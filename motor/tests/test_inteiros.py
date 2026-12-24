# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Um número inteiro escrito com raiz, exponencial ou seno continua inteiro na conferência, e o zero provado continua zero.

Antes, no segundo cálculo ele virava 2,9999...: o índice, o fatorial e os limites do Σ eram recusados, e a raiz de ordem 3 de −8 saía complexa, sem aviso."""
import math
import random

import pytest

from mc_motor import calculo as C


def ultima(*linhas):
    return C.calcular_formulas([(str(i), t) for i, t in enumerate(linhas)])[-1]


# cada escrita vale 1 e não é racional até a prova
UNS = ("sqrt(3)*sqrt(3)/3", "exp(ln(6))/6", "(sin(1)^2+cos(1)^2)", "6*sqrt(2)*sqrt(18)/36", "ln(exp(1))", "atan(1)*4/π", "2^(ln(5)/ln(2))/5", "root(5;3)^3/5")
ZEROS = ("(exp(ln(6))-6)", "(sqrt(6)-sqrt(2)*sqrt(3))", "sin(π)", "(sin(1)^2+cos(1)^2-1)", "ln(sqrt(2)*sqrt(2)/2)")


@pytest.mark.parametrize("linhas, valor", [
    (("root(-8; 6*sqrt(2)*sqrt(18)/12) =",), "-2"), (("n := exp(ln(6))", "root(-27; n/2) ="), "-3"), (("v := [1|2|3]", "v_[sqrt(3)*sqrt(3)] ="), "3"),
    (("(sqrt(2)*sqrt(8))! =",), "24"), (("sum(k;1;sqrt(2)*sqrt(8);k) =",), "10"), (("prod(k;1;sqrt(2)*sqrt(8);k) =",), "24"), (("sqrt(exp(ln(6))-6) =",), "0"),
])
def test_casos_da_auditoria(linhas, valor):
    r = ultima(*linhas)
    assert (r.valor, r.erro, r.aviso) == (valor, None, None) or (r.valor == valor and not r.erro and not r.aviso)


@pytest.mark.parametrize("um", UNS)
def test_inteiro_provado_em_todo_lugar_que_pede_inteiro(um):
    for formula, certo in (("fact({n})", math.factorial), ("({n})!", math.factorial), ("[7|8|9|10|11|12]_[{n}]", lambda n: 6 + n), ("sum(k;1;{n};k^2)", lambda n: sum(k * k for k in range(n + 1))),
                           ("prod(k;1;{n};k)", math.factorial), ("(-2)^({n})", lambda n: (-2) ** n), ("nCr(9;{n})", lambda n: math.comb(9, n)), ("nPr({n}+3;{n})", lambda n: math.perm(n + 3, n)),
                           ("mdc({n}*6;4*{n})", lambda n: 2 * n), ("mmc({n};4)", lambda n: math.lcm(n, 4)), ("round(π;{n})", lambda n: round(math.pi, n)),
                           ("sum(identidade({n}))", lambda n: n), ("root(-(5^3);{n})", lambda n: -5 if n == 3 else None), ("sum(v_)", None)):
        n = random.Random(um + formula).choice([3, 3, 5])
        if certo is None or certo(n) is None:
            continue
        for linhas in ((formula.format(n=f"{n}*{um}") + " =",), (f"n_1 := {n}*{um}", formula.format(n="n_1") + " ="),
                       (f"f(n) := {formula.format(n='n')}", f"f({n}*{um}) =")):
            r = ultima(*linhas)
            assert r.valor is not None and not r.aviso and abs(r.numero - certo(n)) <= 1e-9 * abs(certo(n)), (linhas, r.valor, r.erro, r.aviso, certo(n))


@pytest.mark.parametrize("zero", ZEROS)
def test_zero_provado_nao_troca_de_ramo(zero):
    """Ao lado de um corte, o ruído que troca de sinal troca a resposta: arg(−5 + 0i) é π, e não −π."""
    for z in (zero, "(-1)*" + zero):
        for formula, certo in ((f"sqrt({z})", "0"), (f"root({z};3)", "0"), (f"({z})^(1/2)", "0"), (f"atan2({z};-1)", "3,141592654"), (f"arg(-5+{z}*i)", "3,141592654"),
                               (f"sqrt(-4+{z}*i)", "2i"), (f"abs({z})", "0"), (f"sum(k;{z};3;k)", "6"), (f"({z})!", "1")):
            r = ultima(formula + " =")
            assert r.valor == certo and not r.aviso, (formula, r.valor, r.erro, r.aviso)


@pytest.mark.parametrize("linhas", [("root(-8; 3+10^(-40)*sqrt(2)) =",), ("(3+10^(-40)*sqrt(2))! =",), ("[1|2|3]_[2+10^(-40)*sqrt(2)] =",), ("sum(k;1;3+10^(-40)*sqrt(2);k) =",)])
def test_quase_inteiro_nao_e_inteiro(linhas):
    r = ultima(*linhas)
    assert r.erro or r.valor is None or r.valor.startswith("1 + 1,732")


# ---------- a diferença exata muito pequena ----------

@pytest.mark.parametrize("p, q", [("(9+4*sqrt(5))^(1/3)", "(3+sqrt(5))/2"), ("sqrt(3+2*sqrt(2))", "1+sqrt(2)"), ("sqrt(5+2*sqrt(6))", "sqrt(2)+sqrt(3)")])
@pytest.mark.parametrize("n", [20, 60, 145, 160, 200])
def test_diferenca_exata_muito_pequena(p, q, n):
    """O SymPy lia o sinal da diferença com poucos algarismos: arg(p − q) dava 0 no lugar de π, sem aviso."""
    nomes = (f"p := {p}", f"q := {q}+10^(-{n})")
    for formula, certo in (("sign(q-p)", 1), ("sign(p-q)", -1), ("arg(p-q)", math.pi), ("arg(q-p)", 0), (f"atan(q-p)*10^{n}", 1), (f"abs(p-q)*10^{n}", 1), (f"(q-p)/10^(-{n})", 1),
                           (f"10^(-{n})/(p-q)", -1), (f"max(q-p;0)*10^{n}", 1), ("min(q-p;0)", 0), ("se(sign(q-p)>0;1;2)", 1), ("se(max(p-q;0)==0;1;2)", 1), ("atan2(p-q;-1)", -math.pi),
                           ("floor(p-q)", -1), (f"tanh(p-q)*10^{n}", -1)):
        r = ultima(*nomes, formula + " =")
        assert r.valor is not None and not r.aviso and abs(r.numero - certo) <= 1e-9, (formula, r.valor, r.erro, r.aviso, certo)


@pytest.mark.parametrize("linhas, certo", [
    (("x := tanh(ln(6/5)+exp(1))", "y := sqrt(x^2+1)", "se(cos(5/3) < y;1;0) ="), 1), (("k := 500", "y := exp(-k/(k+7))*sin(k)^2+1", "8/y ="), 7.396347),
    (("x := sinh(ln(7/3)+1)", "se(cos(2) < sqrt(x^2+3);1;0) ="), 1), (("1/(sin(1234)^2+cos(1234)^2*exp(1/7)) =",), None)])
def test_conta_curta_que_nao_acabava(linhas, certo):
    """O trigsimp abria sin(500) em 500 ângulos. O limite é pela forma da conta, e não pelo relógio."""
    r = ultima(*linhas)
    assert r.valor is not None and (certo is None or abs(r.numero - certo) <= 1e-6)


@pytest.mark.parametrize("n", [45, 50, 59, 61, 80, 120])
def test_quinze_casas_de_um_numero_enorme(n):
    """A formatação parava com InvalidOperation."""
    for opcoes in ({"casas": 15}, {"casas": 15, "notacao": "fixa"}, {"casas": 15, "notacao": "cientifica"}):
        r = C.calcular_formulas([("0", f"1/(sqrt(3+2*sqrt(2))-(1+sqrt(2)+10^(-{n}))) =", "formula", opcoes)])[-1]
        assert r.valor is not None and r.numero == pytest.approx(-10.0 ** n, rel=1e-12), opcoes
        assert "notacao" in opcoes or r.valor == f"-1e{n}"


def test_reduzir_uma_constante_e_rapido():
    """A redução trigonométrica é limitada pela forma: nestas, o trigsimp levava de 5 a 40 s de processador."""
    import time

    import sympy as sp

    from mc_motor import dominio as D
    pequeno = sp.Rational(1, 10 ** 33)
    casos = [(-7 + 3 * sp.log(2)) * (7 - sp.sqrt(6)) - ((pequeno + sp.sin(2)) ** 2 + 1) * sp.sin(1) * sp.cos(1) / 10 ** 160 * sp.atan(2),
             sp.sin(500) ** 2 / 10 ** 40 + sp.cos(500) ** 2 / 10 ** 40 + (sp.cos(1) ** 2 + 2 * sp.sinh(sp.log(3))) ** 2 + sp.exp(1),
             10 ** 50 * (sp.cosh(2) + pequeno) * sp.log(8) - (5 - sp.cos(1)) ** 2 + sp.sqrt(7) * sp.sin(1) ** 2]
    for v in casos:
        t = time.process_time()
        r = D.reduzir.__wrapped__(v)
        assert time.process_time() - t < 1.5 and abs(sp.N(r - v, 40)) < abs(sp.N(v, 40)) * sp.Float("1e-30"), v
    assert D.reduzir(sp.sin(500) ** 2 + sp.cos(500) ** 2 - 1) == 0 and D.reduzir(sp.cosh(sp.log(3)) ** 2 - sp.sinh(sp.log(3)) ** 2) == 1
