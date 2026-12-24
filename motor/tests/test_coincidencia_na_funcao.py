# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O número s passa de 1 por 1,4e-77 e entra na folha como 1, "coincide sem prova". O zero de ln(s) ou de sin(π·s) sai dessa coincidência, e a linha diz."""
import pytest

from mc_motor import confirmar as K
from mc_motor.calculo import calcular_formulas

S = "s := sum(k; -∞; ∞; exp(-k^2/18)/(3*sqrt(2*π)))"


def ultima(*linhas):
    return calcular_formulas([("s", S), *((str(i), x) for i, x in enumerate(linhas))])[-1]


@pytest.mark.parametrize("conta", ["ln(s)", "ln(s)*10^77", "log(s)", "log2(s)*10^77", "log(s; 3)", "acosh(s)*10^38", "acos(s)", "asin(s)", "sin(π*s)*10^77", "sen(π*s)", "cos(s*π/2)*10^77", "tan(s*π)", "tan(180°*s)",
                                   "lim(ln(s)/x; x; 0)", "lim(ln(s)*x; x; 2)", "lim((1 - s*cos(x))/x^2; x; 0)"])
def test_o_zero_da_coincidencia_avisa(conta):
    r = ultima(f"{conta} =")
    assert r.valor is not None and K.COINCIDEM in (r.aviso or ""), (r.valor, r.aviso, r.erro)


def test_a_funcao_da_folha_e_o_nome_levam_o_aviso():
    assert K.COINCIDEM in ultima("f(x) := ln(x)", "f(s) =").aviso
    assert ultima("a := ln(s)", "a*10^77 =").aviso == K.VEM_DE_COINCIDEM


@pytest.mark.parametrize("conta", ["ln(2*s)", "exp(s)", "sqrt(s)", "sin(s)", "cos(π*s)", "atan(s)", "abs(s)", "arg(s)", "Im(s)", "max(s; 3)", "lim(s*x; x; 2)", "lim(s*x; x; 0)"])
def test_sem_apoio_nao_avisa(conta):
    r = ultima(f"{conta} =")
    assert r.valor is not None and r.aviso is None, (r.valor, r.aviso, r.erro)


@pytest.mark.parametrize("conta", ["ln(1)", "ln(2,5)", "log(1)", "sin(π)", "sin(π*2)", "tan(π)", "cos(π/2)", "sin(180°)", "acos(1)", "asin(1)", "acosh(1)", "ln(integral(2*x; x; 0; 1))", "ln(integral(exp(-x); x; 0; ∞))",
                                   "sin(π*integral(3*x^2; x; 0; 2))", "ln(sum(k; 1; ∞; 1/2^k))", "ln(derivada(x^2; x; 1/2))", "ln(resolver(x^2 = 1; x; 2))", "lim(sin(x)/x; x; 0)", "lim(ln(x)/x; x; ∞)",
                                   "ln(sin(1)^2 + cos(1)^2)"])
def test_dado_de_aula_nao_ganha_aviso(conta):
    r = ultima(f"{conta} =")
    assert r.valor is not None and r.aviso is None, (r.valor, r.aviso, r.erro)
