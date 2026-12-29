# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A unidade entra por vários lugares da tela, e em todos vale o mesmo que digitada na fórmula: W/m·K é W/(m·K). web/testes/apoio/unidade-da-tela.json traz o que cada entrada manda ao motor
(web/testes/unidade.test.mjs confere que a tela ainda manda isso); aqui se confere o valor e a unidade. A escrita linear do arquivo não muda: W/m*K continua (W/m)*K."""
import json
from pathlib import Path

import pytest

from mc_motor.calculo import calcular_formulas
from mc_motor.cli import calcular_regioes_latex

CASOS = json.loads((Path(__file__).resolve().parents[2] / "web" / "testes" / "apoio" / "unidade-da-tela.json").read_text("utf-8"))
CERTA = {"W/m·K": "W/(m*K)", "J/kg·K": "J/(kg*K)", "kJ/kg·K": "kJ/(kg*K)", "W/m²·K": "W/(m^2*K)", "W/m·°C": "W/(m*°C)", "J/kg·°C": "J/(kg*°C)", "kcal/h·m·°C": "kcal/(h*m*°C)", "kg/m·s": "kg/(m*s)",
         "J/kg/s*K": "J/(kg*s*K)", "W/(m·K)": "W/(m*K)", "m/s": "m/s"}


def _folha(*linhas):
    return calcular_regioes_latex([{"id": f"r{k}", "x": 1, "y": k, "latex": x} for k, x in enumerate(linhas)], None)["blocos"][-1]


@pytest.mark.parametrize("unidade", CASOS)
def test_cada_entrada_vale_o_mesmo_que_digitar(unidade):
    e, certa = dict(CASOS[unidade]), CERTA[unidade]
    certo = calcular_formulas([("r", f"0,8 [{certa}] =")])[0]
    esperado = (certo.valor, certo.unidade)
    assert certo.valor
    for nome in ("colar na fórmula", "campo de letras"):
        x = e.pop(nome)
        b = _folha(x[:-1] + "=}" if x.startswith("\\texttt") else x + "=")
        assert (b["valor"], b["unidade"]) == esperado, nome
    b = _folha(r"x:=0{,}8\left\lbrack\mathrm{" + certa.replace("*", r"\cdot ") + r"}\right\rbrack", e.pop("colar a unidade do resultado"))
    assert b["valor"] == "0,8" and b["erro"] is None, "unidade do resultado"
    for nome in ("título da tabela", "unidade escrita no quadro", "unidade na célula"):
        b = _folha(e.pop(nome), r"k_{\left\lbrack 1\right\rbrack}=")
        assert (b["valor"], b["unidade"]) == esperado, nome
    definicao, opcoes = e.pop("lista do campo"), e.pop("opções da lista")
    b = _folha(definicao, "k=")
    assert (b["valor"], b["unidade"]) == esperado, "lista do campo"
    r = calcular_formulas([("k", f"k := 0,8 [{certa}]", "formula", {"campo": "lista", "opcoes": opcoes, "escolha": "a"}), ("r", "k =")])[1]
    assert (r.valor, r.unidade) == esperado, "a escolha bate com a lista"
    g = calcular_formulas([("g", e.pop("linha do gráfico"), "grafico")])[0].grafico
    assert g["series"][0]["y"] == [0, 0.8], "gráfico"
    assert not e


def test_a_escrita_do_arquivo_nao_muda():
    r = calcular_formulas([("a", "0,8 [W/m*K] ="), ("b", "0,8 [W/(m*K)] =")])
    assert r[0].unidade == "kg*m*K/s^3" and r[1].unidade == "kg*m/(s^3*K)"
