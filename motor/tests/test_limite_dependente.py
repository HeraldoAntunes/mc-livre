# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""atan é limitada. Na reta, o limite em +∞ de atan(a*x) varia com o sinal de a."""
import pytest

from mc_motor.calculo import calcular_formulas


@pytest.mark.parametrize("expr", ["atan(t*x)", "atan(t*x)+1", "atan(2*t*x)"])
def test_infinito_com_parametro(expr):
    r, = calcular_formulas([("r", f"lim({expr};x;∞) ->")])
    assert r.valor is None and "depende" in r.erro and "t" in r.erro


@pytest.mark.parametrize("t, esperado", [(0, "0"), (1, "π / 2"), (-1, "-π / 2")])
def test_com_sinal_conhecido(t, esperado):
    _, r = calcular_formulas([("a", f"t := {t}"), ("b", "lim(atan(t*x);x;∞) ->")])
    assert r.valor == esperado
