# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""mostrar a substituição. O motor devolve `latex_substituida` (a expressão
com cada variável trocada pelo valor com unidade, no formato de números da região) e `substituir` (a escolha da
região ou da folha). Negativos, unidades compostas e bases de potência vão entre parênteses; sem variável, nada."""
import json

import pytest

from mc_motor.arquivo import ler_texto
from mc_motor.calculo import calcular_formulas
from mc_motor.cli import calcular_memorial, calcular_regioes_latex

# ---------- substituição ----------

ANTES = [("v", "V := 12 [V]"), ("i", "I := 2 [A]"), ("x", "x := -3 [m]"), ("g", "g_0 := 9,81 [m/s^2]"),
         ("y", "y := 2"), ("n", "n := 4")]


def _sub(texto: str, opcoes=None):
    r = calcular_formulas(ANTES + [("q", texto, "formula", opcoes or {})])[-1]
    assert r.erro is None and r.aviso is None, (r.erro, r.aviso)
    return r


@pytest.mark.parametrize("texto, esperado", [
    ("V * I =", r"12\,\mathrm{V}\cdot2\,\mathrm{A}"),
    ("P := V * I", r"12\,\mathrm{V}\cdot2\,\mathrm{A}"),
    ("2 * x =", r"2\cdot\left(-3\,\mathrm{m}\right)"),          # negativo entre parênteses
    ("-x =", r"-\left(-3\,\mathrm{m}\right)"),
    ("x^2 =", r"\left(-3\,\mathrm{m}\right)^{2}"),               # base de potência entre parênteses
    ("y^2 =", r"\left(2\right)^{2}"),
    ("g_0 * 2 =", r"\left(9{,}81\,\frac{\mathrm{m}}{\mathrm{s}^{2}}\right)\cdot2"),  # unidade composta
    ("sin(30°) * V =", r"\sin\left(30\degree\right)\cdot12\,\mathrm{V}"),            # função fica
    ("π * y =", r"\pi\cdot2"),                                                         # constante fica
    ("sum(k; 1; n; k * y) =", r"\sum_{k=1}^{4}k\cdot2"),                              # índice é local
    ("integral(t * y; t; 0; 1) =", r"\int_{0}^{1}t\cdot2\,\mathrm{d}t"),
    ("derivada(x^2; x; x) =", r"\left.\frac{\mathrm{d}}{\mathrm{d}x}x^{2}\right|_{x=-3\,\mathrm{m}}"),
    ("V / I =", r"\frac{12\,\mathrm{V}}{2\,\mathrm{A}}"),
])
def test_substituicao(texto, esperado):
    assert _sub(texto).latex_substituida == esperado


@pytest.mark.parametrize("texto", ["2 + 3 =", "V =", "(V) =", "z := 5", "z := π", "sin(30°) =", "sum(k; 1; 3; k) ="])
def test_sem_variavel_ou_igual_nao_mostra(texto):
    assert _sub(texto).latex_substituida is None


def test_substituicao_no_formato_da_regiao_e_a_escolha():
    r = _sub("V * I =", {"casas": 2, "notacao": "fixa", "substituir": True})
    assert r.latex_substituida == r"12{,}00\,\mathrm{V}\cdot2{,}00\,\mathrm{A}" and r.substituir is True
    assert _sub("V * I =").substituir is False
    r = calcular_formulas([("a", "R := 4700 [Ω]"), ("b", "R * 2 =", "formula", {"notacao": "engenharia"})])[-1]
    assert r.latex_substituida == r"4{,}7\,\mathrm{k\Omega}\cdot2" and (r.valor, r.unidade) == ("9,4", "kΩ")


def test_janela_e_mcl_levam_a_escolha():
    regioes = [{"id": "a", "x": 20, "y": 20, "latex": r"R:=4700\left\lbrack \Omega\right\rbrack "},
               {"id": "b", "x": 20, "y": 30, "latex": r"R=", "notacao": "engenharia"},
               {"id": "c", "x": 20, "y": 40, "latex": r"R\cdot2=", "substituir": False}]
    r = {b["id"]: b for b in calcular_regioes_latex(regioes, None, folha={"casas": 1, "substituir": True})["blocos"]}
    assert r["b"]["substituir"] is True and r["c"]["substituir"] is False
    assert r["c"]["latex_substituida"] == r"4700\,\mathrm{\Omega}\cdot2"
    texto = ("mc-livre 1\nsubstituir: sim\n\n::: formula {id=a x=20 y=20}\nV := 12 [V]\n:::\n"
             "::: formula {id=b x=20 y=30}\nV * 2 [A] =\nsubstituir: nao\n:::\n::: formula {id=c x=20 y=40}\nV * 3 =\n:::\n")
    r = {b["id"]: b for b in calcular_memorial(ler_texto(texto))["blocos"]}
    assert r["b"]["substituir"] is False and r["b"]["latex_substituida"] == r"12\,\mathrm{V}\cdot2\left\lbrack \mathrm{A}\right\rbrack "
    assert r["c"]["substituir"] is True and r["c"]["latex_substituida"] == r"12\,\mathrm{V}\cdot3"


def test_resultado_vai_em_json():
    r = calcular_formulas(ANTES + [("q", "V * I =", "formula", {"substituir": True})])[-1]
    d = json.loads(json.dumps(r.como_dict()))
    assert d["latex_substituida"] and d["substituir"] is True
