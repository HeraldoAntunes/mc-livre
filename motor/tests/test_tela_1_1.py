# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O expoente decimal da unidade, `[m^0,5]`, chega da tela como `m^{0{,}5}` e é o mesmo que `[m^(1/2)]`. A tenacidade à fratura, em MPa·m^0,5, se escreve assim."""
import pytest

from mc_motor.cli import calcular_regioes_latex
from mc_motor.escrita import latex as escrever_latex, linear as escrever_linear
from mc_motor.latex import ler_latex
from mc_motor.linear import ler_formula


def _contas(*formulas):
    r = calcular_regioes_latex([{"id": f"r{k}", "x": 20, "y": 20 + 10 * k, "latex": t} for k, t in enumerate(formulas)], None)
    return [(b["erro"], b["valor_latex"]) for b in r["blocos"]]


@pytest.mark.parametrize("unidade", [r"m^{0{,}5}", r"\mathrm{m^{0{,}5}}", r"\mathrm{m}^{0{,}5}", r"m^{0\mathord{,}5}", r"\mathrm{m}^{\frac{1}{2}}"])
def test_expoente_decimal_da_unidade(unidade):
    (erro, valor), (_, meio) = _contas(rf"3\left\lbrack {unidade}\right\rbrack=", r"3\cdot\sqrt{1\left\lbrack m\right\rbrack}=")
    assert erro is None and valor == meio


def test_na_unidade_pedida_e_nas_outras_casas():
    assert _contas(r"K:=50\left\lbrack MPa\cdot m^{0{,}5}\right\rbrack", r"K=\left\lbrack MPa\cdot m^{0{,}5}\right\rbrack")[1][0] is None
    assert _contas(r"2\left\lbrack m^{1{,}5}\right\rbrack\cdot2\left\lbrack m^{0{,}5}\right\rbrack=\left\lbrack m^2\right\rbrack")[0] == (None, _contas(r"4\left\lbrack m^2\right\rbrack=")[0][1])
    assert _contas(r"1\left\lbrack s^{-0{,}5}\right\rbrack\cdot1\left\lbrack s^{0{,}5}\right\rbrack=")[0][1] == "1"


def test_o_que_o_programa_grava_ele_le():
    escrito = escrever_latex(ler_formula("K := 50 [MPa*m^0,5]"))
    assert escrever_linear(ler_latex(escrito)) == escrever_linear(ler_formula("K := 50 [MPa*m^0,5]"))


@pytest.mark.parametrize("digitada, desenho", [(r"integral\left(x^2;x;0;1\right)=", r"\int_{0}^{1}x^{2}\,\mathrm{d}x="), (r"abs\left(-2\right)=", r"\left|-2\right|=")])
def test_a_funcao_por_extenso_devolve_o_desenho_que_teria_ao_reabrir(digitada, desenho):
    bloco, = calcular_regioes_latex([{"id": "r0", "x": 20, "y": 20, "latex": digitada}], None)["blocos"]
    assert bloco["lido"] == {"de": digitada, "latex": desenho}
    de_novo, = calcular_regioes_latex([{"id": "r0", "x": 20, "y": 20, "latex": desenho}], None)["blocos"]
    assert "lido" not in de_novo and de_novo["valor"] == bloco["valor"]


def test_nome_parecido_nao_se_reescreve():
    blocos = calcular_regioes_latex([{"id": "r0", "x": 20, "y": 20, "latex": r"sum_1:=3"}, {"id": "r1", "x": 20, "y": 30, "latex": r"soma\left(1;2\right)="}], None)["blocos"]
    assert all("lido" not in b for b in blocos)
