# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""os nomes de função e as palavras do gráfico em cada idioma levam ao lugar certo do motor.

As tabelas moram em `idiomas/funcoes.json` e `idiomas/grafico.json`. A chave é sempre o que vai para o arquivo. Um nome
de outro idioma não pode levar a duas funções nem esconder unidade, constante, apelido ou palavra lógica do motor.
"""
import json
from pathlib import Path

import pytest

from mc_motor import calculo as C
from mc_motor import catalogo as K
from mc_motor import estatistica as E
from mc_motor import grafico as G
from mc_motor import linear as L
from mc_motor import textos as T
from mc_motor import unidades as U

PASTA = Path(__file__).resolve().parents[2] / "idiomas"
FUNCOES = json.loads((PASTA / "funcoes.json").read_text(encoding="utf-8"))
GRAFICO = json.loads((PASTA / "grafico.json").read_text(encoding="utf-8"))
IDIOMAS = ("en", "es", "zh", "ru")
NOVOS = sorted({v["en"] for v in FUNCOES["funcoes"].values() if not v["en_ja_lido_pelo_motor"]})


def test_a_tabela_tem_todas_as_funcoes_do_motor():
    do_motor = set(C.FUNCOES_PRONTAS) | set(E.FUNCOES) | set(T.FUNCOES) | (C.FUNCOES_ESPECIAIS - {"if"}) | set(K.FUNCOES)
    assert set(FUNCOES["funcoes"]) == do_motor


@pytest.mark.parametrize("idioma", IDIOMAS)
def test_cada_nome_leva_a_uma_funcao_so(idioma):
    nomes = [v[idioma] for v in FUNCOES["funcoes"].values()]
    assert len(nomes) == len(set(nomes))
    for oficial, v in FUNCOES["funcoes"].items():
        # o nome que o motor já lê tem de ser lido como a mesma função; o novo ainda não pode ser de outra
        lido = "se" if v[idioma] == "if" else C.nome_oficial(v[idioma])
        assert lido == (oficial if v["en_ja_lido_pelo_motor"] else v[idioma])


@pytest.mark.parametrize("oficial", sorted(FUNCOES["funcoes"]))
def test_os_apelidos_da_tabela_sao_os_do_motor(oficial):
    for apelido in FUNCOES["funcoes"][oficial]["apelidos"]:
        assert ("se" if apelido == "if" else C.nome_oficial(apelido)) == oficial


@pytest.mark.parametrize("nome", NOVOS)
def test_nome_novo_nao_esconde_nada(nome):
    assert nome not in K.FUNCOES
    assert nome not in C.APELIDOS and nome not in E.APELIDOS and nome not in T.APELIDOS
    assert nome not in C.CONSTANTES and nome not in U.CONSTANTES_FISICAS
    assert nome not in L.PALAVRAS_LOGICAS and nome not in L.PALAVRAS_NAO
    assert nome not in U.UNIDADES and nome not in U.TEMPERATURAS
    with pytest.raises(Exception):  # nem com prefixo, como em km
        U.resolver(nome)


def test_sum_continua_o_somatorio():
    assert FUNCOES["funcoes"]["soma"]["en"] == "total"
    assert FUNCOES["funcoes"]["sum"]["en"] == "sum"


def test_palavras_logicas():
    assert set(FUNCOES["logicos"]) == {*L.LOGICOS, "não"}
    for oficial, v in FUNCOES["logicos"].items():
        for idioma in IDIOMAS:
            assert L.PALAVRAS_LOGICAS.get(v[idioma], "não" if v[idioma] in L.PALAVRAS_NAO else None) == oficial


def test_palavras_do_grafico_sao_as_do_motor():
    assert set(GRAFICO["chaves"]) == set(G.CHAVES)
    assert set(GRAFICO["valores"]["cor"]) == set(G.CORES_NOMEADAS)
    assert set(GRAFICO["valores"]["traco"]) == set(G.TRACOS)
    assert set(GRAFICO["valores"]["marcador"]) == set(G.MARCADORES)


@pytest.mark.parametrize("idioma", IDIOMAS)
def test_palavras_do_grafico_voltam_sem_duvida(idioma):
    for tabela in (GRAFICO["chaves"], *GRAFICO["valores"].values()):
        palavras = [v[idioma] for v in tabela.values()]
        assert all(p and ":" not in p and " " not in p for p in palavras)
        assert len(palavras) == len(set(palavras))
