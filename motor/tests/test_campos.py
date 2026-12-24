# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Campos do aluno (mc_motor/campos.py): o campo em branco nunca deixa passar um valor velho, e a lista nunca mostra um nome com o valor de outro."""
from pathlib import Path

import pytest

from mc_motor.arquivo import ler_texto
from mc_motor.calculo import calcular_formulas
from mc_motor.cli import calcular_memorial, calcular_regioes_latex
from mc_motor.escrita import latex, linear
from mc_motor.formato import canonico, folha_para_texto, texto_para_folha
from mc_motor.latex import ler_latex
from mc_motor.campos import em_branco
from mc_motor.linear import ler_formula

LISTA = {"opcoes": "aço = 7850 [kg/m^3] | alumínio = 2700 [kg/m^3] | água = 1e3 [kg/m^3]"}


def folha(*linhas):
    return calcular_formulas([(f"r{i}", *(t if isinstance(t, tuple) else (t,))) for i, t in enumerate(linhas)])


CAMPO = {"campo": "livre"}


@pytest.mark.parametrize("texto", ['m := "falta preencher" * 1', 'm := "falta preencher" * 1 [kg]'])
def test_o_branco_e_uma_formula_comum(texto):
    """Nenhuma escrita nova no arquivo: é uma conta de texto com número, que já se lia."""
    no = ler_formula(texto)
    assert em_branco(no) and linear(no) == texto and ler_latex(latex(no)) == no


CONTAS = [t for t in (Path(__file__).resolve().parents[2] / "scripts/compat/contas.txt").read_text(encoding="utf-8").splitlines() if t and not t.startswith("#")]
GRAFICOS = ("variavel: x\nde: 0\nate: 1\npontos: 5\ncurva: V*x", "variavel: x\nde: 0\nate: V\npontos: 5\ncurva: x", "pontos: [0; 1]; [V; 1]", "variavel: x\nde: 0\nate: 1\npontos: 5\ncurva: x\nponto: V; 1")


@pytest.mark.parametrize("branco", ['"falta preencher" * 1', '"falta preencher" * 1 [kg]'])
@pytest.mark.parametrize("opcoes", [{}, CAMPO])
def test_nenhuma_conta_sai_com_o_branco(branco, opcoes):
    """Com a opção e sem ela, que é o que uma versão de antes dos campos vê. O V de cima nunca passa, nem com verdadeiro ou falso."""
    r = folha("V := 5", (f"V := {branco}", "formula", opcoes), *CONTAS, *((g, "grafico") for g in GRAFICOS))
    assert r[1].valor is None and (r[1].erro or r[1].aviso)
    assert not [(t, q.valor) for t, q in zip(CONTAS, r[2:]) if q.valor is not None or (not (q.erro or q.aviso) and t.endswith("="))]
    for q in r[-len(GRAFICOS):]:
        assert q.erro or q.aviso or q.grafico["avisos"]


def test_o_texto_so_e_branco_no_campo():
    assert not em_branco(ler_formula('t := "falta preencher"')) and not em_branco(ler_formula('t := "falta preencher" * 2'))
    assert folha('t := "falta preencher"', "t =")[1].valor == "falta preencher"  # texto comum de folha antiga não muda


def test_em_branco_nao_deixa_passar_o_valor_de_cima():
    r = folha("m := 5 [kg]", ('m := "falta preencher" * 1 [kg]', "formula", CAMPO), "2*m =", "m*x ->", "f(t) := m*t", "f(2) =", "g := m + 1 [kg]", "g =")
    assert r[1].aviso == "falta preencher" and not r[1].erro
    for k in (2, 3, 5, 6):
        assert r[k].valor is None and r[k].aviso == "m: falta preencher", (k, r[k].valor, r[k].aviso, r[k].erro)
    assert r[7].valor is None and r[7].aviso
    r = calcular_regioes_latex([{"id": "a", "x": 0, "y": 0, "latex": "m:=5"}, {"id": "b", "x": 0, "y": 20, "latex": "m:=\\text{\"falta preencher\"}\\cdot 1", "campo": "livre"},
                                {"id": "c", "x": 0, "y": 40, "latex": "m="}], None)["blocos"]
    assert [b["valor"] for b in r[1:]] == [None, None] and r[2]["aviso"] == "m: falta preencher"


