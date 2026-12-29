# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Leitura do arquivo .mcl, o mínimo que a F3 precisa para calcular.

Texto UTF-8 com cabeçalho "mc-livre 1", linhas "chave: valor" e blocos cercados por ":::". A ordem dos blocos no
arquivo é a ordem de cálculo. Chave ou bloco desconhecido é guardado sem perda. Gravação, canônica e atômica, é da
F10.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .mensagens import diz
from .linear import do_arquivo

MAX_BYTES = 20 * 1024 * 1024
MAX_BLOCOS = 10_000

_INICIO = re.compile(r"^:::\s*([a-z_][a-z0-9_]*)\s*(\{.*\})?\s*$")
_FIM = re.compile(r"^:::\s*$")
# escape de conteúdo (docs/FORMATO.md, seção 1): a linha que, depois de zero ou mais "\" e de espaços, começa com
# ":::" ganha um "\" na frente ao gravar; ao ler, a que começa com um ou mais "\" assim perde um. Ida e volta exata
# para qualquer número de barras (achado 22 da auditoria externa).
A_ESCAPAR = re.compile(r"\\*\s*:::")
ESCAPADA = re.compile(r"\\+\s*:::")
_ATRIBUTO = re.compile(r'\s*([a-z_][a-z0-9_]*)=(?:"((?:[^"\\]|\\.)*)"|([^\s"}]+))')


class ArquivoInvalido(ValueError):
    pass


@dataclass
class Bloco:
    tipo: str
    atributos: dict = field(default_factory=dict)
    conteudo: str = ""
    linha: int = 0
    opcoes: dict = field(default_factory=dict)  # linhas "chave: valor" depois da fórmula (docs/FORMATO.md, 3.1)

    @property
    def id(self) -> str:
        return self.atributos.get("id", f"linha{self.linha}")


@dataclass
class Memorial:
    versao: int
    cabecalho: dict
    blocos: list


# Opções da região, numa linha cada, depois da fórmula: `substituir: sim`, `casas: 3`, `notacao: engenharia`,
# `desligada: sim`. Num gráfico, só `desligada` (as outras linhas são do próprio gráfico).
# `complexo: polar` e `angulo: radiano` (forma do número complexo no resultado).
OPCOES_ORDEM = ("substituir", "casas", "notacao", "complexo", "angulo", "simbolico", "desligada")
_OPCAO = re.compile(r"^([a-z_][a-z0-9_]*):\s+(\S.*?)\s*$")


def separar_opcoes(tipo: str, conteudo: str) -> tuple[str, dict]:
    """Conteúdo do bloco -> (fórmula, opções). Uma fórmula nunca tem `nome:` seguido de espaço (`x := 2` não é
    opção); chave desconhecida é guardada como veio."""
    if tipo not in ("formula", "grafico"):
        return conteudo, {}
    resto, opcoes = [], {}
    for linha in conteudo.split("\n"):
        m = _OPCAO.match(linha)
        if m and (tipo == "formula" or m.group(1) == "desligada"):
            opcoes[m.group(1)] = m.group(2)
        else:
            resto.append(linha)
    return "\n".join(resto).strip("\n"), opcoes


def juntar_opcoes(conteudo: str, opcoes: dict) -> str:
    chaves = [k for k in OPCOES_ORDEM if k in opcoes] + sorted(k for k in opcoes if k not in OPCOES_ORDEM)
    linhas = [f"{k}: {opcoes[k]}" for k in chaves if str(opcoes[k]).strip()]
    return "\n".join(([conteudo] if conteudo else []) + linhas)


def _atributos(texto: str | None, linha: int) -> dict:
    if not texto:
        return {}
    miolo = texto.strip()[1:-1]
    saida, i = {}, 0
    while i < len(miolo):
        if miolo[i:].strip() == "":
            break
        m = _ATRIBUTO.match(miolo, i)
        if not m:
            raise ArquivoInvalido(diz("arquivo.linha_atributo_entendi", f"linha {linha}: atributo que não entendi: {miolo[i:]!r}", linha=linha, i=repr(miolo[i:])))
        valor = m.group(2) if m.group(2) is not None else m.group(3)
        if m.group(2) is not None:
            valor = re.sub(r"\\(.)", r"\1", valor)
        saida[m.group(1)] = valor
        i = m.end()
    return saida


