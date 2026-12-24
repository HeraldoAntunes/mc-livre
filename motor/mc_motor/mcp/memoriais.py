# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Operações do agente sobre os arquivos .mcl: validar o lote inteiro antes, posicionar
blocos novos, empurrar os de baixo, gravar de uma vez com cópia no histórico, lixeira e registro sem conteúdo."""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import shutil
from pathlib import Path

from ..arquivo import Bloco, Memorial, ler_arquivo, ler_texto, versao_declarada
from ..formato import VERSAO_FORMATO, _ler_mm, _mm, gravar_atomico, memorial_para_texto
from ..linear import ErroDeLeitura, ler_formula
from .guardas import Config, Recusa, relativo

PAPEIS = {"A4": (210.0, 297.0), "Carta": (215.9, 279.4)}
MARGEM = 15.0
GRADE = 5.0
ESPACO = 5.0
MAX_LOTE = 500
MAX_TEXTO = 100_000
MAX_HISTORICO = 50
DIAS_HISTORICO = 30
TIPOS = ("formula", "texto")


def agora() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


# ---------- página ----------

def tamanho_pagina(m: Memorial) -> tuple:
    partes = (m.cabecalho.get("papel") or "A4 retrato").split()
    largura, altura = PAPEIS.get(partes[0] if partes else "A4", PAPEIS["A4"])
    return (altura, largura) if len(partes) > 1 and partes[1] == "paisagem" else (largura, altura)


def _caixa(b: Bloco) -> dict:
    a = b.atributos
    return {"pagina": int(a.get("pagina", "1")), "x": _ler_mm(a.get("x", "0")), "y": _ler_mm(a.get("y", "0")),
            "w": _ler_mm(a.get("w", "40")), "h": _ler_mm(a.get("h", "10"))}


def _por(m: Memorial, b: Bloco, **v) -> None:
    for k, x in v.items():
        if k == "pagina":
            b.atributos["pagina"] = str(int(x))
        else:
            b.atributos[k] = _mm(x)


def estimar_altura(tipo: str, conteudo: str) -> float:
    """O motor estima a altura; a janela grava a medida real quando abre o memorial."""
    if tipo == "texto":
        return max(10.0, 6.0 * (conteudo.count("\n") + 1))
    alta = "/" in conteudo or "^" in conteudo or "sum(" in conteudo or "prod(" in conteudo
    return 15.0 if alta else 10.0


def posicionados(m: Memorial) -> list:
    return [b for b in m.blocos if b.tipo in TIPOS and "x" in b.atributos and "y" in b.atributos]


def empurrar(m: Memorial, origens: list) -> None:
    """Quem está embaixo e encosta desce até o fim de quem chegou, em cascata; quem passa do fim da página vai para o
    topo da próxima. Decisão 1 do professor (opção A): a linha desce inteira (quem começava na mesma linha
    de uma empurrada, topo a menos de meio passo da grade, desce o mesmo tanto), e crescer nunca muda a ordem de
    cálculo. A mesma regra da folha da janela (web/src/folha/modelo.ts)."""
    _, altura = tamanho_pagina(m)
    fundo = altura - MARGEM
    fila = list(origens)
    todos = posicionados(m)
    inicio = {id(b): (_caixa(b)["pagina"], _caixa(b)["y"]) for b in todos}

    def descer(s: Bloco, pagina: int, y: float) -> None:
        _por(m, s, y=y, pagina=pagina)
        fila.append(s)
        p0, y0 = inicio[id(s)]
        for t in todos:
            tp0, ty0 = inicio[id(t)]
            if t is s or any(t is o for o in origens) or tp0 != p0 or abs(ty0 - y0) >= GRADE / 2:
                continue
            ct = _caixa(t)
            ty, tp = max(MARGEM, y + (ty0 - y0)), pagina
            if ty + ct["h"] > fundo:
                if ct["h"] > fundo - MARGEM:
                    continue
                tp, ty = tp + 1, MARGEM
            if tp > ct["pagina"] or (tp == ct["pagina"] and ty > ct["y"]):
                descer(t, tp, ty)

    passos = 0
    while fila and passos < 100_000:
        passos += 1
        a = fila.pop(0)
        ca = _caixa(a)
        abaixo = [s for s in posicionados(m) if s is not a]
        abaixo = [s for s in abaixo if _caixa(s)["pagina"] == ca["pagina"]
                  and ca["y"] <= _caixa(s)["y"] < ca["y"] + ca["h"]
                  and _caixa(s)["x"] < ca["x"] + ca["w"] and ca["x"] < _caixa(s)["x"] + _caixa(s)["w"]]
        for s in sorted(abaixo, key=lambda b: (_caixa(b)["y"], _caixa(b)["x"])):
            cs = _caixa(s)
            if cs["y"] == ca["y"] and s in origens and a not in origens:
                continue
            y = -(-(ca["y"] + ca["h"]) // GRADE) * GRADE
            pagina = cs["pagina"]
            if y + cs["h"] > fundo:
                if cs["y"] == MARGEM and cs["h"] > fundo - MARGEM:
                    continue
                pagina += 1
                y = MARGEM
            if y != cs["y"] or pagina != cs["pagina"]:
                descer(s, pagina, y)


def posicionar(m: Memorial, b: Bloco, pedido: dict) -> None:
    """depois_de: logo abaixo do bloco indicado, mesmo x; x e y explícitos; ou o fim da última página."""
    largura, altura = tamanho_pagina(m)
    if pedido.get("depois_de"):
        ref = next((q for q in posicionados(m) if q.atributos.get("id") == pedido["depois_de"]), None)
        if ref is None:
            raise Recusa(f"não achei o bloco {pedido['depois_de']!r} para depois_de")
        c = _caixa(ref)
        x, y, pagina = c["x"], c["y"] + c["h"] + ESPACO, c["pagina"]
    elif "x" in pedido and "y" in pedido:
        x, y, pagina = float(pedido["x"]), float(pedido["y"]), int(pedido.get("pagina", 1))
    else:
        caixas = [_caixa(q) for q in posicionados(m)]
        if caixas:
            pagina = max(c["pagina"] for c in caixas)
            fim = max(c["y"] + c["h"] for c in caixas if c["pagina"] == pagina)
            x, y = MARGEM + 5, fim + ESPACO
        else:
            x, y, pagina = MARGEM + 5, MARGEM + 5, 1
    x = min(max(round(x / GRADE) * GRADE, MARGEM), largura - MARGEM - _caixa(b)["w"])
    y = max(round(y / GRADE) * GRADE, MARGEM)
    if y + _caixa(b)["h"] > altura - MARGEM:
        pagina, y = pagina + 1, MARGEM
    _por(m, b, pagina=pagina, x=x, y=y)


# ---------- lote ----------

def novo_id(m: Memorial, usados: set) -> str:
    numeros = [int(x.group(1)) for i in usados | {b.atributos.get("id", "") for b in m.blocos}
               | set(re.findall(r"\bid=(b\d+)", "\n".join(b.conteudo for b in m.blocos if b.tipo == "lixeira")))
               if (x := re.fullmatch(r"b(\d+)", i or ""))]
    return f"b{max(numeros, default=0) + 1}"


def validar_bloco(i: int, pedido: dict) -> list:
    """Erros de um bloco do lote (vazia se está bom)."""
    erros = []
    if not isinstance(pedido, dict):
        return [f"bloco {i + 1}: esperava um objeto"]
    tipo = pedido.get("tipo")
    conteudo = pedido.get("conteudo", "")
    if tipo not in TIPOS:
        erros.append(f"bloco {i + 1}: tipo {tipo!r} (aceitos: formula, texto)")
    if not isinstance(conteudo, str) or len(conteudo) > MAX_TEXTO:
        erros.append(f"bloco {i + 1}: conteúdo inválido")
    elif tipo == "formula":
        try:
            ler_formula(conteudo)
        except ErroDeLeitura as e:
            erros.append(f"bloco {i + 1}: fórmula que não entendi ({e}): {conteudo!r}")
    if "legenda" in pedido and (not isinstance(pedido["legenda"], str) or len(pedido["legenda"]) > 200):
        erros.append(f"bloco {i + 1}: legenda inválida")
    for k in ("x", "y"):
        if k in pedido and not isinstance(pedido[k], (int, float)):
            erros.append(f"bloco {i + 1}: {k} é um número em mm")
    return erros


def validar_lote(blocos) -> None:
    if not isinstance(blocos, list) or not blocos:
        raise Recusa("o lote de blocos está vazio")
    if len(blocos) > MAX_LOTE:
        raise Recusa(f"lote com blocos demais (até {MAX_LOTE} blocos)")
    erros = [e for i, b in enumerate(blocos) for e in validar_bloco(i, b)]
    if erros:
        raise Recusa("nada foi gravado; o lote tem erros:\n" + "\n".join(erros))


def inserir(m: Memorial, pedidos: list) -> list:
    validar_lote(pedidos)
    ids = []
    for p in pedidos:
        novo = novo_id(m, set(ids))
        conteudo = p.get("conteudo", "")
        attrs = {"id": novo, "w": _mm(float(p.get("w", 60 if p["tipo"] == "texto" else 40))),
                 "h": _mm(float(p.get("h", estimar_altura(p["tipo"], conteudo))))}
        if p.get("legenda"):
            attrs["legenda"] = p["legenda"]
        b = Bloco(p["tipo"], attrs, conteudo)
        posicionar(m, b, p)
        m.blocos.append(b)
        empurrar(m, [b])
        ids.append(novo)
    return ids


# ---------- lixeira (dentro do arquivo) ----------

def para_lixeira(m: Memorial, ids: list) -> list:
    achados = [b for b in m.blocos if b.tipo in TIPOS and b.atributos.get("id") in ids]
    faltam = set(ids) - {b.atributos.get("id") for b in achados}
    if faltam:
        raise Recusa(f"nada foi apagado; não achei os blocos: {', '.join(sorted(faltam))}")
    for b in achados:
        m.blocos.remove(b)
        cab = memorial_para_texto(Memorial(1, {}, [b])).split("\n", 1)[1].strip("\n")
        m.blocos.append(Bloco("lixeira", {"id": b.atributos["id"], "data": agora()}, cab))
    return [b.atributos["id"] for b in achados]


def restaurar_blocos(m: Memorial, ids: list) -> list:
    achados = [b for b in m.blocos if b.tipo == "lixeira" and b.atributos.get("id") in ids]
    faltam = set(ids) - {b.atributos.get("id") for b in achados}
    if faltam:
        raise Recusa(f"nada foi restaurado; não estão na lixeira: {', '.join(sorted(faltam))}")
    voltaram = []
    for lixo in achados:
        dentro = ler_texto("mc-livre 1\n" + lixo.conteudo).blocos
        m.blocos.remove(lixo)
        for b in dentro:
            m.blocos.append(b)
            empurrar(m, [b])
            voltaram.append(b.atributos.get("id"))
    return voltaram


# ---------- arquivo: gravar com histórico e registro ----------

def _chave_historico(rel: str) -> str:
    """Auditoria 09: o nome da pasta do histórico é o resumo SHA-256 do caminho relativo (sem diferença de maiúsculas,
    como no Windows). Antes, `A B.mcl`, `A_B.mcl` e `A/B.mcl` viravam todos `A_B.mcl` e dividiam o histórico."""
    return hashlib.sha256(rel.casefold().encode("utf-8")).hexdigest()[:32]


def _nome_antigo(rel: str) -> str:
    return re.sub(r"[^\w.-]", "_", rel)


def _migrar_antiga(cfg: Config, rel: str, pasta: Path) -> None:
    """O histórico de antes (nome `A_B.mcl`) passa para a pasta nova só quando um memorial só da pasta dá aquele
    nome; com dois ou mais, ele fica onde está (ambíguo: o professor escolhe pelo menu IA, na pasta do histórico)."""
    antiga = cfg.pasta / ".mc-livre" / "historico" / _nome_antigo(rel)
    if not antiga.is_dir() or pasta.exists():
        return
    donos = {relativo(cfg, c) for c in cfg.pasta.rglob("*.mcl")
             if ".mc-livre" not in c.relative_to(cfg.pasta).parts and "lixeira" not in c.relative_to(cfg.pasta).parts}
    donos.add(rel)
    if sum(_nome_antigo(d) == _nome_antigo(rel) for d in donos) == 1:
        antiga.rename(pasta)
        (pasta / ORIGEM).write_text(rel, encoding="utf-8")


ORIGEM = "origem.txt"


def _pasta_historico(cfg: Config, caminho: Path) -> Path:
    rel = relativo(cfg, caminho)
    pasta = cfg.pasta / ".mc-livre" / "historico" / _chave_historico(rel)
    _migrar_antiga(cfg, rel, pasta)
    return pasta


def _resumo(dados: bytes) -> str:
    return hashlib.sha256(dados).hexdigest()


def guardar_no_historico(cfg: Config, caminho: Path) -> Path | None:
    """Copia o memorial de agora para o histórico dele; devolve a cópia (ou None, se ele ainda não existe). Cada
    pasta guarda o caminho de origem (`origem.txt`): a cópia só volta para ele."""
    if not caminho.exists():
        return None
    pasta = _pasta_historico(cfg, caminho)
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / ORIGEM).write_text(relativo(cfg, caminho), encoding="utf-8")
    selo = dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    copia = pasta / f"{selo}.mcl"
    shutil.copy2(caminho, copia)
    copias = sorted(pasta.glob("*.mcl"))
    limite = dt.datetime.now().timestamp() - DIAS_HISTORICO * 86400
    for velha in copias[:-1]:  # nunca a última
        if len(copias) > MAX_HISTORICO or velha.stat().st_mtime < limite:
            velha.unlink()
            velha.with_name(velha.name + DEPOIS).unlink(missing_ok=True)
            copias.remove(velha)
    return copia


# ao lado de cada cópia que o agente fez antes de gravar: o resumo SHA-256 do arquivo que ele deixou (auditoria 10)
DEPOIS = ".depois"


def ultima_do_historico(cfg: Config, caminho: Path) -> Path | None:
    pasta = _pasta_historico(cfg, caminho)
    origem = pasta / ORIGEM
    if origem.is_file() and origem.read_text(encoding="utf-8").strip() != relativo(cfg, caminho):
        return None  # a pasta é de outro memorial (não deve acontecer com o resumo do caminho)
    copias = sorted(pasta.glob("*.mcl"))
    return copias[-1] if copias else None


def deixado_pelo_agente(copia: Path) -> str | None:
    """O resumo do arquivo que o agente deixou na mudança desta cópia, ou None (cópia de outra origem)."""
    marca = copia.with_name(copia.name + DEPOIS)
    return marca.read_text(encoding="utf-8").strip() if marca.is_file() else None


def ainda_como_o_agente_deixou(caminho: Path, copia: Path) -> bool:
    """O memorial ainda é o que o agente gravou na mudança da cópia? (ninguém editou depois)"""
    esperado = deixado_pelo_agente(copia)
    return esperado is not None and caminho.is_file() and _resumo(caminho.read_bytes()) == esperado


def registrar(cfg: Config, ferramenta: str, caminho: Path | None, ids: list | None = None) -> None:
    """Registro do agente: hora, ferramenta, arquivo e ids; nunca o conteúdo."""
    pasta = cfg.pasta / ".mc-livre"
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = relativo(cfg, caminho) if caminho else "-"
    with open(pasta / "agente.log", "a", encoding="utf-8", newline="\n") as f:
        f.write(f"{agora()}\t{ferramenta}\t{arquivo}\t{','.join(ids or [])}\n")


def versao_mais_nova(caminho: Path) -> int | None:
    """A versão do formato no começo do arquivo, quando ela é mais nova que a deste programa (aberto só para
    leitura: nem o agente nem a janela gravam por cima); senão None."""
    try:
        texto = caminho.read_bytes().decode("utf-8", "replace")
    except OSError:
        return None
    # a mesma regra do leitor (linhas vazias e espaços antes do cabeçalho contam): reauditoria, achado 6
    versao = versao_declarada(texto)
    return versao if versao is not None and versao > VERSAO_FORMATO else None


def gravar(cfg: Config, caminho: Path, m: Memorial) -> str:
    nova = versao_mais_nova(caminho)
    if nova is not None:
        raise Recusa(f"{relativo(cfg, caminho)} é da versão {nova} do formato, mais nova que a deste MC Livre: "
                     "aberto só para leitura; o agente não grava nele")
    if m.versao > VERSAO_FORMATO:
        raise Recusa(f"o memorial é da versão {m.versao} do formato, mais nova que a deste MC Livre: aberto só para "
                     "leitura; o agente não grava a versão nova como se fosse a dele")
    texto = memorial_para_texto(m)
    ler_texto(texto)  # o que vai para o disco tem de ser lido de volta
    copia = guardar_no_historico(cfg, caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    gravar_atomico(caminho, texto)
    if copia is not None:
        copia.with_name(copia.name + DEPOIS).write_text(_resumo(caminho.read_bytes()), encoding="utf-8")
    return texto


def carregar(caminho: Path) -> Memorial:
    return ler_arquivo(caminho)
