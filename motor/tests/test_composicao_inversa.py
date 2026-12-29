# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Identidades exatas na composição direta com uma inversa, inclusive fora do intervalo real."""
import pytest

from mc_motor.calculo import calcular_formulas


@pytest.mark.parametrize("f,g", [("sin", "asin"), ("cos", "acos")])
@pytest.mark.parametrize("x", [-3, -2, 2, 3])
def test_componente_imaginaria_provada_nula(f, g, x):
    r, = calcular_formulas([("r", f"{f}({g}({x})) =")])
    assert r.valor == str(x) and not r.aviso


@pytest.mark.parametrize("n", [35, 90])
def test_imaginario_realmente_presente(n):
    z, r, s = calcular_formulas([("z", f"z := sin(asin(2+i*10^(-{n})))"),
                                ("r", f"Im(z)*10^{n} ="), ("s", f"cos(acos(3-i*10^(-{n}))) =")])
    assert z.valor == f"2 + 1e-{n}i" and r.valor == "1"
    assert s.valor == f"3 - 1e-{n}i"
