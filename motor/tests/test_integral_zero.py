# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""25ª auditoria: a integral de um seno num período inteiro vale zero, e era recusada porque as duas contas davam 10⁻⁷⁴ e 10⁻³³. Quem decide é a expressão exata; a área pequena
de verdade continua como é."""
import math

import pytest

from mc_motor.calculo import calcular_formulas

REDE = ["f := 60 [Hz]", "T := 1/f", "T_5 := 20 [ms]", "V := 311 [V]", "I := 10 [A]"]


def ultima(*formulas):
    return calcular_formulas([(str(i), f) for i, f in enumerate(formulas)])[-1]


@pytest.mark.parametrize("conta", ["sin(2*π*t); t; 0; 1", "sin(2*π*t)*sin(4*π*t); t; 0; 1", "sin(3*π*t)*sin(5*π*t); t; 0; 2", "sin(2*π*t)*cos(2*π*t); t; 0; 1", "sin(π*x); x; 0; 2", "cos(π*x); x; 0; 1", "sin(20*π*t); t; 0; 1", "sin(2*π*t)^3; t; 0; 1",
                                   "sin(x); x; 0; 2*π", "cos(2*π*t); t; 0; 1", "sin(π*x); x; -1; 1", "x^3-x; x; -1; 1", "sin(2*π*t+1); t; 0; 1", "cos(2*π*t)*cos(6*π*t); t; 0; 1", "sin(2*π*t); t; 1; 0"])
@pytest.mark.parametrize("sinal", ["=", "→"])
def test_vale_zero(conta, sinal):
    r = ultima(f"integral({conta}) {sinal}")
    assert r.valor == "0" and r.aviso is None, (r.valor, r.erro)


@pytest.mark.parametrize("conta", ["integral(sin(2*π*f*t); t; 0; T) =", "integral(V*sin(2*π*50 [Hz]*t); t; 0; T_5) = [V*s]", "1/T*integral(V*sin(2*π*f*t)*I*cos(2*π*f*t); t; 0; T) = [W]", "integral(sin(2*π*f*t); t; 0; T) == 0 [s] ="])
def test_com_unidade(conta):
    assert ultima(*REDE, conta).valor == ("1" if "==" in conta else "0")


@pytest.mark.parametrize("conta, certo", [("sin(2*π*t)+10^-25; t; 0; 1", 1e-25), ("sin(2*π*t)+10^-35; t; 0; 1", 1e-35), ("sin(2*π*t)*sin(4*π*t)+10^-30; t; 0; 1", 1e-30), ("10^-40; x; 0; 1", 1e-40), ("10^-40*sin(x); x; 0; 1", 1e-40 * (1 - math.cos(1))),
                                          ("exp(-x^2); x; 9; 12", 3.6663489252133877e-37), ("exp(-(1000*(x-1/3))^2); x; 0; 1", math.sqrt(math.pi) / 1000), ("sin(2*π*t); t; 0; 0,3", 0.20833652524606863)])
def test_a_area_pequena_de_verdade_nao_vira_zero(conta, certo):
    r = ultima(f"integral({conta}) =")
    assert r.valor is not None and abs(float(r.preciso) - certo) <= 1e-9 * certo, (r.valor, r.erro)
