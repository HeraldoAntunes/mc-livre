# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Domínio das curvas 2D no parâmetro da malha, em unidades internas do motor.

A árvore original conserva divisores que somem ao simplificar. As sondagens e
as substituições usam o avaliador da folha. Nunca se executa o texto da curva.
"""
from __future__ import annotations

from bisect import bisect_left, bisect_right
import math
import time

import sympy as sp

from .mensagens import diz, para_json
from . import calculo as C
from . import dominio as D
from . import lados
from . import linear as L
from . import unidades as U

# Limites de trabalho por série. A malha já calculada é mantida ao atingi-los.
_MAX_NOS = 256
_MAX_CORTES = 64
_MAX_GRAU = 12
_MAX_SONDAGENS = 24
_PRAZO_LIMITES = 1.0  # segundos para todos os limites não imediatos da série
_T = sp.Dummy("t", real=True)


def _como(valor, ponto) -> U.Grandeza:
    """O valor com a medida de um ponto da variável. A variável em °C ou em K continua temperatura: sem isso, T < 50 [°C] avisava."""
    return U.Grandeza(valor, ponto.dims, papel=U.KELVIN if ponto.absoluta else ponto.papel)


class _SemProva(Exception):
    pass


def _afim(expr, t):
    a = expr.coeff(t)
    b = expr - a*t
    if a == 0 or a.has(t) or b.has(t):
        raise _SemProva
    return a, b


def _periodicos(arg, t, lo, hi, passo, origem):
    """Soluções de a·t + b = origem + k·passo, inclusive nas bordas."""
    a, b = _afim(arg, t)
    u, v = ((a*x+b-origem)/passo for x in (lo, hi))
    i, j = int(sp.ceiling(min(u, v))), int(sp.floor(max(u, v)))
    if j-i >= _MAX_CORTES:
        raise _SemProva
    return [(origem+k*passo-b)/a for k in range(i, j+1)]


def _zeros(expr, t, lo, hi):
    if not expr.has(t):
        return []
    if expr.is_Mul:
        return [z for f in expr.args for z in _zeros(f, t, lo, hi)]
    if expr.is_Pow and expr.base.is_positive:
        return []
    if expr.is_Pow and expr.exp.is_number:
        return _zeros(expr.base, t, lo, hi) if expr.exp.is_positive else []
    if expr.func in (sp.sin, sp.cos, sp.tan, sp.cot):
        fase = sp.pi/2 if expr.func in (sp.cos, sp.cot) else 0
        return _periodicos(expr.args[0], t, lo, hi, sp.pi, fase)
    if expr.func in (sp.exp, sp.sec, sp.csc):
        return []
    if expr.func == sp.Abs:
        return _zeros(expr.args[0], t, lo, hi)
    if expr.is_Add and len(expr.atoms(sp.Abs)) == 1:
        # Resolver em cada sinal, só aceitando raízes no ramo correspondente.
        modulo = next(iter(expr.atoms(sp.Abs)))
        u = modulo.args[0]
        candidatos = []
        for sinal in (-1, 1):
            for z in _zeros(expr.xreplace({modulo: sinal*u}), t, lo, hi):
                if (sinal*u.subs(t, z)).is_nonnegative is None:
                    raise _SemProva
                if (sinal*u.subs(t, z)).is_nonnegative:
                    candidatos.append(z)
        return candidatos
    if expr.func == sp.log:
        return _zeros(expr.args[0]-1, t, lo, hi)
    # Limitar antes de desenvolver potências ou procurar raízes.
    if any(p.exp.is_Integer and abs(p.exp) > _MAX_GRAU for p in expr.atoms(sp.Pow)):
        raise _SemProva
    if not expr.is_rational_function(t):
        raise _SemProva
    p = sp.Poly(expr.as_numer_denom()[0], t)
    if p.degree() > _MAX_GRAU:
        raise _SemProva
    if p.degree() < 1:
        return []
    if p.degree() == 1:
        return [-p.nth(0)/p.nth(1)]
    if p.degree() == 2:
        d = p.discriminant()
        if d.is_negative:
            return []
        if not d.is_nonnegative:
            raise _SemProva
        return [(-p.nth(1)+s*sp.sqrt(d))/(2*p.nth(2)) for s in (-1,1)]
    if p.domain.is_ZZ or p.domain.is_QQ:
        return [x for x, _ in p.real_roots(multiple=False, radicals=False)]
    raise _SemProva


_SUAVES = frozenset("sin cos atan sinh cosh tanh asinh exp abs min max hypot rad graus".split())


def _fronteiras(arvores, var, ts, nums, amb, avaliar, log_x, log_y, tipo):
    """Recolhe as restrições ANTES de cancelar termos, inclusive nas funções
    definidas acima. Os dois lados de se são candidatos, verificados depois."""
    t = _T
    local = {var: _como(t, ts[0])}
    lo, hi = ts[nums.index(min(nums))].valor, ts[nums.index(max(nums))].valor
    eventos = {}
    pendentes = []
    restantes = _MAX_NOS
    tem_ramos = tem_log = tem_soma = False

    def registrar(raizes, causa):
        for z in raizes:
            if lo <= z <= hi:
                if len(eventos) >= _MAX_CORTES:
                    raise _SemProva
                eventos.setdefault(z, set()).add(causa)

    def zeros(expr, causa):
        try:
            registrar(_zeros(D.reduzir(expr), t, lo, hi), causa)
        except (_SemProva, sp.PolynomialError, ValueError, TypeError):
            pendentes.append(expr)

    def visitar(no, ambiente, nomes):
        nonlocal restantes, tem_ramos, tem_log, tem_soma
        restantes -= 1
        if restantes < 0:
            raise _SemProva

        def q(n):
            return avaliar(n, ambiente, nomes)

        if isinstance(no, (L.Nome, L.Numero, L.Unidade)):
            return
        if isinstance(no, L.Parenteses):
            visitar(no.expr, ambiente, nomes)
        elif isinstance(no, (L.Medida, L.Graus, L.Oposto, L.Nao)):
            visitar(no.arg, ambiente, nomes)
        elif isinstance(no, L.Operacao):
            for filho in (no.esq, no.dir):
                visitar(filho, ambiente, nomes)
            if no.op == "/":
                zeros(C._operando(no.dir, ambiente, nomes).valor, "divisor")
            elif no.op == "^":
                e = q(no.dir).valor
                if e.has(t):
                    if q(no.esq).valor.is_positive is not True:
                        pendentes.append(None)
                elif not e.is_positive or not e.is_Integer:
                    zeros(C._operando(no.esq, ambiente, nomes).valor, "divisor" if not e.is_positive else "dominio")
            elif no.op in L.COMPARACOES:
                tem_ramos = True
                zeros(C._operando(no.esq, ambiente, nomes).valor-C._operando(no.dir, ambiente, nomes).valor, "ramo")
        elif isinstance(no, L.Chamada):
            if no.nome == "sum" and no.nome not in ambiente.nomes and len(no.args) == 4:
                # Uma soma finita de funções contínuas é contínua no domínio
                # comum. Visitar antes de somar, para não cancelar um furo.
                indice, inicio, fim, corpo = no.args
                a, b = C._fracao(inicio), C._fracao(fim)
                if (not isinstance(indice, L.Nome) or a is None or b is None or
                        a.denominator != 1 or b.denominator != 1 or not 0 <= b-a < restantes):
                    raise _SemProva
                tem_soma = True
                try:
                    for k in range(int(a), int(b)+1):
                        visitar(corpo, ambiente, {**nomes, indice.nome: U.pura(sp.Integer(k))})
                except C.ForaDoDominio as erro:
                    raise _SemProva from erro
                return
            for arg in no.args:
                visitar(arg, ambiente, nomes)
            definida = ambiente.nomes.get(no.nome)
            if definida and isinstance(definida[1], C._Funcao):
                f = definida[1]
                visitar(f.expr, f.ambiente, dict(zip(f.params, map(q, no.args), strict=True)))
                return
            nome = C.nome_oficial(no.nome)
            if nome in _SUAVES or nome in ("se", "if"):
                return
            if nome not in ("sqrt","root","ln","log","log2","log10","tan","sec","cot","csc",
                            "asin","acos","sign","floor","ceil","trunc"):
                pendentes.append(None)
                return
            if nome in D.LOGS:
                tem_log = True
                return
            arg = q(no.args[0]).valor
            if not arg.has(t):
                return
            if nome in ("tan","sec","cot","csc"):
                zeros(sp.cos(arg) if nome in ("tan","sec") else sp.sin(arg), "divisor")
            elif nome in ("asin","acos"):
                zeros(arg**2-1, "dominio")
            elif nome in ("floor","ceil","trunc","sign"):
                tem_ramos = True
                if nome == "sign":
                    zeros(arg, "ramo")
                else:
                    registrar(_periodicos(arg, t, lo, hi, 1, 0), "ramo")
            else:
                zeros(arg, "dominio")
        elif isinstance(no, L.Indice):
            # O elemento de um vetor que não muda ao longo da curva é uma constante. O que muda com a variável continua sem prova.
            for filho in (no.base, *no.args):
                visitar(filho, ambiente, nomes)
            if q(no).valor.has(t):
                pendentes.append(None)
        else:
            pendentes.append(None)

    for no in arvores:
        try:
            visitar(no, amb, local)
        except C.ForaDoDominio:
            pass  # Uma expressão de ramo inativo pode não ter valor.
        except Exception:
            pendentes.append(None)
    # Repassar pelo avaliador da folha no interior de cada ramo. Ele registra
    # os operandos de log antes de qualquer cancelamento, inclusive em funções.
    if tem_log:
        bordas = sorted({lo, hi, *eventos})
        for a, b in zip(bordas, bordas[1:]):
            h = C._H_LATERAL
            origem = a+h if tem_ramos else t
            restricoes = []
            try:
                with D.durante(D.coletor, (restricoes, (b-a)/2)):
                    for no in arvores:
                        avaliar(no, amb, {var: _como(origem, ts[0])})
            except C.ForaDoDominio:
                continue
            except Exception:
                pendentes.append(None)
            for expr, causa in restricoes:
                try:
                    if tem_ramos:
                        expr = expr.subs(h, t-a)
                    registrar((z for z in _zeros(expr, t, a, b) if a <= z <= b), causa)
                except (_SemProva, sp.PolynomialError, ValueError, TypeError):
                    pendentes.append(expr)
    # O domínio da escala se soma ao da curva. Só o ramo ativo pode
    # restringir o eixo em cada intervalo aberto. A igualdade é avaliada à parte.
    def eixos_log(p):
        v = [avaliar(no, amb, {var: _como(p, ts[0])}).valor for no in arvores]
        if tipo == "polar":
            x, y = v[0]*sp.cos(p), v[0]*sp.sin(p)
        elif tipo == "parametrica":
            x, y = v
        else:
            x, y = p, v[0]
        return [q for q, ativo in ((x, log_x), (y, log_y)) if ativo]

    if log_y or (log_x and tipo != "funcao"):
        try:
            if not tem_ramos:
                for expr in eixos_log(t):
                    zeros(expr, "escala")
            else:
                bordas = sorted({lo, hi, *eventos})
                for z in bordas:
                    try:
                        if any(q.is_nonpositive for q in eixos_log(z)):
                            registrar([z], "escala")
                    except C.ErroDeCalculo:
                        # O ponto já está excluído pelo domínio da fórmula.
                        registrar([z], "dominio")
                h = C._H_LATERAL
                for a, b in zip(bordas, bordas[1:]):
                    for ramo in eixos_log(a+h):
                        expr = ramo.subs(h, t-a)
                        registrar((z for z in _zeros(expr, t, a, b) if a < z < b), "escala")
        except Exception:
            pendentes.append(None)
    # Em somas com fronteiras ou ramos, manter os pontos até haver prova
    # lateral de cada parcela. A soma reduzida pode esconder a restrição.
    if tem_soma and (eventos or tem_ramos or tem_log):
        pendentes.append(None)
    return eventos, tem_ramos, pendentes, t, lo, hi, tem_log


# Menos de 4 pontos por volta: o gráfico liga pontos de voltas diferentes e desenha outra onda (sen(200·π·t) em 101 pontos dava uma reta em zero).
_PONTOS_POR_VOLTA = 4
_CONTAS = (L.Parenteses, L.Medida, L.Graus, L.Oposto, L.Operacao)
_VOLTA = {"sin": 2, "cos": 2, "sec": 2, "csc": 2, "tan": 1, "cot": 1}  # em meias voltas


def _fases(arvores, locais, amb, avaliar):
    """Os ângulos (argumento, período) dos senos, cossenos e tangentes da curva, também dentro das funções definidas acima."""
    achadas, restantes = [], [_MAX_NOS]

    def visitar(no, ambiente, nomes) -> bool:  # só com contas e funções: integral, somatório e solução não se refazem aqui
        restantes[0] -= 1
        if restantes[0] < 0:
            return False
        if isinstance(no, (L.Nome, L.Numero, L.Unidade)):
            return True
        if isinstance(no, L.Chamada):
            if not all([visitar(a, ambiente, nomes) for a in no.args]):
                return False
            definida = ambiente.nomes.get(no.nome)
            if definida and isinstance(definida[1], C._Funcao):
                f = definida[1]
                return visitar(f.expr, f.ambiente, dict(zip(f.params, [avaliar(a, ambiente, nomes) for a in no.args], strict=True)))
            if meias := _VOLTA.get(C.nome_oficial(no.nome)):
                achadas.append((avaliar(no.args[0], ambiente, nomes).valor, meias * math.pi))
            return True
        filhos = [no.expr] if isinstance(no, L.Parenteses) else [no.esq, no.dir] if isinstance(no, L.Operacao) else [no.arg] if isinstance(no, _CONTAS) else None
        return filhos is not None and all([visitar(f, ambiente, nomes) for f in filhos])

    for no in arvores:
        try:
            visitar(no, amb, locais)
        except Exception:
            pass  # sem o ângulo, sem aviso
    return achadas


def onda_rapida(arvores, variaveis: dict, amb, avaliar, polar: bool = False, dica: str = "pontos") -> str | None:
    """O aviso da onda que os pontos não acompanham. `variaveis`: nome -> os valores dela na malha (uma na curva, duas na superfície)."""
    guardadas = C._usadas.copy()
    try:
        simbolos = {v: sp.Dummy(v, real=True) for v in variaveis}
        fases = _fases(arvores, {v: _como(s, variaveis[v][0]) for v, s in simbolos.items()}, amb, avaliar)
        if polar:
            fases.append((next(iter(simbolos.values())), 2 * math.pi))
        nums = {v: [float(q.valor) for q in qs] for v, qs in variaveis.items()}
        pior = None
        for angulo, volta in fases:
            f = sp.lambdify(list(simbolos.values()), angulo, "math")
            for v, xs in nums.items():
                if not angulo.has(simbolos[v]):
                    continue
                for fixo in ((0.0,) if len(nums) == 1 else (0, 0.5, 1)):  # a outra variável da superfície: o começo, o meio e o fim
                    local = {w: ys[int(fixo * (len(ys) - 1))] for w, ys in nums.items()}
                    angulos = []
                    for x in xs:
                        try:
                            angulos.append(float(f(*(x if w == v else local[w] for w in nums))))
                        except Exception:
                            angulos.append(math.nan)
                    passos = [abs(b - a) / volta for a, b in zip(angulos, angulos[1:]) if math.isfinite(b - a)]
                    if passos and max(passos) * _PONTOS_POR_VOLTA > 1 + 1e-9 and (pior is None or max(passos) > pior[0]):
                        pior = max(passos), len(xs)
        if pior is None:
            return None
        passo, n = pior
        falta = math.ceil(passo * (n - 1) - 1e-6) * 10
        teto = {"pontos": 2000, "malha": 80}[dica]
        if falta > teto:
            return diz("dominio_grafico.onda_rapida_intervalo", "Onda rápida demais. O desenho pode enganar. Diminua o intervalo.")
        if dica == "malha":
            return diz("dominio_grafico.onda_rapida_malha", f"Onda rápida demais. O desenho pode enganar. Use malha: {falta}.", falta=falta)
        return diz("dominio_grafico.onda_rapida", f"Onda rápida demais. O desenho pode enganar. Use pontos: {falta}.", falta=falta)
    except Exception:
        return None
    finally:
        C._usadas.clear()
        C._usadas.update(guardadas)


def _limite_lateral(v, fim):
    """O ramo já foi escolhido em z ± h. Só h se aproxima de zero pela direita."""
    h = C._H_LATERAL
    res = v.subs(h, 0)
    if res.has(sp.nan, sp.zoo, sp.oo, -sp.oo):
        from .simbolico import com_prazo
        restante = fim - time.monotonic()
        if restante <= 0 or sp.count_ops(v) > 64:
            raise _SemProva
        res = com_prazo(lambda: sp.limit(v, h, 0, dir="+"), prazo=restante)
    if res in (sp.oo, -sp.oo):
        return res
    if (res.has(sp.AccumBounds, sp.Limit, sp.nan, sp.zoo) or
            res.is_finite is not True or res.is_real is not True):
        raise _SemProva
    return res


def _iguais(a, b):
    """Comparar cada coordenada sem aproximar uma diferença pequena por zero."""
    for u, v in zip(a, b, strict=True):
        if u == v:
            continue
        igual = (u-v).is_zero
        if igual is None:
            raise _SemProva
        if not igual:
            return False
    return True


def _classificar(z, causas, valores, tem_ramos, expressoes, antes, depois, fim, tem_log):
    """Cortar apenas o lado que não chega ao valor da amostra. O avaliador
    do MC já resolve condições em z ± h para h positivo infinitesimal."""
    if "escala" in causas:
        return "escala", True, True
    if not tem_ramos:
        if "divisor" not in causas:
            # Uma raiz par que apenas toca zero pode continuar dos dois lados.
            # Testar as células delimitadas pelas restrições, sem arredondar z.
            if valores(z) is None:
                return "dominio", True, True
            esq = valores((antes+z)/2) is None
            dire = valores((z+depois)/2) is None
            return ("dominio", esq, dire) if esq or dire else None
        # A exclusão já foi identificada na expressão original. Para distinguir
        # furo e polo, só agora examinar a forma reduzida. Limites laterais
        # independentes são necessários apenas se há escolha de ramo.
        tipo = "removivel"
        for expr in expressoes:
            v = expr.subs(_T,z)
            if v.has(sp.nan) and expr.is_rational_function(_T) and sp.count_ops(expr) <= 64:
                v = sp.cancel(expr).subs(_T,z)
            if v.has(sp.zoo, sp.oo, -sp.oo):
                return "polo", True, True
            if v.is_finite is not True:
                # A exclusão está provada, mesmo se o limite não existir.
                try:
                    lados = [_limite_lateral(expr.subs(_T,z+s*C._H_LATERAL),fim) for s in (-1,1)]
                    if any(l.is_infinite for l in lados):
                        return "polo", True, True
                    if not _iguais(lados[:1],lados[1:]):
                        tipo = "indefinido"
                except (_SemProva, C.ErroDeCalculo):
                    tipo = "indefinido"
        return tipo, True, True
    real = valores(z)
    h = C._H_LATERAL

    def lateral(sinal):
        # Depois de isolar os zeros, o sinal é constante na célula aberta.
        # Não tomar o limite da expressão reduzida por um lado inexistente.
        if tem_log:
            vizinho = antes if sinal < 0 else depois
            if vizinho == z or valores((z+vizinho)/2) is None:
                return None
        ramo = valores(z+sinal*h)
        if ramo is None:
            raise _SemProva
        return tuple(_limite_lateral(v,fim) for v in ramo)

    esq, dire = lateral(-1), lateral(1)
    if esq is None or dire is None:
        return ("dominio", real is None or esq is None or not _iguais(real, esq),
                real is None or dire is None or not _iguais(real, dire))
    polo = any(v.is_infinite for v in esq+dire)
    if real is None:
        if polo:
            return "polo", True, True
        return ("removivel" if _iguais(esq,dire) else "dominio"), True, True
    cortar_esq, cortar_dir = not _iguais(real,esq), not _iguais(real,dire)
    if not cortar_esq and not cortar_dir:
        return None
    return ("polo" if polo else "salto"), cortar_esq, cortar_dir


def _sondar(expr, t, passos):
    """Para uma restrição que ficou sem solução simbólica, refinar por
    bisseção uma troca de sinal. Sem prova, não declarar continuidade."""
    if expr is None or len(passos) < 2:
        return
    a, b = min(passos), max(passos)
    fila = [(a, b)]
    cache = {}

    def numero(v):
        if v not in cache:
            cache[v] = float(expr.subs(t, v).evalf(20))
        return cache[v]

    while fila and len(cache) < _MAX_SONDAGENS:
        a, b = fila.pop(0)
        m = (a+b)/2
        if not a < m < b:
            continue
        u, v, w = numero(a), numero(m), numero(b)
        if v == 0:
            yield m
        for p, q, vp, vq in ((a,m,u,v),(m,b,v,w)):
            if vp*vq < 0:
                if bisect_left(passos, q)-bisect_right(passos, p) <= 0:
                    yield (p+q)/2
                else:
                    fila.insert(0, (p,q))
            elif len(cache) < 9:
                fila.append((p,q))


def _trechos(n, ausentes, cortes):
    """Pares de índices inclusivos na ordem do parâmetro, até em malha inversa."""
    inicio = None
    for i in range(n):
        if inicio is not None and (i in ausentes or i-1 in cortes):
            yield [inicio, i-1]
            inicio = None
        if inicio is None and i not in ausentes:
            inicio = i
    if inicio is not None:
        yield [inicio,n-1]


def analisar(traco, var, ts, amb, avaliar, xs, ys, fora_escala, log_x, log_y, incerto=False):
    """O contrato usa índices dos pontos originais. Não altera a malha, as
    unidades nem o arquivo .mcl. Vetores explicitamente ligados não são funções."""
    faltam = {i for i,(x,y) in enumerate(zip(xs,ys)) if x is None or y is None}
    cortes = set()
    refinar = set()
    plano = {"parametro": var, "indefinidos": sorted(faltam-set(fora_escala)),
             "fora_escala": fora_escala, "descontinuidades": [], "incerto": False}
    plano["incerto"] = incerto
    if ts and len(ts) > 1 and not incerto:
        guardadas = C._usadas.copy()
        try:
            nums = [float(q.valor) for q in ts]
            if not all(map(math.isfinite, nums)):
                raise _SemProva
            plano["intervalo"] = [min(nums), max(nums)]
            limites, ramos, pendentes, t, inferior, superior, tem_log = _fronteiras(traco.arvores, var, ts, nums, amb, avaliar, log_x, log_y, traco.tipo)

            def valores(p):
                try:
                    local = {var: _como(p, ts[0])}
                    vv = tuple(avaliar(no, amb, local).valor for no in traco.arvores)
                    return None if any(v.is_real is False or v.is_finite is False for v in vv) else vv
                except C.DominioIncerto:
                    raise _SemProva
                except Exception:
                    return None

            # Só substituir a busca de zeros que ficou sem solução. Nunca
            # apagar uma fronteira encontrada ou decidir por amostras.
            if (pendentes and not (limites or ramos or faltam or log_x or log_y)
                    and traco.tipo == "funcao"
                    and lados.sem_zeros_na_faixa(pendentes, t, inferior, superior)):
                pendentes = []
            plano["incerto"] = bool(pendentes)
            if pendentes:
                passos = sorted(nums)
                for expr in pendentes[:2]:
                    for p in _sondar(expr,t,passos):
                        limites.setdefault(sp.Float(p), set()).add("incerta")
            expressoes = ()
            if not ramos and any("divisor" in cs for cs in limites.values()):
                local = {var: _como(t, ts[0])}
                expressoes = [avaliar(no,amb,local).valor for no in traco.arvores]
            eventos = []
            fim_limites = time.monotonic() + _PRAZO_LIMITES
            bordas = [inferior, *sorted(limites), superior]
            for j,z in enumerate(bordas[1:-1], 1):
                causas = limites[z]
                motivo = ("incerta",True,True) if "incerta" in causas else _classificar(
                    z, causas, valores, ramos, expressoes, bordas[j-1], bordas[j+1], fim_limites, tem_log)
                if motivo is None:
                    continue
                rotulo, esq, dire = motivo
                p = float(z)
                eventos.append((p, z, esq, dire))
                plano["descontinuidades"].append({"em":p,"tipo":rotulo})
            if eventos:
                pos = [a[0] for a in eventos]
                for i, (a,b) in enumerate(zip(nums,nums[1:])):
                    if i in faltam or i+1 in faltam:
                        continue
                    lo, hi = min(a,b), max(a,b)
                    dentro = eventos[bisect_left(pos,lo):bisect_right(pos,hi)]
                    if len(dentro) > 1:
                        refinar.add(i)
                    for p,z,esq,dire in dentro:
                        # O float acelera a busca. No empate, decidir com o parâmetro
                        # exato: o polo 1 + 10^(-30) não é a amostra em 1.
                        if lo < p < hi:
                            cortes.add(i)
                            break
                        ini, fim = sorted((ts[i].valor, ts[i+1].valor))
                        if ini < z < fim or (z == ini and dire) or (z == fim and esq):
                            cortes.add(i)
                            break
        except Exception:
            plano["incerto"] = True
        finally:
            C._usadas.clear()
            C._usadas.update(guardadas)
    if plano["incerto"]:
        # Sem autorização para ligar, mostrar os pontos originais e a limitação.
        refinar.update(range(len(xs)-1))
        cortes.update(refinar)
        plano["aviso"] = diz("dominio_grafico.continuidade_incerta_so_pontos_divida", "Continuidade incerta. Só pontos. Divida o intervalo.")
    plano["trechos"] = list(_trechos(len(xs), faltam, cortes))
    for a,b in plano["trechos"]:
        if a == b and len(xs)>1 and (a in cortes or a-1 in cortes):
            refinar.add(min(a,len(xs)-2))
    if refinar and not plano["incerto"]:
        plano["aviso"] = diz("dominio_grafico.poucos_pontos_entre_quebras_aumente", "Poucos pontos entre quebras. Aumente a resolução.")
    if ts and len(ts) > 1 and not plano["incerto"] and (rapida := onda_rapida(traco.arvores, {var: ts}, amb, avaliar, traco.tipo == "polar")):
        plano["aviso"], plano["aviso_partes"] = rapida, para_json(rapida)  # vale mais que o conselho das quebras: aqui a curva desenhada é outra
    plano["refinar"] = sorted(refinar)
    return plano
