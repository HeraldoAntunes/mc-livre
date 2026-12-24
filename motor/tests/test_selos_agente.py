# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""O resumo do agente deve manter o selo de cada resultado exibido."""
from types import SimpleNamespace

from mc_motor.mcp import servidor as S


def test_resumo_do_agente_nao_descarta_o_selo(monkeypatch):
    alerta = "⚠ não conferido: divida o intervalo ou confira à mão"
    dados = {"blocos": [{"id": "a", "valor": "2", "selo": alerta}, {"id": "b", "valor": "6", "selo": "conferido"}],
             "erros": 0, "avisos": 0}
    monkeypatch.setattr(S, "calcular_memorial", lambda *args: dados)
    assert S._resultados(None) == dados


def test_mudou_separa_os_selos_antes_e_depois(monkeypatch):
    antes = [{"id": "a", "valor": "2", "selo": "⚠ não conferido: divida o intervalo ou confira à mão"}]
    depois = [{"id": "a", "valor": "6", "selo": "conferido"}]
    monkeypatch.setattr(S, "_cfg_nivel", lambda *args: None)
    monkeypatch.setattr(S, "_alvo", lambda *args: SimpleNamespace(m=None))
    monkeypatch.setattr(S, "_resultados", lambda m: {"blocos": antes})
    monkeypatch.setattr(S.M, "posicionados", lambda m: [])
    monkeypatch.setattr(S.M, "inserir", lambda *args: ["a"])
    monkeypatch.setattr(S, "_gravar", lambda *args: {"resultados": {"blocos": depois}})
    dado = S.definir_variavel({"nome": "a", "valor": "6"})["mudou"][0]
    assert dado["antes"] == ("2", None) and dado["depois"] == ("6", None)
    assert dado["selo_antes"] == antes[0]["selo"] and dado["selo_depois"] == "conferido"
