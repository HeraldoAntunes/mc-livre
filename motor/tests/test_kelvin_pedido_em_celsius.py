# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O último passo do exercício de gás: a temperatura calculada em kelvin, pedida em °C. Continua recusada, porque 50 K de diferença não são -223 °C, e a mensagem dá as duas saídas."""
import json
from pathlib import Path

import pytest

from mc_motor.calculo import calcular_formulas

GAS = ("P := 200 [kPa]", "V := 0,05 [m^3]", "n := 4 [mol]", "R := 8,314 [J/(mol*K)]")


def _um(*linhas):
    return calcular_formulas([(str(k), l) for k, l in enumerate(linhas)])[-1]


@pytest.mark.parametrize("u, valor", [("°C", "326,85"), ("°F", "620,33")])
def test_a_recusa_ensina_e_o_conselho_funciona(u, valor):
    antes = ("T_1 := 300 [K]", "T_3 := T_1*2")
    r = _um(*antes, f"T_3 = [{u}]")
    assert r.valor is None and f"T - 0 [{u}] = [Δ{u}]" in r.aviso and f"Se é uma diferença, peça em [Δ{u}]" in r.aviso
    assert _um(*antes, f"T_3 - 0 [{u}] = [Δ{u}]").valor == valor


@pytest.mark.parametrize("linhas", [("T_1 := 300 [K]", "T_1 = [°C]"), (*GAS, "P*V/(n*R) = [°C]"), ("a := 300 [K]", "b := 350 [K]", "b - a = [°C]")])
def test_os_outros_caminhos(linhas):
    assert _um(*linhas).valor is None and "T - 0 [°C] = [Δ°C]" in _um(*linhas).aviso


@pytest.mark.parametrize("lingua", ["pt-BR", "en", "es", "ru", "zh"])
def test_as_duas_saidas_em_cada_lingua(lingua):
    texto = json.loads((Path(__file__).parents[2] / "idiomas" / lingua / "motor.json").read_text("utf8"))["unidades.conta_passou_kelvin_resultado_temperatura"]
    assert "T - 0 [{pedida}] = [Δ{pedida}]" in texto and texto.count("[Δ{pedida}]") >= 3 and "unidades.diferenca_temperatura_peca" not in texto


# Escalas de temperatura do NIST SP 811, apêndice B.
@pytest.mark.parametrize("linhas, escala, valor", [
    (("20 [°C] = [Δ°C]",), "°C", "293,15"),
    (("T := 20 [°C]", "T = [Δ°C]"), "°C", "293,15"),
    (("68 [°F] = [Δ°F]",), "°F", "527,67"),
    (("T := 68 [°F]", "T = [Δ°C]"), "°C", "293,15"),
    (("v := [20 [°C]; 30 [°C]]", "v = [Δ°C]"), "°C", "[293,15; 303,15]"),
    (("[20 [Δ°C]; 68 [°F]] = [Δ°F]",), "°F", "[36; 527,67]"),
])
def test_temperatura_pedida_como_diferenca_conserva_o_valor_e_avisa_uma_vez(linhas, escala, valor):
    r = _um(*linhas)
    assert (r.valor, r.unidade, r.erro) == (valor, "Δ" + escala, None)
    assert r.aviso and r.aviso.count("zero absoluto") == 1
    assert f"peça [{escala}]" in r.aviso and f"T - 0 [{escala}] = [Δ{escala}]" in r.aviso


@pytest.mark.parametrize("formula, valor", [
    ("T_2 - T_1 = [Δ°C]", "10"), ("T - 0 [°C] = [Δ°C]", "20"), ("T - 0 [°F] = [Δ°F]", "68"),
    ("20 [Δ°C] = [Δ°C]", "20"), ("300 [K] = [Δ°C]", "300"), ("T = [K]", "293,15"),
    ("T = [°F]", "68"), ("1 [J/(kg*K)] = [J/(kg*Δ°C)]", "1"),
    ("[T_2 - T_1; 20 [Δ°C]] = [Δ°C]", "[10; 20]"),
])
def test_diferenca_ou_pedido_sem_delta_nao_ganha_aviso(formula, valor):
    r = _um("T := 20 [°C]", "T_1 := 10 [°C]", "T_2 := 20 [°C]", formula)
    assert (r.valor, r.aviso, r.erro) == (valor, None, None)


def test_aviso_de_delta_conserva_o_aviso_da_conta():
    r = _um("T := 20 [°C]", "T - 293,15 [K] = [Δ°C]")
    assert r.aviso and "entrou como variação" in r.aviso and "zero absoluto" in r.aviso


@pytest.mark.parametrize("lingua", ["pt-BR", "en", "es", "ru", "zh"])
def test_aviso_de_delta_chega_a_tela_no_idioma(lingua):
    r = _um("68 [°F] = [Δ°F]")
    parte, = r.como_dict()["aviso_partes"]
    textos = json.loads((Path(__file__).parents[2] / "idiomas" / lingua / "motor.json").read_text("utf8"))
    assert "T - 0 [°F] = [Δ°F]" in textos[parte["codigo"]].format(**parte["campos"])
