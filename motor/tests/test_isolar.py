# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""isolar(equação; letra): a fórmula certa, todas as soluções, a condição suficiente, e a recusa clara no resto."""
import math
import random

import pytest

from mc_motor import calculo as C


def folha(*linhas, **op):
    return C.calcular_formulas([(str(i), t, "formula", op) for i, t in enumerate(linhas)])


def isolar(equacao, letra, *antes, **op):
    return folha(*antes, f"isolar({equacao}; {letra}) ->", **op)[-1]


@pytest.mark.parametrize("equacao, letra, valor, condicoes", [
    ("F = m*a", "a", "F / m", ["m ≠ 0"]),
    ("F = m*a+b", "m", "(F - b) / a", ["a ≠ 0"]),
    ("1/R = 1/R_1+1/R_2", "R_1", "(R * R_2) / (R_2 - R)", ["R ≠ R_2", "R ≠ 0", "R_2 ≠ 0"]),
    ("T = 2*π*sqrt(L/g)", "L", "(T^2 * g) / (4 * π^2)", ["T ≥ 0", "g ≠ 0"]),
    ("x^2 = a", "x", "[sqrt(a) | -sqrt(a)]", ["a ≥ 0"]),
    ("a*x^2+b*x+c = 0", "x", "[(-b + sqrt(b^2 - 4 * a * c)) / (2 * a) | (-b - sqrt(b^2 - 4 * a * c)) / (2 * a)]",
     ["a ≠ 0", "b^2 - 4 * a * c ≥ 0"]),
    ("N = N_0*e^(-k*t)", "t", "-ln(N / N_0) / k", ["N / N_0 > 0", "k ≠ 0"]),
    ("sen(x) = c", "x", "[2 * π * n + arcsen(c) | 2 * π * n - arcsen(c) + π]", ["-1 ≤ c ≤ 1", "n inteiro"]),
    ("tg(x) = 1", "x", "π * n + π / 4", ["n inteiro"]),
    ("x^3 = a", "x", "root(a; 3)", None),
    ("log(x) = a", "x", "10^a", None),
    ("x^3-a*x = 0", "x", "[0 | sqrt(a) | -sqrt(a)]", ["a ≥ 0 (soluções 2 e 3)"]),
    ("d = 5 [m]+v*t", "t", "(d - 5 [m]) / v", ["v ≠ 0"]),
])
def test_formulas_de_aula(equacao, letra, valor, condicoes):
    r = isolar(equacao, letra)
    assert (r.valor, r.condicoes, r.erro, r.aviso) == (valor, condicoes, None, None)
    assert r.tipo_valor == "simbolico" and r.valor_latex.startswith(f"{letra}=")
    assert ("\\text{se }" in r.valor_latex) == bool(condicoes)


@pytest.mark.parametrize("equacao, letra, motivo", [
    ("a = b", "x", "não aparece"), ("x+a = x+a", "x", "qualquer valor"), ("x+a = x+b", "x", "some da equação"),
    ("x = x+1", "x", "não tem solução"), ("x^2+1 = 0", "x", "não tem solução"), ("x/(x-1) = 1/(x-1)", "x", "não tem solução"),
    ("sqrt(x) = -1", "x", "não tem solução"), ("e^x = 0", "x", "não tem solução"),
    ("x^3+a*x+1 = 0", "x", "use resolver"), ("x*sen(x) = 1", "x", "use resolver"), ("x+a", "x", "pede uma equação"),
    ("a*x = 1", "3", "segundo lugar"), ("V = R*i", "i", "unidade imaginária"), ("V = R*i", "R", "unidade imaginária"),
    ("x*π = 1", "π", "é uma constante"), ("[x | 2] = y", "x", "isolar"), ("x > 2", "x", "pede uma equação"),
    ("integral(t;t;0;x) = 1", "x", "não trabalha com integral"), ("h(x) = 1", "x", "não trabalha com h"),
])
def test_recusa_diz_o_motivo(equacao, letra, motivo):
    r = isolar(equacao, letra)
    assert r.valor is None and r.condicoes is None and motivo in (r.erro or "")


# ---------- a exceção: em isolar, a letra com valor na folha continua letra ----------

DADOS = ("m := 2", "F := 10", "a := 99")


