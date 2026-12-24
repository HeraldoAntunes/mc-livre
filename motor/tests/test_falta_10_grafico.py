# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Falta para a 1.0, grupo (a), gráfico: a variável de cada traço e a faixa em grau no polar."""
import math

import pytest

from mc_motor.calculo import calcular_formulas
from mc_motor.grafico import ler_grafico
from mc_motor.linear import ErroDeLeitura


def _g(spec, antes=(), opcoes=None):
    regioes = [(f"a{k}", t, "formula", {}) for k, t in enumerate(antes)] + [("g", spec, "grafico", opcoes or {})]
    return calcular_formulas(regioes)[-1]


def _ok(spec, antes=(), opcoes=None):
    r = _g(spec, antes, opcoes)
    assert r.erro is None and r.aviso is None, (r.erro, r.aviso)
    return r.grafico


def _pares(serie):
    return [(x, y) for x, y in zip(serie["x"], serie["y"]) if x is not None and y is not None]


# ---------- uma variável por traço ----------

def test_uma_linha_variavel_so_vale_para_o_grafico_todo_esteja_onde_estiver():
    # o arquivo de antes: a variavel logo abaixo do polar era (e continua) do gráfico todo
    g = ler_grafico("curva: t^2\npolar: 1\nvariavel: t\nde: 0\nate: 2")
    assert g.variavel == "t" and all(t.variavel is None for t in g.tracos)
    assert g.de is not None and all(t.de is None for t in g.tracos)


def test_variavel_logo_abaixo_do_traco_vale_so_para_ele():
    g = ler_grafico("variavel: x\nde: 0\nate: 5\ncurva: x^2\npolar: 1 + cos(θ)\nvariavel: θ\n"
                    "curva: (cos(t); sin(t))\ncor: vermelho\nvariavel: t\nde: 0\nate: π")
    assert g.variavel == "x"
    funcao, polar, param = g.tracos
    assert funcao.variavel is None
    assert polar.variavel == "θ" and polar.de is None
    assert param.variavel == "t" and param.de is not None and param.ate is not None
    assert g.estilos[2]["cor"] == "#c0392b"  # o estilo no meio do bloco continua valendo


def test_curva_polar_e_parametrico_cada_um_com_a_sua_variavel():
    g = _ok("variavel: x\nde: 0\nate: 2\npontos: 5\ncurva: x^2\n"
            "polar: 1\nvariavel: θ\n"
            "curva: (cos(t); sin(t))\nvariavel: t\nde: 0\nate: π")
    funcao, polar, param = g["series"]
    assert _pares(funcao) == pytest.approx([(0, 0), (0.5, 0.25), (1, 1), (1.5, 2.25), (2, 4)])
    # o polar sem de e ate: uma volta inteira, com os 5 pontos do gráfico
    assert len(polar["x"]) == 5 and all(abs(math.hypot(x, y) - 1) < 1e-12 for x, y in _pares(polar))
    assert _pares(polar)[2] == pytest.approx((-1, 0), abs=1e-12)
    # o paramétrico de 0 a π: meia volta, por cima
    assert _pares(param)[0] == pytest.approx((1, 0)) and _pares(param)[-1] == pytest.approx((-1, 0), abs=1e-12)
    assert all(y >= -1e-12 for _, y in _pares(param))
    assert g["nome_x"] == "x"


def test_variavel_do_traco_sem_de_e_ate_usa_os_do_grafico():
    g = _ok("variavel: x\nde: 1\nate: 3\npontos: 3\ncurva: x\ncurva: 2 * u\nvariavel: u")
    assert g["series"][1]["x"] == pytest.approx([1, 2, 3])
    assert g["series"][1]["y"] == pytest.approx([2, 4, 6])


def test_curva_so_com_variaveis_dos_tracos_sem_variavel_geral():
    g = _ok("curva: a^2\nvariavel: a\nde: 0\nate: 1\npontos: 3\ncurva: 3 * b\nvariavel: b\nde: 1\nate: 2")
    assert g["series"][0]["y"] == pytest.approx([0, 0.25, 1])
    assert g["series"][1]["x"] == pytest.approx([1, 1.5, 2])
    assert g["nome_x"] == "a"


def test_variavel_do_traco_errada_explica():
    with pytest.raises(ErroDeLeitura, match="de e ate"):
        ler_grafico("variavel: x\nde: 0\nate: 1\ncurva: x\ncurva: u\nvariavel: u\nde: 0")
    # abaixo dos vetores e da superfície, a variavel é a do gráfico (o eixo x da malha)
    g = ler_grafico("curva: x\nvariavel: x\nde: 0\nate: 1\npontos: [1; 2]; [3; 4]\nvariavel: u")
    assert g.tracos[0].variavel == "x" and g.tracos[1].variavel is None and g.variavel == "u"
    g = ler_grafico("superficie: x + y\nvariavel: x\nde: 0\nate: 1\nvariavel_y: y\nde_y: 0\nate_y: 1\n"
                    "curva3d: (s; s; s)\nvariavel: s\nde: 0\nate: 1")
    assert g.variavel == "x" and g.tracos[0].variavel is None and g.tracos[1].variavel == "s"


