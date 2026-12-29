# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O nome do eixo é o da escala dos números dele (°C, °F ou K), e a onda que os pontos não acompanham sai com aviso."""
import pytest

from mc_motor.calculo import calcular_formulas

T, R = "T := [0 | 50 | 100] [°C]", "R := [100 | 119 | 138] [Ω]"
CURVA = "variavel: T\nde: 0 [°C]\nate: 100 [°C]\npontos: 3\n"


def _r(spec, *antes):
    return calcular_formulas([*[(str(i), a) for i, a in enumerate(antes)], ("g", spec, "grafico")])[-1]


def _xy(g, k=0):
    return [round(v, 6) for v in g["series"][k]["x"]], [round(v, 6) for v in g["series"][k]["y"]]


@pytest.mark.parametrize("faixa, curva, y, avisa", [
    # 0, 50 e 100 °C: só o 0 é menor que 50
    ("de: 0 [°C]\nate: 100 [°C]", "se(T < 50 [°C]; 1; 2)", [1, 2, 2], False),
    ("de: 0 [°C]\nate: 100 [°C]\nunidade_x: °C", "se(T < 50 [°C]; 1; 2)", [1, 2, 2], False),
    ("de: 32 [°F]\nate: 212 [°F]", "se(T < 50 [°C]; 1; 2)", [1, 2, 2], False),
    ("de: 273,15 [K]\nate: 373,15 [K]", "se(T < 60 [°C]; 1; 2)", [1, 1, 2], False),
    # a metade da temperatura (136,575 K, 161,575 K e 186,575 K) já não se sabe o que é, e o aviso fica: as três são menores que 323,15 K
    ("de: 0 [°C]\nate: 100 [°C]", "se(T/2 < 50 [°C]; 1; 2)", [1, 1, 1], True),
])
def test_variavel_em_temperatura_comparada_com_grau_celsius(faixa, curva, y, avisa):
    r = _r(f"variavel: T\n{faixa}\npontos: 3\ncurva: {curva}")
    assert not r.erro and _xy(r.grafico)[1] == y
    assert ("comparado com uma temperatura" in str(r.aviso) + str(r.grafico)) is avisa


@pytest.mark.parametrize("spec, unidades, x, y", [
    ("pontos: T; R", ("°C", "Ω"), [0, 50, 100], [100, 119, 138]),
    ("pontos: R; T", ("Ω", "°C"), [100, 119, 138], [0, 50, 100]),
    ("ponto: 20 [°C]; 3", ("°C", ""), [20], [3]),
    ("ponto: 20 [°C]; 68 [°F]", ("°C", "°F"), [20], [68]),
    ("variavel: x\nde: 0\nate: 2\npontos: 3\ncurva: 20 [°C] + x * 5 [Δ°C]", ("", "°C"), [0, 1, 2], [20, 25, 30]),
    # sem pedido, a curva em função da temperatura continua em K, como nas folhas de antes
    (CURVA + "curva: T * 1 [1/K]", ("K", ""), [273.15, 323.15, 373.15], [273.15, 323.15, 373.15]),
    (CURVA + "curva: T - 20 [°C]", ("K", "K"), [273.15, 323.15, 373.15], [-20, 30, 80]),
    (CURVA + "curva: T * 1 [1/K]\nunidade_x: °C", ("°C", ""), [0, 50, 100], [273.15, 323.15, 373.15]),
    (CURVA + "curva: T * 1 [1/K]\nunidade_x: °F", ("°F", ""), [32, 122, 212], [273.15, 323.15, 373.15]),
    (CURVA + "curva: T + 5 [Δ°C]\nunidade_x: °C\nunidade_y: °C", ("°C", "°C"), [0, 50, 100], [5, 55, 105]),
    (CURVA + "curva: (T; T * 1 [1/K])\nunidade_x: °C", ("°C", ""), [0, 50, 100], [273.15, 323.15, 373.15]),
])
def test_o_eixo_diz_a_escala_dos_numeros(spec, unidades, x, y):
    g = _r(spec, T, R).grafico
    assert (g["unidade_x"], g["unidade_y"]) == unidades and _xy(g) == (x, y)


