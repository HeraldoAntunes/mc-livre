# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A derivada com = de uma reta de inclinação irracional era recusada, porque o arredondamento da constante parecia um salto da função. Salto e bico de verdade continuam recusados."""
import math

import pytest

from mc_motor.calculo import calcular_formulas


def ultima(*linhas):
    return calcular_formulas([(str(i), x) for i, x in enumerate(linhas)])[-1]


def confere(r, certo):
    assert r.valor is not None and not r.erro and not r.aviso and abs(r.numero - certo) <= 1e-9 * abs(certo), (r.valor, r.erro, r.aviso)


def test_a_velocidade_horizontal_do_lancamento():
    r = ultima("v_0 := 20 [m/s]", "x(t) := 2 [m] + v_0*cos(40°)*t", "derivada(x(t); t; 1 [s]) =")
    confere(r, 20 * math.cos(math.radians(40)))
    assert r.unidade == "m/s"


@pytest.mark.parametrize("a, valor", [("sqrt(3)", 3**.5), ("tan(35°)", math.tan(math.radians(35))), ("ln(5)", math.log(5)), ("1/sqrt(5)", 5**-.5), ("π", math.pi), ("exp(1/3)", math.exp(1 / 3)),
                                      ("sin(20°)", math.sin(math.radians(20))), ("root(7; 3)", 7 ** (1 / 3)), ("(-sqrt(2)/3)", -(2**.5) / 3)])
@pytest.mark.parametrize("b", ["1", "-7", "1/3", "2,5", "sqrt(2)"])
def test_a_reta_responde(a, valor, b):
    for ponto in ("0", "2", "-1,5", "ln(2)"):
        confere(ultima(f"derivada({a}*x + {b}; x; {ponto}) ="), valor)


@pytest.mark.parametrize("f, ponto, certo", [("sqrt(3)*abs(x) + 1", "2", 3**.5), ("cos(40°)*abs(x) + 1", "-2", -math.cos(math.radians(40))), ("se(x > 0; sqrt(3)*x + 1; 0)", "2", 3**.5),
                                             ("se(x > 0; cos(40°)*x + 1; 0)", "2", math.cos(math.radians(40))), ("se(x < 2; ln(5)*x; ln(5)*x)", "2", math.log(5))])
def test_com_modulo_ou_ramo_longe_do_bico(f, ponto, certo):
    confere(ultima(f"derivada({f}; x; {ponto}) ="), certo)


def test_a_inclinacao_que_veio_de_outra_conta():
    confere(ultima("k := resolver(cos(x) = x; x; 1)", "derivada(k*x + 1; x; 2) ="), 0.7390851332151607)
    confere(ultima("a := integral(exp(-x^2); x; 0; 1)", "derivada(a*x + 3; x; 2) ="), 0.7468241328124271)


@pytest.mark.parametrize("f, ponto", [(f"{a}*x + 1 + {b}", "2") for a in ("sqrt(3)", "cos(40°)") for b in (
    "abs(x-2)", "10^-9*abs(x-2)", "10^-30*abs(x-2)", "floor(x)", "sign(x-2)", "10^-9*sign(x-2)", "10^-12*sign(x-2)", "10^-40*sign(x-2)", "10^-55*sign(x-2)", "10^-60*sign(x-2)", "10^-55*abs(x-2)", "se(x < 2; 0; 10^-9)",
    "se(x < 2; 0; 10^-12)", "se(x < 2; 0; 10^-40)", "se(x < 2; 0; 1)", "sqrt(abs(x-2))", "sign(x-2)*sqrt(abs(x-2))", "max(x; 2)")])
def test_o_salto_e_o_bico_continuam_recusados(f, ponto):
    assert ultima(f"derivada({f}; x; {ponto}) =").valor is None


def test_a_pequena_de_verdade_continua_com_o_valor():
    confere(ultima("derivada(10^-40*sqrt(3)*x + 1; x; 2) ="), 1e-40 * 3**.5)
    confere(ultima("derivada(10^-40*cos(40°)*x + ln(5); x; 2) ="), 1e-40 * math.cos(math.radians(40)))
