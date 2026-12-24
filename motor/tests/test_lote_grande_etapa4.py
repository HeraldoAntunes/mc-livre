# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
""" gráficos paramétrico, polar e por vetores, o → com vetor e matriz e o → numa
definição (`f := expr ->`). Dados sintéticos. As curvas conferem pela geometria (círculo de raio 2, rosácea de três
pétalas) e o simbólico pelo SymPy (derivada elemento a elemento)."""
import math

import pytest
import sympy as sp

from mc_motor import calculo as C
from mc_motor import simbolico as S
from mc_motor.calculo import calcular_formulas
from mc_motor.escrita import latex, linear
from mc_motor.formato import canonico, folha_para_texto, texto_para_folha
from mc_motor.grafico import ler_grafico, par_parametrico, partir_no_topo
from mc_motor.latex import ler_latex
from mc_motor.linear import Definicao, DefinicaoDeFuncao, ErroDeLeitura, ler_expressao, ler_formula


def _g(spec, antes=(), opcoes=None):
    regioes = [(f"a{k}", t, "formula", {}) for k, t in enumerate(antes)] + [("g", spec, "grafico", opcoes or {})]
    return calcular_formulas(regioes)[-1]


def _ok(spec, antes=(), opcoes=None):
    r = _g(spec, antes, opcoes)
    assert r.erro is None and r.aviso is None, (r.erro, r.aviso)
    return r.grafico


def _pares(serie):
    return [(x, y) for x, y in zip(serie["x"], serie["y"]) if x is not None and y is not None]


# ---------- leitura das linhas novas ----------

@pytest.mark.parametrize("texto, par", [
    ("(2 * cos(t); 2 * sin(t))", ("2 * cos(t)", " 2 * sin(t)")),
    ("(t; [1; 2]_[1])", ("t", " [1; 2]_[1]")),
    ("(t + 1) * (t - 1)", None),   # o primeiro parêntese fecha antes do fim: é uma curva y(x)
    ("(t + 1)", None),             # sem ; no topo
    ("t^2", None),
])
def test_par_parametrico(texto, par):
    assert par_parametrico(texto) == par


def test_partir_no_topo_respeita_colchetes():
    assert partir_no_topo("[1; 2]; [3; 4]") == ["[1; 2]", " [3; 4]"]
    assert partir_no_topo("f(a; b)") == ["f(a; b)"]


def test_tipos_de_traco_na_ordem_e_estilo_de_cada_um():
    g = ler_grafico("variavel: t\nde: 0\nate: 1\ncurva: t^2\ncor: azul\ncurva: (t; t^2)\nnome: par\n"
                    "polar: 1\ntraco: tracejado\npontos: vx; vy\nmarcador: quadrado\npontos: 50")
    assert [t.tipo for t in g.tracos] == ["funcao", "parametrica", "polar", "vetores"]
    assert g.estilos == {0: {"cor": "#1f5f99"}, 1: {"legenda": "par"}, 2: {"traco": "tracejado"},
                         3: {"marcador": "quadrado"}}
    assert g.pontos == 50 and g.pontos_dado
    assert g.curvas == [("t^2", g.tracos[0].arvores[0])]  # o nome de antes continua valendo


@pytest.mark.parametrize("spec, trecho", [
    ("curva: (cos(t); sin(t))", "pede variavel"),
    ("variavel: t\nde: 0\ncurva: t", "de e ate"),
    ("pontos: a; b; c", "vx; vy"),
    ("pontos: muitos\nponto: 1; 1", "de 2 a"),
    ("polar: (1", "linha 1"),
    ("variavel: t\nde: 0\nate: 1\n" + "curva: t\n" * 6 + "polar: 1\n" * 5, "no máximo 10"),
])
def test_linhas_ruins_explicam(spec, trecho):
    with pytest.raises(ErroDeLeitura, match=trecho):
        ler_grafico(spec)


# ---------- paramétrico ----------

