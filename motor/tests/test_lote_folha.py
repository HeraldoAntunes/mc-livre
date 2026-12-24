# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
""" parte da folha no motor: casas decimais e notação, região desligada
, quebra de página e as opções da região e da folha no .mcl, com ida e volta.
Os valores esperados das casas são contas de cabeça com (meio para longe do zero)."""
import json

import pytest
import sympy as sp

from mc_motor.arquivo import ler_texto
from mc_motor.calculo import calcular_formulas, formatar, formatar_com_unidade, ler_opcoes
from mc_motor.cli import calcular_memorial, calcular_regioes_latex, valor_latex
from mc_motor.formato import canonico, folha_para_texto, texto_para_folha

R = sp.Rational


# ---------- casas e notação ----------

@pytest.mark.parametrize("valor, casas, notacao, esperado", [
    (R(2675, 1000), 2, "fixa", "2,68"), (R(5, 2), 0, "fixa", "3"), (R(-5, 2), 0, "fixa", "-3"),
    (R(1, 8), None, "fixa", "0,13"), (R(5, 2), 3, "fixa", "2,500"), (R(-1, 1000), 2, "fixa", "0,00"),
    (R(1250), -2, "fixa", "1300"),
    (R(5, 2), 3, "automatica", "2,5"), (sp.pi, 3, "automatica", "3,142"), (R(1, 3), 4, "automatica", "0,3333"),
    (R(1, 10000), 2, "automatica", "1e-4"), (R(12345, 1000), None, "automatica", "12,345"),
    (sp.Integer(10) ** 20, 2, "automatica", "1e20"),
    (R(12345), 2, "cientifica", "1,23e4"), (R(125, 10), 1, "cientifica", "1,3e1"), (R(-4, 1000), None, "cientifica", "-4e-3"),
    (R(9996, 1000), 2, "cientifica", "1,00e1"), (R(0), 2, "cientifica", "0,00"), (R(5), 1, "cientifica", "5,0"),
    (R(4700), None, "engenharia", "4,7e3"), (R(47, 1000000), None, "engenharia", "47e-6"),
    (R(999999), 1, "engenharia", "1,0e6"), (R(123456), 2, "engenharia", "123,46e3"), (R(25, 10), 0, "engenharia", "3"),
])
def test_casas_e_notacao(valor, casas, notacao, esperado):
    assert formatar(valor, casas, notacao)[0] == esperado


@pytest.mark.parametrize("valor, unidade, casas, esperado", [
    (R(4700), "Ω", None, ("4,7", "kΩ")), (R(4700), None, None, ("4,7 k", None)), (R(47, 1000000), "F", None, ("47", "μF")),
    (R(4700), "kg", None, ("4,7e3", "kg")), (R(4700), "m/s", None, ("4,7e3", "m/s")), (R(5), "V", 2, ("5,00", "V")),
    (R(-3300, 1000000), "A", 1, ("-3,3", "mA")), (R(10) ** 15 * 47, "V", None, ("47e15", "V")),
])
def test_engenharia_poe_o_prefixo_na_unidade(valor, unidade, casas, esperado):
    texto, _n, un, _e = formatar_com_unidade(valor, unidade, casas, "engenharia")
    assert (texto, un) == esperado


def test_engenharia_sem_unidade_no_latex():
    assert valor_latex("4,7 k") == r"4{,}7\,\mathrm{k}"
    assert valor_latex("4,7", "kΩ") == r"4{,}7\,\mathrm{k\Omega}"


def test_opcoes_da_regiao_vencem_as_da_folha():
    assert ler_opcoes({"casas": "3", "notacao": "Científica", "substituir": "sim"}, {"casas": 1}) == \
        {"casas": 1, "notacao": "cientifica", "substituir": True}
    assert ler_opcoes({"casas": "muitas", "notacao": "outra", "substituir": "talvez", "desligada": "sim"}) == \
        {"desligada": True}


def test_casas_e_notacao_no_resultado_da_regiao():
    r = calcular_formulas([("a", "R := 4700 [Ω]"), ("b", "R =", "formula", {"notacao": "engenharia"}),
                           ("c", "π =", "formula", {"casas": 3}), ("d", "1/8 =", "formula", {"notacao": "fixa"}),
                           ("e", "R = [kΩ]", "formula", {"casas": 2, "notacao": "fixa"})])
    assert [(x.valor, x.unidade) for x in r[1:]] == [("4,7", "kΩ"), ("3,142", None), ("0,13", None), ("4,70", "kΩ")]
    assert r[1].numero == 4.7 and r[1].preciso.startswith("4.7")


# ---------- região desligada ----------

def test_regiao_desligada_nao_calcula_nem_define():
    r = calcular_formulas([("a", "x := 2", "formula", {"desligada": True}), ("b", "x =")])
    assert r[0].tipo == "desligada" and r[0].valor is None and r[0].erro is None
    assert r[1].aviso == "x ainda não foi definido acima"
    g = calcular_formulas([("g", "variavel: t\nde: 0\nate: 1\ncurva: t", "grafico", {"desligada": "sim"})])[0]
    assert g.tipo == "desligada" and g.grafico is None


