# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""a conversa do agente com a janela aberta, por arquivos. Sem porta e sem `localhost`.

A janela grava `abertos.json` na pasta de dados do programa: uma entrada por janela viva, com o processo (`pid`), o
código de acesso que ela sorteou ao abrir (`codigo`) e o memorial aberto nela (`caminho`, ou nada). O servidor MCP
deixa um pedido em `agente/<pid>/pedidos/<id>.json`, com o código, e espera a resposta em
`agente/<pid>/respostas/<id>.json`. A janela confere o código, faz o pedido e responde. Uma entrada de um processo
que já fechou não vale (a janela caiu sem apagar a linha).

Ações: `ler` (o texto .mcl do que está na tela, com as mudanças ainda não salvas), `aplicar` (troca a folha pelo texto
novo numa entrada só do Desfazer, se o professor não estiver editando e o agente não estiver pausado) e `exportar`
(PDF, PNG ou SVG de um texto .mcl; a janela devolve os bytes e o servidor grava dentro da pasta escolhida).

Com o MC Livre fechado, o PDF e a imagem saem de uma janela aberta só para isso (`janela_so_para_exportar`): o
servidor abre o `MCLivre.exe --so-exportar` (janela/src/exportar.rs), fora de todas as telas, sem botão na barra de
tarefas e sem tomar o foco; ela se anuncia no `abertos.json` com `so_exportar`, atende um pedido e fecha. Se não
fechar a tempo, o servidor a fecha; o exe também tem prazo próprio.
"""
from __future__ import annotations

import json
import os
import secrets
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

from .guardas import Recusa, pasta_de_dados

PRAZO = 20.0
MAX_RESPOSTA = 40 * 1024 * 1024
ARGUMENTO_EXPORTAR = "--so-exportar"
PRAZO_ABRIR = 30.0      # até a janela de exportar se anunciar (WebView2 e motor frios)
PRAZO_FECHAR = 10.0     # depois da resposta, até ela sair sozinha; depois disso, o servidor fecha


def _vivo(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        k32 = ctypes.windll.kernel32
        k32.OpenProcess.restype = ctypes.c_void_p
        h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            codigo = ctypes.c_ulong()
            ok = k32.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(codigo))
            return bool(ok) and codigo.value == 259  # STILL_ACTIVE
        finally:
            k32.CloseHandle(ctypes.c_void_p(h))
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _chave(caminho) -> str:
    return str(Path(caminho).resolve()).lower()


def entradas() -> list:
    """As entradas do `abertos.json`. Texto solto (formato antigo, sem processo) conta como memorial aberto numa janela
    com quem não dá para conversar."""
    try:
        lista = json.loads((pasta_de_dados() / "abertos.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(lista, list):
        return []
    saida = []
    for e in lista:
        if isinstance(e, str):
            saida.append({"pid": 0, "codigo": "", "caminho": e, "so_exportar": False})
        elif isinstance(e, dict) and isinstance(e.get("pid"), int) and not isinstance(e.get("pid"), bool):
            if not _vivo(e["pid"]):
                continue
            caminho = e.get("caminho") if isinstance(e.get("caminho"), str) and e.get("caminho") else None
            saida.append({"pid": e["pid"], "codigo": str(e.get("codigo") or ""), "caminho": caminho,
                          "so_exportar": e.get("so_exportar") is True})
    return saida


def abertos() -> set:
    return {_chave(e["caminho"]) for e in entradas() if e["caminho"]}


def janela_do(caminho: Path) -> dict | None:
    alvo = _chave(caminho)
    return next((e for e in entradas() if e["caminho"] and _chave(e["caminho"]) == alvo), None)


def alguma_janela() -> dict | None:
    """Uma janela do professor com quem dá para conversar (para exportar), a mais recente. A janela só de exportar de
    outro pedido não conta: ela atende um pedido só e fecha."""
    vivas = [e for e in entradas() if e["pid"] and e["codigo"] and not e["so_exportar"]]
    return vivas[-1] if vivas else None


def exe_do_programa() -> Path | None:
    """O MCLivre.exe ao lado da pasta do motor (`<pasta>/mc-motor/codigo/mc_motor/mcp/janela.py`). `MCLIVRE_EXE` o
    troca (testes e a montagem de desenvolvimento). Sem o exe (só o motor), nada."""
    outro = os.environ.get("MCLIVRE_EXE")
    if outro:
        p = Path(outro)
    else:
        aqui = Path(__file__).resolve()
        if len(aqui.parents) < 5 or aqui.parents[3].name.lower() != "mc-motor":
            return None
        p = aqui.parents[4] / "MCLivre.exe"
    return p if p.is_file() else None


def _encerrar(proc: subprocess.Popen) -> None:
    try:
        proc.wait(timeout=PRAZO_FECHAR)
    except subprocess.TimeoutExpired:
        proc.kill()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
    # a janela sai do abertos.json ao fechar; se foi fechada à força, a entrada fica e não vale (processo morto)


@contextmanager
def janela_so_para_exportar():
    """Abre o MC Livre só para exportar e entrega a entrada dele (ou nada, se não há o exe). Fecha sempre no fim."""
    exe = exe_do_programa()
    if exe is None:
        yield None
        return
    sem_janela = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW (o exe é de janela; não abre console)
    proc = subprocess.Popen([str(exe), ARGUMENTO_EXPORTAR], cwd=str(exe.parent), stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=sem_janela)
    try:
        fim = time.monotonic() + PRAZO_ABRIR
        entrada = None
        while entrada is None:
            entrada = next((e for e in entradas() if e["pid"] == proc.pid and e["codigo"]), None)
            if entrada is not None:
                break
            if proc.poll() is not None:
                raise Recusa("o MC Livre não abriu para exportar (o programa fechou); tente de novo")
            if time.monotonic() > fim:
                raise Recusa("o MC Livre demorou demais para abrir e exportar; tente de novo")
            time.sleep(0.1)
        yield entrada
    finally:
        _encerrar(proc)


def pedir(entrada: dict, acao: str, dados: dict | None = None, prazo: float = PRAZO) -> dict:
    """Deixa o pedido para a janela e espera a resposta. Recusa clara se ela não responder ou recusar."""
    if not entrada.get("pid") or not entrada.get("codigo"):
        raise Recusa("a janela do MC Livre com este memorial não atende o agente (versão antiga ou fechada); peça ao "
                     "professor para fechar e abrir o memorial de novo")
    base = pasta_de_dados() / "agente" / str(entrada["pid"])
    pedidos, respostas = base / "pedidos", base / "respostas"
    pedidos.mkdir(parents=True, exist_ok=True)
    respostas.mkdir(parents=True, exist_ok=True)
    ident = secrets.token_hex(16)
    # `ate`: depois desta hora (ms desde 1970) a janela descarta o pedido, que o agente já deu por perdido
    corpo = {"id": ident, "codigo": entrada["codigo"], "acao": acao, "ate": int((time.time() + prazo) * 1000),
             **(dados or {})}
    tmp = pedidos / f".{ident}.tmp"
    tmp.write_text(json.dumps(corpo, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, pedidos / f"{ident}.json")
    resposta = respostas / f"{ident}.json"
    fim = time.monotonic() + prazo
    try:
        while time.monotonic() < fim:
            if resposta.is_file():
                try:
                    if resposta.stat().st_size > MAX_RESPOSTA:
                        raise Recusa("a resposta da janela veio grande demais")
                    r = json.loads(resposta.read_text(encoding="utf-8"))
                except ValueError:
                    time.sleep(0.05)  # ainda sendo gravada
                    continue
                if not isinstance(r, dict):
                    raise Recusa("resposta inválida da janela")
                if r.get("recusado"):
                    raise Recusa(str(r["recusado"]))
                return r
            if not _vivo(entrada["pid"]):
                if resposta.is_file():
                    continue  # respondeu e fechou entre as duas olhadas (a janela de exportar fecha logo depois)
                raise Recusa("a janela do MC Livre fechou antes de responder")
            time.sleep(0.05)
        raise Recusa("a janela do MC Livre não respondeu a tempo (ela pode estar com uma caixa aberta); tente de novo")
    finally:
        for p in (pedidos / f"{ident}.json", resposta):
            try:
                p.unlink()
            except OSError:
                pass
        if entrada.get("so_exportar"):  # a janela de exportar já saiu (ou vai sair): a pasta dela não serve mais
            import shutil
            shutil.rmtree(base, ignore_errors=True)
