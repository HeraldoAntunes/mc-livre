# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Si(kx) entre zero e infinito. Para a cauda logarítmica, u=1/ln(x)."""
import math
import pytest

from mc_motor.calculo import calcular_formulas


def area(corpo, de):
    return calcular_formulas([("i", f"integral({corpo};x;{de};∞) =")])[0]


@pytest.mark.parametrize("corpo,sinal", [("sin(x)/x", 1), ("sen(3*x)/x", 1), ("sin(-2*x)/x", -1)])
def test_seno_integral(corpo, sinal):
    r = area(corpo, 0)
    assert r.numero == pytest.approx(sinal*math.pi/2, rel=1e-10), r
    assert r.selo != "conferido"


@pytest.mark.parametrize("n,b", [(2, 2), (3, 4), (4, 3)])
def test_log_absolutamente_convergente(n, b):
    r = area(f"1/(x*ln(x)^{n})", b)
    assert r.numero == pytest.approx(math.log(b)**(1-n)/(n-1), rel=1e-10), r
    assert r.selo == "conferido"


@pytest.mark.parametrize("corpo,de", [("sin(x)",0), ("1/x",2), ("1/(x*ln(x))",2), ("1/(x*ln(x)^2)",1)])
def test_nao_conclui_divergencia_so_por_falha_numerica(corpo, de):
    r = area(corpo, de)
    assert r.valor is None and r.erro and "a integral até o infinito não convergiu" not in r.erro, r