def test_parametrico_circulo_de_raio_2():
    g = _ok("variavel: t\nde: 0\nate: 2 * π\npontos: 73\ncurva: (2 * cos(t); 2 * sin(t))\nnome: círculo")
    s = g["series"][0]
    assert s["tipo"] == "parametrica" and s["modo"] == "linha" and s["legenda"] == "círculo"
    pares = _pares(s)
    assert len(pares) == 73
    assert all(abs(math.hypot(x, y) - 2) < 1e-12 for x, y in pares)
    assert pares[0] == pytest.approx((2, 0)) and pares[18] == pytest.approx((0, 2), abs=1e-12)
    assert g["nome_x"] == "x" and g["mesma_escala"] is True  # de fábrica na curva paramétrica


def test_parametrico_com_unidades_e_o_que_esta_acima():
    g = _ok("variavel: t\nde: 0 [s]\nate: 2 [s]\npontos: 3\ncurva: (v * t; h - g_0 * t^2 / 2)\nunidade_x: m",
            antes=("v := 3 [m/s]", "h := 20 [m]", "g_0 := 10 [m/s^2]"))
    s = g["series"][0]
    assert s["x"] == [0.0, 3.0, 6.0] and s["y"] == [20.0, 15.0, 0.0]
    assert (g["unidade_x"], g["unidade_y"]) == ("m", "m")


def test_parametrico_buraco_e_unidade_que_nao_combina():
    s = _ok("variavel: t\nde: -1\nate: 1\npontos: 3\ncurva: (t; 1/t)")["series"][0]
    assert s["x"] == [-1.0, None, 1.0] and s["y"] == [-1.0, None, 1.0]
    r = _g("variavel: t\nde: 0\nate: 1\ncurva: t\ncurva: (t [m]; t)")
    assert "eixo x não combina" in r.aviso


# ---------- polar ----------

def test_polar_r_1_e_o_circulo_unitario_numa_volta():
    g = _ok("polar: 1")
    s = g["series"][0]
    assert s["tipo"] == "polar" and len(s["x"]) == 361  # sem pontos: um por grau
    assert all(abs(math.hypot(x, y) - 1) < 1e-12 for x, y in _pares(s))
    assert _pares(s)[0] == pytest.approx((1, 0)) and _pares(s)[-1] == pytest.approx((1, 0), abs=1e-12)
    assert _pares(s)[90] == pytest.approx((0, 1), abs=1e-12)
    assert g["mesma_escala"] is True


def test_rosacea_de_tres_petalas():
    # r = cos(3θ): de 0 a 180° a curva fecha as três pétalas; cada ponto satisfaz (x² + y²)² = x³ − 3xy²
    g = _ok("polar: cos(3 * θ)\nvariavel: θ\nde: 0\nate: 180\npontos: 181")
    pares = _pares(g["series"][0])
    assert len(pares) == 181
    for x, y in pares:
        assert abs((x * x + y * y) ** 2 - (x ** 3 - 3 * x * y * y)) < 1e-12
    maior = max(math.hypot(x, y) for x, y in pares)
    assert maior == pytest.approx(1)
    # as pontas das pétalas: θ = 0°, 60° (r = −1, vai para 240°) e 120°
    pontas = [(x, y) for x, y in pares if abs(math.hypot(x, y) - 1) < 1e-12]
    angulos = sorted({round(math.degrees(math.atan2(y, x)) % 360) for x, y in pontas})
    assert angulos == [0, 120, 240]


def test_polar_angulo_em_grau_ou_radiano_conforme_a_folha():
    em_grau = _ok("polar: 1\nvariavel: φ\nde: 0\nate: 90\npontos: 3")["series"][0]
    em_rad = _ok("polar: 1\nvariavel: φ\nde: 0\nate: π / 2\npontos: 3", opcoes={"angulo": "radiano"})["series"][0]
    com_unidade = _ok("polar: 1\nvariavel: φ\nde: 0\nate: 90°\npontos: 3")["series"][0]  # já convertido
    for s in (em_grau, em_rad, com_unidade):
        assert s["x"] == pytest.approx([1, math.sqrt(0.5), 0], abs=1e-12)
        assert s["y"] == pytest.approx([0, math.sqrt(0.5), 1], abs=1e-12)


