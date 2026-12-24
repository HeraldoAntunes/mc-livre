# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Propriedades das derivadas e integrais. Rodar a seleção ampla com pytest -m gerador."""
from fractions import Fraction

import pytest

from gerador_casos import casos
from mc_motor.calculo import calcular_formulas


def _conferir(formula, alvo):
    r = calcular_formulas([("a", formula)])[0]
    if r.erro:
        assert r.valor is None and not r.valor_latex and r.numero is None, (formula, r)
        if "não existe" in r.erro:
            assert alvo is None, (formula, alvo, r.erro)
        else:
            assert "inconclusivo" in r.erro or "não convergiu" in r.erro, (formula, r.erro)
        return
    assert alvo is not None and r.valor is not None, (formula, r.valor, alvo)
    obtido = Fraction(r.valor.replace(",", "."))
    assert abs(obtido - alvo) <= abs(alvo) / 10**9, (formula, r.valor, str(alvo))


@pytest.mark.parametrize("familia, formula, alvo", casos(amplo=False))
def test_amostra(familia, formula, alvo):
    _conferir(formula, alvo)


@pytest.mark.gerador
@pytest.mark.parametrize("familia, formula, alvo", casos(amplo=True))
def test_gerador(familia, formula, alvo):
    _conferir(formula, alvo)
