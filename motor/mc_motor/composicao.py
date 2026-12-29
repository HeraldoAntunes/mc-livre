# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Propagar os intervalos provados das parcelas de um cálculo composto.

Cada folha guarda a origem das definições conferidas. O valor arredondado de
uma região não é uma prova e nunca é usado como extremo do intervalo.
"""
from fractions import Fraction as Q

from . import intervalos as I, linear as L, prova_trechos as P


class Origens(set):
    """Os nomes sem selo e as definições que permitem refazer um cerco."""
    def __init__(self):
        super().__init__()
        self.definicoes = {}

    def registrar(self, no, r, nomes):
        from . import selos
        entrada = nomes[no.nome]
        prova = None
        if r.selo == "conferido":
            usados = {n.nome for n in selos._partes(no.expr) if isinstance(n, (L.Nome, L.Chamada))}
            if no.nome not in usados:
                prova = no.expr, {n: nomes[n] for n in usados if n in nomes}
        # Uma função pode guardar a definição anterior à redefinição.
        # Manter a própria entrada evita reutilizar um identificador.
        self.definicoes[id(entrada)] = entrada, prova


def _faixa(op, casas):
    from . import fronteiras, selos
    try:
        return I.envolver(op, {}, 1, casas)
    except (I.Fora, ArithmeticError):
        try:
            return P.envolver(op)
        except I.Fora:
            try:
                return fronteiras.envolver(op)
            except I.Fora:
                return selos._faixa_exata(op)


def unidade(no):
    """Grandeza de uma unidade multiplicativa com fator exato em SI."""
    from . import unidades as U
    P.exigir(not U.tem_celsius(no))
    q = U.grandeza_da_unidade(no)
    P.exigir(not q.absoluta and not q.escala and not q.avisos and q.valor.is_Rational and q.valor > 0)
    return q


def _dimensao(op, medidas, ordem=1):
    """A árvore aberta já está em SI. Cada coeficiente de unidade mantém sua dimensão."""
    from . import unidades as U
    if not medidas:
        return U.SEM
    x = op.args[1]

    def ler(no, dx):
        n = P.simples(no)
        if isinstance(n, L.Numero):
            return medidas[id(n)][1] if id(n) in medidas else U.SEM
        if isinstance(n, L.Nome):
            return dx if n == x else U.SEM
        if isinstance(n, L.Oposto):
            return ler(n.arg, dx)
        if isinstance(n, L.Operacao):
            a, b = ler(n.esq, dx), ler(n.dir, dx)
            if n.op in ("+", "-"):
                P.exigir(a == b)
                return a
            if n.op == "^":
                p = I._racional(n.dir)
                P.exigir(b == U.SEM and p is not None)
                return U._vezes(a, p)
            P.exigir(n.op in ("*", "×", "/"))
            return U._diferenca(a, b) if n.op == "/" else U._soma(a, b)
        P.exigir(isinstance(n, L.Chamada) and len(n.args) == 1)
        a = ler(n.args[0], dx)
        if n.nome == "abs":
            return a
        if n.nome in ("sqrt", "raiz"):
            return U._vezes(a, Q(1, 2))
        P.exigir(a == U.SEM)
        return U.SEM

    dx = ler(op.args[2], U.SEM)
    if op.nome == "integral":
        outra = ler(op.args[3], U.SEM)
        if dx == U.SEM and I._racional(op.args[2]) == 0:
            dx = outra
        P.exigir(dx == outra or (outra == U.SEM and I._racional(op.args[3]) == 0))
        return U._soma(ler(op.args[0], dx), dx)
    return U._diferenca(ler(op.args[0], dx), U._vezes(dx, ordem))


def _abrir(op, ambiente, origens, medidas=None, locais=None):
    import sympy as sp
    from . import calculo as C, selos, unidades as U
    marcas = {} if medidas is None else medidas
    aproximados = []
    argumentos = {}
    for nome, q in (locais or {}).items():
        # Não transformar o meio de um intervalo em ponto exato.
        a, b = I._pontas(q.valor)
        P.exigir(a == b and not q.absoluta and not q.escala and not q.avisos)
        argumentos[nome] = U.Grandeza(sp.Rational(a), q.dims)
    limpa = selos._so_numeros(op, C.Resultado("", ""), ambiente, origens, aproximados,
                             medidas=marcas, locais=argumentos)
    P.exigir(not aproximados and (medidas is not None or not marcas))
    return limpa


def _isolar(termos, r, opcoes):
    """Isolar todas as raízes reais em intervalos racionais disjuntos.

    A impressão escolhe uma única raiz. O chamador ainda verifica os
    algarismos internos e as duas pontas do intervalo escolhido.
    """
    import sympy as sp
    from . import selos

    coef = {(i-1,): sp.Rational(i*c) for i, c in termos.items() if i and c}
    P.exigir(coef)
    pol = sp.Poly.from_dict(coef, sp.Dummy(), domain=sp.QQ)
    P.exigir(1 <= pol.degree() <= 3)
    intervalos = pol.intervals(eps=sp.Rational(1, 10**48))
    candidatos = []
    anterior = None
    for (a, b), _ in intervalos:
        P.exigir(anterior is None or anterior < a)
        anterior = b
        faixa = Q(a), Q(b)
        visivel = [selos._na_tela(t, r, opcoes) for t in faixa]
        P.exigir(visivel[0] == visivel[1])
        if visivel[0]:
            candidatos.append(faixa)
    P.exigir(len(candidatos) == 1)
    return tuple(P.limitado(v) for v in candidatos[0])


def derivada_interna(op, definidos, origens, r, opcoes):
    """A segunda derivada usa o coeficiente de Taylor já cercado pelo motor.
    A equação requer uma raiz polinomial inequivocamente identificada."""
    from . import selos
    P.exigir(len(op.args) == 3 and isinstance(op.args[1], L.Nome))
    corpo, variavel, ponto = op.args
    corpo = P.simples(corpo)
    if op.nome == "resolver":
        P.exigir(isinstance(corpo, L.Operacao) and corpo.op in ("=", "==") and I._racional(corpo.dir) == 0)
        corpo = P.simples(corpo.esq)
        ponto = L.Numero("0", Q(0))
    P.exigir(isinstance(corpo, L.Chamada) and corpo.nome == "derivada" and corpo.nome not in definidos)
    P.exigir(len(corpo.args) == 3 and isinstance(corpo.args[1], L.Nome) and P.simples(corpo.args[2]) == variavel)
    f, x, _ = corpo.args
    # A letra interna prende todas as ocorrências no corpo. Se for
    # distinta, a externa não pode variar no corpo por um segundo caminho.
    P.exigir(x == variavel or variavel.nome not in selos._nomes(f))
    chamada = _abrir(L.Chamada("derivada", (f, x, ponto)), definidos, origens)
    termos, a, _, _ = selos._classe(chamada, {})
    P.exigir(all(isinstance(i, int) for i in termos))
    if op.nome == "resolver":
        return _isolar(termos, r, opcoes)
    return _segunda(chamada, a)


def _segunda(chamada, a):
    conta = I._Conta(chamada.args[1].nome, {})
    serie = conta.em(chamada.args[0], conta.numero(a), 2)
    return I._pontas(conta.caber(2*serie[2]))


def envolver(expr, nomes, origens, casas, r, pedida, opcoes):
    """Uma única aritmética de intervalos com arredondamento para fora."""
    from . import calculo as C, selos, unidades as U
    conta = I._Conta(None, {})
    iv = conta.iv
    usados = {}
    definicoes = getattr(origens, "definicoes", {})
    restantes = I.MAX_NOS
    provou_calculo = False

    def parcela(op, ambiente, locais):
        nonlocal restantes, provou_calculo
        P.exigir(len(op.args) == (3 if op.nome == "derivada" else 4) and isinstance(op.args[1], L.Nome))
        medidas = {}
        limpa = _abrir(op, ambiente, origens, medidas, locais)
        restantes -= I._contar(limpa.args)
        P.exigir(restantes >= 0)
        interna = P.simples(limpa.args[0])
        if limpa.nome == "derivada" and isinstance(interna, L.Chamada) and interna.nome == "derivada":
            f, x, alvo = interna.args
            P.exigir(P.simples(alvo) == limpa.args[1] and limpa.args[1].nome not in selos._nomes(f))
            simples = L.Chamada("derivada", (f, x, limpa.args[2]))
            termos, ponto, _, _ = selos._classe(simples, {})
            P.exigir(all(isinstance(i, int) for i in termos))
            dims = _dimensao(simples, medidas, ordem=2)
            a, b = _segunda(simples, ponto)
        else:
            dims = _dimensao(limpa, medidas)
            a, b = _faixa(limpa, casas)
        provou_calculo = True
        faixa = iv.mpf([iv.mpf(a.numerator)/a.denominator, iv.mpf(b.numerator)/b.denominator])
        return U.Grandeza(conta.caber(faixa), dims)

    def grandeza(q):
        P.exigir(isinstance(q, U.Grandeza) and not q.absoluta and not q.escala and
                 not q.avisos and q.valor.is_Rational)
        return U.Grandeza(conta.numero(Q(int(q.valor.p), int(q.valor.q))), q.dims, papel=q.papel)

    def nome(n, ambiente):
        entrada = ambiente[n]
        chave = id(entrada)
        if chave in usados:
            return usados[chave]
        if chave in definicoes:
            _, prova = definicoes[chave]
            P.exigir(prova is not None)
            valor = ler(prova[0], prova[1], {})
        else:
            P.exigir(n not in origens)
            valor = grandeza(entrada[1])
        usados[chave] = valor
        return valor

    def ler(no, ambiente, locais):
        nonlocal restantes
        restantes -= 1
        P.exigir(restantes >= 0)
        n = P.simples(no)
        if isinstance(n, L.Nome):
            if n.nome in locais:
                return locais[n.nome]
            if n.nome in ambiente:
                return nome(n.nome, ambiente)
        if isinstance(n, (L.Numero, L.Nome)):
            return U.Grandeza(conta.em(n, iv.mpf(0), 1)[0])
        if isinstance(n, L.Unidade):
            return grandeza(unidade(n.expr))
        if isinstance(n, L.Medida):
            q = ler(n.arg, ambiente, locais)*grandeza(unidade(n.unidade.expr))
            conta.caber(q.valor)
            return q
        if isinstance(n, L.Oposto):
            return -ler(n.arg, ambiente, locais)
        if isinstance(n, L.Operacao):
            a = ler(n.esq, ambiente, locais)
            if n.op == "^":
                p = I._racional(n.dir)
                P.exigir(p is not None and p.denominator == 1 and abs(p) <= 64 and (p > 0 or 0 not in a.valor))
                return U.Grandeza(conta.caber(conta.potencia([a.valor], p)[0]), U._vezes(a.dims, int(p)))
            b = ler(n.dir, ambiente, locais)
            if n.op == "/":
                P.exigir(0 not in b.valor)
                q = a/b
            else:
                P.exigir(n.op in ("+", "-", "*", "×"))
                q = a+b if n.op == "+" else a-b if n.op == "-" else a*b
            P.exigir(not q.avisos)
            conta.caber(q.valor)
            return q
        P.exigir(isinstance(n, L.Chamada))
        if n.nome in ambiente:
            f = ambiente[n.nome][1]
            P.exigir(isinstance(f, C._Funcao) and f.forma is None and len(f.params) == len(n.args))
            args = {p: ler(a, ambiente, locais) for p, a in zip(f.params, n.args)}
            return ler(f.expr, f.ambiente.nomes, args)
        if n.nome in selos._OPERACOES:
            return parcela(n, ambiente, locais)
        P.exigir(n.nome in ("sqrt", "raiz", "exp", "ln") and len(n.args) == 1)
        a = ler(n.args[0], ambiente, locais)
        if n.nome in ("exp", "ln"):
            P.exigir(a.sem_dimensao)
            f = conta.exp if n.nome == "exp" else conta.ln
            return U.Grandeza(conta.caber(f([a.valor])[0]))
        P.exigir(a.valor.a >= 0)
        return U.Grandeza(conta.caber(conta.aberto(iv.sqrt(a.valor))), U._vezes(a.dims, Q(1, 2)))

    if isinstance(expr, L.Chamada) and expr.nome in ("derivada", "resolver") and expr.nome not in nomes:
        P.exigir(not r.unidade and not pedida)
        return derivada_interna(expr, nomes, origens, r, opcoes)
    resultado = ler(expr, nomes, {})
    P.exigir(provou_calculo and not resultado.avisos)
    limites = I._pontas(resultado.valor)
    if resultado.sem_dimensao and not r.unidade and not pedida:
        return limites
    return _na_unidade_exibida(limites, resultado.dims, r, pedida, opcoes)


def _na_unidade_exibida(limites, dims, r, pedida, opcoes):
    """As duas pontas precisam produzir a própria unidade que o MC imprimiu."""
    import sympy as sp
    from . import calculo as C, unidades as U
    from .escrita import unidade_linear

    texto = unidade_linear(pedida.expr) if pedida else None
    if pedida:
        unidade(pedida.expr)
    fator = unidade(L.ler_unidade(r.unidade)) if r.unidade else U.pura(1)
    P.exigir(dims == fator.dims)
    for extremo in limites:
        valor, nome = U.valor_na_unidade(U.Grandeza(sp.Rational(extremo), dims), texto)
        exibido, _, rotulo, _ = C.formatar_com_unidade(valor, nome or None, opcoes.get("casas"), opcoes.get("notacao"))
        P.exigir((rotulo or None) == r.unidade and exibido == r.valor)
    return tuple(v/Q(int(fator.valor.p), int(fator.valor.q)) for v in limites)
