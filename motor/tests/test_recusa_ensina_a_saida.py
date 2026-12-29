# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A recusa diz o que fazer e não mostra nome interno. O que a mensagem ensina funciona."""
import json
from pathlib import Path

import pytest

from mc_motor.calculo import calcular_formulas
from mc_motor.cli import calcular_regioes_latex
from mc_motor.linear import ler_expressao

SINGULAR = "[2;-1;0;0;-1|-1;2;-1;0;0|0;-1;2;-1;0|0;0;-1;2;-1|-1;0;0;-1;2]"


def _um(*linhas):
    r = calcular_formulas([(str(k), x) for k, x in enumerate(linhas)])[-1]
    return r.valor, r.erro or r.aviso


def _latex(*linhas):
    b = calcular_regioes_latex([{"id": str(k), "x": 10, "y": 10 + 8 * k, "latex": x} for k, x in enumerate(linhas)], None)["blocos"][-1]
    return b["valor"], b["erro"] or b["aviso"]


@pytest.mark.parametrize("conta", ["derivada(abs(x); x) →", "derivada(root(x; 3); x) →"])
def test_o_resultado_que_nao_sai_em_letras(conta):
    valor, erro = _um(conta)
    assert valor is None and "Peça o número, com o =" in erro and "x^(1/3)" in erro and "(Derivative)" not in erro and "Piecewise" not in erro


def test_as_saidas_da_derivada():
    assert _um("derivada(abs(x); x; 2) =")[0] == "1"
    assert _um("derivada(root(x; 3); x; 8) =")[0] == "0,08333333333"  # 1/(3·8^(2/3)) = 1/12
    assert "x^(2 / 3)" in _um("derivada(x^(1/3); x) →")[0]


def test_autovalores_da_matriz_singular():
    valor, erro = _um(f"A := {SINGULAR}", "autovalores(A) =")
    assert valor is None and erro == "não consegui calcular os autovalores com o =. Use a seta: autovalores(A) →"
    assert "3,618033989" in _um(f"A := {SINGULAR}", "autovalores(A) →")[0]  # 2 − 2·cos(4π/5) = 3,618033989


@pytest.mark.parametrize("cru", ["%", "²", "³"])
def test_o_sinal_colado_sozinho(cru):
    for tex in (rf"\texttt{{{cru}}}=", rf"5\texttt{{{cru}}}=", rf"\texttt{{{cru} =}}", rf"\texttt{{\{cru}}}=" if cru == "%" else rf"x+\texttt{{{cru}}}="):
        valor, erro = _latex(tex)
        assert valor is None and "texttt" not in erro and ("8%" in erro or "x^2" in erro), (tex, erro)


def test_o_igual_da_planilha():
    for valor, erro in (_latex(r"\texttt{=2+3*4}"), _latex(r"=2+3\cdot4"), _um("=2+3*4")):
        assert valor is None and erro.startswith("tire o = da frente")
    assert _um("2+3*4 =")[0] == "14"
    assert "Falta um número antes do =" in _um("5 * =")[1]


def test_o_pi_colado_no_nome():
    assert _latex("r:=2", r"2\pi r=")[1].endswith("Se é um produto, falta o *: π*r")
    assert _um("r := 2", "2*π*r =")[0] == "12,56637061"  # 4π
    assert _um("πr := 3", "πr =")[0] == "3"  # o nome que a folha define continua um nome


def test_a_letra_do_pdf_e_o_triangulo_do_word():
    assert _latex("x:=2", r"\texttt{𝑥 + 1 =}")[1].endswith("não é a do teclado. Digite x")
    assert _um("𝑥 := 2", "𝑥 + 1 =")[0] == "3"  # a folha que já a usa nos dois lugares calcula como sempre
    assert "Use a letra Δ" in _latex("∆:=5")[1] and "Use a letra Δ" in _um("∆ := 5")[1]
    assert _um("Δ := 5", "Δ =")[0] == "5"


def test_a_leitura_continua_a_mesma():
    assert ler_expressao("8%") and _um("8% =")[0] == "0,08"


@pytest.mark.parametrize("colado, certo, valor", [("sen²(30°)", "(sen(30°))^2", "0,25"), ("cos^2(60°)", "(cos(60°))^2", "0,25"), ("log₂(8)", "log(8; 2)", "3"), ("|-5|", "abs(-5)", "5"), ("³√8", "root(8; 3)", "2"),
                                                  ("^3√8", "root(8; 3)", "2"), ("∛27", "root(27; 3)", "3"), ("⁴√(8+8)", "root(8+8; 4)", "2")])
def test_a_escrita_do_caderno(colado, certo, valor):
    from mc_motor.latex import cru
    v, erro = _latex(cru(colado + " ="))
    assert v is None and erro.endswith(f"Escreva {certo}"), erro
    assert _um(certo + " =")[0] == valor  # o que se ensina funciona


