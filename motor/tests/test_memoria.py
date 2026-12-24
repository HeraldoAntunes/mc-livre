# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O processo que calcula tem teto de memória: a conta que pede memória sem fim é recusada, e o computador da pessoa segue."""
import subprocess
import sys
from pathlib import Path

import pytest

from mc_motor import memoria, prazo

MOTOR = Path(prazo.__file__).parents[1]
so_windows = pytest.mark.skipif(sys.platform != "win32", reason="Job Object é do Windows")


def _rodar(codigo):
    return subprocess.run([sys.executable, "-c", codigo], cwd=MOTOR, capture_output=True, text=True, timeout=60)


@so_windows
def test_o_teto_nega_e_o_processo_segue():
    r = _rodar("from mc_motor import memoria\nassert memoria.limitar(300 * 1024**2)\nx = []\ntry:\n    while len(x) < 100: x.append(bytearray(10 * 1024**2))\n    print('passou')\nexcept MemoryError:\n    n = len(x); x = None; print('negado', n < 40)")
    assert r.stdout.split() == ["negado", "True"], r


@so_windows
def test_a_linha_pesada_e_recusada_e_as_outras_calculam(monkeypatch):
    """O trabalhador de verdade, com um teto baixo e uma conta trocada por outra que pede memória sem parar."""
    codigo = ("import sys; from mc_motor import memoria, prazo, calculo as C\n"
              "limitar, de_antes = memoria.limitar, C.avaliar_grandeza\nmemoria.limitar = lambda: limitar(500 * 1024**2)\n"
              "def avaliar(no, *a, **k):\n    if getattr(no, 'nome', '') == 'pesada':\n        x = []\n        while True: x.append(bytearray(10 * 1024**2))\n    return de_antes(no, *a, **k)\n"
              "C.avaliar_grandeza = avaliar\nsys.exit(prazo.trabalhar())")
    abrir = subprocess.Popen
    monkeypatch.setattr(prazo.subprocess, "Popen", lambda comando, **k: abrir([sys.executable, "-c", codigo], **k))
    r = prazo.calcular_com_prazo([("a", "2+3 ="), ("b", "pesada + 1 ="), ("c", "2*3 =")])
    assert [x.valor for x in r] == ["5", None, "6"] and r[1].erro == memoria.MEMORIA, r


def test_o_trabalhador_que_cai_nao_leva_a_folha(monkeypatch):
    codigo = ("import os, sys; from mc_motor import prazo, calculo as C\nde_antes = C.avaliar_grandeza\n"
              "def avaliar(no, *a, **k):\n    if getattr(no, 'nome', '') == 'pesada': os._exit(3)\n    return de_antes(no, *a, **k)\nC.avaliar_grandeza = avaliar\nsys.exit(prazo.trabalhar())")
    abrir = subprocess.Popen
    monkeypatch.setattr(prazo.subprocess, "Popen", lambda comando, **k: abrir([sys.executable, "-c", codigo], **k))
    r = prazo.calcular_com_prazo([("a", "2+3 ="), ("b", "pesada + 1 ="), ("c", "2*3 =")])
    assert [x.valor for x in r] == ["5", None, "6"] and r[1].erro == memoria.PAROU, r
