# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A integral com seta de |sen x|, max(sen x; 0), sign(cos x) e irmãs. O SymPy procura os zeros do seno só no primeiro período: ∫ |sen x| de 0 a 4π saía 4, e o certo é 8.

1. Toda integral assim é conferida com uma soma direta da função, que não depende do SymPy. Com letras, em vários valores delas.
2. Se não bate e a função é periódica, a integral se faz período a período, e é conferida de novo.
3. O que não se confere é recusado. A função que não se repete, como e^(−x)·|sen x|, só é aceita dentro do primeiro período: lá na frente, o pedaço perdido seria pequeno demais para a soma ver."""
from __future__ import annotations

import math

import sympy as sp

from .mensagens import diz
from . import calculo as C

NAO_ACHEI = diz("ondas.nao_achei_primitiva_desta_expressao", "não achei a primitiva desta expressão (tente a integral definida, pelo =)")
PONTOS = 40000  # da soma direta, sem letras; com letras, a décima parte em cada sorteio
SORTEIOS = 6
VALORES = [sp.Rational(*p) for p in ((1, 2), (-1, 2), (3, 1), (-2, 1), (12, 1), (-7, 1), (40, 1), (-25, 1), (7, 3))]
_MODULOS = [{"sign": lambda v: (v > 0) - (v < 0), "Heaviside": lambda v, *_: float(v > 0), "floor": math.floor, "ceiling": math.ceil}, "math"]
_FALHAS = (ArithmeticError, ValueError, TypeError, NameError, AttributeError, NotImplementedError, RecursionError)


def _quebra(corpo, x) -> tuple:
    """(tem módulo, máximo, raiz de quadrado... de um seno de x?, a função dá saltos?)"""
    onda = lambda e: any(t.has(x) for t in e.atoms(sp.functions.elementary.trigonometric.TrigonometricFunction))  # noqa: E731
    saltos = corpo.atoms(sp.sign, sp.Heaviside, sp.Piecewise, sp.floor, sp.ceiling)
    quinas = corpo.atoms(sp.Abs, sp.Max, sp.Min) | {p for p in corpo.atoms(sp.Pow) if p.exp.is_Rational and p.exp.q % 2 == 0}
    return any(map(onda, saltos | quinas)), any(map(onda, saltos))


def _bate(corpo, x, de, ate, r, saltos: bool, pontos: int):
    """r é a soma direta da função? None: a soma não serve para dizer. O fundo que é polinômio sai exato dos dois lados, e a folga é a da onda: em 101325 + 0,02·|sen x|, a
    diferença de dois períodos perdidos sumia na folga do fundo."""
    fundo = sp.Add(*(t for t in sp.Add.make_args(sp.expand(corpo)) if not _quebra(t, x)[0]))
    if fundo != 0:
        try:
            area = sp.integrate(fundo, (x, de, ate))
            if area.has(sp.Integral):
                return None
            corpo, r = sp.expand(corpo) - fundo, r - area
        except _FALHAS:
            return None
    try:  # o que sobra de fundo dentro do max ou do min: a média sai dos dois lados
        g = sp.lambdify(x, corpo, _MODULOS)
        media = sp.Rational(sum(g(float(de) + (k + 0.5) * (float(ate) - float(de)) / 64) for k in range(64)) / 64)
        corpo, r = corpo - media, r - media * (ate - de)
    except _FALHAS:
        return None
    try:
        f, a, b, r = sp.lambdify(x, corpo, _MODULOS), float(de), float(ate), float(sp.N(r, 30))

        def soma(n):
            h = (b - a) / n
            v = [f(a + (k + 0.5) * h) for k in range(n)]
            return h * math.fsum(v), abs(h) * math.fsum(map(abs, v)), max(map(abs, v)) * abs(h)
        (meia, _t, _p), (inteira, tamanho, passo) = soma(pontos // 2), soma(pontos)
    except _FALHAS:
        return None
    erro = max(4 * abs(inteira - meia), 1e-6 * tamanho, 8 * passo if saltos else 0)
    if not math.isfinite(inteira + r) or erro > 1e-2 * tamanho:
        return None
    return abs(r - inteira) <= erro


def _periodo(corpo, x):
    """O período de uma função em que x só aparece dentro de senos e cossenos de w·x + c, com frequências proporcionais; None se não é o caso."""
    ondas = [e for e in corpo.atoms(sp.functions.elementary.trigonometric.TrigonometricFunction) if e.has(x)]
    w = [abs(e.args[0].diff(x)) for e in ondas]
    if corpo.xreplace({e: sp.Dummy() for e in ondas}).has(x) or not all(v.is_number and v.is_positive for v in w):
        return None
    razoes = [sp.simplify(v / w[0]) for v in w]
    return 2 * sp.pi / (w[0] * sp.gcd_list(razoes)) if all(k.is_Rational for k in razoes) else None


def _periodos(corpo, x, de, ate, T, unidade, integrar):
    """A integral feita com n períodos inteiros e o que sobra, tudo trazido para o primeiro período."""
    n, k = sp.floor((ate - de) / T), sp.floor(de / T)
    a, b = de - k * T, ate - (k + n) * T
    partes = [(n, sp.S.Zero, T)] + ([(1, a, b)] if sp.N(b - T) <= 0 else [(1, a, T), (1, sp.S.Zero, b - T)])
    return sum(vezes * integrar(corpo, (x, p * unidade, q * unidade))[0] for vezes, p, q in partes if vezes != 0 and p != q)


def conferida(corpo, x, de, ate, r, conds, integrar):
    """`r`, a integral de `corpo` que o SymPy deu, ou a corrigida. ErroDeCalculo se não se confere."""
    from . import condicoes
    from .simbolico import nome_da_unidade
    quebra, saltos = _quebra(corpo, x)
    if not quebra or r.has(sp.Integral) or de == ate:
        return r
    if de.is_infinite or ate.is_infinite:
        raise C.ErroDeCalculo(NAO_ACHEI)
    ondas = [t for t in sp.Add.make_args(sp.expand(corpo)) if _quebra(t, x)[0]]
    if len(ondas) > 1:  # cada parcela se confere sozinha: a onda de 0,0001 some na folga da de 1000
        fundo = sp.expand(corpo) - sp.Add(*ondas)
        partes = [conferida(t, x, de, ate, integrar(t, (x, de, ate))[0], conds, integrar) for t in ondas]
        return sp.Add(*partes) + (integrar(fundo, (x, de, ate))[0] if fundo != 0 else 0)
    simbolos = (corpo.free_symbols | de.free_symbols | ate.free_symbols | r.free_symbols) - {x}
    unidades = {s: sp.S.One for s in simbolos if nome_da_unidade(s) is not None}
    letras = sorted(simbolos - set(unidades), key=str)
    if letras:
        certos = 0
        for v in condicoes._sorteios(letras, conds, 2 * SORTEIOS, VALORES):
            bate = _bate(*(e.subs({**v, **unidades}) if e is not x else x for e in (corpo, x, de, ate, r)), saltos, PONTOS // 10)
            if bate is False:
                raise C.ErroDeCalculo(condicoes.CASOS)
            certos += bate is True
        if certos < 3:
            raise C.ErroDeCalculo(condicoes.CASOS)
        return r
    num, a, b = (e.subs(unidades) for e in (corpo, de, ate))
    if sp.N(b - a) < 0:
        return -conferida(corpo, x, ate, de, -r, conds, integrar)
    unidade = ate / b if b != 0 else de / a  # a de x: os períodos se contam só com números
    T = _periodo(num, x)
    if T is None:
        ondas = [t.args[0].diff(x) for t in num.atoms(sp.functions.elementary.trigonometric.TrigonometricFunction) if t.has(x)]
        if sp.N(a) < 0 or not all(w.is_number and w.is_nonzero for w in ondas) or any(sp.N(abs(w) * b - 2 * sp.pi) > 1e-12 for w in ondas):
            raise C.ErroDeCalculo(NAO_ACHEI)
    if _bate(num, x, a, b, r.subs(unidades), saltos, PONTOS):
        return r
    if T is not None:
        r = sp.expand(_periodos(corpo, x, a, b, T, unidade, integrar))
        if not r.has(sp.Integral) and _bate(num, x, a, b, r.subs(unidades), saltos, PONTOS):
            return r
    raise C.ErroDeCalculo(NAO_ACHEI)