def test_a_escrita_do_caderno_digitada():
    assert _latex(r"log_{2}\left(8\right)=")[1].endswith("Escreva log(8; 2)") and "log(8; 2)" in _latex(r"\log_{10}\left(100\right)=")[1]
    assert "(sen(x))^2" in _latex("sen^2(30°)=")[1]
    assert _latex(r"\texttt{[1 | 2 | 3] =}")[0] is not None  # a barra da matriz não é módulo
    assert "abs" not in (_latex(r"\texttt{x\textasciicircum{}3√8 =}")[1] or "")


@pytest.mark.parametrize("colado, conselho", [("2 500·103", "Escreva 2500*10^3 ou 2500*(103)"), ("12 000·10-3", "Escreva 12000*10^-3 ou 12000*10 - 3"), ("1 234 567·103", "Escreva 1234567*10^3 ou 1234567*(103)"),
                                              ("√2·10-3", None), ("12 50·103", None)])
def test_o_conselho_nunca_leva_um_pedaco_do_coeficiente(colado, conselho):
    from mc_motor.latex import cru
    erro = _latex(cru(colado + " ="))[1]
    assert erro.endswith(conselho) if conselho else "a*10^n" in erro and "Escreva 2*" not in erro and "Escreva 50*" not in erro


@pytest.mark.parametrize("antes, colado, conselho, valor", [
    ([], "SOMA(1;2;4) =", "soma([1 | 2 | 4])", "7"), ([], "SOMA(3) =", "soma(3)", "3"), ([], "PI() =", "π", "3,141592654"), (["r := 2", "x := 3"], "πrx =", "π*r*x", "18,84955592"),
    (["r := 2"], "πr =", "π*r", "6,283185307")])
def test_o_conselho_colado_de_volta_funciona(antes, colado, conselho, valor):
    from mc_motor.latex import cru
    v, erro = _latex(*antes, cru(colado))
    assert v is None and erro.endswith(conselho), erro
    assert _latex(*antes, cru(conselho + " ="))[0] == valor


@pytest.mark.parametrize("planilha, avisa, aqui", [("=-2^2", True, "-4"), ("=2^3^2", True, "512"), ("=3*(-2^2)", True, "-12"), ("=5-2^2", False, "1"), ("=2+3*4", False, "14"), ("=2^3*2^2", False, "32")])
def test_o_igual_da_planilha_avisa_quando_o_excel_da_outro_numero(planilha, avisa, aqui):
    from mc_motor.latex import cru
    for erro in (_latex(cru(planilha))[1], _um(planilha)[1]):
        assert erro.startswith("tire o = da frente") and ("no Excel, -2^2 vale 4" in erro) is avisa, erro
    assert _um(planilha[1:] + " =")[0] == aqui


def test_o_quadrado_sozinho_e_as_letras_de_uma_equacao():
    from mc_motor.latex import cru
    for x in (cru("² ="), cru("^2 ="), "^2="):
        assert "x^2" in _latex(x)[1]
    erro = _latex(cru("𝐹 = 𝑚𝑎 + 𝑏𝑐"))[1]  # fora da forma que se sabe reescrever, a mensagem diz quais são as letras
    assert erro.endswith("Digite de novo: F, m, a, b, c")
    assert "π" not in _latex("r:=2", "x:=3", cru("2rx ="))[1]


CONSELHOS = json.loads((Path(__file__).resolve().parents[2] / "web" / "testes" / "apoio" / "conselhos.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("colado, _ponto, trecho, certo, antes, valor", CONSELHOS)
def test_o_conselho_seguido_da_o_valor(colado, _ponto, trecho, certo, antes, valor):
    """A ida e a volta em cada língua estão em web/testes/conselhos.test.mjs; aqui, o motor: ele cita o trecho, ensina, e o texto com o conselho no lugar dá o valor à mão."""
    from mc_motor.latex import cru
    pedido = "" if "=" in colado else " ="
    v, erro = _latex(*antes, {"2rx": "2rx=", "log₂x": "log_{2x}="}.get(colado) or cru(colado + pedido))
    assert v is None and f" {certo}" in erro, erro
    seguido = colado.replace(trecho, certo)
    assert seguido != colado and _latex(*antes, cru(seguido + ("" if ":=" in seguido else pedido)))[0] == valor


def test_o_ponto_de_milhar_duvidoso_nao_vira_conselho():
    from mc_motor.latex import cru
    assert "a*10^n" in _latex(cru("1.234·103 ="))[1] and "1.234*" not in _latex(cru("1.234·103 ="))[1]


def test_a_variancia_de_um_valor_ensina_a_da_populacao():
    for uma, outra in (("variancia", "variancap"), ("desvio", "desviop")):
        assert _um(f"{uma}([1]) =")[1].endswith(f"use {outra}") and _um(f"{outra}([1]) =")[0] == "0"


def test_a_funcao_escrita_inteira_nao_ganha_a_dica_da_funcao_colada():
    assert "raiz(es)" not in _um("raizes(s*x^2 - 2*x + 1; x) →")[1] and "Se é a função, escreva sen(x)" in _um("senx =")[1]
