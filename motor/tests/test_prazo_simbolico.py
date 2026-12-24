# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Auditoria, achado 15: a conta simbólica que passa do prazo é interrompida. A que não para (uma espera ou uma operação única em C) fica
rodando, mas nunca duas ao mesmo tempo: a seguinte espera a abandonada dentro do próprio prazo, ou sai com DEMOROU sem começar."""
import threading
import time

import pytest

from mc_motor import simbolico as S
from mc_motor.calculo import DEMOROU, ErroDeCalculo


@pytest.fixture(autouse=True)
def _limpa():
    S._abandonada = None
    yield
    if S._abandonada is not None:
        S._abandonada.join(5)
    S._abandonada = None


def test_15_conta_seguinte_nao_disputa_com_a_abandonada():
    solta = threading.Event()
    with pytest.raises(ErroDeCalculo, match=DEMOROU):
        S.com_prazo(lambda: solta.wait(5), prazo=0.1)
    comecou = []
    with pytest.raises(ErroDeCalculo, match=DEMOROU):  # a abandonada ainda roda: a nova nem começa
        S.com_prazo(lambda: comecou.append(1), prazo=0.2)
    assert comecou == []
    solta.set()
    assert S.com_prazo(lambda: 42, prazo=1) == 42  # a abandonada terminou: volta ao normal
    assert S._abandonada is None


def test_15_espera_a_abandonada_dentro_do_proprio_prazo():
    with pytest.raises(ErroDeCalculo, match=DEMOROU):
        S.com_prazo(lambda: time.sleep(0.3), prazo=0.05)
    t0 = time.monotonic()
    assert S.com_prazo(lambda: "ok", prazo=2) == "ok"
    assert time.monotonic() - t0 < 1.5


def test_15_conta_rapida_nao_muda():
    assert S.com_prazo(lambda: 1 + 1) == 2
    with pytest.raises(ZeroDivisionError):
        S.com_prazo(lambda: 1 / 0)


def test_a_conta_que_passou_do_prazo_nao_leva_as_seguintes():
    """Uma integral com seta difícil fazia derivada(x^3; x) → de baixo dizer que demorou demais."""
    import mpmath
    from mc_motor import calculo as C
    precisao, orcamento = mpmath.mp.prec, C.ORCAMENTO_NUMERICO

    def longa():
        with mpmath.workdps(77):
            while True:
                try:
                    sum(range(100))
                except Exception:  # como faz o SymPy no caminho
                    pass
    for _ in range(3):
        with pytest.raises(ErroDeCalculo, match=DEMOROU):
            S.com_prazo(longa, prazo=0.1)
        assert S._abandonada is None and (mpmath.mp.prec, C.ORCAMENTO_NUMERICO) == (precisao, orcamento)
        t0 = time.monotonic()
        assert S.com_prazo(lambda: 42, prazo=1) == 42 and time.monotonic() - t0 < 0.5


def test_na_folha_so_a_dificil_e_recusada(monkeypatch):
    from mc_motor.calculo import calcular_formulas
    monkeypatch.setattr(S, "PRAZO", 2.0)
    r = calcular_formulas([("a", "integral(sqrt(46-x^2)*atan(1/(x+3)); x; 1; 6) →"), ("b", "integral(cos(x); x; 0; 4) →"), ("c", "derivada(x^3; x) →")])
    assert r[0].erro and [q.valor for q in r[1:]] == ["sin(4)", "3 * x^2"]
