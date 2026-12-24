# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A fórmula de um sistema só vale com letras reais e com o determinante diferente de zero, também depois de guardada (o par de test_isolar_guardado.py)."""
import pytest
from mc_motor.calculo import calcular_formulas

DET = "isolar([a*x + y = 1 | x + y = 0]; [x | y])"  # x = 1/(a − 1)
MODULO = "isolar([x + y = abs(a)^2 | x - y = 0]; [x | y])"
RAIZ = "isolar([x + y = sqrt(a)^2 | x - y = 0]; [x | y])"


def folha(*linhas):
    return calcular_formulas([(str(k), t) for k, t in enumerate(linhas)])


@pytest.mark.parametrize("linhas", [
    ("a := 3*i", f"{MODULO} ="), (f"f(a) := {MODULO}", "f(3*i) ="), (f"f(a) := {MODULO} ->", "f(3*i) ="), (f"f(a) := {MODULO} ->", "f(3*i) ->"),
    ("a := 3*i", f"r := {MODULO} ->", "r ="), (f"r := {MODULO} ->", "a := 3*i", "s := r ->", "s ="),
    ("a := 1", f"{DET} ="), (f"f(a) := {DET}", "f(1) ="), (f"f(a) := {DET} ->", "f(1) ="), (f"f(a) := {DET} ->", "f(1) ->"),
    ("a := 1", f"r := {DET} ->", "r ="), (f"r := {DET} ->", "a := 1", "s := r ->", "s ="), (f"f(a) := {DET} ->", "g(b) := f(b) ->", "g(1) ="),
    (f"f(a) := {RAIZ}", "f(-4) ="), (f"f(a) := {RAIZ} ->", "f(-4) ="),
])
def test_fora_da_condicao_nao_sai_numero(linhas):
    r = folha(*linhas)[-1]
    assert r.valor is None and (r.erro or r.aviso), r.valor


@pytest.mark.parametrize("linhas, valor", [
    ((f"f(a) := {DET}", "f(3) ="), "[0,5 | -0,5]"), ((f"f(a) := {DET} ->", "f(3) ="), "[0,5 | -0,5]"), ((f"f(a) := {DET} ->", "f(3) ->"), "[1 / 2 | -1 / 2]"),
    ((f"r := {DET} ->", "a := 3", "s := r ->", "s ="), "[0,5 | -0,5]"), (("a := 3*i", "a := 2", f"{MODULO} ="), "[2 | 2]"),
    (("f(e) := isolar([x + y = 2*e | x - y = 0]; [x | y])", "f(3) ="), "[3 | 3]"),
])
def test_dentro_da_condicao_nada_muda(linhas, valor):
    r = folha(*linhas)[-1]
    assert (r.valor, r.erro, r.aviso) == (valor, None, None)


def test_a_formula_continua_a_vista_com_a_condicao():
    r = folha("a := 3*i", f"{MODULO} ->")[-1]
    assert r.valor == "[a^2 / 2 | a^2 / 2]" and r.condicoes == ["a real"] and "número complexo" in r.aviso