def test_curva3d_com_a_sua_variavel_ao_lado_da_superficie():
    g = _ok("superficie: x + y\nvariavel: x\nde: 0\nate: 1\nvariavel_y: y\nde_y: 0\nate_y: 1\nmalha: 3\n"
            "curva3d: (s; s; 2 * s)\nvariavel: s\nde: 0\nate: 1\npontos: 3")
    c = g["curvas3d"][0]
    assert c["x"] == pytest.approx([0, 0.5, 1]) and c["z"] == pytest.approx([0, 1, 2])
    assert g["superficie"]["x"] == pytest.approx([0, 0.5, 1])


def test_variavel_do_traco_ida_e_volta_no_mcl():
    from mc_motor.formato import canonico
    texto = ("mc-livre 1\n::: grafico {id=g1 x=20 y=140 w=130 h=90}\nvariavel: x\nde: 0\nate: 1\ncurva: x\npolar: 1\n"
             "variavel: θ\n:::\n")
    assert "polar: 1\nvariavel: θ" in canonico(texto)


# ---------- faixa com [°] no polar ----------

def _volta(serie):
    return [round(math.degrees(math.atan2(y, x))) % 360 for x, y in _pares(serie)]


def test_faixa_em_grau_no_polar_conta_em_grau():
    em_grau = _ok("polar: 1\nvariavel: θ", antes=("θ := 0 [°]; 90 [°]..270 [°]",))["series"][0]
    assert _volta(em_grau) == [0, 90, 180, 270]
    com_sinal = _ok("polar: 1\nvariavel: θ", antes=("θ := 0°; 90°..270°",))["series"][0]
    assert _volta(com_sinal) == [0, 90, 180, 270]
    # em radiano escrito, também já vem convertido (folha em grau)
    em_rad = _ok("polar: 1\nvariavel: θ", antes=("θ := 0 [rad]; (π / 2) [rad]..(3 * π / 2) [rad]",))["series"][0]
    assert _volta(em_rad) == [0, 90, 180, 270]


def test_faixa_sem_unidade_no_polar_continua_na_unidade_da_folha():
    em_numero = _ok("polar: 1\nvariavel: θ", antes=("θ := 0; 90..270",))["series"][0]
    assert _volta(em_numero) == [0, 90, 180, 270]
    em_rad = _ok("polar: 1\nvariavel: θ", antes=("θ := 0; 0,5..1",), opcoes={"angulo": "radiano"})["series"][0]
    assert _pares(em_rad)[1] == pytest.approx((math.cos(0.5), math.sin(0.5)))


def test_faixa_feita_de_nomes_em_grau_e_de_e_ate_por_nome():
    s = _ok("polar: 1\nvariavel: θ", antes=("a := 90°", "θ := 0; a..3 * a"))["series"][0]
    assert _volta(s) == [0, 90, 180, 270]
    s = _ok("polar: 1\nvariavel: φ\nde: 0\nate: a\npontos: 3", antes=("a := 90°",))["series"][0]
    assert _volta(s) == [0, 45, 90]


# ---------- π como radiano no polar ----------

def test_polar_com_pi_sem_unidade_conta_em_radiano_e_2pi_da_a_volta_inteira():
    s = _ok("polar: 1\nvariavel: θ\nde: 0\nate: 2 * π\npontos: 5")["series"][0]  # folha em grau (de fábrica)
    assert _volta(s) == [0, 90, 180, 270, 0]
    s = _ok("polar: 1\nvariavel: θ\nde: π / 2\nate: π\npontos: 3")["series"][0]
    assert _volta(s) == [90, 135, 180]
    # com pi escrito em letras, e por um nome feito com π
    assert _volta(_ok("polar: 1\nvariavel: θ\nde: 0\nate: pi\npontos: 3")["series"][0]) == [0, 90, 180]
    assert _volta(_ok("polar: 1\nvariavel: θ\nde: 0\nate: 2 * a\npontos: 3", antes=("a := π / 2",))["series"][0]) == [0, 90, 180]
    # faixa definida acima com π
    s = _ok("polar: 1\nvariavel: θ", antes=("θ := 0; π / 2..3 * π / 2",))["series"][0]
    assert _volta(s) == [0, 90, 180, 270]
    # na folha em radiano, igual
    s = _ok("polar: 1\nvariavel: θ\nde: 0\nate: 2 * π\npontos: 5", opcoes={"angulo": "radiano"})["series"][0]
    assert _volta(s) == [0, 90, 180, 270, 0]


def test_polar_sem_pi_e_sem_unidade_segue_a_unidade_da_folha():
    assert _volta(_ok("polar: 1\nvariavel: θ\nde: 0\nate: 180\npontos: 3")["series"][0]) == [0, 90, 180]
    # 6,28 sem π é 6,28° na folha em grau (só o π muda a regra)
    s = _ok("polar: 1\nvariavel: θ\nde: 0\nate: 6,28\npontos: 2")["series"][0]
    assert math.degrees(math.atan2(*reversed(_pares(s)[1]))) == pytest.approx(6.28)
    # com unidade escrita, já vem convertido, com ou sem π
    assert _volta(_ok("polar: 1\nvariavel: θ\nde: 0\nate: π [rad]\npontos: 3")["series"][0]) == [0, 90, 180]
    # π redefinido pela folha é um nome como outro (conta na unidade da folha)
    assert _volta(_ok("polar: 1\nvariavel: θ\nde: 0\nate: π\npontos: 3", antes=("π := 180",))["series"][0]) == [0, 90, 180]
