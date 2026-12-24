# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A letra e em três papéis: potência de 10 (2E-3), número de Euler (2*e) e palavra lógica (x > 1 e x < 3). Número, e, sinal e algarismos é sempre potência de 10; na dúvida, a linha diz como leu."""
import pytest

from mc_motor.calculo import LIDO_COM_E, calcular_formulas
from mc_motor.cli import calcular_regioes_latex
from mc_motor.escrita import linear
from mc_motor.formato import folha_para_texto, texto_para_folha
from mc_motor.latex import ler_latex


def ultima(*linhas):
    return calcular_formulas([(str(i), x) for i, x in enumerate(linhas)])[-1]


FOLHA = ("E := 200 [GPa]", "e := 1,602e-19 [C]", "α := 12E-6 [1/K]", "m := 9,11e-31 [kg]", "C := 10E-6 [F]", "q := 3E-9 [C]", "V := 12 [V]")


@pytest.mark.parametrize("conta, valor", [
    ("E*α*10 [K] = [MPa]", "24"), ("e/m = [C/kg]", "175850713500"), ("C*V = [μC]", "120"), ("q/e =", "18726591760"), ("e*V = [J]", "1,9224e-18"), ("E*(0,5E-3) = [MPa]", "100"), ("C*V^2/2 = [mJ]", "0,72"), ("1/(2*π*50 [Hz]*C) = [Ω]", "318,3098862"),
    ("8,99E9 [N*m^2/C^2]*q*q/(0,1 [m])^2 = [N]", "0,000008091"), ("e*(1E5 [V/m]) = [N]", "1,602e-14"), ("2,5E-3 [m^2]*E = [MN]", "500"), ("α*(20 [m])*(30 [K]) = [mm]", "7,2"), ("m*(3E8 [m/s])^2 = [J]", "8,199e-14"), ("6,626e-34 =", "6,626e-34"),
    ("1,8e-5 =", "0,000018"), ("1,003e-6 [m^2/s] =", "0,000001003"), ("4,7E-6 [F] = [μF]", "4,7"), ("12E-60 =", "1,2e-59"), ("10E-6 =", "0,00001"), ("15e-10 =", "1,5e-9"), ("3,2E+5 [Pa] = [kPa]", "320"), ("6,02E23 =", "6,02e23"), ("22E-12 [F] = [pF]", "22"),
    ("47E-6*1000 =", "0,047"), ("(1,5E-3)^2 =", "0,00000225"), ("sqrt(4E-6) =", "0,002"), ("1E-3 [m] + 2E-3 [m] = [mm]", "3"), ("5,67E-8*300^4 =", "459,27"), ("E/(210E9 [Pa]) =", "0,9523809524"), ("q/(4*π*8,854E-12 [F/m]*(1 [m])) = [V]", "26,96322731")])
def test_trinta_contas_de_aula_com_a_letra_na_folha(conta, valor):
    """E é a tensão, o módulo de elasticidade, a energia; e é a carga. A potência de 10 com sinal nunca é recusada."""
    r = ultima(*FOLHA, conta)
    assert (r.valor, r.erro) == (valor, None)


@pytest.mark.parametrize("linhas", [("E := 12", "2E-3 ="), ("E := 12", "2E+1 ="), ("2e+1 =",), ("1e-3 =",), ("V := 2e+1",), ("f(x) := 2e+1 + x",), ("f(E) := 2E-3",), ("e := 5", "2e-3 =")])
def test_a_duvida_de_verdade_diz_como_foi_lida(linhas):
    r = ultima(*linhas)
    assert r.erro is None and r.aviso.startswith(LIDO_COM_E) and "; " not in r.aviso


@pytest.mark.parametrize("linhas", [("1,8e-5 =",), ("9,11e-31 =",), ("E := 12", "12E-60 ="), ("E := 12", "1,5E-3 ="), ("1e-10 =",), ("2E-3 =",), ("2E+1 =",), ("2e3 =",), ("[1e-3; 2e-3] =",), ("V := 2e+1", "V*2 =")])
def test_sem_duvida_nao_ha_aviso(linhas):
    r = ultima(*linhas)
    assert r.valor is not None and r.aviso is None


def test_o_nome_e1_na_folha_continua_como_estava():
    r = ultima("E1 := 7", "2E1 =")
    assert r.valor is None and "2*E1" in r.erro and "2*10^1" in r.erro


@pytest.mark.parametrize("conta", ["2e + 1", "2e - 1", "2e + 3*4", "2 e+1", "2e", "3 + 2e - 1", "integral(2e + x; x; 0; 1)"])
def test_o_e_colado_no_numero_nao_e_a_palavra_logica(conta):
    r = ultima(f"{conta} =")
    assert r.valor is None and "*e para o número de Euler" in r.erro


@pytest.mark.parametrize("conta, valor", [("x > 1 e x < 3", "1"), ("(x > 1)e(x < 3)", "1"), ("(x > 1) e (x > 3)", "0"), ("x > 5 ou x < 3", "1"), ("x > 1 e -x < 3", "1"), ("x > 1 xor x < 3", "0"), ("2*e + 1", "6,436563657"), ("e^1 - e", "0"), ("e-1", "1,718281828"), ("3 + e*2", "8,436563657"), ("(e+1)/e", "1,367879441")])
def test_a_palavra_logica_com_espaco_continua(conta, valor):
    assert ultima("x := 2", f"{conta} =").valor == valor


