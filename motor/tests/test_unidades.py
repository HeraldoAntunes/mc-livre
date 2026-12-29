# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""unidades, conversão, prefixos, constantes e a conferência de dimensão.
Fontes: NIST SP 811 (2008), apêndice B (fatores); SI, 9ª edição (BIPM, 2019); CODATA 2022 (constantes).
"""
import random

import pytest
import sympy as sp

from mc_motor import unidades as U
from mc_motor.calculo import calcular_formulas


def _r(texto):
    return calcular_formulas([("b", texto)])[0]


@pytest.mark.parametrize("texto, valor, unidade", [
    # NIST SP 811, apêndice B (fatores exatos)
    ("1 [in] = [m]", "0,0254", "m"), ("1 [ft] = [m]", "0,3048", "m"), ("1 [mi] = [m]", "1609,344", "m"),
    ("1 [lb] = [kg]", "0,45359237", "kg"), ("1 [lbf] = [N]", "4,448221615", "N"), ("1 [atm] = [Pa]", "101325", "Pa"),
    ("1 [bar] = [kPa]", "100", "kPa"), ("1 [cal] = [J]", "4,184", "J"), ("1 [kWh] = [MJ]", "3,6", "MJ"),
    ("1 [eV] = [J]", "1,602176634e-19", "J"), ("1 [L] = [m^3]", "0,001", "m^3"), ("1 [h] = [s]", "3600", "s"),
    ("1 [psi] = [kPa]", "6,894757293", "kPa"), ("1 [kgf] = [N]", "9,80665", "N"),
    # prefixos de p a T, com µ
    ("4,7 [kΩ] = [Ω]", "4700", "Ω"), ("10 [µF] = [F]", "0,00001", "F"), ("10 [uF] = [nF]", "10000", "nF"),
    ("3 [pF] = [F]", "3e-12", "F"), ("2 [GHz] = [Hz]", "2000000000", "Hz"), ("1 [TW] = [MW]", "1000000", "MW"),
    ("5 [mm] = [m]", "0,005", "m"), ("2 [cm] = [mm]", "20", "mm"),
])
def test_a07_conversoes_nist(texto, valor, unidade):
    r = _r(texto)
    assert (r.valor, r.unidade, r.erro, r.aviso) == (valor, unidade, None, None), texto


@pytest.mark.parametrize("texto, valor, unidade", [
    ("2 [kg] * 9,8 [m/s^2] =", "19,6", "N"), ("12 [V] / (4,7 [kΩ]) = [mA]", "2,553191489", "mA"),
    ("5 [A] * 2 [Ω] =", "10", "V"), ("3 [V] * 2 [A] =", "6", "W"), ("100 [W] * 2 [h] = [kWh]", "0,2", "kWh"),
    ("10 [kΩ] * 4,7 [µF] = [ms]", "47", "ms"), ("sqrt(16 [m^2]) =", "4", "m"), ("(3 [m])^2 =", "9", "m^2"),
    ("1 [N] / 1 [m^2] =", "1", "Pa"), ("2 [m] / 4 [s] =", "0,5", "m/s"), ("abs(-3 [V]) =", "3", "V"),
    ("max(1 [m]; 50 [cm]) = [cm]", "100", "cm"), ("sin(30°) =", "0,5", None), ("sin(π/6 [rad]) =", "0,5", None),
])
def test_contas_com_unidade(texto, valor, unidade):
    r = _r(texto)
    assert (r.valor, r.unidade, r.erro, r.aviso) == (valor, unidade, None, None), texto


@pytest.mark.parametrize("texto, aviso", [
    ("1 [V] + 1 [A] =", "unidades que não combinam: V + A"),
    ("1 [m] - 1 [s] =", "unidades que não combinam: m − s"),
    ("sin(2 [m]) =", "sin pede número sem unidade"),
    ("ln(5 [V]) =", "ln pede número sem unidade"),
    ("2^(3 [m]) =", "o expoente não pode ter unidade. Use a seta → para sair do expoente antes de digitar a unidade"),
    ("3 [m] = [s]", "a unidade pedida (s) não combina com o resultado (m)"),
    ("1 [xyz] =", "unidade desconhecida: xyz"),
    ("se(1 [m] > 1 [s]; 1; 2) =", "comparação entre valores com unidades que não combinam"),
    ("2 [kg*°F] =", "°F só pode aparecer sozinho; numa unidade composta use K ou Δ°F"),
    ("20 [°C^1] =", "°C só pode aparecer sozinho; para uma variação de temperatura use K ou Δ°C"),
    ("20 [%*°C] =", "°C só pode aparecer sozinho; para uma variação de temperatura use K ou Δ°C"),
    ("3 [°C^1] →", "°C só pode aparecer sozinho; para uma variação de temperatura use K ou Δ°C"),
    ("1 [kha] =", "unidade desconhecida: kha"),
])
def test_a07_aviso_de_dimensao(texto, aviso):
    r = _r(texto)
    assert r.valor is None and r.aviso == aviso, (texto, r)


def test_o_aviso_fica_so_na_regiao():
    r = calcular_formulas([("a", "x := 1 [V] + 1 [A]"), ("b", "y := 2 [V]"), ("c", "y + 1 [V] ="), ("d", "x =")])
    assert r[0].aviso and r[1].valor == "2" and r[2].valor == "3" and r[2].unidade == "V"
    assert r[3].aviso == "x não pôde ser calculado (região a)"


@pytest.mark.parametrize("nome, valor, unidade", [
    ("c_0", "299792458", "m/s"), ("g_n", "9,80665", "m/s^2"), ("q_e", "1,602176634e-19", "C"),
    ("k_B", "1,380649e-23", "J/K"), ("h_P", "6,62607015e-34", "kg*m^2/s"),
    # falta 1.0: a dimensão composta sai com nome (antes, s^4*A^2/(kg*m^3), kg*m/(s^2*A^2) e kg*m^2/(s^2*K))
    ("ε_0", "8,854187819e-12", "F/m"), ("μ_0", "0,000001256637061", "H/m"),
])
def test_constantes_codata_2022(nome, valor, unidade):
    r = _r(f"{nome} =")
    assert (r.valor, r.unidade, r.constantes) == (valor, unidade, [nome])


def test_c_0_exato_e_g_n_exato():
    assert U.constante("c_0").valor == 299792458 and U.constante("c_0").dims == U._d(0, 1, -1)
    assert U.constante("g_n").valor == sp.Rational("9.80665")


def test_constantes_guardam_o_valor_exato():
    assert U.constante("ε_0").valor == sp.Rational("8.8541878188e-12")
    assert U.constante("µ_0").valor == sp.Rational("1.25663706127e-6")  # µ (micro) ou μ (grego)


@pytest.mark.parametrize("letra", ["c", "g", "k", "h", "q"])
def test_letra_solta_nao_vira_constante(letra):
    # um "c" esquecido não pode virar a velocidade da luz sem aviso
    r = _r(f"{letra} * 2 =")
    assert r.valor is None and r.aviso == f"{letra} ainda não foi definido acima"


def test_e_e_o_numero_de_euler():
    import mpmath
    r = _r("e^1 =")
    with mpmath.workdps(50):
        assert abs(mpmath.mpf(r.preciso) - mpmath.e) <= mpmath.mpf("1e-28")
    assert r.constantes == ["e"]
    assert _r("exp(1) - e =").valor == "0"
    assert _r("ln(e) =").valor == "1"


def test_so_pi_e_e_i_ficam_embutidos():
    from mc_motor.calculo import CONSTANTES
    assert set(CONSTANTES) == {"π", "pi", "e", "i", "j"}  # j também é a unidade imaginária
    assert _r("i^2 =").valor == "-1"


@pytest.mark.parametrize("nome", ["c_0", "e", "k_B"])
def test_nome_definido_pelo_usuario_vale_mais_que_a_constante(nome):
    r = calcular_formulas([("a", f"{nome} := 10"), ("b", f"{nome} =")])
    assert r[1].valor == "10" and r[1].unidade is None and r[1].constantes is None


def test_divisor_de_tensao_do_spec_com_unidades():
    # passos 2 a 5: ~3,84 V e, com R_2 = 5,6 kΩ, ~4,31 V; em mV também
    r = calcular_formulas([
        ("a", "V_e := 12 [V]"), ("b", "R_1 := 10 [kΩ]"), ("c", "R_2 := 4,7 [kΩ]"),
        ("d", "V_s := V_e * R_2 / (R_1 + R_2)"), ("e", "V_s = [V]"), ("f", "V_s = [mV]"),
        ("g", "R_2 := 5,6 [kΩ]"), ("h", "V_s := V_e * R_2 / (R_1 + R_2)"), ("i", "V_s =")])
    assert (r[4].valor, r[4].unidade) == ("3,836734694", "V")
    assert (r[5].valor, r[5].unidade) == ("3836,734694", "mV")
    assert (r[8].valor, r[8].unidade) == ("4,307692308", "V")


def test_a07_conversao_de_ida_e_volta():
    # ida e volta entre unidades da mesma dimensão dá o mesmo número (exato), com valores sorteados
    pares = [("m", "ft"), ("kg", "lb"), ("Pa", "psi"), ("J", "kWh"), ("W", "hp"), ("m^3", "L"), ("N", "lbf"),
             ("s", "h"), ("K", "Δ°F")]
    sorteio = random.Random(12)
    for a, b in pares:
        fa, da = U.avaliar_unidade(U_ler(a))
        fb, db = U.avaliar_unidade(U_ler(b))
        assert da == db
        x = sp.Rational(sorteio.randint(1, 10**6), sorteio.randint(1, 1000))
        assert (x * fa / fb) * fb / fa == x


def U_ler(texto):
    from mc_motor.linear import ler_unidade
    return ler_unidade(texto)


def test_fatores_sao_exatos():
    for nome, (fator, _dims, _p) in U.UNIDADES.items():
        f = sp.sympify(fator)
        assert f.is_Rational or f.has(sp.pi), nome


# cada constante nova com o valor de referência e a fonte. CODATA 2022: NIST, "The 2022 CODATA Recommended
# Values of the Fundamental Physical Constants" (physics.nist.gov/constants). Exatas: SI, 9ª edição (BIPM 2019),
# e as que saem delas por conta (h/2e, h/e², N_A·k, N_A·e, 2π⁵k⁴/15h³c²), cujo valor o CODATA também lista.
REFERENCIAS_R36 = [
    # nome, valor de referência, algarismos a conferir (None = igual exato), fonte
    ("G_N", "6.67430e-11", None, "CODATA 2022"),
    ("Z_0", "376.730313412", None, "CODATA 2022"),
    ("m_e", "9.1093837139e-31", None, "CODATA 2022"),
    ("m_p", "1.67262192595e-27", None, "CODATA 2022"),
    ("m_n", "1.67492750056e-27", None, "CODATA 2022"),
    ("m_u", "1.66053906892e-27", None, "CODATA 2022"),
    ("a_0", "5.29177210544e-11", None, "CODATA 2022"),
    ("α_f", "7.2973525643e-3", None, "CODATA 2022"),
    ("N_A", "6.02214076e23", None, "SI 2019, exata"),
    ("p_atm", "101325", None, "CGPM 1954, exata"),
    ("T_0", "273.15", None, "definição da escala Celsius, exata"),
    ("Φ_0", "2.067833848e-15", 10, "exata; CODATA 2022 lista 2,067 833 848... e-15 Wb"),
    ("R_K", "25812.80745", 10, "exata; CODATA 2022 lista 25 812,807 45... Ω"),
    ("R_u", "8.314462618", 10, "exata; CODATA 2022 lista 8,314 462 618... J/(mol K)"),
    ("F_a", "96485.33212", 10, "exata; CODATA 2022 lista 96 485,332 12... C/mol"),
    ("σ_SB", "5.670374419e-8", 10, "exata; CODATA 2022 lista 5,670 374 419... e-8 W/(m² K⁴)"),
]


@pytest.mark.parametrize("nome, ref, algarismos, fonte", REFERENCIAS_R36, ids=[r[0] for r in REFERENCIAS_R36])
def test_constantes_r36_contra_a_fonte(nome, ref, algarismos, fonte):
    v = U.constante(nome).valor
    if algarismos is None:
        assert v == sp.Rational(ref), fonte
    else:
        assert abs(sp.N(v, 25) / sp.Float(ref, 25) - 1) < sp.Float(10) ** (1 - algarismos), fonte


@pytest.mark.parametrize("nome, unidade", [
    ("G_N", "m^3/(kg*s^2)"), ("Z_0", "Ω"), ("Φ_0", "Wb"), ("R_K", "Ω"), ("m_e", "kg"), ("a_0", "m"), ("α_f", None),
    ("N_A", "1/mol"), ("R_u", "J/(mol*K)"), ("F_a", "C/mol"), ("σ_SB", "W/(m^2*K^4)"), ("p_atm", "Pa"), ("T_0", "K"),
])
def test_constantes_r36_tem_a_dimensao_certa(nome, unidade):
    r = _r(f"{nome} = [{unidade}]" if unidade else f"{nome} =")
    assert r.valor is not None and r.aviso is None and r.constantes == [nome], r
    if unidade is None:
        assert r.unidade is None


def test_relacoes_entre_constantes():
    # conferência cruzada: R = N_A·k, F = N_A·e, Z_0 ≈ µ_0·c (CODATA: Z_0 = µ_0 c), Φ_0·R_K... = h²/(2e³)
    assert _r("R_u - N_A * k_B =").valor == "0"
    assert _r("F_a - N_A * q_e =").valor == "0"
    z = _r("Z_0 / (μ_0 * c_0) =")
    assert abs(float(z.valor.replace(",", ".")) - 1) < 1e-9


@pytest.mark.parametrize("letra", ["G", "Z", "R", "F", "T", "p", "m", "a", "N", "σ", "α"])
def test_r36_nao_toma_letra_solta(letra):
    r = _r(f"{letra} * 2 =")
    assert r.valor is None and r.aviso == f"{letra} ainda não foi definido acima"


# o. Medidas: CODATA 2022 (NIST, "The 2022 CODATA Recommended Values of the
# Fundamental Physical Constants", maio de 2024). Exatas: conta sobre as definições do SI 2019, conferida com o valor
# que o CODATA 2022 lista. Astronomia: IAU 2012 B2 e IAU 2015 B2/B3. Água e ar: convenções (ISO 2533 para o ar).
REFERENCIAS_R42 = [
    ("m_μ", "1.883531627e-28", None, "CODATA 2022"),
    ("m_d", "3.3435837768e-27", None, "CODATA 2022"),
    ("m_α", "6.6446573450e-27", None, "CODATA 2022"),
    ("r_e", "2.8179403205e-15", None, "CODATA 2022"),
    ("λ_C", "2.42631023538e-12", None, "CODATA 2022"),
    ("R_inf", "10973731.568157", None, "CODATA 2022"),
    ("E_h", "4.3597447222060e-18", None, "CODATA 2022"),
    ("μ_B", "9.2740100657e-24", None, "CODATA 2022"),
    ("μ_N", "5.0507837393e-27", None, "CODATA 2022"),
    ("q_me", "1.75882000838e11", None, "CODATA 2022 (módulo)"),
    ("E_eV", "1.602176634e-19", None, "SI 2019, exata"),
    ("ħ", "1.054571817e-34", 10, "exata; CODATA 2022 lista 1,054 571 817... e-34 J s"),
    ("K_J", "483597.8484e9", 10, "exata; CODATA 2022 lista 483 597,848 4... e9 Hz/V"),
    ("G_q", "7.748091729e-5", 10, "exata; CODATA 2022 lista 7,748 091 729... e-5 S"),
    ("V_m0", "22.41396954e-3", 10, "exata; CODATA 2022 lista 22,413 969 54... e-3 m³/mol"),
    ("n_L", "2.686780111e25", 10, "exata; CODATA 2022 lista 2,686 780 111... e25 m⁻³"),
    ("b_W", "2.897771955e-3", 10, "exata; CODATA 2022 lista 2,897 771 955... e-3 m K"),
    ("c_r1", "3.741771852e-16", 10, "exata; CODATA 2022 lista 3,741 771 852... e-16 W m²"),
    ("c_r2", "1.438776877e-2", 10, "exata; CODATA 2022 lista 1,438 776 877... e-2 m K"),
    ("d_UA", "149597870700", None, "IAU 2012 B2, exata"),
    ("d_al", "9460730472580800", None, "IAU, ano juliano de 365,25 dias"),
    ("d_pc", "3.0856775814913673e16", 15, "IAU 2015 B2, UA·648000/π"),
    ("R_Terra", "6.3781e6", None, "IAU 2015 B3, nominal"),
    ("R_Sol", "6.957e8", None, "IAU 2015 B3, nominal"),
    ("M_Terra", "5.9722e24", 4, "GM nominal IAU 2015 B3 / G CODATA 2022"),
    ("M_Sol", "1.9884e30", 4, "GM nominal IAU 2015 B3 / G CODATA 2022"),
    ("ρ_ar", "1.225", None, "ISO 2533, nível do mar"),
    ("R_ar", "287.05287", None, "ISO 2533"),
]


@pytest.mark.parametrize("nome, ref, algarismos, fonte", REFERENCIAS_R42, ids=[r[0] for r in REFERENCIAS_R42])
def test_constantes_r42_contra_a_fonte(nome, ref, algarismos, fonte):
    v = U.constante(nome).valor
    if algarismos is None:
        assert v == sp.Rational(ref), fonte
    else:
        assert abs(sp.N(v, 25) / sp.Float(ref, 25) - 1) < sp.Float(10) ** (1 - algarismos), fonte


def test_r42_relacoes_conferem_os_valores_medidos():
    # cada medida do lote bate com as que já estavam, pelas relações da física (erro relativo < 1e-9)
    def perto(formula):
        r = _r(formula)
        assert r.valor is not None and abs(float(r.valor.replace(",", ".")) - 1) < 1e-9, (formula, r)
    perto("μ_B / (q_e * ħ / (2 * m_e)) =")
    perto("μ_N / (q_e * ħ / (2 * m_p)) =")
    perto("r_e / (α_f^2 * a_0) =")
    perto("λ_C / (h_P / (m_e * c_0)) =")
    perto("E_h / (2 * R_inf * h_P * c_0) =")
    perto("q_me / (q_e / m_e) =")
    perto("ħ * 2 * π / h_P =")


@pytest.mark.parametrize("nome, unidade", [
    ("ħ", "J*s"), ("K_J", "Hz/V"), ("G_q", "S"), ("R_inf", "1/m"), ("μ_B", "J/T"), ("q_me", "C/kg"), ("E_h", "J"),
    ("V_m0", "m^3/mol"), ("n_L", "1/m^3"), ("b_W", "m*K"), ("c_r1", "W*m^2"), ("c_r2", "m*K"), ("d_pc", "m"),
    ("M_Sol", "kg"), ("ρ_agua", "kg/m^3"), ("c_agua", "J/(kg*K)"), ("R_ar", "J/(kg*K)"),
])
def test_constantes_r42_tem_a_dimensao_certa(nome, unidade):
    r = _r(f"{nome} = [{unidade}]")
    assert r.valor is not None and r.aviso is None and r.constantes == [nome], r


def test_r42_convencao_fica_marcada():
    from mc_motor.cli import fonte_da_constante
    for nome in U.CONSTANTES_AREAS["Água e ar (convenções)"]:
        assert fonte_da_constante(U.CONSTANTES_FISICAS[nome][2]) == "convenção", nome
    todas = [n for nomes in U.CONSTANTES_AREAS.values() for n in nomes]
    assert sorted(todas) == sorted(U.CONSTANTES_FISICAS), "toda constante numa área, uma vez só"
    assert all(fonte_da_constante(d) for _v, _d, d in U.CONSTANTES_FISICAS.values()), "toda constante com fonte"
