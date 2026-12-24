# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""gráfico 2D calculado pelo motor, na ordem da folha, com unidades e escalas."""
import pytest

from mc_motor.calculo import calcular_formulas
from mc_motor.formato import canonico, texto_para_folha
from mc_motor.grafico import ler_grafico
from mc_motor.linear import ErroDeLeitura

DIVISOR = [("a", "V_e := 12 [V]"), ("b", "R_1 := 10 [kΩ]")]


def _g(spec, antes=DIVISOR, depois=()):
    r = calcular_formulas([*antes, ("g", spec, "grafico"), *depois])
    return r[len(antes)]


def test_curva_com_unidades_nos_eixos():
    r = _g("variavel: R_2\nde: 1 [kΩ]\nate: 10 [kΩ]\npontos: 10\ncurva: V_e * R_2 / (R_1 + R_2)\nunidade_x: kΩ")
    s = r.grafico["series"][0]
    assert (r.grafico["unidade_x"], r.grafico["unidade_y"], r.grafico["nome_x"]) == ("kΩ", "V", "R_2")
    assert s["x"][0] == 1 and s["x"][-1] == 10 and len(s["x"]) == 10
    assert abs(s["y"][-1] - 6) < 1e-12


def test_pontos_com_passo_exato_achado_a4():
    # de 0 a 1 com 11 pontos: o último é exatamente 1 (somar 0,1 dez vezes daria 0,9999999999999999)
    r = _g("variavel: t\nde: 0\nate: 1\npontos: 11\ncurva: t", antes=())
    xs = r.grafico["series"][0]["x"]
    assert len(xs) == 11 and xs[-1] == 1.0 and xs[3] == 0.3


def test_escala_log_e_pontos_soltos():
    r = _g("variavel: f\nde: 10 [Hz]\nate: 10 [kHz]\npontos: 4\ncurva: 1/f\nescala_x: log\nescala_y: log\n"
           "ponto: 100 [Hz]; 0,01 [s]", antes=())
    xs = r.grafico["series"][0]["x"]
    assert [round(x) for x in xs] == [10, 100, 1000, 10000]
    assert r.grafico["series"][1]["modo"] == "pontos" and r.grafico["unidade_y"] == "s"


def test_varias_curvas_e_divisao_por_zero_vira_buraco():
    r = _g("variavel: x\nde: -1\nate: 1\npontos: 3\ncurva: 1/x\ncurva: x^2", antes=())
    assert r.grafico["series"][0]["y"] == [-1.0, None, 1.0]
    assert r.grafico["series"][1]["y"] == [1.0, 0.0, 1.0]


def test_usa_so_o_que_esta_acima():
    r = calcular_formulas([("a", "k := 2"), ("g", "variavel: x\nde: 0\nate: 1\npontos: 2\ncurva: k*x", "grafico"),
                           ("b", "k := 100")])
    assert r[1].grafico["series"][0]["y"] == [0.0, 2.0]


@pytest.mark.parametrize("spec, trecho", [
    ("curva: x", "pede variavel, de e ate"), ("", "não tem curva nem ponto"), ("variavel: 2\nde: 0\nate: 1\ncurva: 1", "é um nome"),
    ("variavel: x\nde: 0\nate: 1\npontos: 1\ncurva: x", "pontos"), ("escala_x: torta\nponto: 1; 1", "linear ou log"),
    ("variavel: x\nde: 0\nate: 1\ncurva: (x", "linha 4"), ("sem dois pontos", "chave: valor"),
])
def test_especificacao_ruim(spec, trecho):
    with pytest.raises(ErroDeLeitura, match=trecho):
        ler_grafico(spec)


def test_avisos():
    assert "não combinam" in _g("variavel: x\nde: 1 [m]\nate: 2 [s]\ncurva: x", antes=()).aviso
    assert "q ainda não foi definido acima" in _g("variavel: x\nde: 0\nate: 1\ncurva: q*x", antes=()).aviso
    assert "maiores que zero" in _g("variavel: x\nde: 0\nate: 1\ncurva: x\nescala_x: log", antes=()).aviso


