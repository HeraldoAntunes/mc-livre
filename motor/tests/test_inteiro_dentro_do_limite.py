# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""ln(8)/ln(2) é 3 exato: floor, trunc, round e mod dentro de um lim têm de saber disso como fora dele. E raizes() olha a conta escrita, e não a simplificada."""
import pytest

from mc_motor.calculo import calcular_formulas

TRES = "ln(8)/ln(2)"


def _um(folha, sinal=" ="):
    linhas = folha.split(" // ")
    r = calcular_formulas([(str(k), l) for k, l in enumerate(linhas[:-1] + [linhas[-1] + sinal])])[-1]
    return r.valor or r.erro or r.aviso


@pytest.mark.parametrize("folha, certo", [
    (f"lim(t^2; t; floor({TRES}))", "9"), (f"lim(t; t; trunc({TRES}))", "3"), (f"lim(t; t; ceil({TRES}))", "3"), (f"lim(t; t; round({TRES}*0,5; 0))", "2"), (f"lim(floor(t)*0 + floor({TRES}); t; 1,5)", "3"),
    (f"lim(t; t; se({TRES} == 3; 1; 0))", "1"), (f"g(a) := a*floor({TRES}) // lim(g(t); t; 1)", "3"), (f"g(a) := floor(a) // lim(t; t; g({TRES}))", "3"), (f"g(a) := floor(a)*0 + floor({TRES}) // lim(g(t); t; 1,5)", "3"),
    (f"derivada(t^2; t; floor({TRES}))", "6"), (f"integral(t; t; 0; floor({TRES}))", "4,5"), (f"resolver(t = floor({TRES}); t; 1)", "3"), ("lim(floor(t); t; 1,5)", "1"), (f"lim(t^2; t; floor({TRES} - 10^(-20)))", "4"),
])
def test_o_inteiro_exato_vale_dentro_do_lim(folha, certo):
    assert _um(folha) == certo


def test_a_seta_compara_com_o_valor_que_o_igual_mostra(monkeypatch):
    """O = mostra o valor confirmado, que podia não ser o da primeira conta."""
    from mc_motor import confirmar
    assert _um("5 + 1", " →") == "6"
    certo = confirmar.regiao
    monkeypatch.setattr(confirmar, "regiao", lambda no, amb, q, avaliar: __import__("dataclasses").replace(certo(no, amb, q, avaliar), valor=q.valor + 1))
    assert "deram valores diferentes" in _um("5 + 1", " →")


@pytest.mark.parametrize("conta", ["(x-13)^2*(x-7)/(x-13)", "(x-17)^2/(x-17)", "(x-13)^(-1)*(x-13)^2", "x^3/x", "1/x", "exp(ln(x-13))"])
def test_raizes_recusa_o_x_no_denominador(conta):
    for linhas in (f"raizes({conta}; x)", f"f(x) := {conta} // raizes(f(x); x)"):
        for sinal in (" =", " →"):
            assert _um(linhas, sinal) == "raizes pede um polinômio em x"


def test_raizes_do_que_e_polinomio():
    for conta, igual, seta in (("x/2 + 1", "[-2;]", "-2"), ("(x^2 - 4)/2/4", "[-2 | 2]", "[-2 | 2]"), ("(x-13)^2", "[13 | 13]", "[13 | 13]"), ("det([x; 1 | 1; x])", "[-1 | 1]", "[-1 | 1]"), ("x/ln(2) - 1/ln(2)", "[1;]", "1")):
        assert (_um(f"raizes({conta}; x)"), _um(f"raizes({conta}; x)", " →")) == (igual, seta)
