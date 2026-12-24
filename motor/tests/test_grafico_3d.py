# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
""" gráfico 3D. Superfície z(x; y) em malha, curva 3D paramétrica, unidades nos três
eixos, limites da malha, a vista e a ida e volta do .mcl. Dados sintéticos; os pontos conferem pela conta à mão
(z = x² + y² em pontos conhecidos, hélice de raio 1)."""
import math

import pytest

from mc_motor.calculo import calcular_formulas
from mc_motor.formato import canonico, folha_para_texto, texto_para_folha
from mc_motor.grafico import MAX_MALHA, MALHA_PADRAO, VISTA_PADRAO, ler_grafico, trio_parametrico

PARABOLOIDE = "superficie: x^2 + y^2\nvariavel: x\nde: -2\nate: 2\nvariavel_y: y\nde_y: -1\nate_y: 1"


def _g(spec, antes=()):
    regioes = [(f"a{k}", t, "formula", {}) for k, t in enumerate(antes)] + [("g", spec, "grafico", {})]
    return calcular_formulas(regioes)[-1]


def _ok(spec, antes=()):
    r = _g(spec, antes)
    assert r.erro is None and r.aviso is None, (r.erro, r.aviso)
    return r.grafico


# ---------- pontos da malha ----------

def test_paraboloide_confere_em_pontos_conhecidos():
    g = _ok(PARABOLOIDE + "\nmalha: 5; 3")
    s = g["superficie"]
    assert g["tres_d"] is True and g["series"] == []
    assert s["x"] == [-2.0, -1.0, 0.0, 1.0, 2.0] and s["y"] == [-1.0, 0.0, 1.0]
    assert len(s["z"]) == 3 and all(len(linha) == 5 for linha in s["z"])  # z[j][i] = z(x_i; y_j)
    assert s["z"][1][2] == 0.0          # (0; 0)
    assert s["z"][0][0] == 5.0          # (-2; -1): 4 + 1
    assert s["z"][2][3] == 2.0          # (1; 1)
    assert s["z"][1][4] == 4.0          # (2; 0)
    for j, y in enumerate(s["y"]):
        for i, x in enumerate(s["x"]):
            assert s["z"][j][i] == pytest.approx(x * x + y * y, abs=1e-15)


def test_malha_padrao_e_passo_exato():
    s = _ok(PARABOLOIDE)["superficie"]
    assert len(s["x"]) == len(s["y"]) == MALHA_PADRAO
    assert s["x"][-1] == 2.0 and s["y"][-1] == 1.0 and s["x"][15] == 0.0  # o último ponto é exato (achado A4)


def test_usa_o_que_esta_acima_e_buraco_na_divisao_por_zero():
    g = _ok("superficie: k / x\nvariavel: x\nde: -1\nate: 1\nvariavel_y: y\nde_y: 0\nate_y: 1\nmalha: 3; 2",
            antes=["k := 3"])
    assert g["superficie"]["z"] == [[-3.0, None, 3.0], [-3.0, None, 3.0]]


def test_nome_nao_definido_avisa_o_traco_todo():
    r = _g(PARABOLOIDE.replace("x^2 + y^2", "x + w") + "\nmalha: 3")
    assert r.erro is None and "w" in r.aviso and r.grafico["superficie"] is None


# ---------- unidades nos três eixos ----------

def test_unidades_nos_tres_eixos():
    g = _ok("superficie: x * y\nvariavel: x\nde: 0 [m]\nate: 2 [m]\nvariavel_y: y\nde_y: 0 [cm]\nate_y: 100 [cm]\n"
            "malha: 3\nunidade_y: cm\nunidade_z: cm^2\nrotulo_z: Área")
    s = g["superficie"]
    assert (g["unidade_x"], g["unidade_y"], g["unidade_z"]) == ("m", "cm", "cm^2")
    assert s["y"] == [0.0, 50.0, 100.0]
    assert s["z"][2][2] == pytest.approx(20000.0)  # 2 m · 1 m = 20 000 cm²
    assert g["rotulo_z"] == "Área" and (g["nome_x"], g["nome_y"]) == ("x", "y")


def test_unidade_do_eixo_z_sem_pedido_vem_do_si():
    g = _ok("superficie: x + y\nvariavel: x\nde: 0 [kN]\nate: 1 [kN]\nvariavel_y: y\nde_y: 0 [N]\nate_y: 5 [N]\nmalha: 2")
    assert g["unidade_z"] == "N" and g["superficie"]["z"][1][1] == 1005.0