def test_as_letras_ficam_letras_e_o_numero_fica_a_um_passo():
    rs = folha(*DADOS, "isolar(F = m*a; a) ->", "isolar(F = m*a; a) =", "r := isolar(F = m*a; a)", "r =",
               "s := isolar(F = m*a; a) ->", "s =", "a =")
    assert [r.valor for r in rs[3:]] == ["F / m", "5", "5", "5", "F / m", "5", "99"]


def test_com_unidade():
    rs = folha("m := 2 [kg]", "F := 10 [N]", "r := isolar(F = m*a; a)", "r =", "s := isolar(F = m*a; a) ->", "s =")
    assert [(r.valor, r.unidade) for r in rs[2:]] == [("5", "m/s^2")] * 2 + [("F / m", None), ("5", "m/s^2")]


def test_so_o_isolar_guarda_as_letras():
    rs = folha("m := 2", "x := 3", "m*a+m ->", "expandir((a+m)^2) ->", "fatorar(m*a+m*b) ->", "simplificar(m*a/a) ->",
               "derivada(m*x^2;x) ->", "integral(m*x;x) ->")
    assert [r.valor for r in rs[2:]] == ["2 * a + 2", "a^2 + 4 * a + 4", "2 * (a + b)", "2", "4 * x", "x^2"]


def test_valor_da_folha_que_quebra_a_condicao_avisa():
    rs = folha("m := 0", "F := 10", "isolar(F = m*a; a) ->", "isolar(F = m*a; a) =", "s := isolar(F = m*a; a) ->")
    assert rs[2].valor == "F / m" and "não vale a condição m ≠ 0" in rs[2].aviso
    assert rs[3].valor is None and "não vale a condição m ≠ 0" in rs[3].erro
    assert "não vale a condição m ≠ 0" in rs[4].aviso
    assert isolar("x^2 = c", "x", "c := -4").aviso and not isolar("x^2 = c", "x", "c := 4").aviso


def test_constantes_e_nomes_redefinidos():
    assert isolar("e*x = 1", "x").valor == "e^(-1)"
    assert isolar("e*x = 1", "x", "e := 3").valor == "1 / e"
    assert isolar("e*x = 1", "e", "e := 3").valor == "1 / x"
    r = folha("e := 3", "s := isolar(ln(x) = 2; x) ->", "s =")
    assert r[1].valor == "exp(2)" and r[2].numero == pytest.approx(math.exp(2))
    assert isolar("tg(x) = 1", "x", "n := 5").valor == "π * k + π / 4"
    assert "função da folha" in isolar("f(x) = 4", "x", "f(t) := t^2").erro
    assert "vetor" in isolar("v*x = 1", "x", "v := [1 | 2]").erro
    assert "outro sentido" in isolar("x^2 = a", "x", "sqrt(t) := t").erro
    assert folha("isolar(x) := 2*x", "isolar(4) =")[-1].valor == "8"  # a função da pessoa continua dela


def test_varias_solucoes_no_igual_e_dentro_de_outra_conta():
    assert folha("c := 9", "isolar(x^2 = c; x) =")[-1].valor == "[3 | -3]"
    assert "infinitas soluções" in folha("isolar(sen(x) = 1/2; x) =")[-1].erro
    assert folha(*DADOS, "2*isolar(F = m*a; a) =")[-1].valor == "10"
    assert "sozinho" in folha("2*isolar(F = m*a; a) ->")[-1].erro


def test_formula_do_editor_em_latex():
    from mc_motor.cli import calcular_regioes_latex
    latex = "\\mathrm{isolar}\\left(F=m\\cdot a;a\\right)\\to"
    b, = calcular_regioes_latex([{"id": "a", "x": 1, "y": 1, "latex": latex}], None)["blocos"]
    assert (b["valor"], b["condicoes"]) == ("F / m", ["m ≠ 0"])


# ---------- todas as soluções: contra uma varredura que não usa o isolar ----------

