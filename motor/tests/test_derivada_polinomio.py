# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A derivada de cos(40°)·x³ + sin(40°)·x² + … passava do prazo: depois de cada soma, a conta com x0 + h em letra perguntava ao SymPy se ela era zero, e ele procurava as raízes do polinômio.
A derivada segunda com um ângulo em graus, ou com sqrt(3) guardado num nome, era recusada."""
import math
import time

import pytest

from mc_motor.calculo import calcular_formulas

c, s, t35 = math.cos(math.radians(40)), math.sin(math.radians(40)), math.tan(math.radians(35))
PEDRA = ["y_0 := 2 [m]", "v_0 := 20 [m/s]", "g := 9,81 [m/s^2]", "y(t) := y_0 + v_0*sin(40°)*t - g*t^2/2"]


@pytest.mark.parametrize("linhas, certo", [
    (["derivada(cos(40°)*x^3 + sin(40°)*x^2 + tan(35°)*x + 3; x; 2) ="], 12 * c + 4 * s + t35),
    (["derivada(sqrt(2)*x^3 + sqrt(3)*x^2 + π*x + ln(2); x; 1,7) ="], 3 * 2**.5 * 1.7**2 + 3.4 * 3**.5 + math.pi),
    (["derivada(cos(40°)*x^5 - sqrt(7)*x^4 + sin(40°)*x^3 - ln(3)*x^2 + tan(35°)*x + 3; x; 2) ="], 80 * c - 32 * 7**.5 + 12 * s - 4 * math.log(3) + t35),
    (["derivada(1/(cos(40°)*x^3 + sin(40°)*x^2 + 3); x; 1) ="], -(3 * c + 2 * s) / (c + s + 3)**2),
    (["derivada(abs(cos(40°)*x^3 + sin(40°)*x^2 - 30); x; 2) ="], -12 * c - 4 * s), (["derivada(se(x > 0; cos(40°)*x^3 + sin(40°)*x^2; 0); x; 2) ="], 12 * c + 4 * s),
    ([*PEDRA, "derivada(y(t); t; 1,2 [s]) ="], 20 * s - 9.81 * 1.2), ([*PEDRA, "derivada(derivada(y(t); t; t); t; 1,2 [s]) ="], -9.81),
    (["derivada(derivada(cos(40°)*x^3 + sin(40°)*x^2; x; x); x; 2) ="], 12 * c + 2 * s), (["θ := 40 [°]", "derivada(derivada(sin(θ)*x^3; x; x); x; 2) ="], 12 * s),
    (["a := sqrt(3)", "derivada(derivada(a*x^3; x; x); x; 2) ="], 12 * 3**.5), (["a := (1 + sqrt(2))*π/3", "derivada(derivada(a*π^3; π; π); π; 2) ="], 4 * (1 + 2**.5) * math.pi),
    (["derivada(derivada(sin(x°); x; x); x; 30) ="], -.5 * (math.pi / 180)**2), (["derivada(integral(sin(40°)*t^2; t; 0; x); x; 2) ="], 4 * s)])
def test_responde_logo_e_sem_aviso(linhas, certo):
    antes = time.process_time()
    r = calcular_formulas([(str(i), f) for i, f in enumerate(linhas)])[-1]
    assert r.valor is not None and not r.aviso and abs(r.numero - certo) <= 1e-9 * abs(certo), (r.valor, r.erro, r.aviso)
    assert time.process_time() - antes < 3  # leva 0,1 s; levava de 4 a 100


@pytest.mark.parametrize("conta", ["derivada(cos(40°)*x^3 + sin(40°)*x^2 + 10^-12*sign(x - 2); x; 2) =", "derivada(sqrt(2)*x^3 + sqrt(3)*x^2 + 10^-9*abs(x - 2); x; 2) =", "derivada(abs(sqrt(2)*x^2 - 4*sqrt(2)); x; 2) =", "derivada(abs(x^2 - 3); x; sqrt(3)) =", "derivada(derivada(sin(40°)*abs(x)*x; x; x); x; 0) =",
                                   "derivada(derivada(sin(40°)*sqrt(x); x; x); x; 0) ="])
def test_salto_e_bico_continuam_recusados(conta):
    assert calcular_formulas([("0", conta)])[0].valor is None
