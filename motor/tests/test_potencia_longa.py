# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Fração elevada a expoente enorme: responde logo, e não monta a fração exata de milhões de algarismos."""
import time

import mpmath as mp
import pytest

from mc_motor.calculo import calcular_formulas


@pytest.mark.parametrize("folha, certo", [
    (["(1/3)^(10^8) ="], lambda: (mp.mpf(1) / 3) ** 10 ** 8), (["1,000001^(10^6) ="], lambda: mp.mpf("1.000001") ** 10 ** 6), (["1,00001^(10^5) ="], lambda: mp.mpf("1.00001") ** 10 ** 5),
    (["n := 10^9", "(1+1/n)^n - e ="], lambda: (1 + mp.mpf(10) ** -9) ** 10 ** 9 - mp.e), (["(-1/3)^(10^8+1) ="], lambda: (mp.mpf(-1) / 3) ** (10 ** 8 + 1)),
    (["a := (1/3)^(10^8)", "a*3^5 ="], lambda: (mp.mpf(1) / 3) ** (10 ** 8 - 5)), (["(1/3)^(10^8) < (1/3)^(10^8+1) ="], lambda: mp.mpf(0)), (["(1-1/10^6)^(10^6) == exp(-1) ="], lambda: mp.mpf(0))])
def test_responde_certo_e_logo(folha, certo):
    t = time.process_time()
    r = calcular_formulas([(str(i), x) for i, x in enumerate(folha)])[-1]
    with mp.workdps(60):
        v = certo()
        assert abs(mp.mpf(r.preciso) - v) <= mp.mpf("1e-9") * abs(v), r
    assert time.process_time() - t < 10
