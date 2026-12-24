# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Auditoria, achado 14: o botão "Cancelar" da tela. O pedido {"cancelar": id} encerra o trabalhador da conta em
andamento; a conta responde {"id", "cancelado": true} e o motor continua aberto para a próxima."""
import json
import queue
import subprocess
import sys
import threading
import time

import pytest

from mc_motor import prazo as P

LENTA = r"\sum_{k=1}^{99999}k^{k}="  # passa dos 10 s da região se ninguém cancelar


def test_14_cancelar_encerra_o_trabalhador_simulado(monkeypatch):
    procs = []

    class _Proc:
        def __init__(self):
            self.stdin = self
            self.mortos = 0

        def write(self, _):
            pass

        def close(self):
            pass

        def kill(self):
            self.mortos += 1

        def wait(self, _):
            pass

    def abrir():
        fila = queue.Queue()
        fila.put(b'{"pronto": true}\n')  # e nunca responde a região
        procs.append(_Proc())
        return procs[-1], fila

    monkeypatch.setattr(P, "_abrir_trabalhador", abrir)
    t = P.Trabalhadores()
    threading.Timer(0.3, t.cancelar.set).start()
    inicio = time.monotonic()
    with pytest.raises(P.Cancelado):
        P.calcular_com_prazo([("a", "x := 1")], prazo=5, trabalhadores=t)
    assert time.monotonic() - inicio < 2
    assert procs[0].mortos  # o trabalhador da conta foi encerrado


def test_14_servir_cancela_e_segue():
    p = subprocess.Popen([sys.executable, "-m", "mc_motor", "servir"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL)

    def enviar(o):
        p.stdin.write((json.dumps(o) + "\n").encode())
        p.stdin.flush()

    def ler():
        return json.loads(p.stdout.readline())

    try:
        enviar({"id": 1, "constantes": True})
        ler()
        inicio = time.monotonic()
        enviar({"id": 2, "regioes": [{"id": "a", "x": 10, "y": 10, "latex": LENTA}]})
        time.sleep(1.0)
        enviar({"cancelar": 2})
        r = ler()
        assert r == {"id": 2, "cancelado": True}
        assert time.monotonic() - inicio < 6  # bem antes dos 10 s da região
        enviar({"cancelar": 2})  # cancelar atrasado de um pedido já respondido: ignorado, sem resposta
        enviar({"id": 3, "regioes": [{"id": "a", "x": 10, "y": 10, "latex": "1+1="}]})
        r = ler()
        assert r["id"] == 3 and r["resultado"]["blocos"][0]["valor"] == "2"
    finally:
        p.stdin.close()
        p.wait(20)


SERRA = r"\int_0^1\left(x-\frac{\operatorname{floor}\left(7x\right)}{7}\right)\mathrm{d}x="  # 10 s do orçamento


def test_d_edicao_durante_a_serra_cancela_e_a_folha_nova_chega_logo():
    """Opção D, o lado do motor: a tela manda o cancelar da conta da serra e logo o pedido da folha nova
    (web/src/folha.ts, ContaDaTela). A conta velha responde "cancelado" e a nova chega bem antes dos 10 s."""
    p = subprocess.Popen([sys.executable, "-m", "mc_motor", "servir"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL)

    def enviar(o):
        p.stdin.write((json.dumps(o) + "\n").encode())
        p.stdin.flush()

    def ler():
        return json.loads(p.stdout.readline())

    try:
        enviar({"id": 1, "constantes": True})
        ler()
        enviar({"id": 2, "regioes": [{"id": "a", "x": 10, "y": 10, "latex": "a:=2"},
                                     {"id": "s", "x": 10, "y": 30, "latex": SERRA}]})
        time.sleep(1.0)
        edicao = time.monotonic()
        enviar({"cancelar": 2})
        enviar({"id": 3, "regioes": [{"id": "a", "x": 10, "y": 10, "latex": "a:=3"},
                                     {"id": "b", "x": 10, "y": 30, "latex": "a+1="}]})
        assert ler() == {"id": 2, "cancelado": True}
        r = ler()
        espera = time.monotonic() - edicao
        assert r["id"] == 3 and r["resultado"]["blocos"][1]["valor"] == "4"
        assert espera < 5, f"a folha nova levou {espera:.1f} s depois da edição"
    finally:
        p.stdin.close()
        p.wait(20)
