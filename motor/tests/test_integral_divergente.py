# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Uma integral que não converge não dá número, nem com o selo de não conferido. As que convergem continuam dando."""
from fractions import Fraction as Q

import pytest

from mc_motor import calculo as C


def calcular(expr, a, b):
    return C.calcular_formulas([('k', 'k := 10^6'), ('a', f'integral({expr};x;{a};{b}) =')])[1]


@pytest.mark.parametrize('expr,a,b', [
    ('1', '0', '∞'), ('x', '0', '∞'), ('x', '-∞', '0'), ('ln(x)', '2', '∞'), ('1/sqrt(x)', '1', '∞'), ('1/x', '1', '∞'),
    ('x^2/(x^2+1)', '-∞', '∞'), ('se(x>2;1;0)', '0', '∞'), ('se(x>2;ln(x-1);1/(x+4))', '3', '∞'),
    ('se(x>0;1/sqrt(x);0)', '-∞', '∞'), ('exp(-x)', '-∞', '0'), ('1+exp(-x^2)', '-∞', '∞'), ('x/k', '0', '∞'),
])
def test_divergente_nao_da_numero(expr, a, b):
    r = calcular(expr, a, b)
    assert r.valor is None and (r.erro or r.aviso), r


@pytest.mark.parametrize('expr,a,b,alvo', [
    ('1/x^2', '1', '∞', 1), ('1/x^(1.5)', '1', '∞', 2), ('x*exp(-x)', '0', '∞', 1), ('x^5*exp(-x)', '0', '∞', 120),
    ('exp(-x/k)', '0', '∞', 10**6), ('x*exp(-x/k)', '0', '∞', 10**12), ('se(x>2;1/x^2;0)', '0', '∞', Q(1, 2)),
    ('se(x<5;1;0)', '0', '∞', 5), ('1/(x^2+2*x+1)', '0', '∞', 1), ('x*exp(-x^2)', '-∞', '∞', 0), ('0', '0', '∞', 0),
])
def test_convergente_continua_dando(expr, a, b, alvo):
    r = calcular(expr, a, b)
    assert r.valor and abs(Q(r.preciso) - Q(alvo)) <= Q(1, 10**9) * max(1, abs(Q(alvo))), r
