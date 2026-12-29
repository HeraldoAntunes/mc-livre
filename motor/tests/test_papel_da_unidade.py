# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Unidades que o SI mede igual e que não se trocam. 60 Hz são 2π·60 = 376,99 rad/s, e não 60 rad/s; 3 kW e 4 kvar dão 5 kVA (raiz de 3² + 4²), e não 7. As duas saíam sem aviso."""
import pytest

from mc_motor import unidades as U
from mc_motor.calculo import calcular_formulas

PREPARO = ["f := 60 [Hz]", "w := 377 [rad/s]", "P := 3 [kW]", "Q := 4 [kvar]", "S := 5 [kVA]"]


def _conta(formula):
    return calcular_formulas([(f"r{k}", t) for k, t in enumerate(PREPARO + [formula])])[-1]


@pytest.mark.parametrize("formula", ["f = [rad/s]", "w = [Hz]", "f = [krad/s]", "2 [kHz] = [°/s]", "f == 60 [rad/s] =", "f < w =", "f + w =", "w - f =", "max(f; w) =", "se(f > w; 1; 2) =", "f+f = [rad/s]"])
def test_hertz_e_radiano_por_segundo_nao_se_trocam(formula):
    r = _conta(formula)
    assert r.valor is None and r.aviso.startswith(U.CICLO_E_RADIANO)


@pytest.mark.parametrize("formula, valor", [("2*π*f = [rad/s]", "376,9911184"), ("w/(2*π) = [Hz]", "60,00141355"), ("6,28*f = [rad/s]", "376,8"), ("1/(0,02 [s]) = [Hz]", "50"), ("w = [°/s]", "21600,50888"),
                                            ("f = [1/s]", "60"), ("f = [kHz]", "0,06"), ("f + 10 [Hz] = [Hz]", "70"), ("f > 50 [Hz] =", "1"), ("w > 300 [1/s] =", "1")])
def test_a_conta_com_o_2_pi_continua(formula, valor):
    r = _conta(formula)
    assert (r.valor, r.aviso, r.erro) == (valor, None, None)


@pytest.mark.parametrize("formula, valor", [("P + Q = [kVA]", "7"), ("P - Q = [kW]", "-1"), ("S + P = [kVA]", "8")])
def test_potencias_somadas_direto_avisam(formula, valor):
    r = _conta(formula)
    assert r.valor == valor and U.AVISO_POTENCIAS in r.aviso


@pytest.mark.parametrize("formula, valor", [("sqrt(P^2+Q^2) = [kVA]", "5"), ("P + 1 [cv] = [W]", "3735,49875"), ("Q + 1 [kvar] = [kvar]", "5"), ("P = [kvar]", "3"), ("abs(P+i*Q) = [kVA]", "5"), ("S*0,6 + P = [kW]", "6"), ("P + 10 [V]*2 [A] = [W]", "3020")])
def test_o_que_combina_segue_sem_aviso(formula, valor):
    r = _conta(formula)
    assert (r.valor, r.aviso, r.erro) == (valor, None, None)
