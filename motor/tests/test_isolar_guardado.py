# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A fórmula do isolar só vale com letras reais e com a condição dela, também depois de guardada num nome ou numa função.

Dava número errado sem aviso: com a := 3i, isolar(x = |a|² + 1; x) dava −8 (o certo é 10); com f(a) := isolar(√x = a; x), f(−2) dava 4, e √x = −2 não tem solução."""
import pytest
from mc_motor.calculo import calcular_formulas

COMPLEXO = "vale um número complexo, e a fórmula do isolar só vale para letras reais"
QUADRADO = "isolar(x = abs(a)^2 + 1; x)"
RAIZ = "isolar(sqrt(x) = a; x)"


def folha(*linhas):
    return calcular_formulas([(str(k), t) for k, t in enumerate(linhas)])


@pytest.mark.parametrize("valor", ["3*i", "1 + 2*i", "sqrt(-2)", "3*i [m]", "10^(-30)*i + 1", "[1; 2*i]"])
@pytest.mark.parametrize("formula", [QUADRADO, "isolar(x = sqrt(a^2); x)", "isolar(x + abs(a)^2 = a^2; x)", "isolar(x = a + 1; x)"])
def test_letra_complexa_recusa_e_diz_qual(valor, formula):
    r = folha(f"a := {valor}", f"{formula} =")[-1]
    assert r.valor is None
    assert r.erro.startswith("a " + COMPLEXO) or valor.startswith("[") and "vetor" in r.erro


@pytest.mark.parametrize("linhas", [
    ("a := 3*i", f"r := {QUADRADO}"), ("a := 3*i", f"r := {QUADRADO} ->", "r ="), (f"r := {QUADRADO} ->", "a := 3*i", "r ="),
    (f"r := {QUADRADO} ->", "a := 3*i", "s := r + 1 ->", "s ="), (f"r := {QUADRADO} ->", "a := 3*i", "v_[1] := r ->", "v ="),
    (f"f(a) := {QUADRADO}", "f(3*i) ="), (f"f(a) := {QUADRADO} ->", "f(3*i) ="), (f"f(a) := {QUADRADO} ->", "f(3*i) ->"),
    (f"f(a) := {QUADRADO} ->", "g(b) := f(b) + 1 ->", "g(3*i) ="), (f"f(a) := {QUADRADO}", "g(b) := f(b) + 1", "g(3*i) ="),
    (f"f(a) := {QUADRADO} ->", "s := f(b) ->", "b := 3*i", "t := s ->", "t ="), (f"f(a) := {QUADRADO} ->", "raizes(f(t); t) ="),
])
def test_nenhum_caminho_da_numero_com_letra_complexa(linhas):
    r = folha(*linhas)[-1]
    assert r.valor is None and (r.erro or r.aviso), r.valor


def test_a_formula_continua_a_vista_com_a_condicao():
    r = folha("a := 3*i", f"{QUADRADO} ->")[-1]
    assert r.valor == "a^2 + 1" and r.condicoes == ["a real"] and COMPLEXO in r.aviso and "a\\text{ real}" in r.valor_latex
    assert folha(f"{QUADRADO} ->")[-1].condicoes is None


@pytest.mark.parametrize("linhas", [
    (f"f(a) := {RAIZ}", "f(-2) ="), (f"f(a) := {RAIZ} ->", "f(-2) ="), (f"f(a) := {RAIZ} ->", "f(-2) ->"),
    ("a := -2", f"r := {RAIZ} ->", "r ="), (f"r := {RAIZ} ->", "a := -2", "s := r + 1 ->", "s ="), (f"r := {RAIZ} ->", "a := -2", "v_[1] := r ->", "v ="),
    (f"f(a) := {RAIZ}", "integral(f(t); t; -2; 2) ="), (f"f(a) := {RAIZ}", "derivada(f(t); t; -3) ="), (f"f(a) := {RAIZ}", "sum(k; -2; 2; f(k)) ="),
    ("f(m) := isolar(F = m*a; a) ->", "F := 10", "f(0) ="),
])
def test_condicao_quebrada_nao_da_numero_nem_guardada(linhas):
    r = folha(*linhas)[-1]
    assert r.valor is None and (r.erro or r.aviso), r.valor


@pytest.mark.parametrize("linhas, valor", [
    ((f"f(a) := {RAIZ}", "f(3) ="), "9"), ((f"f(a) := {RAIZ} ->", "f(3) ="), "9"), ((f"f(a) := {RAIZ} ->", "f(3) ->"), "9"), ((f"f(a) := {RAIZ} ->", "f(b) ->"), "b^2"),
    ((f"f(a) := {RAIZ} ->", "g(b) := f(b) + 1 ->", "g(2) ="), "5"), ((f"f(a) := {RAIZ}", "integral(f(t); t; 0; 3) ="), "9"),
    ((f"f(a) := {RAIZ}", "derivada(f(t); t; 3) ="), "6"), ((f"f(a) := {RAIZ}", "resolver(f(t) = 4; t; 1) ="), "2"),
    (("f(e) := isolar(x = 2*e; x)", "f(3) ="), "6"), (("f(e) := isolar(x = 2*e; x) ->", "f(3) ="), "6"),
    (("r := isolar(F = m*a; a) ->", "F := 10 [N]", "m := 2 [kg]", "s := r ->", "s = [m/s^2]"), "5"),
    (("x := 3*i", "isolar(2*x = 4; x) ="), "2"), (("a := 3*i", "a := 2", f"{QUADRADO} ="), "5"),
    (("f(a) := isolar(x = a^2 + 1; x) ->", "sum(k; 1; 3; f(k)) ="), "17"),
])
def test_com_letra_real_e_condicao_cumprida_nada_muda(linhas, valor):
    r = folha(*linhas)[-1]
    assert r.valor == valor and not r.erro and not r.aviso, (r.valor, r.erro, r.aviso)


def test_expoente_em_letra_diz_que_so_ha_a_solucao_positiva():
    """x^n = 9 com n = 2 tem 3 e −3; só o 3 saía, sem aviso."""
    assert "x > 0" in folha("isolar(x^n = 9; x) ->")[0].condicoes
    assert "x + 1 > 0" in folha("isolar((x+1)^n = 8; x) ->")[0].condicoes
    for linhas in (("n := 2", "isolar(x^n = 9; x) ="), ("f(n) := isolar(x^n = 9; x) ->", "f(2) ="), ("f(n) := isolar(x^n = 9; x) ->", "f(2) ->")):
        r = folha(*linhas)[-1]
        assert r.valor is None and "solução negativa" in r.erro
    assert folha("n := 3", "isolar(x^n = 27; x) =")[1].valor == "3"
