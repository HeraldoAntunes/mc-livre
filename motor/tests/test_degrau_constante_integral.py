# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Amostragem e quadratura não podem alterar uma decisão constante da folha."""
import pytest
from mc_motor.calculo import calcular_formulas


@pytest.mark.parametrize("termo,esperado", [
    ("floor(P)", "1"), ("sign(P-1)", "0"), ("mod(P;1)", "0"),
    ("trunc(P)", "1"), ("round(P-1/2)", "1"), ("ceil(-P)", "-1"),
    ("floor(P-10^(-45))", "0"), ("sign(P-1+10^(-45))", "1"),
])
def test_decisao_fixa_na_integral(termo, esperado):
    termo = termo.replace("P", "(sin(1)^2+cos(1)^2)")
    a, b = calcular_formulas([("a", f"integral({termo};t;0;1) ="), ("b", f"integral(t*{termo};t;0;2) =")])
    assert a.valor == esperado, a
    assert b.valor == str(2*int(esperado)), b


def test_indice_variavel_e_ramo_inativo():
    a, b = calcular_formulas([("a", "integral(floor(t);t;0;3) ="), ("b", "integral(se(t>=0;2;floor(1/0));t;0;1) =")])
    assert a.valor == "3" and b.valor == "2", (a, b)