MODELOS = [
    ("a*x+b = c*x", lambda x, a, b, c: a * x + b - c * x), ("a*x^2+b*x+c = 0", lambda x, a, b, c: a * x * x + b * x + c),
    ("abs(a*x+b) = c", lambda x, a, b, c: abs(a * x + b) - c), ("a*sen(x)+b = c", lambda x, a, b, c: a * math.sin(x) + b - c),
    ("cos(a*x+b) = c/5", lambda x, a, b, c: math.cos(a * x + b) - c / 5), ("sen(x)^2 = a/4", lambda x, a, b, c: math.sin(x) ** 2 - a / 4),
    ("x^4+a*x^2+b = 0", lambda x, a, b, c: x ** 4 + a * x * x + b), ("a*x^3 = b", lambda x, a, b, c: a * x ** 3 - b),
    ("e^(2*x)+a*e^x+b = 0", lambda x, a, b, c: math.exp(2 * x) + a * math.exp(x) + b),
    ("(x-a)*(x^2-b) = 0", lambda x, a, b, c: (x - a) * (x * x - b)), ("root(x+a;3) = b/2", lambda x, a, b, c: math.cbrt(x + a) - b / 2),
    ("sqrt(x+a) = b", lambda x, a, b, c: (math.sqrt(x + a) if x + a >= 0 else math.nan) - b),
    ("cosh(x) = a", lambda x, a, b, c: math.cosh(x) - a),
]


def varredura(f, ate=7.0, passos=2800):
    """As raízes em [−ate; ate], por troca de sinal e por mínimo que toca o zero."""
    h, xs = 2 * ate / passos, []
    pontos = [-ate + (i + 0.3137) * h for i in range(passos)]
    ys = [f(x) for x in pontos]
    for p, q, u, v in zip(pontos, pontos[1:], ys, ys[1:]):
        if not (math.isnan(u) or math.isnan(v)) and u * v < 0:
            for _ in range(60):
                m = (p + q) / 2
                p, q = (m, q) if f(p) * f(m) > 0 else (p, m)
            if abs(f(p)) < 1e-6:
                xs.append(p)
    return xs


@pytest.mark.parametrize("texto, f", MODELOS)
def test_nenhuma_solucao_falta_nem_sobra(texto, f):
    sorte = random.Random(texto)
    r = isolar(texto, "x")
    assert r.valor, r
    formas = r.valor[1:-1].split(" | ") if r.valor.startswith("[") else [r.valor]
    feitas = 0
    for _ in range(12):
        a, b, c = (sorte.choice([-1, 1]) * sorte.randint(1, 39) / 8 for _ in range(3))
        dados = [f"{n} := ({v!r})".replace(".", ",") for n, v in zip("abc", (a, b, c))]
        com_n = "n inteiro" in (r.condicoes or [])
        achadas = set()
        for n in range(-12, 13) if com_n else (0,):
            for q in folha(*dados, *([f"n := ({n})"] if com_n else []), *(f"{e} =" for e in formas))[-len(formas):]:
                if q.valor is not None and q.tipo_valor == "real" and abs(q.numero) < 6.99:
                    achadas.add(round(q.numero, 7))
        if folha(*dados, f"isolar({texto}; x) ->")[-1].aviso:  # a condição mostrada não vale aqui: só fica o que resolve
            achadas = {x for x in achadas if abs(f(x, a, b, c)) < 1e-4}
        for x in achadas:
            assert abs(f(x, a, b, c)) < 1e-4, (texto, a, b, c, x)
        for x in varredura(lambda x: f(x, a, b, c)):
            assert any(abs(x - y) < 1e-5 for y in achadas), (texto, a, b, c, x, achadas)
            feitas += 1
    assert feitas >= 1


# ---------- a condição mostrada basta: dentro dela, a resposta resolve a equação escrita ----------

CONDICOES = [  # equação, letra, dentro da condição a conta tem de fechar; fora dela, pelo menos parte falha
    ("T = 2*π*sqrt(L/g)", "g"), ("T = 2*π*sqrt(L/g)", "L"), ("1/R = 1/R_1+1/R_2", "R_1"), ("A = P*(1+b)^t", "b"), ("A = P*(1+b)^t", "t"),
    ("a*x^2+b*x+c = 0", "x"), ("sqrt(x+a) = b*x^0", "x"), ("y = ln(x+a)-ln(b)", "x"), ("sen(a*x) = c", "x"), ("abs(x-a) = b", "x"),
    ("f = 1/(2*π*sqrt(L*C))", "C"), ("N = M*e^(-k*t)", "t"), ("x^k = a", "x"),
]


