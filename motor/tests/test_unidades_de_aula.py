# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Hectare, °C dentro de unidade composta (o calor específico do livro) e a recusa do rpm, que mostra as duas saídas. E a derivada da raiz cúbica com a seta."""
import pytest

from mc_motor.calculo import calcular_formulas

CALOR = ("m := 200 [g]", "c := 4,186 [J/(g*°C)]", "T_1 := 25 [°C]", "T_2 := 80 [°C]")


def ultima(*linhas):
    return calcular_formulas([(str(i), x) for i, x in enumerate(linhas)])[-1]


@pytest.mark.parametrize("linhas, valor, unidade", [
    (["5 [ha] = [m^2]"], "50000", "m^2"), (["25000 [m^2] = [ha]"], "2,5", "ha"), (["3 [t/ha]*2 [ha] = [kg]"], "6000", "kg"), (["ha := 3", "2 [ha] + ha*1 [m^2] = [m^2]"], "20003", "m^2"),
    (["rpm := 1750", "2*π*rpm/60 ="], "183,2595715", None), ([*CALOR, "m*c*(T_2 - T_1) = [kJ]"], "46,046", "kJ"), ([*CALOR, "c = [J/(kg*K)]"], "4186", "J/(kg*K)"), ([*CALOR, "c = [J/(g*°C)]"], "4,186", "J/(g*°C)"),
    (["12 [W/(m^2*°C)]*2 [m^2]*(80 [°C] - 20 [°C]) ="], "1440", "W"), (["(12*10^-6) [1/°C]*10 [m]*(40 [°C] - 10 [°C]) = [mm]"], "3,6", "mm"), (["0,5 [°C/W]*100 [W] ="], "50", "K"), (["0,5 [°C/W]*100 [W] + 25 [°C] ="], "75", "°C"),
    (["5 [J/(g*°C)]*2 [g] →"], "10 [J/K]", None), (["20 [°C] = [K]"], "293,15", "K")])
def test_o_valor_do_livro(linhas, valor, unidade):
    r = ultima(*linhas)
    assert (r.valor, r.unidade, r.aviso) == (valor, unidade, None)


def test_o_celsius_composto_vale_como_o_kelvin():
    for u in ("J/(g*{})", "kJ/(kg*{})", "W/(m^2*{})", "1/{}", "{}/W", "V/{}", "J/(mol*{})", "W/(m*{})"):
        a, b = (ultima(f"7,3 [{u.format(t)}] =") for t in ("°C", "K"))
        assert a.valor is not None and (a.valor, a.unidade, a.aviso) == (b.valor, b.unidade, b.aviso)


def test_a_temperatura_absoluta_no_produto_continua_com_aviso():
    r = ultima(*CALOR, "m*c*T_2 = [kJ]")
    assert r.valor == "295,65718" and r.aviso == "temperatura em °C convertida para kelvin"
    assert "Se é uma diferença, peça em [Δ°C]" in ultima("0,5 [°C/W]*100 [W] = [°C]").aviso and ultima("0,5 [°C/W]*100 [W] = [Δ°C]").valor == "50"


@pytest.mark.parametrize("linha", ["n := 1750 [rpm]", "188 [rad/s] = [rpm]", "n := 3 [RPM]"])
def test_rpm_recusa_e_mostra_as_duas_saidas(linha):
    r = ultima(linha)
    assert r.valor is None and "(1750*2*π/60) [rad/s]" in r.aviso and "(1750/60) [Hz]" in r.aviso


def test_as_duas_saidas_do_rpm_respondem():
    assert ultima("ω := (1750*2*π/60) [rad/s]", "10 [N*m]*ω = [W]").valor == "1832,595715" and ultima("(1750/60) [Hz] =").valor == "29,16666667"


@pytest.mark.parametrize("linha, certo", [("derivada(root(x; 3); x; 8) →", "1 / 12"), ("derivada(root(x; 3); x; -8) →", "1 / 12"), ("derivada(root(x^2+1; 3); x; 1) →", "root(2; 3) / 3"), ("derivada(root(x; 5)*x; x; 32) →", "12 / 5"),
                                          ("derivada(abs(x); x; -3) →", "-1"), ("derivada(root(x; 3); x; 0) →", None), ("derivada(abs(x); x; 0) →", None)])
def test_derivada_da_raiz_de_indice_impar_com_a_seta(linha, certo):
    assert ultima(linha).valor == certo
