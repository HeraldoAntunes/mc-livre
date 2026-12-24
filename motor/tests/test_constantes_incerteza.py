# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Auditoria, achado 20: as constantes medidas trazem a incerteza padrão do CODATA 2022 (NIST, tabela "allascii",
coluna "Uncertainty"), e o quadro diz se cada constante é exata, medida, nominal ou convenção. A conta não muda."""
import sympy as sp
import pytest

from mc_motor import unidades as U
from mc_motor.calculo import calcular_formulas
from mc_motor.cli import listar_constantes

# (nome, valor central, incerteza padrão), copiados da tabela do NIST (CODATA 2022)
NIST = [
    ("G_N", "6.67430e-11", "0.00015e-11"),
    ("ε_0", "8.8541878188e-12", "0.0000000014e-12"),
    ("μ_0", "1.25663706127e-6", "0.00000000020e-6"),
    ("Z_0", "376.730313412", "0.000000059"),
    ("m_e", "9.1093837139e-31", "0.0000000028e-31"),
    ("m_p", "1.67262192595e-27", "0.00000000052e-27"),
    ("m_n", "1.67492750056e-27", "0.00000000085e-27"),
    ("m_u", "1.66053906892e-27", "0.00000000052e-27"),
    ("a_0", "5.29177210544e-11", "0.00000000082e-11"),
    ("α_f", "7.2973525643e-3", "0.0000000011e-3"),
    ("m_μ", "1.883531627e-28", "0.000000042e-28"),
    ("m_d", "3.3435837768e-27", "0.0000000010e-27"),
    ("m_α", "6.6446573450e-27", "0.0000000021e-27"),
    ("r_e", "2.8179403205e-15", "0.0000000013e-15"),
    ("λ_C", "2.42631023538e-12", "0.00000000076e-12"),
    ("R_inf", "10973731.568157", "0.000012"),
    ("E_h", "4.3597447222060e-18", "0.0000000000048e-18"),
    ("μ_B", "9.2740100657e-24", "0.0000000029e-24"),
    ("μ_N", "5.0507837393e-27", "0.0000000016e-27"),
    ("q_me", "1.75882000838e11", "0.00000000055e11"),
]


@pytest.mark.parametrize("nome,valor,incerteza", NIST)
def test_20_as_20_constantes_medidas_contra_o_nist(nome, valor, incerteza):
    assert U.CONSTANTES_FISICAS[nome][0] == sp.Rational(valor)
    assert U.INCERTEZA_PADRAO[nome] == sp.Rational(incerteza)
    assert U.natureza_da_constante(nome) == "medida"


def test_20_exata_medida_nominal_e_convencao():
    assert U.natureza_da_constante("c_0") == "exata" and U.incerteza_relativa("c_0") is None
    assert U.natureza_da_constante("k_B") == "exata"
    assert U.natureza_da_constante("R_Sol") == "nominal"
    assert U.natureza_da_constante("ρ_agua") == "convenção"
    # massa do Sol: GM nominal exato dividido por G_N, com a incerteza relativa de G_N
    assert U.natureza_da_constante("M_Sol") == "medida"
    assert U.incerteza_relativa("M_Sol") == pytest.approx(U.incerteza_relativa("G_N"))
    assert U.incerteza_relativa("G_N") == pytest.approx(0.00015 / 6.67430)
    # toda constante física tem uma natureza
    assert {U.natureza_da_constante(n) for n in U.CONSTANTES_FISICAS} == {"exata", "medida", "nominal", "convenção"}


def test_20_o_quadro_mostra_a_natureza_e_a_incerteza():
    por_nome = {c["nome"]: c for c in listar_constantes()}
    g = por_nome["G_N"]
    assert (g["natureza"], g["incerteza"], g["incerteza_relativa"]) == ("medida", "1.5e-15", "2.2e-05")
    assert por_nome["m_e"]["incerteza"] == "2.8e-40"
    assert por_nome["c_0"]["natureza"] == "exata" and "incerteza" not in por_nome["c_0"]
    assert por_nome["π"]["natureza"] == "exata"


def test_20_a_conta_usa_o_valor_central_como_antes():
    r = {x.id: x for x in calcular_formulas([("a", "G_N ="), ("b", "m_e =")])}
    assert r["a"].valor.replace(",", ".").startswith("6.6743") and r["a"].erro is None
    assert r["b"].erro is None


def test_20_o_agente_tambem_ve_a_natureza():
    from mc_motor.mcp.servidor import dados_funcoes
    por_nome = {c["nome"]: c for c in dados_funcoes()["constantes"]}
    assert por_nome["G_N"]["natureza"] == "medida" and por_nome["G_N"]["incerteza_padrao_si"] == "1.5e-15"
    assert por_nome["c_0"]["natureza"] == "exata" and "incerteza_padrao_si" not in por_nome["c_0"]