@pytest.mark.parametrize("equacao, letra", CONDICOES)
def test_a_condicao_mostrada_basta_para_a_equacao_original(equacao, letra):
    import re
    r = isolar(equacao, letra)
    formas = r.valor[1:-1].split(" | ") if r.valor.startswith("[") else [r.valor]
    letras = sorted(set(re.findall(r"[A-Za-z]\w*", equacao)) - {letra, "sqrt", "ln", "sen", "abs", "e", "π"})
    esq, dir_ = equacao.split(" = ")
    sorte, dentro, fora, falhas = random.Random(equacao + letra), 0, 0, 0
    for volta in range(60):
        dados = [f"{n} := ({sorte.choice([-1, 1, 1, 1]) * sorte.randint(1, 40)}/{sorte.choice([1, 4, 9])})" for n in letras]
        if volta % 6 == 5:
            k = sorte.randrange(len(dados))
            dados[k] = f"{letras[k]} := 0"
        vale = not folha(*dados, f"isolar({equacao}; {letra}) ->")[-1].aviso
        for forma in formas:
            q = folha(*dados, *(["n := 1"] if "n" not in letras else []), f"{letra} := {forma}", f"abs(({esq})-({dir_}))/(1+abs({dir_})) =")[-1]
            fecha = q.valor is not None and q.tipo_valor == "real" and q.numero < 1e-12
            if vale:
                dentro += 1
                assert fecha, (dados, forma, q)
            else:
                fora += 1
                falhas += not fecha
    assert dentro >= 5 and (fora == 0 or falhas)


# ---------- a resposta da seta, lida de volta, não pega um nome redefinido ----------

@pytest.mark.parametrize("definicao, formula, mostrado, numero", [
    ("e := 3", "exp(2)", "exp(2)", math.exp(2)), ("π := 3", "integral(sen(x)^2;x;0;2*asin(1))", "pi / 2", math.pi / 2),
])
def test_seta_com_constante_redefinida(definicao, formula, mostrado, numero):
    rs = folha(definicao, f"s := {formula} ->", "s =")
    assert rs[1].valor == mostrado and rs[2].numero == pytest.approx(numero)


def test_seta_complexa_com_i_redefinido():
    rs = folha("i := 3", "s := (2+3*sqrt(-1))^2 ->", "s =")
    assert rs[1].valor == "(2 + 3 * j)^2" and rs[2].valor.replace("j", "i") == "-5 + 12i"
    rs = folha("i := 3", "j := 4", "s := (2+3*sqrt(-1))^2 ->", "s =")
    assert "unidade imaginária" in rs[2].erro and rs[3].valor is None


def test_seta_com_funcao_redefinida_recusa_em_vez_de_trocar_o_numero():
    rs = folha("ln(t) := t", "s := integral(1/x;x;2;4) ->", "s =")
    assert "outro sentido" in rs[1].erro and rs[2].valor is None


def test_exponencial_do_parametro_chamado_e():
    rs = folha("u(e) := derivada(exp(e);e) ->", "u(2) =", "w(e) := exp(2) ->", "w(5) =")
    assert [rs[1].numero, rs[3].numero] == pytest.approx([math.exp(2)] * 2)


@pytest.mark.parametrize("formula, folha_toda, pronta", [
    (r"i\cdot i\cdot R", ["i:=2"], "R * i^2"), (r"i\cdot i\cdot R", [], "-R"), (r"e\cdot e", ["e:=3"], "e^2"),
    (r"\sin(\pi)", ["\\pi:=3"], "sin(π)"), (r"\sin(\pi)", [], "0"), (r"f(i):=i^2+1", [], "f(i) := i^2 + 1"),
])
def test_o_botao_simplificar_respeita_o_que_a_folha_define(formula, folha_toda, pronta):
    from mc_motor.cli import simplificar_latex
    assert simplificar_latex(formula, folha_toda)["linear"] == pronta


def test_simplificar_nao_usa_funcao_redefinida():
    from mc_motor.cli import simplificar_latex
    with pytest.raises(C.ErroDeCalculo):
        simplificar_latex(r"e^{x}\cdot e^{x}", [r"\mathrm{exp}(t):=t"])
