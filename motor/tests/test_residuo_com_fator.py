# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Fatores racionais e diferenças que a primeira avaliação arredondava para zero."""
from decimal import Decimal

import pytest

from mc_motor.calculo import calcular_formulas


@pytest.mark.parametrize("expressao", [
    "4*integral(1/(1+x^2);x;0;1)-π", "integral(1/(1+x^2);x;0;1)*4-π",
    "π-4*integral(1/(1+x^2);x;0;1)", "π/8-integral(1/(1+x^2);x;0;1)/2",
    "integral(1/x;x;1;2)-ln(2)", "derivada(sin(x);x;1)-cos(1)",
    "derivada(exp(t);t;1)/3-e/3", "resolver(x^2=2;x;1)^2-2",
])
def test_nulo_provado_nesta_linha(expressao):
    r, outra = calcular_formulas([("a", expressao+" ="), ("b", "integral(x;x;0;1)+sin(1) =")])
    assert r.valor == "0" and not r.aviso and r.selo != "⚠ não conferido: divida o intervalo ou confira à mão"
    if "resolver" not in expressao:
        assert r.selo == "conferido"
    assert outra.selo != "conferido"


def test_nao_certifica_coincidencia_com_decimal():
    d = "0,69314718055994530941723212145817656807550013436"
    for texto,sinal in [("integral(1/x;x;1;2)-"+d,1),(d+"-integral(1/x;x;1;2)",-1)]:
        r, = calcular_formulas([("q",texto+" =")])
        alvo = Decimal("2.552541206800094933936219696947e-49")*sinal
        assert r.preciso and abs(Decimal(r.preciso)/alvo-1) < Decimal("1e-12"), r
        assert r.selo != "conferido"
