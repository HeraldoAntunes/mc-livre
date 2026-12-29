# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Regras da 1.0: a linha desce inteira (item 1), comparar
complexos com = e ≠ (item 3) e o → em decimal como opção da região (item 4). Dados sintéticos."""
from __future__ import annotations

import pytest

from mc_motor import calculo as C
from mc_motor.arquivo import juntar_opcoes, ler_texto, separar_opcoes
from mc_motor.calculo import calcular_formulas, ler_opcoes
from mc_motor.formato import canonico, folha_para_texto, texto_para_folha
from mc_motor.mcp import memoriais as MM


# ---------- item 1: a linha desce inteira (o empurrar do agente, igual ao da janela) ----------

A01 = """mc-livre 1
papel: A4 retrato

::: texto {id=t x=20 y=20 w=60 h=10}
texto
:::

::: formula {id=b x=20 y=30 w=40 h=10}
b := 2
:::

::: formula {id=c x=100 y=30 w=40 h=10}
c := b + 1
:::

::: formula {id=d x=150 y=60 w=40 h=10}
d := 1
:::

::: formula {id=e x=100 y=20 w=40 h=10}
e := 1
:::
"""


def _caixas(m):
    return {b.atributos["id"]: (int(b.atributos.get("pagina", "1")), float(b.atributos["x"]), float(b.atributos["y"]))
            for b in MM.posicionados(m)}


def _bloco(m, ident):
    return next(b for b in MM.posicionados(m) if b.atributos["id"] == ident)


def test_item1_a_linha_desce_inteira_e_a_ordem_nao_muda():
    m = ler_texto(A01)
    t = _bloco(m, "t")
    t.atributos["h"] = "20"  # o texto ganha duas linhas: 20..40
    MM.empurrar(m, [t])
    c = _caixas(m)
    assert c["b"] == (1, 20, 40)
    assert c["c"] == (1, 100, 40), "c, na linha do b, desce o mesmo tanto"
    assert c["d"] == (1, 150, 60), "quem está longe, numa coluna que nada empurrou, fica"
    assert c["e"] == (1, 100, 20), "a linha da que cresceu não desce"
    texto = A01.replace("y=30", "y=40").replace("{id=t x=20 y=20 w=60 h=10}", "{id=t x=20 y=20 w=60 h=20}")
    blocos = {x["id"]: x for x in __import__("mc_motor.cli", fromlist=["x"]).calcular_memorial(ler_texto(texto))["blocos"]}
    assert blocos["c"]["erro"] is None and blocos["c"]["aviso"] is None


def test_item1_na_virada_de_pagina_a_linha_passa_inteira():
    texto = (A01.replace("y=20 w=60", "y=250 w=60").replace("{id=b x=20 y=30", "{id=b x=20 y=260")
             .replace("{id=c x=100 y=30", "{id=c x=100 y=260"))
    m = ler_texto(texto)
    t = _bloco(m, "t")
    t.atributos["h"] = "25"
    MM.empurrar(m, [t])
    c = _caixas(m)
    assert c["b"] == (2, 20, 15)
    assert c["c"] == (2, 100, 15)


def test_item1_fora_da_tolerancia_nao_e_a_mesma_linha():
    m = ler_texto(A01.replace("{id=c x=100 y=30", "{id=c x=100 y=33"))
    t = _bloco(m, "t")
    t.atributos["h"] = "20"
    MM.empurrar(m, [t])
    assert _caixas(m)["c"] == (1, 100, 45), "não é a mesma linha, mas usa o b: desce para depois dele, como na tela (manterOrdem)"


# ---------- item 3: complexos com = e ≠ ----------

@pytest.mark.parametrize("texto, valor", [
    ("z == 3 + 4i =", "1"),
    ("z ≡ 3 + 4 * i =", "1"),
    ("z <> 3 + 4i =", "0"),
    ("z ≠ 3 =", "1"),
    ("z == conj(conj(z)) =", "1"),
    ("(1 / 3 + i) * 3 == 1 + 3i =", "1"),
    ("se(z == 3 + 4i; 10; 20) =", "10"),
    ("se(z ≠ 3 + 4i; 10; 20) =", "20"),
])
def test_item3_igualdade_e_diferenca_valem_para_complexos(texto, valor):
    r = calcular_formulas([("a", "z := 3 + 4i"), ("b", texto)])[1]
    assert r.erro is None and r.valor == valor, (texto, r.erro, r.valor)


@pytest.mark.parametrize("texto", ["z < 1 =", "z > 1 =", "z ≤ 1 =", "z ≥ 1 =", "se(z > 0; 1; 2) ="])
def test_item3_ordem_com_complexo_da_erro_claro(texto):
    r = calcular_formulas([("a", "z := 3 + 4i"), ("b", texto)])[1]
    assert r.erro == C.SEM_COMPLEXO_COMPARAR, (texto, r.erro)
    assert "só = e ≠" in r.erro


# ---------- item 4: o → em decimal, opção da região ----------

def _seta(texto, opcoes=None, antes=()):
    itens = [(f"p{i}", t) for i, t in enumerate(antes)] + [("x", texto, "formula", opcoes or {})]
    return calcular_formulas(itens)[-1]


def test_item4_de_fabrica_o_seta_da_fracao_exata():
    r = _seta("2,5 * x ->")
    assert r.valor == "(5 * x) / 2" and r.tipo_valor == "simbolico"


def test_item4_decimal_mostra_o_seta_em_decimal():
    r = _seta("2,5 * x ->", {"simbolico": "decimal"})
    assert r.valor == "2,5 * x" and r.valor_latex == "2{,}5\\cdot x"
    r = _seta("x^2 / 3 + sin(x / 3) + sqrt(x) + π ->", {"simbolico": "decimal"})
    assert "0,3333333333 * x^2" in r.valor and "sin(0,3333333333 * x)" in r.valor
    assert "sqrt(x)" in r.valor, "o expoente racional fica exato: a raiz continua raiz"
    assert "3,141592654" in r.valor


def test_item4_decimal_segue_as_casas_da_regiao():
    r = _seta("x / 3 + π ->", {"simbolico": "decimal", "casas": 3})
    assert r.valor == "0,333 * x + 3,142"


def test_item4_decimal_numa_definicao_o_nome_guarda_a_forma_exata():
    r = calcular_formulas([("a", "f(x) := x / 3 ->", "formula", {"simbolico": "decimal"}), ("b", "f(3) =")])
    assert r[0].valor == "0,3333333333 * x"
    assert r[1].valor == "1"


def test_item4_opcao_lida_e_invalida_descartada():
    assert ler_opcoes({"simbolico": "Decimal"}) == {"simbolico": "decimal"}
    assert ler_opcoes({"simbolico": "exato"}) == {"simbolico": "exato"}
    assert ler_opcoes({"simbolico": "talvez"}) == {}


def test_item4_mcl_ida_e_volta_na_ordem_da_gravacao():
    conteudo = juntar_opcoes("y := 2,5 * x ->", {"desligada": "sim", "simbolico": "decimal", "casas": "2"})
    assert conteudo == "y := 2,5 * x ->\ncasas: 2\nsimbolico: decimal\ndesligada: sim"
    assert separar_opcoes("formula", conteudo)[1] == {"casas": "2", "simbolico": "decimal", "desligada": "sim"}
    texto = "mc-livre 1\npapel: A4 retrato\n\n::: formula {id=a x=20 y=20}\n2,5 * x ->\nsimbolico: decimal\n:::\n"
    folha = texto_para_folha(texto)
    regiao = next(r for r in folha["regioes"] if r["id"] == "a")
    assert regiao["simbolico"] == "decimal" and "opcoes_extra" not in regiao
    assert canonico(folha_para_texto(folha)) == canonico(texto)


def test_item4_pedido_da_janela_leva_a_opcao():
    from mc_motor.cli import calcular_regioes_latex
    saida = calcular_regioes_latex([{"id": "a", "x": 20, "y": 20, "latex": "2{,}5\\cdot x\\to", "simbolico": "decimal"}],
                                   None)
    bloco = next(b for b in saida["blocos"] if b["id"] == "a")
    assert bloco["valor"] == "2,5 * x", bloco


# ---------- item 2: ret e polar ficam como forma de mostrar ----------

def test_item2_ret_e_polar_so_mudam_a_forma():
    r = calcular_formulas([("a", "z := 3 + 4i"), ("b", "polar(z) ="), ("c", "ret(z) ="), ("d", "polar(z) + 1 ="),
                           ("e", "polar(z) == z =")])
    assert r[1].valor.startswith("5∠53,13") and r[2].valor == "3 + 4i"
    assert r[3].valor == "4 + 4i", "no meio da conta, polar(z) vale z"
    assert r[4].valor == "1"
    from mc_motor.catalogo import FUNCOES
    assert "forma de mostrar" in FUNCOES["ret"][0] and "forma de mostrar" in FUNCOES["polar"][0]


# ---------- nota 5: 1/2x no gráfico é (1/2)·x ----------

def test_nota5_meio_x_no_grafico_e_meio_vezes_x():
    from mc_motor import linear as L
    assert L.ler_expressao_grafico("1/2x") == L.ler_expressao("1 / 2 * x")


# ---------- nota 6: o * sem par (a tela é que lê a marcação; o motor guarda o texto como veio) ----------

def test_nota6_texto_com_asterisco_sozinho_vai_e_volta_sem_perda():
    texto = "mc-livre 1\npapel: A4 retrato\n\n::: texto {id=t x=20 y=20 w=60 h=10}\nsem o *\n:::\n"
    folha = texto_para_folha(texto)
    assert next(r for r in folha["regioes"] if r["id"] == "t")["conteudo"] == "sem o *"
    assert "sem o *" in folha_para_texto(folha)
