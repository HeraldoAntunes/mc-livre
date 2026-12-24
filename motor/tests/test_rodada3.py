# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Terceira auditoria externa, reproduzida no motor: derivada com inclinação infinita dos dois lados e integral de
pico estreito escrito sem abs."""
import pytest

from mc_motor.calculo import calcular_formulas


def _uma(formula):
    return calcular_formulas([("a", formula)])[0]


# ---------- auditoria 3, achado 3: derivada com tangente vertical e potência que some devagar ----------

@pytest.mark.parametrize("formula", [
    "derivada(sign(x)*sqrt(abs(x)); x; 0) =",
    "derivada(sign(x)*abs(x)^(3/4); x; 0) =",
    "derivada(sign(x - 2)*sqrt(abs(x - 2)); x; 2) =",
    "derivada(-sign(x)*abs(x)^(1/3); x; 0) =",
])
def test_tangente_vertical_nao_da_numero(formula):
    """As duas laterais são iguais e crescem sem limite: não há número finito para mostrar."""
    r = _uma(formula)
    assert r.valor is None and "não existe" in (r.erro or ""), (r.valor, r.erro)


def test_potencia_que_some_devagar_nao_e_declarada_inexistente():
    """|x|^1,0001 tem derivada 0 em 0, mas o quociente |h|^0,0001 some devagar demais para os passos decidirem: o
    motor diz que não concluiu, e nunca que a derivada não existe."""
    r = _uma("derivada(abs(x)^(10001/10000); x; 0) =")
    assert r.valor is None and "inconclusivo" in (r.erro or ""), (r.valor, r.erro)


@pytest.mark.parametrize("formula, esperado", [
    ("derivada(abs(x)^(3/2); x; 0) =", "0"),
    ("derivada(x^(1/3); x; 8) =", "0,08333333333"),
    ("derivada(sqrt(x); x; 0.0001) =", "50"),
])
def test_derivadas_que_existem_seguem_com_numero(formula, esperado):
    r = _uma(formula)
    assert r.erro is None and r.valor == esperado, (r.valor, r.erro)


# ---------- auditoria 3, achado 4: pico estreito escrito sem abs ----------

@pytest.mark.parametrize("formula, esperado", [
    ("integral(max(1 - 1000*abs(x - 1/3); 0); x; 0; 1) =", "0,001"),
    ("integral(max(1 - 1000*sqrt((x - 1/3)^2); 0); x; 0; 1) =", "0,001"),
    ("integral(max(1 - 1000*sqrt((x - 1/3)^2); 0); x; 1; 0) =", "-0,001"),          # limites invertidos
    ("integral(max(1 - 10000*sqrt((x - 0.7)^2); 0); x; 0; 1) =", "0,0001"),         # deslocado e mais estreito
    ("integral(max(1 - 1000000*(x - 1/3)^2; 0); x; 0; 1) =", "0,001333333333"),     # parábola: 1/750
    ("integral(max(1 - 1000000*(x - 1/3)^2; 0); x; 1; 0) =", "-0,001333333333"),
    ("integral(max(1 - 100000000*(x - 0.61)^2; 0); x; 0; 1) =", "0,0001333333333"),  # deslocada e mais estreita
    ("integral(max(1 - 1000000*(x - 1/3)^2; 0); x; 1/3 - 1/1000; 1/3 + 1/1000) =", "0,001333333333"),
    ("integral(-min(1000000*(x - 0.26)^2 - 1; 0); x; 0; 1) =", "0,001333333333"),   # o mesmo pico por min
])
def test_pico_estreito_bate_com_a_area(formula, esperado):
    r = _uma(formula)
    assert r.erro is None and r.valor == esperado, (r.valor, r.erro)


def test_um_sobre_x_atravessando_zero_segue_recusado():
    r = _uma("integral(1/x; x; -1; 2) =")
    assert r.valor is None and "a integral não existe" in r.erro
    r = _uma("integral(max(1/x; 0); x; -1; 2) =")
    assert r.valor is None and r.erro
