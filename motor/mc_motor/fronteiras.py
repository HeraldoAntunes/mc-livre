# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Partição exata para o selo. Nenhuma malha escolhe os pontos de mudança.

Os ramos são polinômios racionais de grau até dois. Todas as raízes relevantes
e todas as passagens de patamar precisam ser racionais e enumeráveis.
"""
import math
from fractions import Fraction as Q

from . import intervalos as I, linear as L
from .prova_trechos import afim, exigir, extremo, limitado, polinomio, simples

MAX_CORTES = 64


def _valor(p, x):
    a, b, c = p
    return a + x*(b+x*c)


def _zeros(p):
    a, b, c = p
    if not c:
        return [-a/b] if b else []
    d = b*b-4*a*c
    if d < 0:
        return []
    r = Q(math.isqrt(d.numerator), math.isqrt(d.denominator))
    exigir(r*r == d)
    return [(-b-r)/(2*c), (-b+r)/(2*c)]


def _argumento(n, x):
    # ln(a)/ln(b) é um inteiro k se a == b**k. Não arredondar logaritmos.
    n = simples(n)
    if isinstance(n, L.Operacao) and n.op == "/":
        u, v = simples(n.esq), simples(n.dir)
        if all(isinstance(f, L.Chamada) and f.nome == "ln" and len(f.args) == 1 for f in (u, v)):
            a, b = (I._racional(f.args[0]) for f in (u, v))
            exigir(a and b and limitado(a) > 0 and limitado(b) > 0 and b != 1)
            exigir(max(a.denominator, b.denominator) <= I.MAIOR)
            for k in range(-32, 33):
                if b**k == a:
                    return Q(k), Q(0)
            raise I.Fora
    return afim(n, x)


def _degrau(n, x, a, b):
    """Pontos de mudança e polinômio válido entre eles, inclusive para argumento decrescente."""
    nome = n.nome
    exigir(nome in ("floor", "ceil", "trunc", "sign", "sinal", "round", "mround", "mod"))
    exigir(len(n.args) == (2 if nome in ("mround", "mod") else 1) or (nome == "round" and len(n.args) == 2))
    c, m = _argumento(n.args[0], x)
    passo = Q(1)
    if len(n.args) == 2:
        v = I._racional(n.args[1])
        exigir(v is not None)
        if nome == "round":
            exigir(v.denominator == 1 and abs(v) <= 9)
            passo = Q(10)**-int(v)
        else:
            exigir(v)
            passo = limitado(v)
    h = Q(1, 2) if nome in ("round", "mround") else Q(0)
    u, v = sorted((limitado((c+m*a)/passo), limitado((c+m*b)/passo)))
    if nome in ("sign", "sinal"):
        cortes = [-c/m] if m else []
    elif m:
        ini, fim = math.ceil(u-h), math.floor(v-h)
        exigir(fim-ini < MAX_CORTES)
        cortes = [((k+h)*passo-c)/m for k in range(ini, fim+1)]
    else:
        cortes = []

    def ramo(t):
        z = (c+m*t)/passo
        if nome == "mod":
            return c-passo*math.floor(z), m, Q(0)
        if nome in ("sign", "sinal"):
            r = (z > 0)-(z < 0)
        elif h:
            r = ((z > 0)-(z < 0))*math.floor(abs(z)+h)
        else:
            r = {"floor": math.floor, "ceil": math.ceil, "trunc": math.trunc}[nome](z)
        return passo*r, Q(0), Q(0)
    return cortes, ramo


def _numero(v):
    return L.Numero(str(v), v)


def _linear(c, m, x):
    if not m:
        return _numero(c)
    return L.Operacao("+", _numero(c), L.Operacao("*", _numero(m), L.Nome(x)))


def envolver(op):
    exigir(I._contar(op.args) <= I.MAX_NOS)
    corpo, x = op.args[0], op.args[1].nome
    d = op.nome == "derivada"
    t = extremo(op.args[2])
    a, b = (t-1, t+1) if d else (t, extremo(op.args[3]))
    sentido = 1 if a < b else -1
    a, b = sorted((a, b))
    exigir(-I.MAIOR <= a < b <= I.MAIOR)
    cortes, ramos = {a, b}, {}

    def localizar(n):
        n = simples(n)
        if isinstance(n, L.Oposto):
            localizar(n.arg)
        elif isinstance(n, L.Operacao):
            localizar(n.esq)
            localizar(n.dir)
        elif isinstance(n, L.Chamada):
            if n.nome in ("se", "if"):
                exigir(len(n.args) == 3)
                cond, sim, nao = n.args
                cond = simples(cond)
                exigir(isinstance(cond, L.Operacao) and cond.op in L.COMPARACOES)
                p = polinomio(L.Operacao("-", cond.esq, cond.dir), x)
                novos = _zeros(p)
                def escolher(y):
                    v = _valor(p, y)
                    return sim if {"<": v < 0, ">": v > 0, "<=": v <= 0, ">=": v >= 0,
                                   "==": v == 0, "<>": v != 0}[cond.op] else nao
                localizar(sim)
                localizar(nao)
            elif n.nome == "max":
                # O maior de duas retas só troca de ramo no zero da diferença.
                exigir(len(n.args) == 2)
                esq, direita = n.args
                a0, a1 = afim(esq, x)
                b0, b1 = afim(direita, x)
                p = a0-b0, a1-b1, Q(0)
                novos = _zeros(p)

                def escolher(y):
                    return esq if _valor(p, y) >= 0 else direita
            elif n.nome == "abs":
                exigir(len(n.args) == 1)
                p = polinomio(n.args[0], x)
                novos = _zeros(p)
                def escolher(y):
                    return n.args[0] if _valor(p, y) >= 0 else L.Oposto(n.args[0])
            else:
                novos, ramo = _degrau(n, x, a, b)
                def escolher(y):
                    c, m, _ = ramo(y)
                    return _linear(c, m, x)
            ramos[id(n)] = escolher
            cortes.update(v for v in novos if a < v < b)
            exigir(len(cortes) <= MAX_CORTES+2)

    def reduzir(n, y):
        n = simples(n)
        if id(n) in ramos:
            return reduzir(ramos[id(n)](y), y)
        if isinstance(n, L.Oposto):
            return L.Oposto(reduzir(n.arg, y))
        if isinstance(n, L.Operacao):
            return L.Operacao(n.op, reduzir(n.esq, y), reduzir(n.dir, y))
        return n

    localizar(corpo)
    exigir(ramos)
    if d:
        cortes.add(t)
    pontos = sorted(cortes)
    valores = {v: limitado(_valor(polinomio(reduzir(corpo, v), x), v)) for v in pontos}
    soma, inclinacoes = Q(0), []
    for u, v in zip(pontos, pontos[1:]):
        # Não há mudança dentro de (u,v). O interior seleciona a expressão,
        # e a área é a integral exata da expressão inteira, não uma amostra.
        limitado(v-u)
        p = polinomio(reduzir(corpo, (u+v)/2), x)
        c, m, q = p
        if d and t in (u, v):
            exigir(_valor(p, t) == valores[t])
            inclinacoes.append(m+2*q*t)
        elif not d:
            soma += c*(v-u)+m*(v*v-u*u)/2+q*(v**3-u**3)/3
    if d:
        exigir(len(inclinacoes) == 2 and inclinacoes[0] == inclinacoes[1])
        return (limitado(inclinacoes[0]),)*2
    return (limitado(sentido*soma),)*2
