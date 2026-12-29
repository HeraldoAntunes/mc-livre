# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Identidades por primitiva, derivação e raiz de polinômio. As vizinhas não são identidades."""
import pytest
import sympy as sp

from mc_motor.calculo import calcular_formulas


def folha(*linhas):
    return calcular_formulas([(str(i), s) for i, s in enumerate(linhas)])


EXATAS = [
    "integral(1/x;x;1;2)-ln(2)",
    "integral(sqrt(1-x^2);x;0;1)-pi/4",
    "integral(sin(x)^2;x;0;pi)-pi/2",
    "integral(x*e^(-x);x;0;1)-(1-2/e)",
    "derivada(sin(x);x;1)-cos(1)",
    "derivada(e^x;x;1)-e",
    "resolver(x^2=2;x;1)-sqrt(2)",
    "resolver(x^2=2;x;1)^2-2",
    "cos(2)-derivada(sin(z);z;2)",
    "integral(1/z;z;3;1)+ln(3)",
    "resolver(t^2=5;t;-3)+sqrt(5)",
]


@pytest.mark.parametrize("expr", EXATAS)
def test_residuo_com_prova(expr):
    a, b, c = folha("r := "+expr, "r =", "1/r =")
    assert a.valor == b.valor == "0", (a, b)
    assert c.valor is None and "zero" in c.erro


@pytest.mark.parametrize("expr", [
    "integral(1/x;x;1;2)-(ln(2)+10^(-70))",
    "derivada(sin(x);x;1)-(cos(1)-10^(-60))",
    "resolver(x^2=2;x;1)-(sqrt(2)+10^(-80))",
    "resolver(x^2=2;x;-1)-sqrt(2)",
    "integral(1/x;x;-1;1)-0",
    "derivada(abs(x);x;0)-0",
    "integral(sin(x)^2;x;0;pi)-(pi/2+1/10^120)",
])
def test_nao_troca_diferenca_ou_erro_por_zero(expr):
    r, = folha(expr+" =")
    assert r.valor is None or sp.sympify(r.preciso) != 0 and r.valor != "0", r
