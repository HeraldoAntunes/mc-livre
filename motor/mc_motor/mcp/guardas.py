# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Guardas do agente: interruptor, níveis e a pasta escolhida.

A configuração fica na pasta de dados do programa (`config.json`, que só a janela grava) e é relida a cada chamada:
o que o professor muda na janela vale na hora. O agente só enxerga a pasta de memoriais escolhida; todo caminho é
relativo a ela e é conferido depois de resolvido.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from ..mensagens import diz

IDENTIFICADOR = "br.gizlivre.mclivre"
NIVEIS = {1: diz("agente.nivel.so_ler", "Só ler"), 2: diz("agente.nivel.criar_novos", "Criar novos"), 3: diz("agente.nivel.editar_fechados", "Editar fechados"), 4: diz("agente.nivel.editar_apagar_trabalhar_aberto", "Editar, apagar e trabalhar no aberto")}
EXTENSOES = {".mcl", ".pdf", ".png", ".jpg", ".jpeg", ".svg"}
RESERVADOS = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
MAX_ARQUIVO = 20 * 1024 * 1024
MAX_PARTES = 32


class Recusa(Exception):
    """O pedido do agente não pode ser feito. A mensagem vai para o agente, em português."""


@dataclass
class Config:
    permitido: bool = False
    nivel: int = 1
    pasta: Path | None = None


def pasta_de_dados() -> Path:
    valor = os.environ.get("MCLIVRE_DADOS")
    if valor:
        return Path(valor)
    return Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / IDENTIFICADOR


def ler_config() -> Config:
    """Desligado de fábrica: sem arquivo, com arquivo ruim ou sem pasta, o agente não faz nada."""
    try:
        dados = json.loads((pasta_de_dados() / "config.json").read_text(encoding="utf-8"))
        ag = dados.get("agentes", {})
        pasta = Path(ag["pasta"]) if ag.get("pasta") else None
        nivel = int(ag.get("nivel", 1))
        return Config(bool(ag.get("permitido", False)), nivel if nivel in NIVEIS else 1, pasta)
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        return Config()


def exigir(cfg: Config, nivel: int, o_que: str) -> None:
    if not cfg.permitido:
        raise Recusa("os agentes de IA estão desligados no MC Livre (menu IA → Permitir agentes de IA)")
    if cfg.pasta is None or not cfg.pasta.is_dir():
        raise Recusa("o professor ainda não escolheu a pasta dos memoriais (menu IA → Pasta dos memoriais)")
    if cfg.nivel < nivel:
        raise Recusa(f"{o_que} pede o nível {nivel} ({NIVEIS[nivel]}); o nível liberado é {cfg.nivel} "
                     f"({NIVEIS[cfg.nivel]})")


def _tem_link(caminho: Path, raiz: Path) -> bool:
    atual = caminho
    while True:
        try:
            if atual.is_symlink() or (hasattr(atual, "is_junction") and atual.is_junction()):
                return True
        except OSError:
            return True
        if atual == raiz or atual.parent == atual:
            return False
        atual = atual.parent


def caminho_seguro(cfg: Config, relativo: str, extensoes: set | None = None, deve_existir: bool = False) -> Path:
    """Resolve um caminho do agente dentro da pasta escolhida, ou recusa."""
    extensoes = extensoes or {".mcl"}
    if not isinstance(relativo, str) or not relativo.strip() or len(relativo) > 260 or "\x00" in relativo:
        raise Recusa("caminho inválido")
    win, pos = PureWindowsPath(relativo), PurePosixPath(relativo.replace("\\", "/"))
    if win.is_absolute() or win.drive or pos.is_absolute() or relativo.startswith(("\\\\", "//")):
        raise Recusa("use um caminho relativo à pasta dos memoriais (sem letra de unidade nem barra no começo)")
    partes = [p for p in re.split(r"[\\/]", relativo) if p not in ("", ".")]
    if not partes or len(partes) > MAX_PARTES:
        raise Recusa("caminho inválido")
    for parte in partes:
        if parte == "..":
            raise Recusa("o caminho não pode sair da pasta dos memoriais (..)")
        if ":" in parte or parte != parte.rstrip(" .") or any(c in parte for c in '<>"|?*'):
            raise Recusa(f"nome não permitido: {parte!r}")
        if parte.split(".")[0].upper() in RESERVADOS:
            raise Recusa(f"nome reservado do Windows: {parte!r}")
    if PurePosixPath(partes[-1]).suffix.lower() not in extensoes:
        raise Recusa(f"extensão não permitida (aceitas: {', '.join(sorted(extensoes))})")
    raiz = cfg.pasta.resolve()
    alvo = raiz.joinpath(*partes)
    if _tem_link(alvo if alvo.exists() else alvo.parent, raiz):
        raise Recusa("atalho, link simbólico ou junção não são aceitos")
    final = alvo.resolve()
    if final != raiz and raiz not in final.parents:
        raise Recusa("o caminho não pode sair da pasta dos memoriais")
    if deve_existir and not final.is_file():
        raise Recusa(f"não achei {relativo}")
    if final.exists() and final.stat().st_size > MAX_ARQUIVO:
        raise Recusa("arquivo grande demais")
    return final


def relativo(cfg: Config, caminho: Path) -> str:
    return caminho.resolve().relative_to(cfg.pasta.resolve()).as_posix()


def abertos_na_janela() -> set:
    """Memoriais abertos numa janela viva agora (a janela grava `abertos.json` na pasta de dados; ver janela.py)."""
    from .janela import abertos
    return abertos()
