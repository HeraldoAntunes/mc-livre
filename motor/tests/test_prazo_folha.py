# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Auditoria, achado 14: a folha inteira tem prazo, além do prazo de cada região. Trabalhador simulado (fila de
linhas JSON com atrasos previsíveis), sem SymPy."""
import json
import queue
import time

from mc_motor import prazo as P
from mc_motor.calculo import DEMOROU


class _Proc:
    def __init__(self):
        self.stdin = self
        self.mortos = 0

    def write(self, dados):
        pass

    def close(self):
        pass

    def kill(self):
        self.mortos += 1

    def wait(self, _):
        pass


def _trabalhador_que_trava_depois_de(n_prontas: int, procs: list):
    """Cada trabalhador avisa que está pronto, responde n_prontas regiões e depois não responde mais."""
    def abrir():
        fila = queue.Queue()
        fila.put(b'{"pronto": true}\n')
        for k in range(n_prontas):
            fila.put(json.dumps({"id": f"r{k}", "formula": "x := 1", "tipo": "definicao"}).encode() + b"\n")
        proc = _Proc()
        procs.append(proc)
        return proc, fila
    return abrir


FORMULAS = [(f"r{k}", "x := 1") for k in range(5)]


def test_14_a_folha_para_no_prazo_total(monkeypatch):
    procs = []
    monkeypatch.setattr(P, "_abrir_trabalhador", _trabalhador_que_trava_depois_de(2, procs))
    t0 = time.monotonic()
    saida = P.calcular_com_prazo(FORMULAS, prazo=0.4, prazo_total=1.0)
    gasto = time.monotonic() - t0
    assert 0.9 < gasto < 2.0  # sem o total: 0,4 s por região travada, mais as voltas
    assert [r.id for r in saida] == [f"r{k}" for k in range(5)]
    assert all(r.erro is None for r in saida[:2])
    assert all("tempo total de cálculo (1 s)" in r.erro for r in saida[2:])
    assert procs and all(p.mortos for p in procs)  # nenhum trabalhador fica para trás


def test_14_regiao_demorada_dentro_do_total_segue_como_antes(monkeypatch):
    """Com tempo de sobra, a região que passa do prazo dela é marcada e a volta seguinte calcula as outras."""
    procs = []
    feitas = iter([2, 5])  # a primeira volta trava na r2; a segunda (com r2 demorada) responde tudo
    def abrir():
        fila = queue.Queue()
        fila.put(b'{"pronto": true}\n')
        n = next(feitas)
        for k in range(n):
            erro = DEMOROU if (n == 5 and k == 2) else None
            fila.put(json.dumps({"id": f"r{k}", "formula": "x := 1", "erro": erro}).encode() + b"\n")
        proc = _Proc()
        procs.append(proc)
        return proc, fila
    monkeypatch.setattr(P, "_abrir_trabalhador", abrir)
    saida = P.calcular_com_prazo(FORMULAS, prazo=0.3, prazo_total=30)
    assert [r.erro for r in saida] == [None, None, DEMOROU, None, None]
    assert len(procs) == 2


def test_14_sem_prazo_total_fica_o_comportamento_antigo(monkeypatch):
    procs = []
    feitas = iter([1, 5])
    def abrir():
        fila = queue.Queue()
        fila.put(b'{"pronto": true}\n')
        for k in range(next(feitas)):
            fila.put(json.dumps({"id": f"r{k}", "formula": "x := 1"}).encode() + b"\n")
        procs.append(_Proc())
        return procs[-1], fila
    monkeypatch.setattr(P, "_abrir_trabalhador", abrir)
    assert len(P.calcular_com_prazo(FORMULAS, prazo=0.2, prazo_total=None)) == 5


def test_reabrir_o_trabalhador_nao_passa_do_prazo_da_folha_nem_perde_o_que_ja_saiu(monkeypatch):
    """Com o computador ocupado, reabrir leva segundos. A janela encerra o motor aos 120 s: a folha tem de responder antes, com as contas de cima."""
    abertos = []

    def abrir():
        fila = queue.Queue()
        proc = _Proc()
        abertos.append(proc)
        if len(abertos) == 1:  # o segundo nunca fica pronto
            fila.put(b'{"pronto": true}\n')
            for k in range(2):
                fila.put(json.dumps({"id": f"r{k}", "formula": "x := 1"}).encode() + b"\n")
        return proc, fila
    monkeypatch.setattr(P, "_abrir_trabalhador", abrir)
    t0 = time.monotonic()
    saida = P.calcular_com_prazo(FORMULAS, prazo=0.3, prazo_total=1.0)
    assert time.monotonic() - t0 < 2.0
    assert [r.id for r in saida] == [f"r{k}" for k in range(5)] and all(r.erro is None for r in saida[:2])
    assert all("tempo total de cálculo (1 s)" in r.erro for r in saida[2:]) and all(p.mortos for p in abertos)
