# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""o menu IA da janela.

Quem chama é só a janela, pelo modo `servir` (pedido {"ia": "<ação>", "dados": {...}}); o servidor MCP não expõe
nada daqui, então o agente nunca muda o próprio nível. Ações:

- `config`: interruptor, nível e pasta, com o nome de cada nível;
- `gravar_config`: grava o `config.json` na pasta de dados (gravação atômica; chaves desconhecidas ficam);
- `mudancas`: o que o agente mudou (registro `.mc-livre/agente.log`, do mais recente ao mais antigo) e as cópias
  do histórico de cada memorial;
- `desfazer`: o professor volta um memorial para uma cópia do histórico; a versão de agora vai antes para o
  histórico, então o próprio Desfazer pode ser desfeito;
- `registro`: as últimas linhas do registro do agente, para "Ver registro do agente".
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from ..mensagens import diz
from ..arquivo import ArquivoInvalido, ler_texto
from ..formato import gravar_atomico
from . import memoriais as M
from .guardas import NIVEIS, Recusa, caminho_seguro, ler_config, pasta_de_dados, relativo

COPIA = re.compile(r"^\d{8}-\d{6}-\d{6}\.mcl$")
MAX_LINHAS = 500


def config(_d: dict) -> dict:
    cfg = ler_config()
    return {"permitido": cfg.permitido, "nivel": cfg.nivel, "pasta": str(cfg.pasta) if cfg.pasta else "",
            "pasta_existe": bool(cfg.pasta and cfg.pasta.is_dir()),
            "niveis": [{"nivel": n, "nome": nome, "pronto": True} for n, nome in NIVEIS.items()]}


def gravar_config(d: dict) -> dict:
    permitido = d.get("permitido")
    nivel = d.get("nivel")
    pasta = d.get("pasta", "")
    if not isinstance(permitido, bool):
        raise Recusa(diz("agente.interruptor_ligado_desligado", "o interruptor tem de ser ligado ou desligado"))
    if not isinstance(nivel, int) or isinstance(nivel, bool) or nivel not in NIVEIS:
        raise Recusa(diz("agente.nivel_vai_1_4", "o nível vai de 1 a 4"))
    if not isinstance(pasta, str) or len(pasta) > 260 or "\x00" in pasta:
        raise Recusa(diz("agente.pasta_invalida", "pasta inválida"))
    pasta = pasta.strip()
    if pasta:
        if pasta.startswith(("\\\\", "//")):
            raise Recusa(diz("agente.pasta_rede_aceita_escolha_pasta", "pasta de rede não é aceita: escolha uma pasta deste computador"))
        p = Path(pasta)
        if not p.is_absolute() or not p.is_dir():
            raise Recusa(diz("agente.pasta_memoriais_existir_neste_computador", "a pasta dos memoriais tem de existir neste computador"))
        pasta = str(p.resolve())
    elif permitido:
        raise Recusa(diz("agente.escolha_pasta_memoriais_antes_ligar", "escolha a pasta dos memoriais antes de ligar os agentes"))
    arquivo = pasta_de_dados() / "config.json"
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
        if not isinstance(dados, dict):
            dados = {}
    except (OSError, ValueError):
        dados = {}
    agentes = dados.get("agentes") if isinstance(dados.get("agentes"), dict) else {}
    agentes.update({"permitido": permitido, "nivel": nivel, "pasta": pasta})
    dados["agentes"] = agentes
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    gravar_atomico(arquivo, json.dumps(dados, ensure_ascii=False, indent=2) + "\n")
    return config({})


def _cfg_com_pasta():
    cfg = ler_config()
    if cfg.pasta is None or not cfg.pasta.is_dir():
        raise Recusa(diz("agente.escolha_antes_pasta_memoriais_menu", "escolha antes a pasta dos memoriais (menu IA → Pasta dos memoriais)"))
    return cfg


