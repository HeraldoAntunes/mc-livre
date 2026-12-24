# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Auditoria, caso 30: ∫ abs(x) de −1 a 2 dava "não convergiu". A conta certa é 0,5 + 2 = 2,5 (as duas áreas de
triângulo). A integral que não converge de uma vez é refeita dividida nos pontos onde a expressão quebra; polo
continua com o aviso."""
import pytest

from mc_motor.calculo import calcular_formulas


def _uma(formula):
    return calcular_formulas([("a", formula)])[0]


@pytest.mark.parametrize("formula,esperado", [
    ("integral(abs(x); x; -1; 2) =", "2,5"),                 # caso 30: 1/2 + 4/2
    ("integral(max(x; 0); x; -1; 2) =", "2"),                # quina em 0
    ("integral(abs(x^2 - 1); x; -2; 2) =", "4"),             # duas quinas: 4/3 + 4/3 + 4/3
    ("integral(abs(sin(x)); x; 0; 2*π) =", "4"),             # quina em π
    ("integral(sign(x); x; -1; 2) =", "1"),                  # salto em 0: −1 + 2
    ("integral(abs(x - 1/3); x; 0; 3) =", "3,611111111"),    # quina fora da amostra: 1/18 + 64/18 = 65/18
])
def test_30_integral_com_quina_ou_salto(formula, esperado):
    r = _uma(formula)
    assert r.erro is None and r.valor == esperado, (r.valor, r.erro)


def test_30_unidade_da_integral_dividida():
    r = _uma("integral(abs(x) [m]; x; -1 [s]; 2 [s]) =")
    assert (r.valor, r.unidade, r.erro) == ("2,5", "m*s^2", None)


def test_30_polo_continua_sem_numero():
    r = _uma("integral(1/x; x; -1; 2) =")
    assert r.valor is None and "a integral não existe" in r.erro


def test_30_integral_lisa_nao_muda():
    assert _uma("integral(x^2; x; 0; 3) =").valor == "9"