def test_unidade_que_nao_combina_avisa():
    r = _g(PARABOLOIDE + "\nmalha: 3\ncurva3d: (t; t; t [m])\nvariavel_t: t\nde_t: 0\nate_t: 1")
    assert "eixo z" in r.aviso


# ---------- curva 3D ----------

def test_helice_de_raio_1():
    g = _ok("curva3d: (cos(t); sin(t); t / (2 * π))\nvariavel: t\nde: 0\nate: 4 * π\npontos: 9\nnome: hélice\n"
            "cor: vermelho")
    c = g["curvas3d"][0]
    assert g["superficie"] is None and len(c["x"]) == 9
    for x, y in zip(c["x"], c["y"]):
        assert math.hypot(x, y) == pytest.approx(1, abs=1e-12)
    assert c["z"][-1] == pytest.approx(2) and c["legenda"] == "hélice" and c["cor"] == "#c0392b"


def test_superficie_com_curva3d_pelo_parametro_proprio():
    g = _ok(PARABOLOIDE + "\nmalha: 3\ncurva3d: (cos(s); sin(s); 1)\nvariavel_t: s\nde_t: 0\nate_t: 2 * π\npontos: 5")
    assert g["superficie"]["z"][1][1] == 0.0 and g["curvas3d"][0]["z"] == [1.0] * 5


def test_trio_parametrico():
    assert trio_parametrico("(cos(t); sin(t); f(a; b))") == ("cos(t)", " sin(t)", " f(a; b)")
    assert trio_parametrico("(t; t)") is None and trio_parametrico("(a) * (b; c; d)") is None


# ---------- limites e linhas ruins ----------

@pytest.mark.parametrize("spec, trecho", [
    (PARABOLOIDE + f"\nmalha: {MAX_MALHA + 1}", "malha"),
    (PARABOLOIDE + "\nmalha: 1", "malha"),
    (PARABOLOIDE + "\nmalha: 3; 3; 3", "malha"),
    (PARABOLOIDE + "\nmalha: muitos", "malha"),
    ("superficie: x + y\nvariavel: x\nde: 0\nate: 1", "variavel_y"),
    ("superficie: x + y\nvariavel: x\nde: 0\nate: 1\nvariavel_y: y", "de_y"),
    ("superficie: x\nvariavel: x\nde: 0\nate: 1\nvariavel_y: x\nde_y: 0\nate_y: 1", "diferentes"),
    (PARABOLOIDE + "\ncurva: x^2", "não se mistura"),
    (PARABOLOIDE + "\nponto: 1; 1", "não se mistura"),
    (PARABOLOIDE + "\nsuperficie: x", "uma superfície só"),
    (PARABOLOIDE + "\nz_min: 3\nz_max: 1", "z_min tem de ser menor que z_max"),
    (PARABOLOIDE + "\nescala_z: log\nz_min: 0", "z_min e z_max maiores que zero"),
    (PARABOLOIDE + "\nescala_z: cubica", "linear ou log"),
    ("variavel: x\nde: 0\nate: 1\ncurva: x\nz_min: 0", "são do gráfico 3D"),
    ("variavel: x\nde: 0\nate: 1\ncurva: x\nescala_z: log", "são do gráfico 3D"),
    (PARABOLOIDE + "\ncurva3d: (t; t)", "três expressões"),
    (PARABOLOIDE + "\ncurva3d: (t; t; t)", "parâmetro"),
    (PARABOLOIDE + "\nvista: 30", "azimute; elevação"),
    (PARABOLOIDE + "\nvista: 30; 91", "-90 a 90"),
    (PARABOLOIDE + "\nvariavel_y: 2", "é um nome"),
])
def test_linhas_ruins_explicam(spec, trecho):
    r = _g(spec)
    assert trecho in (r.erro or ""), (r.erro, r.aviso)


def test_malha_maxima_cabe_no_prazo():
    import time
    t0 = time.monotonic()
    s = _ok(PARABOLOIDE + f"\nmalha: {MAX_MALHA}")["superficie"]
    assert len(s["z"]) == MAX_MALHA and len(s["z"][0]) == MAX_MALHA
    assert time.monotonic() - t0 < 10  # o prazo de sempre de uma região (prazo.PRAZO_PADRAO)


# ---------- a vista ----------

def test_vista_padrao_e_vista_guardada():
    assert _ok(PARABOLOIDE + "\nmalha: 2")["vista"] == list(VISTA_PADRAO)
    assert _ok(PARABOLOIDE + "\nmalha: 2\nvista: -60,5; 40")["vista"] == [-60.5, 40.0]
    assert _ok(PARABOLOIDE + "\nmalha: 2\nvista: 370; -10")["vista"] == [10.0, -10.0]  # o azimute dá a volta
    assert ler_grafico(PARABOLOIDE + "\nvista: 200; 0").vista == (-160.0, 0.0)


