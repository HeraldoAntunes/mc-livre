# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Decisões constantes no limite devem coincidir com a conta direta."""
import pytest

from mc_motor.calculo import calcular_formulas


@pytest.mark.parametrize("termo,certo", [
    ("sign(sin(1)^2+cos(1)^2-1)", "0"),
    ("sinal(4*cosh(ln(2))-5)", "0"),
    ("sign(sin(1)^2+cos(1)^2-1+10^(-60))", "1"),
    ("sign(4*cosh(ln(2))-5-10^(-50))", "-1"),
    ("(ln(8)/ln(2))!", "6"), ("(ln(8)/ln(2)==3)", "1"),
    ("(ln(8)/ln(2)<3)", "0"), ("abs(sin(1)^2+cos(1)^2-1)", "0"),
])
def test_constante_fora_e_dentro(termo, certo):
    a, b = calcular_formulas([("a", termo+" ="), ("b", f"lim(t*{termo};t;1) =")])
    assert a.valor == certo, a
    assert b.valor == certo, b


def test_nao_congela_a_variavel_do_limite():
    a, b = calcular_formulas([("a", "t := 4"), ("b", "lim(sign(t);t;0) =")])
    assert b.valor is None and b.erro


def test_sinal_fixo_e_nome_da_folha():
    _, r = calcular_formulas([("a", "u := 4*cosh(ln(2))-5"), ("b", "lim(sinal(u)*x;x;2) =")])
    assert r.valor == "0", r