def test_polar_com_unidade_no_raio():
    g = _ok("polar: a * (1 + cos(θ))\nunidade_x: cm\nunidade_y: cm", antes=("a := 2 [cm]",))
    assert max(g["series"][0]["x"]) == pytest.approx(4)
    assert (g["unidade_x"], g["unidade_y"]) == ("cm", "cm")


def test_polar_com_angulo_com_unidade_de_comprimento_da_aviso():
    assert "não tem unidade" in _g("polar: 1\nvariavel: θ\nde: 0 [m]\nate: 1 [m]").aviso


# ---------- por vetores e faixas ----------

def test_pontos_por_vetores_com_unidade():
    g = _ok("pontos: vx; vy\nnome: medidas", antes=("vx := [1 [s] | 2 [s] | 3 [s]]", "vy := [2 [m] | 4 [m] | 9 [m]]"))
    s = g["series"][0]
    assert (s["tipo"], s["modo"], s["legenda"]) == ("vetores", "pontos", "medidas")
    assert s["x"] == [1.0, 2.0, 3.0] and s["y"] == [2.0, 4.0, 9.0]
    assert (g["unidade_x"], g["unidade_y"], g["nome_x"]) == ("s", "m", "vx")


def test_pontos_por_faixa_e_conta_com_faixa():
    s = _ok("pontos: x; x^2\ntraco: continuo", antes=("x := 0; 0,5..2",))["series"][0]
    assert s["x"] == [0, 0.5, 1, 1.5, 2] and s["y"] == [0, 0.25, 1, 2.25, 4]
    assert s["modo"] == "linha"  # com traço, os pontos se ligam


def test_pontos_vetor_linha_e_literal():
    s = _ok("pontos: [1; 2; 3]; [3; 2; 1]")["series"][0]
    assert s["x"] == [1, 2, 3] and s["y"] == [3, 2, 1]


def test_pontos_de_tamanhos_diferentes_ou_matriz():
    assert "mesmo tamanho" in _g("pontos: [1 | 2]; [1 | 2 | 3]").aviso
    assert "não uma matriz" in _g("pontos: [1; 2 | 3; 4]; [1 | 2]").aviso


def test_curva_com_a_variavel_definida_como_faixa():
    g = _ok("variavel: x\ncurva: x^2\ncurva: 2 * x", antes=("x := 0; 0,5..2",))
    assert g["series"][0]["x"] == [0, 0.5, 1, 1.5, 2] and g["series"][0]["y"] == [0, 0.25, 1, 2.25, 4]
    assert g["series"][1]["y"] == [0, 1, 2, 3, 4] and g["nome_x"] == "x"


def test_curva_sem_de_e_ate_e_sem_faixa_avisa():
    assert "como faixa" in _g("variavel: x\ncurva: x^2").aviso


def test_curva_que_da_vetor_aponta_o_caminho():
    r = _g("variavel: x\nde: 0\nate: 1\npontos: 2\ncurva: y", antes=("y := 0..3",))
    assert "pontos: vx; vy" in r.aviso


def test_varios_tipos_juntos_com_legenda():
    g = _ok("variavel: t\nde: 0\nate: 1\npontos: 3\ncurva: t\nnome: reta\ncurva: (t; 2 * t)\nnome: dobro\n"
            "pontos: [0 | 1]; [1 | 0]\nnome: dados\nponto: 0,5; 0,5\nnome: meio")
    assert [(s["tipo"], s.get("legenda")) for s in g["series"]] == [
        ("funcao", "reta"), ("parametrica", "dobro"), ("vetores", "dados"), ("pontos", "meio")]


def test_limites_e_rotulos_valem_para_o_polar():
    g = _ok("polar: 2\nx_min: -3\nx_max: 3\nrotulo_x: Horizontal\nrotulo_y: Vertical\ngrade: nao")
    assert (g["x_min"], g["x_max"], g["rotulo_x"], g["rotulo_y"], g["grade"]) == (-3, 3, "Horizontal", "Vertical", False)


