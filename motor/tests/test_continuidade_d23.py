# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Continuidade e controles com as singularidades entre duas amostras."""
import math

import pytest

from mc_motor.calculo import calcular_formulas


def serie(expr, a, b, antes=(), opcoes=""):
    texto = f"variavel: x\nde: {a}\nate: {b}\npontos: 24\ncurva: {expr}\n{opcoes}"
    formulas = [(str(k), s) for k, s in enumerate(antes)]
    r = calcular_formulas(formulas + [("g", texto, "grafico")])[-1]
    assert r.grafico and r.grafico["series"], (r.erro, r.aviso)
    return r.grafico["series"][0]


RLC = "220/sqrt(30^2 + (2*π*x*0,12 - 1/(2*π*x*0,00005))^2)"
MEDIDAS = ("V := 220 [V]", "R := 30 [Ω]", "L := 120 [mH]", "C := 50 [µF]",
           "i_m(f) := V/sqrt(R^2 + (2*π*f*L - 1/(2*π*f*C))^2)")
VPL = ("F := [-80000;18000;22000;26000;28000;30000]",
       "vpl(r) := sum(j;0;5;F_[j+1]/(1+r)^j)")
SWAMEE = "0,25/log(0,0005 + 5,74/x^0,9)^2"
PLANCK = "x^3/(e^x-1)"


@pytest.mark.parametrize("dados", [
    ("vpl(x)", 0, "0,4", VPL),
    ("i_m(x)", "20 [Hz]", "200 [Hz]", MEDIDAS, "unidade_x: Hz\nunidade_y: A"),
    ("sum(j;1;3;F_[j]*x^j)", 0, 1, ("F := [1;2;3]",)),
    (RLC, 20, 200),
    ("sum(j;0;3;1/(1+x)^j)", 0, 1),
    ("sum(j;1;3;x^j)", 0, 1),
    ("100/(1+9*e^(-0,5*x))", 0, 20),
    (SWAMEE, 5000, 100000),
    (PLANCK, "0,1", 10),
    # Mesmas propriedades com faixa invertida, limite negativo e parâmetro.
    ("sum(k;-2;2;x^k)", 5, 1),
    ("g(x)", 8, -3, ("a := 7", "g(t) := 1/(a+exp(2*t))")),
])
def test_liga_toda_a_faixa(dados):
    s = serie(*dados)
    assert len(s["x"]) == 24 and all(math.isfinite(y) for y in s["y"])
    assert not s["tracado"]["incerto"]
    assert s["tracado"]["trechos"] == [[0, 23]]
    assert s["tracado"]["descontinuidades"] == []


@pytest.mark.parametrize("dados,proibidos", [
    ((RLC, -5, 5), [0]),
    ((PLANCK, -1, 2), [0]),
    ((SWAMEE, 4, 10), [(5.74/(1-0.0005))**(1/0.9)]),
    (("100/(1-9*e^(-0,5*x))", 0, 20), [2*math.log(9)]),
    (("1/(exp(x)-2)^2", 0, 1), [math.log(2)]),
    (("1/((exp(x)-2)*(exp(x)-2,001))", 1, 0), [math.log(2), math.log(2.001)]),
    (("vpl(x)", -2, 0, VPL), [-1]),
    (("sum(j;1;3;1/(x-j))", 0, 4), [1, 2, 3]),
    (("sum(j;1;3;(x-j)/(x-j))", 0, 4), [1, 2, 3]),
    (("sum(j;1;3;floor(x)+j)", "-0,7", "0,7"), [0]),
    (("se(x>0;1;-1)/(1+exp(x))", -1, 1), [0]),
])
def test_nao_cruza_polo_furo_ou_degrau(dados, proibidos):
    s = serie(*dados)
    xs = s["x"]
    for p in proibidos:
        assert min(xs) < p < max(xs) and p not in xs
        for a, b in s["tracado"]["trechos"]:
            assert not min(xs[a], xs[b]) < p < max(xs[a], xs[b])
