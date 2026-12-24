# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Limite que depende do sinal de uma letra: a linha recusa e diz qual é a letra. Antes, a exceção do SymPy parava a folha inteira."""
import pytest
from mc_motor import simbolico
from mc_motor.calculo import calcular_formulas


@pytest.mark.parametrize("conta", ["lim(exp(-b*x); x; ∞) ->", "f(b) := lim(exp(-b*x); x; ∞) ->", "lim(x*exp(b*x); x; ∞) ->"])
def test_a_linha_recusa_e_a_folha_continua(conta):
    antes, r, depois = calcular_formulas([("a", "1 + 1 ="), ("b", conta), ("c", "2 + 2 =")])
    assert (antes.valor, depois.valor) == ("2", "4")
    assert r.valor is None and r.erro == "o limite depende do sinal ou do valor de b: defina acima"


def test_com_a_letra_definida_o_limite_sai():
    assert calcular_formulas([("a", "b := 2"), ("b", "lim(exp(-b*x); x; ∞) ->")])[1].valor == "0"


def test_o_que_o_sympy_nao_implementa_nunca_derruba_a_folha(monkeypatch):
    def cai(*_a, **_k):
        raise NotImplementedError("qualquer")
    monkeypatch.setattr(simbolico, "calcular_simbolico_completo", cai)
    r = calcular_formulas([("a", "x + x ->"), ("b", "2 + 2 =")])
    assert r[0].valor is None and r[0].erro and r[1].valor == "4"
