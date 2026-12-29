# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O trabalhador que não abre, que demora a abrir ou que cai: a resposta diz o motivo, e não "erro interno"."""
import io
import json
import queue
import subprocess
import sys

import pytest

from mc_motor import cli, prazo as P

PRONTO = b'{"pronto": true}\n'
LINHA = json.dumps({"id": "a", "formula": "1+1=", "valor": "2"}).encode() + b"\n"


class _Proc:
    def __init__(self, cai=False):
        self.stdin, self.cai, self.mortos = self, cai, 0

    def write(self, _):
        if self.cai:
            raise BrokenPipeError

    def close(self):
        pass

    def kill(self):
        self.mortos += 1

    def wait(self, _):
        pass


def _abrir(monkeypatch, *vezes):
    """Cada vez: as linhas que o trabalhador manda (None = fechou), ou um erro ao criar o processo."""
    abertos, fila_de_vezes = [], iter(vezes)

    def abrir():
        vez = next(fila_de_vezes)
        if isinstance(vez, Exception):
            raise vez
        fila = queue.Queue()
        for x in vez:
            fila.put(x)
        abertos.append(_Proc(cai=vez == [PRONTO, None]))
        return abertos[-1], fila
    monkeypatch.setattr(P, "_abrir_trabalhador", abrir)
    return abertos


@pytest.mark.parametrize("primeira", [[None], [PRONTO, None]])
def test_fechou_ao_abrir_tenta_mais_uma_vez(monkeypatch, primeira):
    abertos = _abrir(monkeypatch, primeira, [PRONTO, LINHA])
    assert [r.valor for r in P.calcular_com_prazo([("a", "1+1=")])] == ["2"]
    assert len(abertos) == 2 and all(p.mortos for p in abertos)


@pytest.mark.parametrize("vezes, diz", [([[None], [None]], "não abriu. Pode faltar memória"), ([OSError(1455, "arquivo de paginação")], "não abriu. Pode faltar memória"),
                                        ([[PRONTO, None], [PRONTO, None]], "não abriu. Pode faltar memória")])
def test_nao_abriu_diz_o_que_fazer(monkeypatch, vezes, diz):
    _abrir(monkeypatch, *vezes)
    with pytest.raises(P.MotorFalhou, match=diz):
        P.calcular_com_prazo([("a", "1+1=")])


def test_demorou_a_abrir_fala_do_computador_ocupado(monkeypatch):
    monkeypatch.setattr(P, "PRAZO_ABRIR", 0.2)
    _abrir(monkeypatch, [])
    with pytest.raises(P.MotorFalhou, match=r"passou de 0\.2 s para abrir. O computador pode estar ocupado"):
        P.calcular_com_prazo([("a", "1+1=")])


def test_sem_o_de_reserva_a_conta_segue(monkeypatch):
    _abrir(monkeypatch, [PRONTO, LINHA], OSError(1455, "arquivo de paginação"))
    assert [r.valor for r in P.calcular_com_prazo([("a", "1+1=")], trabalhadores=P.Trabalhadores())] == ["2"]


def test_a_janela_recebe_o_motivo_com_o_codigo(monkeypatch):
    """O pedido da janela, com o trabalhador fechando toda vez; depois, o motor segue aberto."""
    abrir = subprocess.Popen
    monkeypatch.setattr(P.subprocess, "Popen", lambda comando, **k: abrir([sys.executable, "-c", "raise SystemExit(3)"], **k))
    pedidos = [{"id": 1, "regioes": [{"id": "a", "x": 1, "y": 1, "latex": "1+1="}]}, {"id": 2, "constantes": True}]
    saida = io.BytesIO()
    monkeypatch.setattr(sys, "stdin", type("E", (), {"buffer": io.BytesIO(b"".join(json.dumps(p).encode() + b"\n" for p in pedidos))})())
    monkeypatch.setattr(sys, "stdout", type("S", (), {"buffer": saida})())
    cli.servir(35)
    r = [json.loads(x) for x in saida.getvalue().splitlines()]
    assert "Pode faltar memória" in r[0]["erro_arquivo"] and "interno" not in r[0]["erro_arquivo"]
    assert "prazo.nao_motor_abriu" in json.dumps(r[0]["erro_arquivo_partes"]) and r[1]["constantes"]
