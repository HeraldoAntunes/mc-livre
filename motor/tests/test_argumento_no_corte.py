# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""O logaritmo no eixo negativo tem parte real muito menor que a imaginária."""
import math

import pytest

from mc_motor.calculo import calcular_formulas


@pytest.mark.parametrize("lado", [1, -1])
def test_argumento_proximo_do_corte(lado):
    # A razão de radicais é 1 e a soma trigonométrica também.
    d = f"5*sqrt(3+2*sqrt(2))/(1+sqrt(2))-(sin(1)^2+cos(1)^2)+({lado})*10^(-31)-4"
    _, r = calcular_formulas([("z", f"z := -1+({d})*i"), ("r", "Im(ln(z)) =")])
    assert r.numero == pytest.approx(lado*math.pi, rel=1e-10), r
