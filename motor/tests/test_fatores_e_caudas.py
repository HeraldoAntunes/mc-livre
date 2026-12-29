# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Identidades para múltiplos de integrais e caudas absolutamente convergentes."""
import math
import pytest

from mc_motor import calculo as C, linear as L, selos


@pytest.mark.parametrize("conta,alvo", [
    ("2*integral(x^2;x;0;3)", 18), ("π*integral((2-x)^2;x;0;2)", 8*math.pi/3),
    ("integral(x^2;x;0;3)/3", 3), ("integral(1/x^2;x;1;∞)", 1),
    ("integral(1/x^3;x;2;∞)", 1/8), ("integral(x*e^(-x);x;0;∞)", 1),
    ("integral(x^2*e^(-2*x);x;0;∞)", 1/4), ("integral(x^2*exp(-3*x);x;0;∞)", 2/27),
])
def test_prova_da_area(conta, alvo):
    r, = C.calcular_formulas([("a", conta+" =")])
    assert r.numero == pytest.approx(alvo, rel=1e-10) and r.selo=="conferido", r
    r.preciso = "37"
    assert not selos.conferir(L.ler_formula(conta+" ="),r,{})


@pytest.mark.parametrize("conta", [
    "2*integral(sin(x^2);x;0;∞)", "integral(1/x;x;1;∞)",
    "integral(1/x^3;x;-2;∞)", "integral(1/x^2;x;0;∞)",
    "integral(x*exp(x);x;0;∞)", "integral(1/(x*ln(x)^2);x;1;∞)",
])
def test_divergencia_e_oscilacao_ficam_fora(conta):
    f=conta+" ="
    r=C.Resultado("a",f)
    r.tipo_valor,r.valor,r.preciso,r.numero = "real","1","1",1
    assert not selos.conferir(L.ler_formula(f),r,{})