def test_o_2d_de_antes_nao_muda():
    g = _ok("variavel: x\nde: 0\nate: 1\npontos: 2\ncurva: x")
    assert "tres_d" not in g and g["series"][0]["y"] == [0.0, 1.0]


# ---------- ida e volta do .mcl ----------

GRAFICO_3D = ("titulo: Paraboloide\nsuperficie: x^2 + y^2\nnome: tigela\nvariavel: x\nde: -2 [m]\nate: 2 [m]\n"
              "variavel_y: y\nde_y: -2 [m]\nate_y: 2 [m]\nmalha: 41; 21\nunidade_z: m^2\nrotulo_z: Altura\n"
              "curva3d: (cos(t) [m]; sin(t) [m]; 1 [m^2])\ncor: vermelho\nvariavel_t: t\nde_t: 0\nate_t: 2 * π\n"
              "vista: -60; 40")


def test_grafico_3d_ida_e_volta_no_mcl():
    texto = f"mc-livre 1\n::: grafico {{id=g1 x=20 y=40 w=120 h=80}}\n{GRAFICO_3D}\n:::\n"
    c = canonico(texto)
    assert canonico(c) == c and GRAFICO_3D in c
    folha = texto_para_folha(c)
    assert folha["regioes"][0]["conteudo"] == GRAFICO_3D
    assert canonico(folha_para_texto(folha)) == c
    g = _ok(folha["regioes"][0]["conteudo"])
    assert g["vista"] == [-60.0, 40.0] and len(g["superficie"]["x"]) == 41 and len(g["superficie"]["y"]) == 21
    assert g["unidade_z"] == "m^2" and g["superficie"]["z"][10][20] == 0.0


# ---------- z_min, z_max e escala log (prova no PC) ----------

def test_z_min_e_z_max_vao_para_a_janela_e_a_malha_fica_inteira():
    g = _ok(PARABOLOIDE + "\nmalha: 5; 3\nz_min: 0,5\nz_max: 4")
    assert g["z_min"] == 0.5 and g["z_max"] == 4.0
    # o motor manda a malha inteira; a janela corta na altura (o corte limpo passa no meio da face)
    assert g["superficie"]["z"][0][0] == 5.0 and g["superficie"]["z"][1][2] == 0.0
    assert "z_min" not in _ok(PARABOLOIDE + "\nmalha: 2")


def test_z_min_sozinho_vale():
    g = _ok(PARABOLOIDE + "\nmalha: 2\nz_max: 3")
    assert g["z_max"] == 3.0 and "z_min" not in g


def test_escala_log_no_z_com_superficie_positiva():
    g = _ok("superficie: 10^(x + y)\nvariavel: x\nde: 0\nate: 2\nvariavel_y: y\nde_y: 0\nate_y: 1\nmalha: 3; 2\n"
            "escala_z: log")
    assert g["escala_z"] == "log" and g["escala_x"] == "linear"
    assert g["superficie"]["z"][0] == pytest.approx([1.0, 10.0, 100.0]) and g["superficie"]["z"][1][2] == pytest.approx(1000.0)


def test_escala_log_no_z_com_valor_zero_da_erro_claro():
    r = _g(PARABOLOIDE + "\nmalha: 5; 3\nescala_z: log")
    msg = r.erro or r.aviso or ""  # como a unidade que não combina: a região mostra a mensagem
    assert "escala logarítmica no eixo z" in msg and "(0; 0)" in msg and "z = 0" in msg, msg
    assert "maior que zero" in msg and "z_min" in msg


def test_escala_log_no_z_abaixo_do_z_min_e_corte():
    g = _ok(PARABOLOIDE + "\nmalha: 5; 3\nescala_z: log\nz_min: 0,1")
    assert g["superficie"]["z"][1][2] is None and g["superficie"]["z"][0][0] == 5.0


def test_escala_log_no_x_e_no_y_da_superficie_passo_no_logaritmo():
    g = _ok("superficie: x * y\nvariavel: x\nde: 1\nate: 100\nvariavel_y: y\nde_y: 1\nate_y: 1000\nmalha: 3; 4\n"
            "escala_x: log\nescala_y: log")
    s = g["superficie"]
    assert s["x"] == pytest.approx([1.0, 10.0, 100.0]) and s["y"] == pytest.approx([1.0, 10.0, 100.0, 1000.0])
    assert g["escala_x"] == g["escala_y"] == "log"


