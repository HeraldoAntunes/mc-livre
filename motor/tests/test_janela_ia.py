# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""menu IA da janela (mc_motor/mcp/janela_ia.py): config.json, mudanças do agente e Desfazer. Sem janela."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from mc_motor.mcp import janela_ia as J
from mc_motor.mcp import memoriais as M
from mc_motor.mcp.guardas import ler_config

MOTOR = Path(__file__).resolve().parents[1]
UM = "mc-livre 1\ntitulo: Um (sintético)\n\n::: formula {id=b1 x=20 y=20}\nx := 1\n:::\n"
DOIS = "mc-livre 1\ntitulo: Dois (sintético)\n\n::: formula {id=b1 x=20 y=20}\nx := 2\n:::\n"


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    dados, pasta = tmp_path / "dados", tmp_path / "memoriais"
    pasta.mkdir()
    monkeypatch.setenv("MCLIVRE_DADOS", str(dados))
    return dados, pasta


def test_desligado_de_fabrica(ambiente):
    r = J.atender("config", {})
    assert (r["permitido"], r["nivel"], r["pasta"]) == (False, 1, "")
    assert [n["nome"] for n in r["niveis"]] == ["Só ler", "Criar novos", "Editar fechados",
                                                "Editar, apagar e trabalhar no aberto"]
    assert [n["pronto"] for n in r["niveis"]] == [True, True, True, True]


def test_grava_config_que_o_servidor_mcp_le(ambiente):
    dados, pasta = ambiente
    (dados).mkdir()
    (dados / "config.json").write_text(json.dumps({"outra": 1, "agentes": {"extra": "x"}}), encoding="utf-8")
    r = J.atender("gravar_config", {"permitido": True, "nivel": 3, "pasta": str(pasta)})
    assert r["permitido"] and r["nivel"] == 3 and r["pasta_existe"]
    cfg = ler_config()
    assert (cfg.permitido, cfg.nivel, cfg.pasta) == (True, 3, pasta.resolve())
    gravado = json.loads((dados / "config.json").read_text(encoding="utf-8"))
    assert gravado["outra"] == 1 and gravado["agentes"]["extra"] == "x", "chave desconhecida fica"
    assert not [p for p in dados.iterdir() if p.suffix == ".tmp"]


@pytest.mark.parametrize("pedido, motivo", [
    ({"permitido": "sim", "nivel": 2, "pasta": ""}, "ligado ou desligado"),
    ({"permitido": True, "nivel": 5, "pasta": "X"}, "1 a 4"),
    ({"permitido": True, "nivel": True, "pasta": "X"}, "1 a 4"),
    ({"permitido": True, "nivel": 2, "pasta": ""}, "escolha a pasta"),
    ({"permitido": True, "nivel": 2, "pasta": "relativa"}, "tem de existir"),
    ({"permitido": True, "nivel": 2, "pasta": "\\\\servidor\\memoriais"}, "rede"),
    ({"permitido": True, "nivel": 2, "pasta": "C:\\nao\\existe\\mesmo"}, "tem de existir"),
])
def test_config_recusada(ambiente, pedido, motivo):
    r = J.atender("gravar_config", pedido)
    assert motivo in r["recusado"]
    assert ler_config().permitido is False


def test_desligar_sem_pasta_pode(ambiente):
    r = J.atender("gravar_config", {"permitido": False, "nivel": 1, "pasta": ""})
    assert r["permitido"] is False


def test_mudancas_e_desfazer(ambiente):
    dados, pasta = ambiente
    J.atender("gravar_config", {"permitido": True, "nivel": 2, "pasta": str(pasta)})
    cfg = ler_config()
    alvo = pasta / "calc.mcl"
    alvo.write_text(UM, encoding="utf-8")
    # o agente muda o memorial: a cópia anterior vai para o histórico e o registro ganha uma linha
    M.guardar_no_historico(cfg, alvo)
    alvo.write_text(DOIS, encoding="utf-8")
    M.registrar(cfg, "editar_blocos", alvo, ["b1"])

    r = J.atender("mudancas", {})
    assert r["registro"][0]["ferramenta"] == "editar_blocos" and r["registro"][0]["ids"] == ["b1"]
    [mem] = r["memoriais"]
    assert mem["arquivo"] == "calc.mcl" and mem["existe"] and len(mem["copias"]) == 1
    copia = mem["copias"][0]["copia"]
    assert "/" in mem["copias"][0]["hora"]
    assert J.atender("mudancas", {"arquivo": "calc.mcl"})["memoriais"][0]["arquivo"] == "calc.mcl"

    r = J.atender("desfazer", {"arquivo": "calc.mcl", "copia": copia})
    assert r["desfeito"] == "calc.mcl"
    assert alvo.read_text(encoding="utf-8") == UM
    # a versão do agente não se perdeu: foi para o histórico, e o Desfazer ficou no registro
    r = J.atender("mudancas", {"arquivo": "calc.mcl"})
    assert len(r["memoriais"][0]["copias"]) == 2
    assert r["registro"][0]["ferramenta"].startswith("desfazer")
    textos = {(M._pasta_historico(cfg, alvo) / c["copia"]).read_text(encoding="utf-8") for c in r["memoriais"][0]["copias"]}
    assert DOIS in textos


@pytest.mark.parametrize("pedido, motivo", [
    ({"arquivo": "../fora.mcl", "copia": "20261213-000000-000000.mcl"}, "sair da pasta"),
    ({"arquivo": "calc.mcl", "copia": "../../config.json"}, "inválida"),
    ({"arquivo": "calc.mcl", "copia": "20261213-000000-000000.mcl"}, "não está mais"),
])
def test_desfazer_recusado(ambiente, pedido, motivo):
    _, pasta = ambiente
    J.atender("gravar_config", {"permitido": False, "nivel": 1, "pasta": str(pasta)})
    (pasta / "calc.mcl").write_text(UM, encoding="utf-8")
    assert motivo in J.atender("desfazer", pedido)["recusado"]
    assert (pasta / "calc.mcl").read_text(encoding="utf-8") == UM


def test_sem_pasta_e_acao_desconhecida(ambiente):
    assert "pasta dos memoriais" in J.atender("mudancas", {})["recusado"]
    assert "desconhecida" in J.atender("apagar_tudo", {})["recusado"]


def test_agente_nao_alcanca_o_menu_ia():
    from mc_motor.mcp.servidor import FERRAMENTAS
    assert not set(FERRAMENTAS) & {"config", "gravar_config", "desfazer", "mudancas"}


def test_pelo_modo_servir(ambiente, tmp_path):
    dados, pasta = ambiente
    env = {**os.environ, "MCLIVRE_DADOS": str(dados)}
    p = subprocess.run([sys.executable, "-m", "mc_motor", "servir"], cwd=MOTOR, env=env, capture_output=True, timeout=120,
                       input=(json.dumps({"id": 7, "ia": "gravar_config", "dados": {"permitido": True, "nivel": 2,
                                                                                    "pasta": str(pasta)}}) + "\n"
                              + json.dumps({"id": 8, "ia": "config"}) + "\n").encode("utf-8"))
    linhas = [json.loads(l) for l in p.stdout.decode("utf-8").splitlines()]
    assert linhas[0]["id"] == 7 and linhas[0]["nivel"] == 2
    assert linhas[1]["id"] == 8 and linhas[1]["permitido"] is True
