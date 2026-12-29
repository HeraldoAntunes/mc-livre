# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Prazo por cálculo.

Algumas contas do SymPy podem não terminar. O cálculo roda num processo trabalhador (`python -m mc_motor
trabalhador`), que devolve uma linha JSON por região. Cada região tem `prazo` segundos, contados depois que o
trabalhador avisa que carregou o SymPy. Se passar, o trabalhador é encerrado e reaberto; a região fica com
"cálculo demorou demais" e as outras calculam (as de cima de novo, as de baixo pela primeira vez).

A folha inteira também tem prazo (`prazo_total`, PRAZO_FOLHA de fábrica): sem ele, uma folha com várias regiões
demoradas somaria PRAZO_PADRAO por região, mais as contas de cima refeitas a cada volta. Passou do total, o trabalhador é
encerrado, as regiões já calculadas ficam e as que faltam saem com o aviso, sem nova volta (auditoria, achado 14).

O professor também pode cancelar (botão "Cancelar" da tela, achado 14): `Trabalhadores.cancelar` é ligado pela
linha que lê a entrada do `servir`; a espera olha o sinal a cada fração de segundo, encerra o trabalhador e lança
`Cancelado`. O motor continua aberto, com o trabalhador de reserva pronto para a conta seguinte.
"""
from __future__ import annotations

import json
import queue
import subprocess
import sys
import threading
import time

from .mensagens import Molde, diz
from . import memoria
from .em_json import em_json
from .calculo import DEMOROU, Resultado

# acima do orçamento de cada conta numérica (calculo.ORCAMENTO_NUMERICO, 25 s de processador, e NA_PAREDE, 28 s) com folga: a serra lenta sai
# "inconclusivo (tempo esgotado)" pelo orçamento, e não "cálculo demorou demais" pelo prazo da região
PRAZO_PADRAO = 35.0
PRAZO_ABRIR = 60.0
PRAZO_FOLHA = 90.0  # segundos para a folha inteira (a janela espera 120 pela resposta: janela/src/motor.rs)
DEMOROU_A_ABRIR = Molde("prazo.motor_demorou_abrir", "o motor passou de {:g} s para abrir. O computador pode estar ocupado: espere um pouco e calcule de novo", "valor")
SEM_TEMPO = Molde("prazo.folha_passou_tempo_total_calculo", "a folha passou do tempo total de cálculo ({:g} s): esta região não foi calculada", "valor")


class MotorFalhou(RuntimeError):
    pass


def _fechou_ao_abrir() -> MotorFalhou:
    return MotorFalhou(diz("prazo.nao_motor_abriu", "o motor não abriu. Pode faltar memória no computador: feche outros programas e calcule de novo"))


class Cancelado(RuntimeError):
    """O professor cancelou o cálculo: nenhum resultado desta conta vale."""


_FATIA = 0.05  # de quanto em quanto tempo a espera olha o pedido de cancelar


def _abrir_trabalhador() -> tuple[subprocess.Popen, queue.Queue]:
    # no pacote (PyInstaller) o próprio mc-motor.exe faz o papel de trabalhador; no código, "python -m mc_motor"
    comando = [sys.executable, "trabalhador"] if getattr(sys, "frozen", False) else \
        [sys.executable, "-m", "mc_motor", "trabalhador"]
    extra = {"creationflags": 0x08000000} if sys.platform == "win32" else {}  # sem janela de console
    proc = subprocess.Popen(comando, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            cwd=_pasta_do_pacote(), **extra)
    fila: queue.Queue = queue.Queue()

    def ler():
        for linha in proc.stdout:
            fila.put(linha)
        fila.put(None)

    threading.Thread(target=ler, daemon=True).start()
    return proc, fila


def _pasta_do_pacote() -> str:
    from pathlib import Path
    if getattr(sys, "frozen", False):
        return str(Path(sys.executable).resolve().parent)
    return str(Path(__file__).resolve().parent.parent)


def _encerrar(proc: subprocess.Popen) -> None:
    try:
        proc.kill()
        proc.wait(5)
    except (OSError, subprocess.TimeoutExpired):
        pass


def _proxima(fila: queue.Queue, prazo: float, cancelar: threading.Event | None = None):
    fim = time.monotonic() + prazo
    while True:
        if cancelar is not None and cancelar.is_set():
            raise Cancelado(diz("prazo.calculo_cancelado", "cálculo cancelado"))
        falta = fim - time.monotonic()
        if falta <= 0:
            return "prazo"
        try:
            linha = fila.get(timeout=min(falta, _FATIA) if cancelar is not None else falta)
            break
        except queue.Empty:
            continue
    if linha is None:
        return "fim"
    return json.loads(linha.decode("utf-8"))


class Trabalhadores:
    """Guarda um trabalhador já aberto (SymPy carregado) para o próximo cálculo: a carga do SymPy leva um ou dois
    segundos e não deve pesar em cada recálculo da janela. Cada trabalhador faz um cálculo só e é encerrado."""

    def __init__(self):
        self._reserva = None
        self.cancelar = threading.Event()  # ligado pelo pedido {"cancelar": id} do cálculo em andamento

    def pegar(self) -> tuple[subprocess.Popen, queue.Queue]:
        par = self._reserva or _abrir_trabalhador()
        self._reserva = None
        try:
            self._reserva = _abrir_trabalhador()
        except OSError:  # sem lugar para o de reserva, a conta de agora segue
            pass
        return par

    def fechar(self) -> None:
        if self._reserva:
            _encerrar(self._reserva[0])
            self._reserva = None


def _sem_tempo(saida: list, formulas: list, prazo_total: float) -> list[Resultado]:
    return saida + [Resultado(id=i, formula=f, erro=SEM_TEMPO.format(prazo_total)) for i, f in formulas[len(saida):]]


def calcular_com_prazo(formulas: list[tuple[str, str]], prazo: float = PRAZO_PADRAO,
                       trabalhadores: Trabalhadores | None = None,
                       prazo_total: float | None = PRAZO_FOLHA) -> list[Resultado]:
    demoradas: list[str] = []
    pesadas: set[str] = set()  # as que derrubaram o trabalhador, em geral ao bater no teto de memória (memoria.py)
    inicio = time.monotonic()
    cancelar = trabalhadores.cancelar if trabalhadores else None
    prontas: list[Resultado] = []  # as da volta anterior: se o tempo da folha acaba enquanto o trabalhador reabre, elas não se perdem

    def acabou(saida: list) -> list[Resultado]:
        return _sem_tempo(max(saida, prontas, key=len), formulas, prazo_total)
    fechou_ao_abrir = False
    while True:
        try:
            proc, fila = trabalhadores.pegar() if trabalhadores else _abrir_trabalhador()
        except OSError as e:  # o Windows negou o processo novo, em geral por falta de memória
            raise _fechou_ao_abrir() from e
        try:
            abrir = PRAZO_ABRIR
            if prazo_total is not None and demoradas:  # reabrir também gasta o tempo da folha
                abrir = min(PRAZO_ABRIR, max(0.0, prazo_total - (time.monotonic() - inicio)))
            pronto = _proxima(fila, abrir, cancelar)
            if pronto == "prazo" and abrir < PRAZO_ABRIR:
                return acabou([])
            if pronto == "prazo":
                raise MotorFalhou(DEMOROU_A_ABRIR.format(PRAZO_ABRIR))
            pedido = {"formulas": formulas, "demoradas": demoradas}
            try:
                if not isinstance(pronto, dict) or not pronto.get("pronto"):
                    raise OSError("fechou ao abrir")
                proc.stdin.write(json.dumps(pedido, ensure_ascii=False).encode("utf-8") + b"\n")
                proc.stdin.close()
            except OSError as e:  # fechou antes de receber a folha: mais uma tentativa, porque o de reserva pode ter caído parado
                if fechou_ao_abrir:
                    raise _fechou_ao_abrir() from e
                fechou_ao_abrir = True
                continue
            saida: list[Resultado] = []
            while len(saida) < len(formulas):
                espera = prazo
                if prazo_total is not None:
                    restante = prazo_total - (time.monotonic() - inicio)
                    if restante <= 0:
                        return acabou(saida)
                    espera = min(prazo, restante)
                item = _proxima(fila, espera, cancelar)
                if item == "prazo" and espera < prazo:  # acabou o tempo da folha, não o da região
                    return acabou(saida)
                if item == "prazo":
                    demoradas.append(formulas[len(saida)][0])
                    prontas = saida
                    break
                if item == "fim":
                    if formulas[len(saida)][0] in demoradas:
                        raise MotorFalhou(diz("prazo.motor_fechou_meio_calculo", "o motor fechou no meio do cálculo. Pode faltar memória no computador: feche outros programas e calcule de novo"))
                    pesadas.add(formulas[len(saida)][0])
                    demoradas.append(formulas[len(saida)][0])
                    prontas = saida
                    break
                r = Resultado(**item)
                if r.id in pesadas and r.erro == str(DEMOROU):
                    r.erro = memoria.PAROU
                saida.append(r)
            else:
                return saida
        finally:
            _encerrar(proc)


def trabalhar() -> int:
    """Lado do trabalhador: avisa que está pronto, lê um pedido e devolve uma linha por região."""
    from .calculo import calcular_regioes

    memoria.limitar()
    out = sys.stdout.buffer
    out.write(b'{"pronto": true}\n')
    out.flush()
    pedido = json.loads(sys.stdin.buffer.readline().decode("utf-8"))
    formulas = [tuple(f) for f in pedido["formulas"]]
    for r in calcular_regioes(formulas, frozenset(pedido.get("demoradas", []))):
        out.write(em_json(r.como_dict()).encode("utf-8") + b"\n")
        out.flush()
    return 0


__all__ = ["calcular_com_prazo", "trabalhar", "Trabalhadores", "PRAZO_PADRAO", "PRAZO_FOLHA", "DEMOROU", "MotorFalhou",
           "Cancelado"]