def test_curva3d_com_valor_negativo_em_eixo_log_da_erro_claro():
    r = _g("curva3d: (cos(t); sin(t); t)\nvariavel: t\nde: 0\nate: 1\npontos: 3\nescala_x: log")
    # x = cos(t) fica positivo de 0 a 1 (log no x passa); y = sin(0) = 0 (log no y explica)
    assert r.erro is None, r.erro
    r = _g("curva3d: (cos(t); sin(t); t)\nvariavel: t\nde: 0\nate: 1\npontos: 3\nescala_y: log")
    msg = r.erro or r.aviso or ""
    assert "escala logarítmica no eixo y" in msg and "t = 0" in msg and "y = 0" in msg, msg


def test_escala_log_no_x_da_superficie_com_de_negativo_explica():
    r = _g(PARABOLOIDE + "\nescala_x: log")
    assert "escala logarítmica no eixo x da superfície pede de e ate maiores que zero" in (r.erro or r.aviso or "")


def test_z_min_e_escala_ida_e_volta_no_mcl():
    spec = PARABOLOIDE + "\nz_min: 0,5\nz_max: 4\nescala_z: log"
    texto = f"mc-livre 1\n::: grafico {{id=g1 x=20 y=40 w=120 h=80}}\n{spec}\n:::\n"
    c = canonico(texto)
    assert canonico(c) == c and texto_para_folha(c)["regioes"][0]["conteudo"] == spec


# ---------- x_min, x_max, y_min e y_max no 3D ----------

def test_x_e_y_min_e_max_vao_para_a_janela_no_3d_e_a_malha_fica_inteira():
    g = _ok(PARABOLOIDE + "\nmalha: 5; 3\nx_min: -1\nx_max: 1,5\ny_min: -0,5\ny_max: 1")
    assert (g["x_min"], g["x_max"], g["y_min"], g["y_max"]) == (-1.0, 1.5, -0.5, 1.0)
    # o motor manda a malha do domínio inteiro (de/ate); quem corta é a janela, como no z
    assert g["superficie"]["x"] == [-2.0, -1.0, 0.0, 1.0, 2.0] and g["superficie"]["z"][0][0] == 5.0
    assert "x_min" not in _ok(PARABOLOIDE + "\nmalha: 2")


def test_x_min_sozinho_vale_no_3d():
    g = _ok("curva3d: (cos(t); sin(t); t)\nvariavel: t\nde: 0\nate: 1\npontos: 3\ny_max: 0,5")
    assert g["y_max"] == 0.5 and "y_min" not in g and "x_min" not in g


@pytest.mark.parametrize("spec, trecho", [
    (PARABOLOIDE + "\nx_min: 1\nx_max: 1", "x_min tem de ser menor que x_max"),
    (PARABOLOIDE + "\ny_min: 2\ny_max: 0", "y_min tem de ser menor que y_max"),
    (PARABOLOIDE + "\nescala_y: log\ny_min: 0", "eixo y pede y_min e y_max maiores que zero"),
    (PARABOLOIDE + "\nx_max: abc", "x_max"),
])
def test_limites_de_x_e_y_ruins_no_3d(spec, trecho):
    r = _g(spec)
    assert trecho in (r.erro or r.aviso or ""), (r.erro, r.aviso)


def test_escala_log_no_y_da_curva3d_abaixo_do_y_min_e_corte():
    # y = sin(t) vale 0 em t = 0: sem y_min, erro claro (com a dica); com y_min: 0,1, o ponto vira corte
    r = _g("curva3d: (cos(t); sin(t); t)\nvariavel: t\nde: 0\nate: 1\npontos: 3\nescala_y: log")
    assert "y_min maior que zero" in (r.erro or r.aviso or "")
    g = _ok("curva3d: (cos(t); sin(t); t)\nvariavel: t\nde: 0\nate: 1\npontos: 3\nescala_y: log\ny_min: 0,1")
    c = g["curvas3d"][0]
    assert c["y"][0] is None and c["x"][0] is None and c["y"][2] == pytest.approx(math.sin(1))


def test_x_e_y_limites_ida_e_volta_no_mcl():
    spec = PARABOLOIDE + "\nx_min: -1\nx_max: 1\ny_min: 0\ny_max: 0,5"
    texto = f"mc-livre 1\n::: grafico {{id=g1 x=20 y=40 w=120 h=80}}\n{spec}\n:::\n"
    c = canonico(texto)
    assert canonico(c) == c and texto_para_folha(c)["regioes"][0]["conteudo"] == spec
