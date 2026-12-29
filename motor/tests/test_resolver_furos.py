# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""A extensão por continuidade não é solução da equação antes de cancelar os fatores."""
import pytest

from mc_motor.calculo import calcular_formulas


def resolver(equacao, sistema):
    expr = f"resolver([{equacao} | y=4];[x|y];[2|3])" if sistema else f"resolver({equacao};x;2)"
    return calcular_formulas([("r", expr+" =")])[0]


@pytest.mark.parametrize("sistema", [True, False])
@pytest.mark.parametrize("equacao", ["(x^2-1)/(x-1)=2", "(x-1)^2/(x-1)=0"])
def test_candidato_excluido(equacao, sistema):
    r = resolver(equacao, sistema)
    assert r.valor is None and r.erro, r


@pytest.mark.parametrize("sistema", [True, False])
def test_raiz_valida_no_mesmo_dominio(sistema):
    r = resolver("(x^2-1)/(x-1)=4", sistema)
    assert r.valor == ("[3 | 4]" if sistema else "3"), r