def test_grafico_no_arquivo_e_na_folha():
    texto = ("mc-livre 1\n::: formula {id=a x=20 y=20}\nk := 2\n:::\n"
             "::: grafico {id=g1 x=20 y=40 w=120 h=80}\nvariavel: x\nde: 0\nate: 1\ncurva: k*x\n:::\n")
    c = canonico(texto)
    assert "::: grafico {id=g1 x=20 y=40 w=120 h=80}" in c and canonico(c) == c
    regiao = texto_para_folha(c)["regioes"][1]
    assert regiao["tipo"] == "grafico" and regiao["conteudo"].startswith("variavel: x")


def test_regiao_de_grafico_pela_janela():
    from mc_motor.cli import calcular_regioes_latex
    r = calcular_regioes_latex([{"id": "a", "x": 20, "y": 20, "latex": "k:=3"},
                                {"id": "g", "x": 20, "y": 40, "grafico": "variavel: x\nde: 0\nate: 1\npontos: 2\ncurva: k*x"}],
                               prazo=None)
    assert r["blocos"][1]["grafico"]["series"][0]["y"] == [0.0, 3.0]


# eixos (limites, rótulos, grade) e estilo de cada curva
def test_r43_eixos_e_estilo_saem_para_a_janela():
    r = _g("variavel: t\nde: 0\nate: 2\npontos: 5\ncurva: t\ncor: vermelho\ntraco: tracejado\nespessura: 2,5\n"
           "curva: t^2\ncor: #00838F\nponto: 1; 1\nmarcador: quadrado\nx_min: -1\nx_max: 3\ny_min: 0\ny_max: 5\n"
           "rotulo_x: Tempo\nrotulo_y: Distância\ngrade: nao", antes=())
    g = r.grafico
    assert r.erro is None and r.aviso is None
    assert (g["x_min"], g["x_max"], g["y_min"], g["y_max"]) == (-1, 3, 0, 5)
    assert (g["rotulo_x"], g["rotulo_y"], g["grade"]) == ("Tempo", "Distância", False)
    a, b, p = g["series"]
    assert (a["cor"], a["traco"], a["espessura"]) == ("#c0392b", "tracejado", 2.5)
    assert b["cor"] == "#00838f" and "traco" not in b
    assert p["modo"] == "pontos" and p["marcador"] == "quadrado"


def test_r43_sem_as_chaves_novas_fica_como_antes():
    g = _g("variavel: t\nde: 0\nate: 1\ncurva: t", antes=()).grafico
    assert g["grade"] is True and g["rotulo_x"] == "" and "x_min" not in g and "cor" not in g["series"][0]


@pytest.mark.parametrize("spec, trecho", [
    ("cor: azul\nvariavel: t\nde: 0\nate: 1\ncurva: t", "logo abaixo de uma curva"),
    ("variavel: t\nde: 0\nate: 1\ncurva: t\ncor: rosa-choque", "cor:"),
    ("variavel: t\nde: 0\nate: 1\ncurva: t\ntraco: ondulado", "traço"),
    ("variavel: t\nde: 0\nate: 1\ncurva: t\nespessura: 9", "espessura"),
    ("variavel: t\nde: 0\nate: 1\ncurva: t\nx_min: 2\nx_max: 1", "menor que"),
    ("variavel: t\nde: 1\nate: 2\ncurva: t\nescala_y: log\ny_min: 0", "maiores que zero"),
    ("variavel: t\nde: 0\nate: 1\ncurva: t\ny_max: muito", "número"),
    ("variavel: t\nde: 0\nate: 1\ncurva: t\ngrade: talvez", "grade"),
])
def test_r43_estilo_ruim_explica(spec, trecho):
    with pytest.raises(ErroDeLeitura, match=trecho):
        ler_grafico(spec)


def test_r48_legenda_do_grafico():
    g = calcular_formulas([("g", "variavel: t\nde: 0\nate: 1\npontos: 3\ncurva: t^2\nnome: Parábola\ncor: azul\n"
                                 "curva: t\nponto: 1; 2\nnome: medidas", "grafico")])[0]
    assert g.erro is None
    assert [(s["nome"], s.get("legenda")) for s in g.grafico["series"]] == \
        [("t^2", "Parábola"), ("t", None), ("pontos", "medidas")]
    erro = calcular_formulas([("g", "nome: solto\nponto: 1; 2", "grafico")])[0]
    assert erro.erro == "gráfico, linha 1 (nome): o nome vem logo abaixo de uma curva ou de um ponto"
