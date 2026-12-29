# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Teste p, caso logarítmico e primitivas oscilantes, separados do diagnóstico inconclusivo."""
import pytest

from mc_motor.calculo import calcular_formulas


@pytest.mark.parametrize("expr", ["1/x", "5/x^(2/3)", "-3/x^(-2)", "2/sqrt(x)", "1/(x*ln(x))"])
def test_divergencia_demonstrada(expr):
    r, = calcular_formulas([("r", f"integral({expr};x;2;∞) =")])
    assert r.valor is None and "integral diverge" in r.erro, r


@pytest.mark.parametrize("expr", ["sin(x)", "cos(x)", "sen(2*x)"])
def test_primitiva_sem_limite(expr):
    r, = calcular_formulas([("r", f"integral({expr};x;0;∞) =")])
    assert r.valor is None and "não existe limite" in r.erro, r


@pytest.mark.parametrize("expr,alvo", [("0/x", 0), ("1/x^2", 0.5), ("1/(x*ln(x)^2)", 1.4426950408889634)])
def test_preserva_caudas_convergentes(expr, alvo):
    r, = calcular_formulas([("r", f"integral({expr};x;2;∞) =")])
    assert r.numero == pytest.approx(alvo, rel=1e-10), r