def _cabecalho(linhas: list[str]) -> tuple[int, int] | None:
    """A versão do cabeçalho e o número da linha dele: pula linhas vazias e espaços (e a marca UTF-8 do começo)."""
    n = 0
    while n < len(linhas) and not linhas[n].lstrip("\ufeff" if n == 0 else "").strip():
        n += 1
    if n >= len(linhas):
        return None
    m = re.fullmatch(r"mc-livre (\d+)", linhas[n].lstrip("\ufeff" if n == 0 else "").strip())
    return (int(m.group(1)), n) if m else None


def versao_declarada(texto: str) -> int | None:
    """A versão que o leitor enxerga no cabeçalho, pela mesma regra do ler_texto; None se não houver cabeçalho.
    Regra única: a guarda do agente usa esta função (reauditoria, achado 6)."""
    return (_cabecalho(texto.replace("\r\n", "\n").split("\n")) or (None,))[0]


def ler_texto(texto: str, gravado: bool = True) -> Memorial:
    """`gravado`: o texto é de um arquivo, em que 3.281 sempre foi 3,281. O texto que o agente manda agora segue a regra nova, que recusa."""
    if len(texto.encode("utf-8")) > MAX_BYTES:
        raise ArquivoInvalido(diz("arquivo.arquivo_grande_demais", "arquivo grande demais"))
    linhas = texto.replace("\r\n", "\n").split("\n")
    achou = _cabecalho(linhas)
    if achou is None:
        raise ArquivoInvalido(diz("arquivo.primeira_linha_arquivo_mcl_mc", 'a primeira linha de um arquivo .mcl é "mc-livre 1"'))
    versao, n = achou
    cabecalho: dict = {}
    blocos: list = []
    n += 1
    atual: Bloco | None = None
    corpo: list = []
    for k in range(n, len(linhas)):
        linha = linhas[k]
        if atual is not None:
            if _FIM.match(linha):
                # "\:::" no começo da linha é o escape de uma linha de conteúdo que começa com ":::" (docs/FORMATO.md)
                corpo = [l[1:] if ESCAPADA.match(l) else l for l in corpo]
                atual.conteudo, atual.opcoes = separar_opcoes(atual.tipo, "\n".join(corpo).strip("\n"))
                if gravado and atual.tipo in ("formula", "grafico"):
                    atual.conteudo = do_arquivo(atual.conteudo, atual.tipo == "grafico")
                blocos.append(atual)
                if len(blocos) > MAX_BLOCOS:
                    raise ArquivoInvalido(diz("arquivo.blocos_demais_arquivo", "blocos demais no arquivo"))
                atual, corpo = None, []
            else:
                corpo.append(linha)
            continue
        ini = _INICIO.match(linha)
        if ini:
            atual = Bloco(ini.group(1), _atributos(ini.group(2), k + 1), linha=k + 1)
            continue
        if not linha.strip():
            continue
        chave, sep, valor = linha.partition(":")
        if not sep or blocos:
            raise ArquivoInvalido(diz("arquivo.nao_linha_entendi", f"linha {k + 1}: não entendi {linha!r}", k=k + 1, linha=repr(linha)))
        cabecalho[chave.strip()] = valor.strip()
    if atual is not None:
        raise ArquivoInvalido(diz("arquivo.bloco_linha_fechado", f"o bloco da linha {atual.linha} não foi fechado com :::", linha=atual.linha))
    return Memorial(versao, cabecalho, blocos)


def ler_arquivo(caminho: str | Path) -> Memorial:
    caminho = Path(caminho)
    if caminho.stat().st_size > MAX_BYTES:
        raise ArquivoInvalido(diz("arquivo.arquivo_grande_demais", "arquivo grande demais"))
    try:
        texto = caminho.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as e:
        raise ArquivoInvalido(diz("arquivo.nao_arquivo_utf_8", "o arquivo não está em UTF-8")) from e
    return ler_texto(texto)