# ---------- ida e volta do .mcl ----------

GRAFICO = ("variavel: t\nde: 0\nate: 2 * π\npontos: 73\ncurva: (2 * cos(t); 2 * sin(t))\nnome: círculo\n"
           "polar: 1 + cos(θ)\ncor: vermelho\npontos: vx; vy\nmarcador: quadrado")


def test_grafico_novo_ida_e_volta_no_mcl():
    texto = (f"mc-livre 1\n::: formula {{id=a x=20 y=20}}\nvx := [1 | 2]\n:::\n::: formula {{id=b x=20 y=30}}\n"
             f"vy := [3 | 4]\n:::\n::: grafico {{id=g1 x=20 y=40 w=120 h=80}}\n{GRAFICO}\n:::\n")
    c = canonico(texto)
    assert canonico(c) == c and GRAFICO in c
    folha = texto_para_folha(c)
    assert folha["regioes"][2]["conteudo"] == GRAFICO
    assert canonico(folha_para_texto(folha)) == c


def test_definicao_simbolica_ida_e_volta_no_mcl_e_no_latex():
    for texto in ("f := (x + 1)^2 - 1 ->", "g(u) := derivada(u^3; u) ->", "M := [x; 1 | 0; x^2] ->"):
        no = ler_formula(texto)
        assert no.simbolica and linear(no) == texto
        assert latex(no).endswith("\\to ") and ler_latex(latex(no)) == no
    assert ler_latex("f:=x^2\\rightarrow") == Definicao("f", ler_expressao("x^2"), True)
    assert ler_formula("f := x^2") == Definicao("f", ler_expressao("x^2"))  # sem a seta, como sempre
    mcl = "mc-livre 1\n::: formula {id=a x=20 y=20}\nf := x^2 + x →\n:::\n"
    c = canonico(mcl)
    assert "f := x^2 + x ->" in c and canonico(c) == c


# ---------- → com vetor e matriz ----------

def _r(*formulas):
    return calcular_formulas([(f"r{k}", t, "formula", {}) for k, t in enumerate(formulas)])


def _sympy(texto):
    return S._Conversor("simbolico").expr(ler_expressao(texto), C.Ambiente(), {})


x = sp.Symbol("x")


def test_derivada_de_matriz_elemento_a_elemento():
    r = _r("derivada([x^2; sin(x) | 3 * x; e^x]; x) ->")[0]
    assert r.erro is None and r.tipo_valor == "simbolico" and r.dimensao == [2, 2]
    assert _sympy(r.valor) == sp.Matrix([[2 * x, sp.cos(x)], [3, sp.exp(x)]])
    assert r.valor_latex == ("\\begin{bmatrix}2\\cdot x&\\cos\\left(x\\right)\\\\3&e^{x}\\end{bmatrix}")


def test_derivada_de_matriz_conferida_pelo_sympy():
    M = sp.Matrix([[x ** 3 * sp.sin(x), sp.log(x)], [sp.exp(2 * x), 1 / x]])
    r = _r("M := [x^3 * sin(x); ln(x) | e^(2 * x); 1 / x] ->", "derivada(M; x) ->")
    assert r[0].dimensao == [2, 2] and _sympy(r[0].valor) == M
    assert sp.simplify(_sympy(r[1].valor) - M.diff(x)) == sp.zeros(2, 2)


