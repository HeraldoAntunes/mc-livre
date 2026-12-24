# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Auditoria externa 1.0.0, achados 09 e 10: o histórico do agente é de um memorial só, a lixeira devolve cada
memorial ao seu caminho, e o desfazer do agente nunca apaga uma edição do professor feita depois dele."""
import pytest

from mc_motor.arquivo import ler_texto
from mc_motor.mcp import memoriais as M
from mc_motor.mcp import servidor as S
from mc_motor.mcp.guardas import Config


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    pasta = tmp_path / "memoriais"
    pasta.mkdir()
    c = Config(True, 3, pasta)
    monkeypatch.setattr(S, "_cfg_nivel", lambda nivel, o_que: c)
    monkeypatch.setattr(S, "_do_aberto", lambda cfg, caminho, rel: (None, None))
    return c


def _memorial(titulo: str) -> str:
    return f"mc-livre 1\ntitulo: {titulo}\n"


def test_09_tres_memoriais_desfeitos_em_ordem_inversa_voltam_cada_um_ao_seu(cfg):
    (cfg.pasta / "A").mkdir()
    nomes = ["A B.mcl", "A_B.mcl", "A/B.mcl"]
    for n in nomes:
        (cfg.pasta / n).write_text(_memorial(f"antes {n}"), encoding="utf-8")
    for n in nomes:
        M.gravar(cfg, cfg.pasta / n, ler_texto(_memorial(f"agente {n}")))
    for n in reversed(nomes):
        S.desfazer_ultima_mudanca({"caminho": n})
        assert (cfg.pasta / n).read_text(encoding="utf-8") == _memorial(f"antes {n}"), n
    for n in nomes:  # nada sobrou para desfazer em nenhum
        with pytest.raises(S.Recusa, match="não há mudança"):
            S.desfazer_ultima_mudanca({"caminho": n})


def test_09_pasta_do_historico_guarda_a_origem(cfg):
    caminho = cfg.pasta / "m.mcl"
    caminho.write_text(_memorial("antes"), encoding="utf-8")
    M.gravar(cfg, caminho, ler_texto(_memorial("agente")))
    pasta = M._pasta_historico(cfg, caminho)
    assert (pasta / M.ORIGEM).read_text(encoding="utf-8") == "m.mcl"
    assert M._pasta_historico(cfg, cfg.pasta / "M.mcl") == pasta  # o Windows não diferencia maiúsculas


def test_09_historico_antigo_sem_duvida_migra_e_o_ambiguo_fica(cfg):
    antiga = cfg.pasta / ".mc-livre" / "historico"
    (antiga / "so.mcl").mkdir(parents=True)
    (antiga / "so.mcl" / "20261201-100000-000000.mcl").write_text(_memorial("velha"), encoding="utf-8")
    (cfg.pasta / "so.mcl").write_text(_memorial("agora"), encoding="utf-8")
    assert M.ultima_do_historico(cfg, cfg.pasta / "so.mcl").read_text(encoding="utf-8") == _memorial("velha")
    # A B.mcl e A_B.mcl davam o mesmo nome antigo: a pasta antiga não vai para nenhum dos dois
    (antiga / "A_B.mcl").mkdir()
    (antiga / "A_B.mcl" / "20261201-100000-000000.mcl").write_text(_memorial("de quem?"), encoding="utf-8")
    for n in ["A B.mcl", "A_B.mcl"]:
        (cfg.pasta / n).write_text(_memorial(n), encoding="utf-8")
    for n in ["A B.mcl", "A_B.mcl"]:
        assert M.ultima_do_historico(cfg, cfg.pasta / n) is None
    assert (antiga / "A_B.mcl").is_dir()


def test_09_lixeira_volta_cada_um_para_o_seu_caminho(cfg):
    (cfg.pasta / "a").mkdir()
    (cfg.pasta / "a" / "b.mcl").write_text(_memorial("subpasta"), encoding="utf-8")
    (cfg.pasta / "a__b.mcl").write_text(_memorial("raiz"), encoding="utf-8")
    S.mover_para_lixeira({"caminho": "a__b.mcl"})
    S.mover_para_lixeira({"caminho": "a/b.mcl"})
    S.restaurar({"caminho": "a/b.mcl"})
    assert (cfg.pasta / "a" / "b.mcl").read_text(encoding="utf-8") == _memorial("subpasta")
    S.restaurar({"caminho": "a__b.mcl"})
    assert (cfg.pasta / "a__b.mcl").read_text(encoding="utf-8") == _memorial("raiz")
    assert not any((cfg.pasta / "lixeira").iterdir())  # nem a marca de origem sobra


def test_09_lixeira_antiga_sem_origem_so_volta_quando_o_nome_nao_deixa_duvida(cfg):
    lixeira = cfg.pasta / "lixeira"
    lixeira.mkdir()
    (lixeira / "20261201-100000__simples.mcl").write_text(_memorial("simples"), encoding="utf-8")
    (lixeira / "20261201-100000__a__b.mcl").write_text(_memorial("ambiguo"), encoding="utf-8")
    S.restaurar({"caminho": "simples.mcl"})
    assert (cfg.pasta / "simples.mcl").read_text(encoding="utf-8") == _memorial("simples")
    for n in ["a/b.mcl", "a__b.mcl"]:
        with pytest.raises(S.Recusa, match="não está na lixeira"):
            S.restaurar({"caminho": n})


def test_10_sem_edicao_no_meio_o_desfazer_volta(cfg):
    caminho = cfg.pasta / "m.mcl"
    caminho.write_text(_memorial("antes"), encoding="utf-8")
    M.gravar(cfg, caminho, ler_texto(_memorial("do agente")))
    r = S.desfazer_ultima_mudanca({"caminho": "m.mcl"})
    assert r["desfeito"] == "m.mcl"
    assert caminho.read_text(encoding="utf-8") == _memorial("antes")
    assert not list(M._pasta_historico(cfg, caminho).glob("*" + M.DEPOIS))


def test_10_edicao_do_professor_depois_do_agente_recusa_e_explica(cfg):
    caminho = cfg.pasta / "m.mcl"
    caminho.write_text(_memorial("antes"), encoding="utf-8")
    M.gravar(cfg, caminho, ler_texto(_memorial("do agente")))
    caminho.write_text(_memorial("do professor"), encoding="utf-8")
    with pytest.raises(S.Recusa, match="mudou depois da última mudança do agente"):
        S.desfazer_ultima_mudanca({"caminho": "m.mcl"})
    assert caminho.read_text(encoding="utf-8") == _memorial("do professor")
    # a versão de antes do agente continua no histórico, para o professor escolher pelo menu IA
    assert M.ultima_do_historico(cfg, caminho).read_text(encoding="utf-8") == _memorial("antes")


def test_10_copia_sem_marca_do_agente_nao_e_desfeita_por_ele(cfg):
    """A cópia que o professor deixou ao desfazer pela janela (menu IA) não tem a marca: o agente não a usa."""
    caminho = cfg.pasta / "m.mcl"
    caminho.write_text(_memorial("agora"), encoding="utf-8")
    M.guardar_no_historico(cfg, caminho)
    with pytest.raises(S.Recusa, match="mudou depois"):
        S.desfazer_ultima_mudanca({"caminho": "m.mcl"})
    assert caminho.read_text(encoding="utf-8") == _memorial("agora")
