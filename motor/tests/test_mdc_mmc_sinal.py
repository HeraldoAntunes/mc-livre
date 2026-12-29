# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Convenção de math.gcd e math.lcm. Para um só inteiro, o resultado é seu módulo."""
import math

import pytest

from mc_motor.calculo import calcular_formulas


@pytest.mark.parametrize("nome,funcao", [("mdc", math.gcd), ("mmc", math.lcm)])
@pytest.mark.parametrize("dados", [(-12,), (0,), (7,), (-12, -18), (-2, 0), (-10, 4, 8)])
def test_divisor_e_multiplo_nao_negativos(nome, funcao, dados):
    r, = calcular_formulas([("r", f"{nome}({';'.join(map(str, dados))}) =")])
    assert r.valor == str(funcao(*dados)) and not r.aviso