def _linhas_do_registro(cfg) -> list:
    try:
        texto = (cfg.pasta / ".mc-livre" / "agente.log").read_text(encoding="utf-8")
    except OSError:
        return []
    saida = []
    for linha in texto.splitlines()[-MAX_LINHAS:]:
        partes = linha.split("\t")
        if len(partes) == 4:
            saida.append({"hora": partes[0], "ferramenta": partes[1], "arquivo": partes[2],
                          "ids": [i for i in partes[3].split(",") if i]})
    return saida[::-1]


def mudancas(d: dict) -> dict:
    """Mudanças do agente. Com `arquivo` (relativo à pasta), só as daquele memorial."""
    cfg = _cfg_com_pasta()
    filtro = d.get("arquivo")
    if filtro is not None:
        filtro = relativo(cfg, caminho_seguro(cfg, filtro))
    registro = [r for r in _linhas_do_registro(cfg) if filtro is None or r["arquivo"] == filtro]
    nomes = sorted({r["arquivo"] for r in registro if r["arquivo"] != "-"} | ({filtro} if filtro else set()))
    memoriais = []
    for nome in nomes:
        try:
            caminho = caminho_seguro(cfg, nome)
        except Recusa:
            continue
        copias = sorted(M._pasta_historico(cfg, caminho).glob("*.mcl"), reverse=True)
        memoriais.append({"arquivo": nome, "existe": caminho.is_file(),
                          "copias": [{"copia": c.name, "hora": _hora(c.name)} for c in copias if COPIA.match(c.name)]})
    return {"pasta": str(cfg.pasta), "registro": registro[:200], "memoriais": memoriais}


def _hora(nome: str) -> str:
    # 20261213-214455-123456.mcl -> 21:44:55
    return f"{nome[6:8]}/{nome[4:6]}/{nome[0:4]} {nome[9:11]}:{nome[11:13]}:{nome[13:15]}"


def desfazer(d: dict) -> dict:
    cfg = _cfg_com_pasta()
    caminho = caminho_seguro(cfg, d.get("arquivo"))
    nome = d.get("copia")
    if not isinstance(nome, str) or not COPIA.match(nome):
        raise Recusa(diz("agente.copia_historico_invalida", "cópia do histórico inválida"))
    copia = M._pasta_historico(cfg, caminho) / nome
    if not copia.is_file():
        raise Recusa(diz("agente.nao_essa_copia_historico", "essa cópia não está mais no histórico"))
    texto = copia.read_text(encoding="utf-8")
    try:
        ler_texto(texto)
    except ArquivoInvalido as e:
        raise Recusa(diz("agente.nao_copia_abre", f"a cópia não abre: {e}", e=e)) from e
    M.guardar_no_historico(cfg, caminho)  # a versão de agora não se perde
    gravar_atomico(caminho, texto)
    M.registrar(cfg, diz("agente.desfazer_professor_pela_janela", "desfazer (professor, pela janela)"), caminho, [])
    return {"desfeito": relativo(cfg, caminho), "voltou_para": _hora(nome)}


def registro(_d: dict) -> dict:
    return {"registro": _linhas_do_registro(_cfg_com_pasta())[:MAX_LINHAS]}


ACOES = {"config": config, "gravar_config": gravar_config, "mudancas": mudancas, "desfazer": desfazer,
         "registro": registro}


def atender(acao, dados) -> dict:
    """Pedido da janela -> resposta. Recusa vira {"recusado": "..."}; nunca lança."""
    if acao not in ACOES:
        return {"recusado": diz("agente.acao_desconhecida", f"ação desconhecida: {acao!r}", acao=repr(acao))}
    if not isinstance(dados, dict):
        dados = {}
    try:
        return ACOES[acao](dados)
    except Recusa as e:
        return {"recusado": str(e)}
    except OSError as e:
        return {"recusado": diz("agente.nao_consegui_ler_gravar", f"não consegui ler ou gravar: {e.strerror or e}", e=e.strerror or e)}
