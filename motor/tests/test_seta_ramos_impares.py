# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""A potência usa o ramo principal. A raiz de índice ímpar de um real usa a raiz real."""
import pytest

from mc_motor.calculo import calcular_formulas


def folha(*linhas):
    return calcular_formulas([(str(i), l) for i, l in enumerate(linhas)])


@pytest.mark.parametrize("conta", [
    "x^(1/3)", "x^(1/5)+1", "(3*x/(4*π))^(1/3)", "expandir((x^(1/3)+1)^2)",
    "(x+1)^(1/3)", "(x+3)^(-1/3)", "(1+2*x)^(1/5)", "(x+1)^0,2",
    "root(x;3)", "root(x+1;5)", "root(x;3)+x^(1/3)",
])
def test_reler_a_resposta_com_ambos_os_sinais(conta):
    r, = folha(conta + " ->")
    assert r.valor and not r.erro and not r.aviso, r
    if "root" not in conta:
        assert "^" in r.valor and "root(x;" not in r.valor
    if conta == "root(x;3)":
        assert r.valor == "root(x; 3)"
    for x in (-1000, -50, -8, 0, 8):
        _, antes, depois = folha(f"x := {x}", conta + " =", r.valor + " =")
        assert antes.valor is not None and depois.valor == antes.valor, (r, antes, depois)


def test_potencia_pela_funcao_e_raiz_guardada():
    _, f, _, p, r, u = folha("f(x) := x^(1/3)", "f(a) ->", "g(x) := root(x;3) ->",
                              "f(-8) =", "g(-8) =", "g(8) =")
    assert f.valor == "a^(1 / 3)"
    assert (p.valor, r.valor, u.valor) == ("1 + 1,732050808i", "-2", "2")
