# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O valor numérico que cai num número curto: ∫ 3x² de 0 a 2 é 8, e não 8,0000... com 30 algarismos.

A integral, a raiz, a derivada e a série numéricas dão um número arredondado. Se ele coincide com um número curto (8, 1/3, 0,25), o valor passa a ser esse
número exato em toda a folha. Assim `u − 8`, `u == 8`, `u < 8`, `floor(u)`, `mod(u; 2)` e `1/(u − 8)` partem do mesmo valor, e não têm como se contradizer.

1. Primeiro a prova: a primitiva exata, a regra da derivada ou a raiz posta na equação. Com ela, não há aviso.
2. Sem prova, a conta se refaz com 60 algarismos e com 120 (numa integral só, os 60 podem bastar). O número curto só vale se a distância até ele some no ruído. Uma diferença de 10⁻⁴⁰
   escrita na folha não some, e o valor fica como estava. Numa integral com salto, o corte tem 32 algarismos certos, e não mais: ali bastam 31, se a distância muda de
   um nível para o outro; a que não muda é uma parcela de verdade. Se o tempo acaba antes, a distância tem de caber no erro das duas contas do motor.
3. O aviso não é do valor, que a tela já mostra com dez algarismos. É da resposta que se apoia na coincidência: a igualdade, a parte inteira em cima do salto, a
   diferença que dá zero, a divisão por zero. `apoiado` diz se uma parte da fórmula depende de um valor assim, por qualquer caminho: nome, função ou parâmetro."""
from __future__ import annotations

import dataclasses
import time
from fractions import Fraction

import sympy as sp

from . import calculo as C
from . import confirmar as K
from . import dominio as D
from . import linear as L
from . import unidades as U

# (denominador da mantissa, algarismos do motor que têm de coincidir): quanto mais curto o número, menos algarismos bastam para não ser acaso
FAIXAS = ((10**9, 25), (1000, 15))
MAIOR_ESCALA = 2000  # em bits, perto de 10^600: a fração de exp(10^9) teria 400 milhões de algarismos
DE_UMA_CONTA = 31  # algarismos certos que bastam a uma integral, raiz, derivada ou série que não ganha mais deles nos níveis
PARADA = 100  # a distância que muda menos de 1/100 entre os dois níveis não é ruído: alguém somou 10⁻³² na folha
FIRMES = 5  # algarismos da distância que têm de ser os mesmos nos dois níveis, para ela seguir adiante
DO_MOTOR = 18  # os que as duas contas do próprio motor têm de ter em comum, se o tempo acaba antes dos níveis
ATE_AQUI = 28.0  # segundos de uma linha: depois disso não se começa conferência nova, que o prazo da linha é 35
FINO = 300  # em bits: mais que os 30 algarismos do motor, só o valor cuja diferença se provou
MAIS_CASAS = 2000  # algarismos que uma diferença lida da expressão exata pode pedir
MAIS_OPERACOES = 15  # integrando maior que isto não se tenta integrar em letras
PRAZO_DA_PROVA = 2.0  # segundos da integral em letras; sem ela, a conferência numérica decide
MAIOR_POTENCIA = 40  # (1 − x)^100000 não se abre termo a termo


def numero(v):
    """O racional curto que coincide com o número arredondado `v`, ou None."""
    if not isinstance(v, sp.Float) and v.has(sp.Float) and v.is_number:  # 11,26…/ln(5): meio arredondado
        v = sp.N(v, C.PRECISAO)
    if not isinstance(v, sp.Float) or not v.is_finite or not v or abs(v._mpf_[2] + v._mpf_[3]) > MAIOR_ESCALA:
        return None
    exato = Fraction(int(sp.Rational(v).p), int(sp.Rational(v).q))
    e = int(sp.floor(sp.log(abs(v), 10)))
    escala = Fraction(10) ** e
    for maior, algarismos in FAIXAS:
        r = (exato / escala).limit_denominator(maior) * escala
        if abs(r - exato) <= abs(exato) / 10**algarismos:
            return sp.Rational(r.numerator, r.denominator)
    return None


def _vale(f, q) -> bool:
    return f is not None and not f.sondando and not K._na_amostra() and isinstance(q, U.Grandeza) and isinstance(q.valor, sp.Expr) and not q.valor.free_symbols


def _chave(f, no, locais) -> tuple:
    return id(no), f.caminho, K._pontos(locais, 25)


def guardado(no, locais):
    """O valor já trocado nesta parte da fórmula, no motor ou num nível, ou None."""
    f = K.folha()
    return None if f is None or not f.curtos or f.sondando else f.curtos.get(_chave(f, no, locais))


def encaixar(no, locais, q, fazer, prova=None, uma_conta=False, erro=None):
    """`q`, ou o número curto em que ele cai. `fazer()` refaz a conta no nível corrente. `prova(r)`: True se r é o valor exato, False se há prova de que não é, e
    None se não se sabe. `uma_conta`: `no` é uma só integral, raiz, derivada ou série; `erro`: quanto as duas contas do motor diferiram."""
    f = K.folha()
    if D.nivel.get() is not None or not _vale(f, q):
        return q
    if isinstance(q.valor, sp.Float) and q.valor._prec > FINO:
        return q  # já veio daqui: 1 − e^(−300) com os algarismos que mostram a diferença
    r = numero(q.valor)
    if r is None:
        return q
    chave, provado = _chave(f, no, locais), None
    if chave in f.nao_curtos:
        return q
    if prova is not None:
        try:
            provado = prova(r)
        except K._falhas():
            provado = None
    if provado is None:
        provado = False
        vale, fino = _confere(f, r, fazer, uma_conta)
        if vale is None:  # o tempo acabou
            pior = abs(r) * sp.Float(10, 20) ** -DO_MOTOR
            vale = uma_conta and erro is not None and sp.Float(str(erro), 20) <= pior and abs(sp.N(q.valor, C.PRECISAO) - r) <= max(sp.Float(str(erro), 20), abs(r) * sp.Float(10, 20) ** -DE_UMA_CONTA)
    else:
        vale, fino = provado, None if provado else _confere(f, r, fazer, uma_conta, True)[1] or _pela_prova(r, getattr(prova, "falta", None))
        if not vale and fino is None:  # há prova de que não é r, e não há algarismos para mostrar a diferença
            f.apoiados.update((id(no), *f.caminho))
    if not vale:
        f.vivos.append(no)
        f.nao_curtos.add(chave)
        if fino is None:
            return q
        novo = f.curtos[chave] = dataclasses.replace(q, valor=fino, perda=0)
        return novo
    f.vivos.append(no)
    if not provado:
        f.apoiados.update((id(no), *f.caminho))
    novo = f.curtos[chave] = dataclasses.replace(q, valor=r, perda=0)
    return novo


def _pela_prova(r, falta):
    """1 − e^(−300): a diferença que os níveis não alcançam sai da própria expressão exata, com os algarismos que ela pedir."""
    if falta is None:
        return None
    d = abs(sp.N(falta, 20))
    if not d.is_finite or not d or d > abs(r) * sp.Float("1e-20"):
        return None
    casas = 40 - int(sp.floor(sp.log(d / abs(r), 10)))
    return sp.N(r + falta, casas) if casas <= MAIS_CASAS else None


def _confere(f, r, fazer, uma_conta, outro=False) -> tuple:
    """Refeita com 60 e 120 algarismos, a conta se aproxima de r como só o ruído se aproxima? None: o tempo acabou antes.
    Se não, e a distância é a mesma nos dois, vai junto o valor com os algarismos do último nível: com 30, `u − 8` daria um zero que não é.
    `outro`: já há prova de que o valor não é r."""
    antes, _fim = None, getattr(K._linha, "fim", None)
    agora = time.monotonic()
    prazo = min(K.PRAZO, ATE_AQUI - (agora - f.comeco))
    if prazo < 0.2 and K.PRAZO > 0.2:
        return None, None
    a_fundo, f.a_fundo = f.a_fundo, True
    K._linha.fim = agora + prazo
    usadas = C._usadas.copy()
    try:
        for p in K.NIVEIS[:2]:
            with D.durante(D.nivel, p):
                q = K._contando("calada", fazer)
                d = abs(sp.N(C._num(q).valor, p) - r) / abs(r)
            if not outro and d < sp.Float(10, 20) ** (10 - p) and (uma_conta or p > K.NIVEIS[0]):
                return True, None
            if antes is not None:
                ruido = max(d, antes) < sp.Float(10, 20) ** -DE_UMA_CONTA and PARADA * abs(d - antes) > antes
                if not outro and (d <= antes * sp.Float(10, 20) ** (30 - (p - K.NIVEIS[0])) or uma_conta and ruido):
                    return True, None
                # numa integral com salto, a diferença traz junto o erro do corte, que muda de um nível para o outro: ela não serve
                firme = d > 0 and (abs(d - antes) <= antes * sp.Float(10, 20) ** -FIRMES or outro and antes < sp.Float(10, 20) ** -40 and d > sp.Float(10, 20) ** (20 - p))
                return False, sp.N(C._num(q).valor, p) if firme else None
            antes = d
    except (K._SemPrazo, C._Inconclusivo):
        return (None if antes is None or antes < sp.Float(10, 20) ** -DE_UMA_CONTA else False), None
    except K._falhas():
        return False, None
    finally:
        K._linha.fim, f.a_fundo = _fim, a_fundo
        C._usadas.clear()
        C._usadas.update(usadas)
    return False, None


def argumento(no, q, amb, locais):
    """Um lado da comparação, um argumento de degrau ou um divisor: também a soma de duas integrais pode cair num número curto."""
    if q.valor.is_Rational or not isinstance(q.valor, sp.Expr) or K._na_amostra():  # numa integral, passam por aqui centenas de pontos
        return q
    if locais and not C._nomes_em(no, set()).isdisjoint(locais):
        return q  # o parâmetro já chega arredondado, e refazer a conta aqui não prova nada: quem troca é a chamada da função
    achado = guardado(no, locais)
    return achado if achado is not None else encaixar(no, locais, q, lambda: C.avaliar_grandeza(no, amb, locais), da_expressao(no, amb, locais))


def do_nome(no, q, amb):
    """O valor que um nome guarda."""
    return encaixar(no.expr, {}, q, lambda: C.avaliar_grandeza(no.expr, amb), da_expressao(no.expr, amb, {}))


# ---------- quem se apoia numa coincidência sem prova ----------

def apoiado(no) -> bool:
    f = K.folha()
    if f is None or not (f.apoiados or f.nomes_apoiados or f.parametros_apoiados):
        return False
    unidades = {id(n) for u in C._nos(no) if isinstance(u, L.Unidade) for n in C._nos(u.expr)}  # o s de [s] é o segundo, e não a variável s da folha
    return any(id(n) in f.apoiados or isinstance(n, (L.Nome, L.Chamada)) and id(n) not in unidades and (n.nome in f.nomes_apoiados or n.nome in f.parametros_apoiados) for n in C._nos(no))


def avisar(*nos) -> None:
    """A resposta que acabou de sair está em cima do empate, do salto ou do zero. Se um valor dela é só coincidência conferida, a linha diz."""
    if D.nivel.get() is None and any(map(apoiado, nos)):
        K.ressalva(K.COINCIDEM)


def na_lista(nos, args, q, iguais=True) -> None:
    """Função de lista ou de matriz: soma, média, desvio, moda, mediana, quartil, correlação, ajuste, det, autovalores... O valor que só coincide com um número exato faz o empate
    com outro elemento, ou o zero do resultado, e a função compara, ordena, subtrai ou conta com ele. Dado digitado nunca é apoiado: a primeira linha sai.
    `iguais`: False na conta entre matrizes, em que só o zero conta."""
    if not any(map(apoiado, nos)):
        return
    firmes, soltos = [], []
    for n, a in zip(nos, args):
        elementos = list(a.elementos()) if isinstance(a, C.M.Matriz) else ()
        if not isinstance(a, C.M.Matriz):
            (soltos if apoiado(n) else firmes).append(a)
        elif isinstance(n, L.MatrizLiteral) and sum(map(len, n.linhas)) == len(elementos):
            for x, e in zip((x for linha in n.linhas for x in linha), elementos):
                (soltos if apoiado(x) else firmes).append(e)
        else:
            (soltos if apoiado(n) else firmes).extend(elementos)
    valores = [getattr(e, "valor", None) for e in soltos]
    outros = {getattr(e, "valor", None) for e in firmes}
    saida = q.elementos() if isinstance(q, C.M.Matriz) else (q,)
    if iguais and (len(set(valores)) < len(valores) or outros.intersection(valores)) or any(getattr(e, "valor", None) == 0 for e in saida):
        avisar(*nos)


NA_BORDA = ("asin", "acos", "asec", "acsc", "acosh", "asech")  # em 1 e −1 acaba o domínio: um pouco além, a conta não teria valor
SEM_CORTE = ("arg", "Im")  # o zero destas diz que o número é real, e não com que número ele coincide


def na_funcao(oficial, nos, args, q) -> None:
    """ln(s), acosh(s), sin(π·s), tan(π·s): o zero sai porque s vale 1 e nada mais, e um s só parecido com 1 daria outro número. Com o argumento zero, quem fez o zero já avisou."""
    if not any(map(apoiado, nos)) or not all(isinstance(a, U.Grandeza) for a in args):
        return
    if q.valor == 0 and oficial not in SEM_CORTE and all(a.valor != 0 for a in args) or oficial in NA_BORDA and abs(args[0].valor) == 1:
        avisar(*nos)


def no_limite(no, amb, locais) -> None:
    """O limite com um valor que só coincide. Se a expressão tem valor no próprio ponto, a conta feita ali diz o que se apoia na coincidência. Se não tem, como ln(s)/x no 0,
    é a coincidência que pode decidir entre um número e o infinito."""
    if D.nivel.get() is not None or not apoiado(no):
        return
    try:
        q0 = C._limite(no.args[2], amb, locais)
        C.avaliar_grandeza(no.args[0], amb, {**locais, no.args[1].nome: q0})
    except K._falhas():
        avisar(no)


def anotar(no, falhou: bool) -> None:
    """O nome que esta linha define se apoia numa coincidência?"""
    f = K.folha()
    if f is None:
        return
    f.comeco = time.monotonic()  # a linha seguinte começa agora
    if not isinstance(no, (L.Definicao, L.DefinicaoDeElemento, L.DefinicaoDeFuncao)):
        return
    if not falhou and apoiado(no.expr):
        f.nomes_apoiados.add(no.nome)
    elif not isinstance(no, L.DefinicaoDeElemento):  # os outros elementos do vetor continuam
        f.nomes_apoiados.discard(no.nome)


# ---------- as provas ----------

def _em_letras(corpo, variavel, dims, amb, locais, onde):
    """(a expressão exata, o símbolo), ou None."""
    if C._tem_especial(corpo):
        return None
    t = sp.Dummy("x", real=True)
    e = C._FuncaoNumerica(corpo, variavel, dims, amb, locais, onde).grandeza(t).valor
    return (e, t) if isinstance(e, sp.Expr) and e.free_symbols <= {t} and not e.has(sp.Float) else None


def da_expressao(no, amb, locais):
    """A conta relida desde a origem, sem arredondar: Σ 5^k/k! vezes e⁻⁵ é 1 por álgebra."""
    def prova(r):
        v = C._num(C._operando(no, amb, locais)).valor
        if not v.is_number or v.has(sp.Float) or sp.count_ops(v) > C.MAX_NOS_EXATO:
            return None
        prova.falta = v - r
        return True if D.nulo(v - r) else None if D.separar(v - r) is None else False
    return prova


def da_derivada(no, amb, locais):
    def prova(r):
        q0 = C._limite(no.args[2], amb, locais)
        lida = _em_letras(no.args[0], no.args[1].nome, q0.dims, amb, locais, "derivada")
        if lida is None:
            return None
        prova.falta = sp.diff(*lida).subs(lida[1], q0.valor) - r
        return D.nulo(prova.falta)
    return prova


def da_raiz(no, amb, locais):
    """A raiz achada está a menos de 10⁻²⁵ de r; se r satisfaz a equação, é ele."""
    def prova(r):
        eq, q0 = no.args[0], C._limite(no.args[2], amb, locais)
        em = {**locais, no.args[1].nome: U.Grandeza(r, q0.dims)}
        with D.durante(D.preservar):
            a, b = (C._num(C.avaliar_grandeza(x, amb, em)) for x in (eq.esq, eq.dir))
        d = a.valor - b.valor
        return D.nulo(d) if (a.dims == b.dims or b.sem_dimensao and b.valor.is_zero) and d.is_number and not d.has(sp.Float) else None
    return prova


def _no_infinito(e, t, lado: int):
    """O limite de uma soma de termos simples em ±∞, ou None. O `limit` do SymPy não volta com exp(−x/10²⁰⁰)·sen(x/10²⁰⁰)."""
    total = sp.S.Zero
    for termo in sp.Add.make_args(sp.expand(e)):
        fora, dentro = termo.as_independent(t, as_Add=False)
        if dentro == 1:
            total += fora
            continue
        some = valor = None
        for f in sp.Mul.make_args(dentro):
            base, x = f.as_base_exp()
            if isinstance(f, sp.exp) or base.is_number:
                p = sp.Poly(x * (1 if isinstance(f, sp.exp) else sp.log(base)), t) if x.is_polynomial(t) else None
                if p is None or p.degree() < 1 or p.LC() * lado ** p.degree() >= 0:
                    return None
                some = True  # a exponencial que cai vence qualquer potência
            elif isinstance(f, sp.erf) and f.args[0].is_polynomial(t) and sp.degree(f.args[0], t) == 1 and valor is None:
                valor = sp.sign(sp.Poly(f.args[0], t).LC()) * lado
            elif not (isinstance(f, (sp.sin, sp.cos)) and f.args[0].is_polynomial(t) or base == t and x.is_number):
                return None
        if some:
            continue
        if valor is None or len(sp.Mul.make_args(dentro)) > 1:
            if dentro.as_base_exp()[0] == t and dentro.as_base_exp()[1].is_negative and lado > 0:  # 1/x²
                continue
            return None
        total += fora * valor
    return total


def _integral_em_letras(e, t, a, b):
    """O valor exato pela primitiva, ou None. Só SymPy: roda à parte, com prazo, porque uma integral em letras pode não voltar nunca."""
    if e.is_polynomial(t):
        primitiva = sp.integrate(sp.expand(e), t)
    elif sp.count_ops(e) <= MAIS_OPERACOES and not e.has(sp.Abs, sp.sign, sp.Max, sp.Min, sp.floor, sp.ceiling, sp.Piecewise, sp.tan):
        # a numérica já provou que a integral existe; a primitiva só confirma o valor. Ela tem de ser contínua: nada de tangente nem de arco
        from sympy.integrals.manualintegrate import manualintegrate
        primitiva = manualintegrate(e, t)
        if primitiva.has(sp.Integral, sp.Piecewise, sp.tan, sp.atan, sp.acot) or sp.powsimp(sp.expand(sp.diff(primitiva, t) - e)) != 0:
            return None
    else:
        return None
    valor = [_no_infinito(primitiva, t, 1 if x > 0 else -1) if x.is_infinite else primitiva.subs(t, x) for x in (a, b)]
    return None if None in valor else valor[1] - valor[0]



def _sem_parenteses(no):
    while isinstance(no, L.Parenteses):
        no = no.expr
    return no


def _valor_provado(op, numero, amb, *, primitiva=None):
    """Só expressões reais fechadas. A conta numérica já verificou a árvore original."""
    from .simbolico import _Conversor
    from sympy.calculus.util import continuous_domain

    nome = op.args[1].nome
    t = sp.Dummy(nome, real=True)
    ler = _Conversor("simbolico").expr
    corpo = op.args[0]
    if op.nome == "resolver":
        if not isinstance(corpo, L.Operacao) or corpo.op not in ("=", "=="):
            return None
        # A álgebra não pode cancelar uma restrição de domínio da equação.
        if any(isinstance(n, L.Operacao) and (n.op == "/" or n.op == "^" and
               not (isinstance(n.dir, L.Numero) and n.dir.valor in (1, 2))) for n in C._nos(corpo)):
            return None
        pol = sp.Poly(ler(corpo.esq, amb, {nome: t}) - ler(corpo.dir, amb, {nome: t}), t)
        if not (pol.domain.is_QQ or pol.domain.is_ZZ) or pol.degree() not in (1, 2):
            return None
        # A aproximação identifica a raiz, nunca demonstra a igualdade.
        raizes = set(pol.real_roots())
        perto = [r for r in raizes if K._coincidem(numero, r, DO_MOTOR)]
        if len(perto) == 1 and all(r == perto[0] or not K._coincidem(numero, r) for r in raizes):
            return perto[0]
        return None

    e = ler(corpo, amb, {nome: t})
    pontas = [ler(x, amb, {}) for x in op.args[2:]]
    if e.free_symbols - {t} or any(not p.is_number or not p.is_real or not p.is_finite or p.has(sp.Float)
                                 for p in pontas if primitiva is None or p not in (sp.oo, -sp.oo)):
        return None
    if (e.has(sp.Float) or sp.count_ops(e) > MAIS_OPERACOES or
            any(p.exp.is_number and abs(p.exp) > MAIOR_POTENCIA for p in e.atoms(sp.Pow))):
        return None
    if op.nome == "derivada":
        ponto, = pontas
        return sp.diff(e, t).subs(t, ponto)
    a, b = pontas
    if primitiva is not None:
        # A via do selo já provou o domínio na árvore original. Ainda
        # exigimos a identidade da derivada e cada limite separadamente.
        f = primitiva(t)
        if f.has(sp.Integral, sp.Piecewise, sp.Float) or sp.cancel(sp.diff(f, t)-e) != 0:
            return None
        def ponta(p, direcao):
            v = f.subs(t, p)
            if not p.is_finite or not v.is_finite:
                v = sp.limit(f, t, p, dir=direcao)
            return v if v.is_real and v.is_finite and not v.has(sp.Limit, sp.Float) else None

        u = ponta(a, "+" if a < b else "-")
        v = ponta(b, "-" if a < b else "+")
        return None if u is None or v is None else v-u
    trecho = sp.Interval(min(a, b), max(a, b))
    if continuous_domain(e, t, trecho) != trecho:
        return None
    f = sp.integrate(e, t)
    if f.has(sp.Integral, sp.Piecewise, sp.Float) or continuous_domain(f, t, trecho) != trecho:
        return None
    if sp.simplify(sp.diff(f, t) - e) != 0:
        return None
    return f.subs(t, b) - f.subs(t, a)


def _termo_numerico(n):
    """Fator racional, chamada e expoente, sem cancelar denominadores."""
    n = _sem_parenteses(n)
    fator = Fraction(1)
    if isinstance(n, L.Operacao) and n.op in ("*", "×", "/"):
        a, b = C._fracao(n.esq), C._fracao(n.dir)
        if b:
            fator, n = (1/b if n.op == "/" else b), _sem_parenteses(n.esq)
        elif a and n.op != "/":
            fator, n = a, _sem_parenteses(n.dir)
    expoente = 1
    if isinstance(n, L.Operacao) and n.op == "^" and isinstance(n.dir, L.Numero) and n.dir.valor == 2:
        n, expoente = _sem_parenteses(n.esq), 2
    if isinstance(n, L.Chamada) and n.nome in ("integral", "derivada", "resolver"):
        return sp.Rational(fator.numerator, fator.denominator), n, expoente
    return None


def residuo_exato(no, amb):
    """Prova a diferença em letras. Sem prova não há autorização para escrever zero."""
    from .simbolico import _Conversor, com_prazo
    no = _sem_parenteses(no)
    if not isinstance(no, L.Operacao) or no.op not in ("+", "-"):
        return None
    termo = _termo_numerico(no.esq)
    invertida = termo is None
    if invertida:
        termo = _termo_numerico(no.dir)
    if termo is None:
        return None
    fator, chamada, expoente = termo
    outra = no.esq if invertida else no.dir
    if len(chamada.args) != (4 if chamada.nome == "integral" else 3) or not isinstance(chamada.args[1], L.Nome):
        return None
    f = K.folha()
    achada = K._achar_integral(f, chamada, {})
    if not achada or f.sem_tempo or f.ressalvas or not isinstance(achada[0], U.Grandeza) or not achada[0].sem_dimensao:
        return None
    # Não inferir o valor de parâmetros arredondados, de ramos ou de uma segunda operação.
    for n in C._nos(no):
        if isinstance(n, (L.Nome, L.Chamada)) and n.nome in amb.nomes:
            return None
        if isinstance(n, L.Chamada) and n is not chamada and C.nome_oficial(n.nome) not in ("sqrt", "sin", "cos", "ln", "exp"):
            return None
        if isinstance(n, (L.Medida, L.Unidade, L.Indice, L.Fatorial, L.MatrizLiteral, L.Faixa)):
            return None

    def provar():
        valor = _valor_provado(chamada, achada[0].valor, amb)
        if valor is None or not valor.is_finite or not valor.is_real or valor.has(sp.Float):
            return None
        if not K._coincidem(achada[0].valor, valor, DO_MOTOR):
            return None
        alvo = _Conversor("simbolico").expr(outra, amb, {})
        if not alvo.is_number or not alvo.is_finite or not alvo.is_real or alvo.has(sp.Float):
            return None
        v = fator * valor**expoente
        diferenca = v + alvo if no.op == "+" else (alvo - v if invertida else v - alvo)
        if D.nulo(diferenca):
            return sp.S.Zero
        return D.separar(diferenca) if diferenca.is_real else None

    try:
        return com_prazo(provar, PRAZO_DA_PROVA)
    except (*K._falhas(), NotImplementedError, sp.PolynomialError):
        return None


def da_integral(no, amb, locais):
    def prova(r):
        pontas = [sp.oo * C._infinito(x) if C._infinito(x) else C._limite(x, amb, locais) for x in no.args[2:4]]
        dims = next((q.dims for q in pontas if isinstance(q, U.Grandeza) and not (q.sem_dimensao and q.valor.is_zero)), U.SEM)
        lida = _em_letras(no.args[0], no.args[1].nome, dims, amb, locais, "integral")
        a, b = (q.valor if isinstance(q, U.Grandeza) else q for q in pontas)
        if lida is None or a.has(sp.Float) or b.has(sp.Float):
            return None
        e, t = lida
        if sp.count_ops(e) > 4 * MAIS_OPERACOES or any(p.exp.is_number and abs(p.exp) > MAIOR_POTENCIA for p in e.atoms(sp.Pow)):
            return None
        from .simbolico import com_prazo
        d = com_prazo(lambda: _integral_em_letras(e, t, a, b), PRAZO_DA_PROVA)  # passou do prazo: ErroDeCalculo, que conta como "sem prova"
        if d is None:
            return None
        d -= r
        prova.falta = d
        return D.nulo(d) if d.is_number and d.is_finite else None
    return prova