def test_preenchido_calcula():
    assert folha("m := 3 [kg]", "2*m =")[1].valor == "6"


def test_lista():
    r = folha(("ρ := 7850 [kg/m^3]", "formula", {**LISTA, "escolha": "aço"}), "ρ*2 [m^3] = [kg]")
    assert r[0].aviso is None and r[1].valor == "15700"
    r = folha(("ρ := 7850 [kg/m^3]", "formula", {**LISTA, "escolha": "alumínio"}), "ρ*2 [m^3] =")
    assert "alumínio" in r[0].aviso and r[1].valor is None and "alumínio" in r[1].aviso
    for escolha in ("cobre", "", None):
        r = folha(("ρ := 7850 [kg/m^3]", "formula", {**LISTA, "escolha": escolha}), "ρ =")
        assert r[1].valor is None and "Escolha de novo" in r[0].aviso
    r = folha(('ρ := "falta preencher" * 1', "formula", {**LISTA, "campo": "lista"}), "ρ =")
    assert r[0].aviso == "falta preencher" and r[1].valor is None
    r = folha(("ρ := 1000 [kg/m^3]", "formula", {**LISTA, "escolha": "água"}), "ρ =")
    assert r[1].valor is None  # 1000 e 1e3 valem o mesmo, mas não foi a lista que escreveu


ARQUIVO = """mc-livre 1
papel: A4 retrato
criado_por: professor
so_campos: sim

::: formula {id=r1 x=20 y=20 w=40 h=10}
ρ := 7850 [kg/m^3]
campo: lista
escolha: aço
opcoes: aço = 7850 [kg/m^3] | alumínio = 2700 [kg/m^3]
:::

::: formula {id=r2 x=20 y=40 w=40 h=10}
V := "falta preencher" * 1 [m^3]
campo: livre
:::

::: formula {id=r3 x=20 y=60 w=40 h=10}
ρ * V = [kg]
:::
"""


def test_o_arquivo_vai_e_volta_e_calcula():
    assert canonico(ARQUIVO) == ARQUIVO
    f = texto_para_folha(ARQUIVO)
    assert f["cabecalho_extra"]["so_campos"] == "sim" and f["regioes"][0]["opcoes_extra"]["escolha"] == "aço"
    assert f["regioes"][1]["conteudo"].startswith("V:=\\text{\"falta preencher\"}\\cdot1")
    r = calcular_memorial(ler_texto(ARQUIVO))["blocos"]
    assert [b["aviso"] for b in r] == [None, "falta preencher", "V: falta preencher"]
    f["regioes"][1]["conteudo"] = f["regioes"][1]["conteudo"].replace("\\text{\"falta preencher\"}\\cdot1", "0{,}2")
    assert calcular_memorial(ler_texto(folha_para_texto(f)))["blocos"][2]["valor"] == "1570"


def test_o_pedido_da_janela_leva_a_lista():
    r = calcular_regioes_latex([{"id": "a", "x": 0, "y": 0, "latex": "k:=2", "opcoes": "um = 1 | dois = 2", "escolha": "um"}, {"id": "b", "x": 0, "y": 20, "latex": "k="}], None)
    assert r["blocos"][1]["valor"] is None and "um" in r["blocos"][0]["aviso"]


def test_a_coluna_recolhida_nao_muda_conta_nem_se_perde():
    """`dados: recolhidos`: os mesmos valores com ela e sem ela, a coluna inteira no arquivo, e salvar de novo não muda nada."""
    valores = " | ".join(str(k) for k in range(40))
    com = f"mc-livre 1\npapel: A4 retrato\ncriado_por: professor\n\n::: formula {{id=r1 x=20 y=20 w=40 h=10}}\nt := [{valores}] [s]\ndados: recolhidos\n:::\n\n::: formula {{id=r2 x=20 y=90 w=40 h=10}}\nsoma(t) =\n:::\n"
    calcula = lambda t: [(b["valor"], b["unidade"], b["erro"], b["aviso"]) for b in calcular_memorial(ler_texto(t))["blocos"]]  # noqa: E731
    assert calcula(com) == calcula(com.replace("dados: recolhidos\n", "")) and calcula(com)[1][0] == "780"
    assert canonico(com) == com == canonico(canonico(com))
