# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Comprimento de arco e outras integrais com a derivada dentro (derivar.na_integral), e a integral dupla polar, em que a parte de r se calcula uma vez só."""
import math
import time

import pytest

from mc_motor import calculo as C

ARCO = "integral(sqrt(1+derivada(f(x); x; x)^2); x; {}; {}) ="


def ultima(*linhas):
    return C.calcular_formulas([(str(i), x) for i, x in enumerate(linhas)])[-1]


def certo(r, valor):
    assert r.valor is not None and abs(r.numero - valor) <= 1e-9 * max(1, abs(valor)), (r.valor, r.erro, valor)


@pytest.mark.parametrize("linhas, valor", [
    (["f(x) := x^1,5", ARCO.format(0, 4)], 8 / 27 * (10 ** 1.5 - 1)), (["f(x) := ln(cos(x))", ARCO.format(0, "π/4")], math.log(1 + math.sqrt(2))), (["f(x) := x^3/6+1/(2*x)", ARCO.format(1, 2)], 17 / 12),
    (["f(x) := x^2", ARCO.format(0, 1)], math.sqrt(5) / 2 + math.asinh(2) / 4), (["f(x) := 2 [m]*cosh(x/(2 [m]))", ARCO.format("0 [m]", "3 [m]").replace("=", "= [m]")], 2 * math.sinh(1.5)),
    (["p(t) := cos(t)^3", "q(t) := sin(t)^3", "4*integral(sqrt(derivada(p(t); t; t)^2+derivada(q(t); t; t)^2); t; 0; π/2) ="], 6), (["f(x) := x^3", "integral(derivada(f(x); x; x); x; 0; 2) ="], 8),
    (["integral(derivada(x^3; x; t); t; 0; 2) ="], 8), (["integral(derivada(1-cos(π*x/2); x; x); x; 0; 1) ="], 1), (["x := 5", "f(t) := x*t^2", "x := 1", "integral(derivada(f(x); x; x); x; 0; 2) ="], 20)])
def test_a_derivada_entra_em_letras(linhas, valor):
    inicio = time.thread_time()
    certo(ultima(*linhas), valor)
    assert time.thread_time() - inicio < 4  # medido: até 0,7 s; antes, de 2 a 9 s, ou recusa


@pytest.mark.parametrize("conta", ["derivada(ln(x); x; x); x; -2; -1", "1/(1+derivada(ln(x); x; x)^2); x; -1; 1", "1/(1+derivada(ln(x); x; x)^2); x; -0,001; 1", "derivada(asin(x); x; x); x; 0; 2",
                                   "derivada(tan(x); x; x); x; 0; 2", "derivada(1/x; x; x); x; -1; 1"])
def test_onde_a_funcao_nao_existe_continua_recusada(conta):
    """A derivada de ln(x) é 1/x, que vale também nos negativos: a conta em letras não pode responder por ela."""
    assert ultima(f"integral({conta}) =").valor is None


@pytest.mark.parametrize("dentro, a, b, valor", [("r*e^(-r^2)", 0, 1, math.pi * (1 - 1 / math.e)), ("r*exp(-r^2)", 0, 2, math.pi * (1 - math.exp(-4))), ("r", 0, 3, 9 * math.pi), ("r^3*cos(θ)^2", 0, 2, 4 * math.pi),
                                                 ("r*sqrt(4-r^2)", 0, 2, 16 * math.pi / 3), ("cos(θ)^2*r*θ", 0, 1, math.pi ** 2 / 2), ("r+θ", 0, 1, math.pi + 2 * math.pi ** 2), ("r", 0, "1+cos(θ)", 1.5 * math.pi)])
def test_a_dupla_polar(dentro, a, b, valor):
    inicio = time.thread_time()
    certo(ultima(f"integral(integral({dentro}; r; {a}; {b}); θ; 0; 2*π) ="), valor)
    assert time.thread_time() - inicio < 8  # medido: até 1,6 s; r·e^(−r²) levava 28


def test_o_expoente_constante_nao_tira_a_regra_rapida():
    """r^2 com r a partir de 0: o 2, lido com folga, contava como expoente que varia, e a integral de dentro ia pelo caminho lento."""
    from mc_motor import linear as L
    assert C._varia_demais(L.ler_expressao("r*exp(-r^2)"), "r", C.Ambiente(), {}, 0, 1) is False
    assert C._varia_demais(L.ler_expressao("(4*x*(1-x))^(10^7)"), "x", C.Ambiente(), {}, 0, 1) is True


@pytest.mark.parametrize("linha, valor", [("resolver(integral(2*x; x; 0; b) = 0,3; b; 1) =", math.sqrt(0.3)), ("integral(integral(x*y; y; 0; x); x; 0; 1) =", 1 / 8), ("integral(integral(x^2+y; x; 0; 1); y; 0; 2) =", 8 / 3)])
def test_integral_sem_derivada_segue_o_caminho_dela(linha, valor):
    certo(ultima(linha), valor)
