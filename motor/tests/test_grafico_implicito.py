# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Linhas do gráfico: o número colado a um nome multiplica (`2π` é `2 * π`, `3x` é `3 * x`), como o `4i`.
Só no gráfico; o texto linear das fórmulas do .mcl continua o de sempre."""
import math

import pytest

from mc_motor import linear as L
from mc_motor.calculo import calcular_formulas


def _ok(spec, antes=(), opcoes=None):
    regioes = [(f"a{k}", t, "formula", {}) for k, t in enumerate(antes)] + [("g", spec, "grafico", opcoes or {})]
    r = calcular_formulas(regioes)[-1]
    assert r.erro is None and r.aviso is None, (r.erro, r.aviso)
    return r.grafico


def _volta(serie):
    return [round(math.degrees(math.atan2(y, x))) % 360 for x, y in zip(serie["x"], serie["y"])]


@pytest.mark.parametrize("colado, com_sinal", [
    ("2π", "2 * π"), ("3x", "3 * x"), ("2,5π", "2,5 * π"), ("2sen(x)", "2 * sen(x)"), ("2x_1", "2 * x_1"),
    ("x^2 + 3x", "x^2 + 3 * x"), ("2π/3", "2 * π/3"), ("4i", "4 * i"),
])
def test_numero_colado_ao_nome_multiplica_no_grafico(colado, com_sinal):
    assert L.ler_expressao_grafico(colado) == L.ler_expressao(com_sinal)


def test_o_que_ja_tinha_sentido_nao_muda():
    # e de expoente
    assert L.ler_expressao_grafico("2e3") == L.ler_expressao("2e3") == L.Numero("2e3", 2000)
    assert L.ler_expressao_grafico("2e-3") == L.ler_expressao("2e-3")
    assert L.ler_expressao_grafico("1,5E2") == L.ler_expressao("1,5E2")
    # nome com algarismo é um nome só
    for t in ("R2", "x_1", "V_out", "R_2"):
        assert L.ler_expressao_grafico(t) == L.Nome(L.normalizar_nome(t))
    # unidades
    for t in ("4 [m]", "2[m]", "4,7 [kΩ]", "90°", "(π / 2) [rad]"):
        assert L.ler_expressao_grafico(t) == L.ler_expressao(t)


def test_continua_erro_o_que_e_ambiguo():
    for t in ("2e", "2E", "2 x", "2 π"):
        with pytest.raises(L.ErroDeLeitura):
            L.ler_expressao_grafico(t)


def test_fora_do_grafico_nada_muda():
    for t in ("2π", "3x"):
        with pytest.raises(L.ErroDeLeitura):
            L.ler_expressao(t)
    with pytest.raises(L.ErroDeLeitura):
        L.ler_formula("a := 2π")


def test_polar_com_2pi_colado_da_a_volta_inteira():
    s = _ok("polar: 1\nvariavel: θ\nde: 0\nate: 2π\npontos: 5")["series"][0]  # folha em grau (de fábrica)
    assert _volta(s) == [0, 90, 180, 270, 0]


def test_curva_e_parametrico_com_numero_colado():
    g = _ok("variavel: x\nde: 0\nate: 2\npontos: 3\ncurva: 3x\n"
            "curva: (cos(t); sin(t))\nvariavel: t\nde: 0\nate: 2π\npontos: 5")
    assert g["series"][0]["y"] == pytest.approx([0, 1.5, 3, 4.5, 6])
    par = g["series"][1]
    assert (par["x"][2], par["y"][2]) == pytest.approx((-1, 0), abs=1e-12)
    assert (par["x"][-1], par["y"][-1]) == pytest.approx((1, 0), abs=1e-12)


def test_ponto_com_numero_colado():
    pontos = _ok("ponto: 2π; 1")["series"][0]
    assert (pontos["x"], pontos["y"]) == (pytest.approx([2 * math.pi]), pytest.approx([1]))
