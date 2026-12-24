# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Arquivo de uma versão mais nova do formato: aberto só para leitura, o agente não grava por cima (decisão do
professor, junto com a auditoria B01)."""
import pytest

from mc_motor.arquivo import ler_texto
from mc_motor.formato import VERSAO_FORMATO
from mc_motor.mcp import memoriais as M
from mc_motor.mcp.guardas import Config, Recusa


def test_agente_nao_grava_em_arquivo_de_versao_mais_nova(tmp_path):
    cfg = Config(True, 3, tmp_path)
    caminho = tmp_path / "futuro.mcl"
    futuro = f"mc-livre {VERSAO_FORMATO + 1}\ntitulo: de amanhã\n"
    caminho.write_text(futuro, encoding="utf-8")
    with pytest.raises(Recusa, match="só para leitura"):
        M.gravar(cfg, caminho, ler_texto("mc-livre 1\ntitulo: do agente\n"))
    assert caminho.read_text(encoding="utf-8") == futuro
    assert not (tmp_path / ".mc-livre").exists()  # nem cópia no histórico


@pytest.mark.parametrize("primeira", [f"mc-livre {VERSAO_FORMATO}", "mc-livre 0", "outra coisa", ""])
def test_versao_desta_ou_mais_velha_grava(tmp_path, primeira):
    cfg = Config(True, 3, tmp_path)
    caminho = tmp_path / "m.mcl"
    caminho.write_text(primeira + "\n", encoding="utf-8")
    assert M.versao_mais_nova(caminho) is None
    M.gravar(cfg, caminho, ler_texto("mc-livre 1\ntitulo: do agente\n"))
    assert "do agente" in caminho.read_text(encoding="utf-8")


def test_arquivo_que_nao_existe_grava(tmp_path):
    cfg = Config(True, 3, tmp_path)
    assert M.versao_mais_nova(tmp_path / "novo.mcl") is None
    M.gravar(cfg, tmp_path / "novo.mcl", ler_texto("mc-livre 1\ntitulo: novo\n"))