def test_vetor_e_matriz_no_simbolico():
    r = _r("A := [1; 2 | 3; 4]", "A^-1 ->", "A^T ->", "det(A) ->", "[a; b | c; d] * [x | y] ->", "[a | b] * [c | d] ->",
           "v := [x | x^2]", "v_[2] ->", "integral(v; x) ->", "expandir([(x + 1)^2 | x]) ->", "sin([x | 0]) ->",
           "[1; 0; 0] × [0; 1; 0] ->", "2 * [x | 1] ->")
    assert r[1].valor == "[-2; 1 | 3 / 2; -1 / 2]"
    assert r[2].valor == "[1; 3 | 2; 4]" and r[3].valor == "-2" and r[3].dimensao is None
    assert r[4].valor == "[a * x + b * y | c * x + d * y]" and r[4].dimensao == [2, 1]
    assert r[5].valor == "a * c + b * d"  # dois vetores da mesma forma: o produto escalar
    assert r[7].valor == "x^2"
    assert _sympy(r[8].valor) == sp.Matrix([x ** 2 / 2, x ** 3 / 3])
    assert _sympy(r[9].valor) == sp.Matrix([x ** 2 + 2 * x + 1, x])
    assert r[10].valor == "[sin(x) | 0]"
    assert r[11].valor == "[0; 0; 1]"
    assert r[12].valor == "[2 * x | 2]"


def test_matriz_com_unidade_no_simbolico():
    r = _r("a := 2 [m]", "[a * x; 3 [m]] ->")[1]
    assert r.valor == "[2 * x [m]; 3 [m]]"
    assert r.valor_latex == "\\begin{bmatrix}2\\cdot x\\,\\mathrm{m}&3\\,\\mathrm{m}\\end{bmatrix}"


@pytest.mark.parametrize("formula, trecho", [
    ("[1 | 2] + x ->", "matriz com número"),
    ("[1 | 2] + [1; 2] ->", "tamanhos diferentes"),
    ("[1; 2 | 3; 4] * [1; 2; 3] ->", "colunas da primeira"),
    ("[1; 1 | 1; 1]^-1 ->", "não tem inversa"),
    ("[1; 2]^2 ->", "quadrada"),
    ("x / [1 | 2] ->", "divisão por matriz"),
    ("[x | 1]_[3] ->", "fora do vetor"),
])
def test_matriz_no_simbolico_explica_o_erro(formula, trecho):
    assert trecho in _r(formula)[0].erro


# ---------- → numa definição ----------

def test_definicao_simbolica_guarda_a_forma():
    r = _r("f := (x + 1)^2 - 1 ->", "f ->", "f =", "g := expandir(f) ->")
    assert (r[0].tipo, r[0].nome, r[0].tipo_valor) == ("definicao", "f", "simbolico")
    assert r[0].erro is None and r[0].aviso is None  # a forma com x sem valor não é falha
    assert r[1].valor == r[0].valor == "(x + 1)^2 - 1"
    assert "forma simbólica" in r[2].aviso and "use →" in r[2].aviso
    assert r[3].valor == "x^2 + 2 * x"


def test_definicao_simbolica_que_da_numero_vale_no_igual():
    r = _r("k := 3", "y := k^2 + 1 ->", "y =", "x := 2", "h := derivada(x^3; x) ->", "h =")
    assert r[1].valor == "10" and r[2].valor == "10"
    assert r[4].valor == "3 * x^2" and r[5].valor == "12"  # o x de cima entra no = de baixo


def test_funcao_simbolica_guarda_o_corpo_ja_derivado():
    r = _r("x := 5", "f(x) := derivada(x^3; x) ->", "f(2) =", "f(t) ->")
    assert (r[1].tipo, r[1].valor) == ("funcao", "3 * x^2")  # o parâmetro fica símbolo, mesmo com x definido
    assert r[2].valor == "12" and r[3].valor == "3 * t^2"


def test_definicao_simbolica_de_matriz():
    r = _r("M := [x; 1 | 0; x^2] ->", "derivada(M; x) ->")
    assert r[0].dimensao == [2, 2] and r[1].valor == "[1; 0 | 0; 2 * x]"


def test_definicao_simbolica_com_erro_explica_e_nao_derruba_o_resto():
    r = _r("f := x > 2 ->", "f ->", "b := 1", "b =")
    assert "comparações" in r[0].erro and r[0].valor is None
    assert r[1].valor is None and (r[1].erro or r[1].aviso)  # f ficou com a expressão de antes, que o → também recusa
    assert r[3].valor == "1"


def test_funcao_simbolica_recursiva_e_recusada():
    assert "recursão" in _r("f(x) := f(x) + 1 ->")[0].erro
