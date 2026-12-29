# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""ln(8)/ln(2) é exatamente 3. Os vizinhos são distintos em ambos os lados."""
import pytest

from mc_motor.calculo import calcular_formulas


def folha(*linhas):
    return calcular_formulas([(str(i), l) for i, l in enumerate(linhas)])


@pytest.mark.parametrize("expr,valor", [
    ("floor(P)", 3), ("ceil(-P)", -3), ("trunc(P)", 3), ("round(P-1/2)", 3),
    ("mround(P-1/2;1)", 3), ("mod(P;3)", 0), ("se(P==3;3;9)", 3), ("se(P<3;9;3)", 3),
    ("v_[floor(P)]", 11), ("v_[P]", 11), ("floor(P-10^(-35))", 2), ("ceil(P+10^(-35))", 4),
])
def test_ponto_e_constante_no_corpo(expr, valor):
    e = expr.replace("P", "(ln(8)/ln(2))")
    _, ponto, corpo = folha("v := [5;7;11]", f"lim(t^2;t;{e}) =", f"lim(t+{e};t;0) =")
    assert ponto.valor == str(valor**2), ponto
    assert corpo.valor == str(valor), corpo


def test_resto_nulo_nao_vira_divisor():
    u, d = folha("u := lim(t+mod(ln(8)/ln(2);3);t;0)", "1/u =")
    assert u.valor == "0" and d.valor is None and "zero" in d.erro


def test_nome_da_folha_e_controle_variavel():
    _, p, v = folha("a := ln(8)/ln(2)", "lim(t^2;t;floor(a)) =", "lim(se(t>0;3;9);t;0) =")
    assert p.valor == "9"
    assert v.valor is None and v.erro
