# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A raiz e o polo na mesma casa da malha do resolver: a função troca de sinal duas vezes ali, e a raiz do lado do chute ficava escondida."""
import math

import pytest

from mc_motor import confirmar, dominio, raiz
from mc_motor.calculo import calcular_formulas

CERTO = (-50 + math.sqrt(3300)) / 8  # 4x² + 50x − 50 = 0


def ultima(*formulas):
    return calcular_formulas([(str(i), f) for i, f in enumerate(formulas)])[-1]


@pytest.mark.parametrize("linhas, certo", [
    (["resolver(4*x^2/(1 - x) = 50; x; 0,3) ="], CERTO), (["resolver(4*x^2/(1 - x) = 50; x; 0,5) ="], CERTO), (["resolver(4*x^2*(1 - x)^(-1) = 50; x; 0,3) ="], CERTO),
    (["K := 50", "g(z; k) := 4*z^2/(k - z)", "resolver(g(x; 1) = K; x; 0,3) ="], CERTO), (["resolver(4*x^2/(1 - x) = 4000; x; 0,3) ="], (-1000 + math.sqrt(1004000)) / 2),
    (["resolver(9*x^2/(1 - x) = 20; x; 0,17) ="], (-20 + math.sqrt(1120)) / 18),
    (["resolver(x^2/((0,2 - x)*(1 - x)) = 50; x; 0,15) ="], (60 - math.sqrt(1640)) / 98),
    (["resolver(4 [m]*x^2/(3 [m] - x) = 500 [m^2]; x; 0,7 [m]) ="], (-500 + math.sqrt(274000)) / 8)])
def test_a_raiz_do_lado_do_chute(linhas, certo):
    """Num computador ocupado, a conferência pode ficar sem tempo e dizer isso. O valor é o mesmo."""
    r = ultima(*linhas)
    assert r.valor is not None and abs(r.numero - certo) < 1e-12 * certo and r.aviso in (None, confirmar.SEM_TEMPO), (r.valor, r.aviso, r.erro)


@pytest.mark.parametrize("conta", ["resolver(x/(1 - x) = -1; x; 0,3) =", "resolver(1/(1 - x) = 0; x; 0,3) =", "resolver(1/(x - 1)^2 + 1 = 0; x; 0,3) =", "resolver(1/(x - 1) + x = 2,1; x; 0,3) ="])
def test_o_polo_nao_e_raiz(conta):
    assert ultima(conta).valor is None


def test_a_raiz_do_outro_lado_nunca_sai_calada(monkeypatch):
    """Se a conferência não alcança a raiz que o motor achou, o valor dela aparece com o aviso de sempre."""
    de_sempre = raiz._junto_do_polo
    monkeypatch.setattr(raiz, "_junto_do_polo", lambda *a: iter(()) if dominio.nivel.get() else de_sempre(*a))
    r = ultima("resolver(4*x^2/(1 - x) = 50; x; 0,3) =")
    assert r.valor is None or r.numero > 0 or r.aviso == raiz.OUTRO_SINAL, (r.valor, r.aviso)
