# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
""" parte do motor: o bloco `secao` no .mcl (aberta, fechada e trancada), quem
está dentro dela (`secao=<id>`), a ordem de cálculo com o conteúdo no lugar da linha da seção e o texto formatado
(título de nível 3) de ida e volta. Dados sintéticos."""
from mc_motor.arquivo import ler_texto
from mc_motor.calculo import ordem_com_secoes, ordem_de_calculo
from mc_motor.cli import calcular_memorial, calcular_regioes_latex
from mc_motor.formato import canonico, folha_para_texto, texto_para_folha

# Seção fechada: a região de baixo (b9) já subiu para y=47, por cima do lugar do conteúdo (y=50 e 60).
FECHADA = """mc-livre 1
titulo: Seções
papel: A4 retrato
criado_por: professor

::: formula {id=b1 x=15 y=20 w=40 h=10}
a := 2
:::

::: secao {id=s1 x=15 y=40 w=180 h=7 fechada=sim trancada=sim}
Dados do circuito
:::

::: formula {id=b9 x=15 y=47 w=40 h=10}
V * I =
:::

::: formula {id=b2 x=15 y=50 w=40 h=10 secao=s1}
V := 12 [V]
:::

::: formula {id=b3 x=15 y=60 w=40 h=10 secao=s1}
I := a * 1 [A]
:::
"""


def _ids(resultado):
    return [b["id"] for b in resultado["blocos"]]


def _por_id(folha):
    return {**folha, "regioes": sorted(folha["regioes"], key=lambda r: r["id"])}


def test_secao_fechada_calcula_e_o_de_baixo_usa_as_variaveis():
    r = calcular_memorial(ler_texto(FECHADA))
    assert _ids(r) == ["b1", "b2", "b3", "b9"]
    por_id = {b["id"]: b for b in r["blocos"]}
    assert por_id["b9"]["erro"] is None and por_id["b9"]["aviso"] is None
    assert por_id["b9"]["valor"] == "24" and por_id["b9"]["unidade"] == "W"


def test_sem_a_secao_a_ordem_seria_outra():
    # a prova de que a regra conta: pura, b9 (y=47) viria antes de V e I e daria aviso
    sem = FECHADA.replace(" secao=s1", "")
    por_id = {b["id"]: b for b in calcular_memorial(ler_texto(sem))["blocos"]}
    assert por_id["b9"]["aviso"] or por_id["b9"]["erro"]


def test_ida_e_volta_fechada_e_trancada():
    f = texto_para_folha(FECHADA)
    s = next(r for r in f["regioes"] if r["tipo"] == "secao")
    assert s == {"id": "s1", "tipo": "secao", "pagina": 1, "x": 15.0, "y": 40.0, "w": 180.0, "h": 7.0,
                 "conteudo": "Dados do circuito", "fechada": True, "trancada": True}
    dentro = {r["id"]: r.get("secao") for r in f["regioes"] if r["tipo"] == "formula"}
    assert dentro == {"b1": None, "b9": None, "b2": "s1", "b3": "s1"}
    texto = folha_para_texto(f)
    assert texto == canonico(texto)
    # o conteúdo vai logo depois da linha da seção, na ordem da seção, e b9 depois
    assert texto.index("id=s1") < texto.index("id=b2") < texto.index("id=b3") < texto.index("id=b9")
    assert "::: secao {id=s1 x=15 y=40 w=180 h=7 fechada=sim trancada=sim}\nDados do circuito\n:::" in texto
    assert "::: formula {id=b2 x=15 y=50 w=40 h=10 secao=s1}" in texto
    assert _por_id(texto_para_folha(texto)) == _por_id(f)


def test_aberta_sem_fechada_nem_trancada():
    aberta = FECHADA.replace(" fechada=sim trancada=sim", "").replace("y=47", "y=75")
    f = texto_para_folha(aberta)
    s = next(r for r in f["regioes"] if r["tipo"] == "secao")
    assert "fechada" not in s and "trancada" not in s
    texto = folha_para_texto(f)
    assert "fechada" not in texto and "trancada" not in texto
    assert _por_id(texto_para_folha(texto)) == _por_id(f)
    # aberta, a ordem é a mesm pura
    assert _ids(calcular_memorial(ler_texto(aberta))) == ["b1", "b2", "b3", "b9"]


def test_secao_da_janela_vira_bloco():
    folha = {"titulo": "", "papel": "A4", "orientacao": "retrato", "regioes": [
        {"id": "r1", "tipo": "secao", "pagina": 1, "x": 15, "y": 20, "w": 180, "h": 7, "conteudo": "  Cargas\n  ",
         "fechada": True},
        {"id": "r2", "tipo": "texto", "pagina": 1, "x": 15, "y": 30, "w": 60, "h": 10, "conteudo": "### Nota", "secao": "r1"},
    ]}
    texto = folha_para_texto(folha)
    assert "::: secao {id=r1 x=15 y=20 w=180 h=7 fechada=sim}\nCargas\n:::" in texto
    assert "::: texto {id=r2 x=15 y=30 w=60 h=10 secao=r1}\n### Nota\n:::" in texto


def test_regiao_de_secao_que_nao_existe_vale_como_solta():
    itens = [{"id": "a", "pagina": 1, "x": 0, "y": 30, "secao": "nao_existe"}, {"id": "b", "pagina": 1, "x": 0, "y": 10}]
    assert [i["id"] for i in ordem_com_secoes(itens)] == ["b", "a"]
    assert ordem_com_secoes(itens) == ordem_de_calculo(itens)


def test_pedido_da_janela_com_secao_fechada():
    regioes = [
        {"id": "s1", "tipo": "secao", "pagina": 1, "x": 15, "y": 20},
        {"id": "r9", "pagina": 1, "x": 15, "y": 27, "latex": "x\\cdot2="},
        {"id": "r2", "pagina": 1, "x": 15, "y": 30, "latex": "x:=21", "secao": "s1"},
    ]
    r = calcular_regioes_latex(regioes, None)
    assert _ids(r) == ["r2", "r9"]  # a linha da seção não devolve bloco
    assert r["blocos"][1]["valor"] == "42" and r["blocos"][1]["aviso"] is None


def test_texto_formatado_ida_e_volta():
    marcacao = ("# Título\n## Subtítulo\n### Nível 3 {alinhar=centro}\n**negrito** *itálico* "
                "[sublinhado]{sublinhado cor=#c00000 tamanho=14}\n- um\n- dois\n1. primeiro\n2. segundo {alinhar=direita}")
    texto = folha_para_texto({"titulo": "", "papel": "A4", "orientacao": "retrato", "regioes": [
        {"id": "r1", "tipo": "texto", "pagina": 1, "x": 15, "y": 20, "w": 60, "h": 30, "conteudo": marcacao}]})
    f = texto_para_folha(texto)
    assert f["regioes"][0]["conteudo"] == marcacao
    assert canonico(texto) == texto