def test_janela_manda_as_opcoes_por_regiao_e_da_folha():
    regioes = [{"id": "a", "x": 20, "y": 20, "latex": r"R:=4700\left\lbrack \Omega\right\rbrack "},
               {"id": "b", "x": 20, "y": 30, "latex": r"R=", "notacao": "engenharia"},
               {"id": "c", "x": 20, "y": 40, "latex": r"R\cdot2=", "substituir": False},
               {"id": "d", "x": 20, "y": 50, "latex": r"y:=\frac{1}{", "desligada": True}]
    r = {b["id"]: b for b in calcular_regioes_latex(regioes, None, folha={"casas": 1, "substituir": True})["blocos"]}
    assert (r["b"]["valor"], r["b"]["unidade"], r["b"]["valor_latex"]) == ("4,7", "kΩ", r"4{,}7\,\mathrm{k\Omega}")
    assert r["c"]["valor"] == "9400"
    assert r["d"]["tipo"] == "desligada" and r["d"]["erro"] is None  # desligada nem é lida


# ---------- .mcl: opções, quebra, desligada e legenda, ida e volta ----------

MCL = """mc-livre 1
titulo: Folha de teste (sintético)
casas: 3
notacao: automatica
substituir: sim

::: formula {id=b1 x=20 y=20 w=40 h=10}
V := 12 [V]
:::

::: formula {id=b2 x=20 y=30 w=40 h=10}
P := V * 2 [A]
substituir: nao
:::

::: formula {id=b3 x=20 y=40 w=40 h=10}
P =
casas: 1
notacao: engenharia
:::

::: quebra {id=q1 x=0 y=150}

:::

::: formula {id=b4 x=20 y=10 w=40 h=10 pagina=2}
V := 1 [V]
desligada: sim
chave_futura: guardada
:::

::: formula {id=b5 x=20 y=20 w=40 h=10 pagina=2}
V =
:::

::: grafico {id=g1 x=20 y=40 w=120 h=80 pagina=2}
variavel: t
de: 0
ate: 1
pontos: 3
curva: V * t
nome: Tensão
cor: azul
ponto: 0,5; 6 [V]
nome: medida
desligada: sim
:::
"""


def test_mcl_ida_e_volta_com_tudo():
    c = canonico(MCL)
    assert canonico(c) == c
    for trecho in ("substituir: sim", "casas: 3", "notacao: automatica", "P := V * 2 [A]\nsubstituir: nao",
                   "P =\ncasas: 1\nnotacao: engenharia", "::: quebra {id=q1 x=0 y=150}",
                   "V := 1 [V]\ndesligada: sim\nchave_futura: guardada", "curva: V * t\nnome: Tensão",
                   "nome: medida\ndesligada: sim"):
        assert trecho in c, trecho
    folha = texto_para_folha(MCL)
    por_id = {r["id"]: r for r in folha["regioes"]}
    assert por_id["b2"]["substituir"] is False and "casas" not in por_id["b2"]
    assert (por_id["b3"]["casas"], por_id["b3"]["notacao"]) == (1, "engenharia")
    assert por_id["q1"] == {"id": "q1", "tipo": "quebra", "pagina": 1, "x": 0.0, "y": 150.0, "conteudo": ""}
    assert por_id["b4"]["desligada"] is True and por_id["b4"]["opcoes_extra"] == {"chave_futura": "guardada"}
    assert por_id["g1"]["desligada"] is True and "desligada" not in por_id["g1"]["conteudo"]
    assert folha["cabecalho_extra"] == {"casas": "3", "notacao": "automatica", "substituir": "sim"}
    assert folha_para_texto(folha) == c


def test_mcl_calcula_com_as_opcoes():
    r = {b["id"]: b for b in calcular_memorial(ler_texto(MCL))["blocos"]}
    assert (r["b3"]["valor"], r["b3"]["unidade"]) == ("24,0", "W")  # 1 casa na mantissa
    assert r["b4"]["tipo"] == "desligada" and r["b5"]["valor"] == "12"  # a redefinição desligada não vale
    assert r["g1"]["tipo"] == "desligada"
    assert "q1" not in r  # a quebra não entra na conta


def test_janela_grava_as_opcoes_com_tipo():
    folha = {"titulo": "", "regioes": [
        {"id": "r1", "tipo": "formula", "pagina": 1, "x": 20, "y": 20, "w": 40, "h": 10, "conteudo": "x:=2",
         "substituir": True, "casas": 4, "notacao": "cientifica", "desligada": False},
        {"id": "r2", "tipo": "quebra", "pagina": 1, "x": 0, "y": 140},
        {"id": "r3", "tipo": "grafico", "pagina": 2, "x": 20, "y": 20, "w": 100, "h": 60,
         "conteudo": "ponto: 1; 2\nnome: A", "desligada": True}]}
    texto = folha_para_texto(folha)
    assert "x := 2\nsubstituir: sim\ncasas: 4\nnotacao: cientifica\n:::" in texto
    assert "::: quebra {id=r2 x=0 y=140}" in texto
    assert "ponto: 1; 2\nnome: A\ndesligada: sim" in texto
    de_volta = {r["id"]: r for r in texto_para_folha(texto)["regioes"]}
    assert (de_volta["r1"]["substituir"], de_volta["r1"]["casas"], de_volta["r1"]["notacao"]) == (True, 4, "cientifica")
    assert "desligada" not in de_volta["r1"]


def test_formula_sem_posicao_guarda_as_opcoes():
    texto = "mc-livre 1\n::: formula {id=z}\nx := 1\nsubstituir: sim\n:::\n"
    assert "x := 1\nsubstituir: sim" in canonico(texto)