@pytest.mark.parametrize("tela", ["2e+1=", "2e + 1=", "2\\:e+1=", "2e-x=", "x>1\\text{ e }x<3=", "2E-3=", "2\\times10^{-3}=", "2\\cdot e+1="])
def test_a_folha_da_tela_volta_do_arquivo_com_o_mesmo_valor(tela):
    texto = linear(ler_latex(tela))
    folha = texto_para_folha(f"mc-livre 1\n\n::: formula {{id=a x=10 y=10 w=30 h=10}}\n{texto}\n:::\n")
    volta = linear(ler_latex(texto_para_folha(folha_para_texto(folha))["regioes"][0]["conteudo"]))
    a, b = (ultima("x := 2", t) for t in (texto, volta))
    assert a.valor is not None and (a.valor, a.erro) == (b.valor, b.erro), (texto, volta, a.valor, b.valor)


def na_tela(*latex):
    return calcular_regioes_latex([{"id": str(k), "x": 0, "y": 20 * k, "latex": t} for k, t in enumerate(latex)], None)["blocos"][-1]


@pytest.mark.parametrize("tela", ["1E3\\:500=", "1E12\\:500+1=", "2E-3\\:5=", "2E3\\:500x="])
def test_o_numero_depois_da_potencia_de_dez_nao_some(tela):
    b = na_tela("x:=3", tela)
    assert b["valor"] is None and "há um espaço entre dois números" in b["erro"]


@pytest.mark.parametrize("texto", ["2x^10 =", "2e^10 =", "(x + 1)^10(x - 1) =", "2x^12 + 1 =", "2e + 1 =", "V_a := 2e + 1", "a_b {c} \\ % $ # & ~ = 2 3 ="])
def test_o_texto_que_o_motor_nao_le_aparece_e_nao_calcula(texto):
    """Escrito à mão no arquivo: a tela lia o texto como se fosse fórmula do editor, e 2x^10 dava 0."""
    arquivo = "mc-livre 1\n\n::: formula {id=z x=20 y=10 w=40 h=10}\nx := 3\n:::\n\n::: formula {id=a x=20 y=30 w=40 h=10}\n" + texto + "\n:::\n"
    folha = texto_para_folha(arquivo)
    b = calcular_regioes_latex([{"id": q["id"], "x": q["x"], "y": q["y"], "latex": q["conteudo"]} for q in folha["regioes"]], None)["blocos"][1]
    assert b["valor"] is None and (b["erro"] or b["aviso"])
    assert texto in folha_para_texto(folha) and texto_para_folha(folha_para_texto(folha))["regioes"][1]["conteudo"] == folha["regioes"][1]["conteudo"]


@pytest.mark.parametrize("tela, valor, gravado", [("x^2E-10=", "38", "x^2 * E - 10 ="), ("\\frac12E-10=", "-4", "1 / 2 * E - 10 ="), ("\\frac12E-3=", "3", "1 / 2 * E - 3 ="), ("\\frac{1}2E-3=", "3", "1 / 2 * E - 3 ="), ("\\sqrt2E-3=", "13,97056275", "sqrt(2) * E - 3 ="),
                                                  ("x^2e-10=", "0,8731273138", "x^2 * e - 10 ="), ("x^22E-10=", "8e-10", "x^2 * 2E-10 ="), ("5\\cdot2E-10=", "1e-9", "5 * 2E-10 ="), ("\\frac{2E-10}{4}=", "5e-11", "2E-10 / 4 ="), ("x^{2E-1}=", "1,148698355", "x^2E-1 =")])
def test_o_algarismo_do_expoente_da_fracao_e_da_raiz_nao_se_junta_ao_e(tela, valor, gravado):
    """O editor grava x²E − 10 como x^2E-10: o 2 é do expoente, e não de 2·10⁻¹⁰."""
    b = na_tela("E:=12", "x:=2", tela)
    assert (b["valor"], b["linear"]) == (valor, gravado)


def test_o_texto_nao_lido_vai_e_volta_letra_por_letra():
    import random

    from mc_motor.latex import cru, texto_cru
    g, sinais = random.Random(5), '2x^{}[]\\$&#_% ~"=*+-().,;|!?eE√πθé°…€:'
    for _ in range(4000):
        t = "".join(g.choice(sinais) for _ in range(g.randint(1, 14)))
        assert texto_cru(cru(t)) == t
    assert texto_cru("x:=2") is None and texto_cru("\\text{abc}") is None


def test_o_texto_corrigido_na_tela_traz_a_formula():
    from mc_motor.latex import cru
    b = na_tela("x:=2", cru("3*x^2 + 2*x ="))
    assert (b["valor"], b["lido"]) == ("16", {"de": cru("3*x^2 + 2*x ="), "latex": "3\\cdot x^{2}+2\\cdot x="})
    assert "lido" not in na_tela("x:=2", cru("3*x^2 + 2x =")) and "lido" not in na_tela("x:=2", "x+1=")