@pytest.mark.parametrize("outra", ["U := [32 | 122 | 212] [°F]", "U := [273,15 | 323,15 | 373,15] [K]"])
def test_escalas_diferentes_no_mesmo_eixo_vao_para_kelvin(outra):
    g = _r("pontos: T; R\npontos: U; R", T, R, outra).grafico
    assert g["unidade_x"] == "K" and _xy(g, 0) == _xy(g, 1) == ([273.15, 323.15, 373.15], [100, 119, 138])


def test_os_pontos_em_celsius_caem_sobre_a_curva():
    g = _r(CURVA + "pontos: T; R\ncurva: 100 [Ω] * (1 + 0,0038 [1/K] * (T - 0 [°C]))", T, R).grafico
    assert g["unidade_x"] == "K" and _xy(g, 0) == _xy(g, 1)


def test_superficie_com_o_eixo_em_celsius():
    base = "superficie: x * T\nvariavel: x\nde: 0\nate: 1\nvariavel_y: T\nde_y: 0 [°C]\nate_y: 100 [°C]\nmalha: 2"
    a, b = _r(base).grafico, _r(base + "\nunidade_y: °C").grafico
    assert (a["unidade_y"], a["superficie"]["y"]) == ("K", [273.15, 373.15]) and (b["unidade_y"], b["superficie"]["y"]) == ("°C", [0, 100])
    assert a["superficie"]["z"] == b["superficie"]["z"]


def _onda(curva, de, ate, mais="", *antes):
    r = _r(f"variavel: t\nde: {de}\nate: {ate}\ncurva: {curva}{mais}", *antes)
    return r.grafico["series"][0]["tracado"].get("aviso")


@pytest.mark.parametrize("curva, de, ate, conselho, antes", [
    ("sen(200*π*t)", "0", "1", "Use pontos: 1000.", ()), ("sen(2*π*60*t)", "0", "1", "Use pontos: 600.", ()),
    ("311 [V] * cos(2*π*60 [Hz]*t)", "0 [s]", "1 [s]", "Use pontos: 600.", ()), ("sen(t)", "0 [°]", "36000 [°]", "Use pontos: 1000.", ()),
    ("f(t)", "0", "1", "Use pontos: 800.", ("ω := 500", "f(x) := exp(-x)*cos(ω*x)")), ("se(t < 0,5; sen(200*π*t); 0)", "0", "1", "Use pontos: 1000.", ()),
    ("sen(1/t)", "0,001", "1", "Diminua o intervalo.", ()), ("(cos(50*t); sen(t))", "0", "2*π", "Use pontos: 500.", ()),
])
def test_onda_rapida_avisa(curva, de, ate, conselho, antes):
    assert _onda(curva, de, ate, "", *antes) == f"Onda rápida demais. O desenho pode enganar. {conselho}"


@pytest.mark.parametrize("curva, de, ate, mais", [
    ("sen(2*π*60*t)", "0", "0,05", ""), ("sen(200*π*t)", "0", "1", "\npontos: 1000"), ("sen(2*π*20*t)", "0", "1", ""), ("t^2", "0", "100", ""), ("tan(3*t)", "0", "6", ""),
])
def test_onda_bem_desenhada_nao_avisa(curva, de, ate, mais):
    assert _onda(curva, de, ate, mais) is None


def test_o_aviso_leva_o_codigo_para_a_tela():
    partes = _r("variavel: t\nde: 0\nate: 1\ncurva: sen(200*π*t)").grafico["series"][0]["tracado"]["aviso_partes"]
    assert partes[0]["codigo"] == "dominio_grafico.onda_rapida" and partes[0]["campos"]["falta"] in (1000, "1000")


def test_o_aviso_da_onda_nao_muda_os_pontos():
    g = _r("variavel: t\nde: 0\nate: 1\ncurva: sen(200*π*t)").grafico
    assert len(g["series"][0]["x"]) == 101 and g["avisos"] == []


def test_onda_rapida_no_polar_e_no_3d():
    assert "Diminua o intervalo." in _r("polar: 1 + cos(20*θ)\nvariavel: θ\nde: 0\nate: 200*π").grafico["series"][0]["tracado"]["aviso"]
    assert "Use pontos: 1000." in _r("curva3d: (cos(t); sen(t); t)\nvariavel: t\nde: 0\nate: 200*π").aviso
    r = _r("superficie: sen(16*x)*y\nvariavel: x\nde: 0\nate: 3\nvariavel_y: y\nde_y: 0\nate_y: 1")
    assert "Use malha: 80." in r.aviso and r.grafico["superficie"]
