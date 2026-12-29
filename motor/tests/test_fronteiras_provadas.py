# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Gabaritos por área exata e inclinações laterais."""
from fractions import Fraction
import pytest

from mc_motor import calculo as C, linear as L, selos


@pytest.mark.parametrize("expr,certo", [
    ("integral(se(x<1;x;2-x);x;0;2)", 1),
    ("integral(floor(t);t;0;3)", 3), ("integral(ceil(t);t;-1;2)", 3),
    ("integral(trunc(t);t;-2;1)", -1), ("integral(round(t);t;0;2)", 2),
    ("integral(mod(t;2);t;0;5)", Fraction(9,2)),
    ("integral(sign(x-1);x;0;3)", 1), ("integral(round(2,5)*t;t;0;2)", 6),
    ("derivada(floor(5/2)*x^2;x;3)", 12),
    ("derivada(x^trunc(ln(9)/ln(3));x;2)", 4),
    ("integral(abs(x^2-1);x;0;2)", 2),
    ("integral(se(x<1;2;0);x;2;0)", -2),
])
def test_fronteiras_e_trechos_provados(expr,certo):
    linha = expr+" ="
    r, = C.calcular_formulas([("a", linha)])
    assert r.selo == "conferido" and r.numero == pytest.approx(float(certo)), (r.valor,r.erro,r.aviso,r.selo)
    r.preciso = "12345"
    assert not selos.conferir(L.ler_formula(linha), r, {})


@pytest.mark.parametrize("expr", [
    "integral(se(x<1;1/(x-1);0);x;0;2)", "integral(se(sin(x)>0;1;0);x;0;1)",
    "integral(se(x<1;0;1/(x-1));x;0;1)", "integral(floor(100000*x);x;0;1)",
    "integral(sign(sin(700*x));x;0;1)", "integral(abs(x^2-2);x;0;2)",
    "integral(round(tan(x));x;0;3)", "derivada(floor(x);x;2)", "derivada(abs(x);x;0)",
    "derivada(se(x<1;x;2-x);x;1)", "integral(se(x<1;se(x<2;1;0);1/x);x;0;3)",
])
def test_sem_prova_de_um_lado_ou_de_uma_ponta(expr):
    linha = expr+" ="
    r=C.Resultado("a",linha)
    r.tipo_valor,r.valor,r.preciso,r.numero = "real","1","1",1
    assert not selos.conferir(L.ler_formula(linha), r, {})
