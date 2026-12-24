# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A fórmula da seta sai com a condição, e a condição acompanha o nome ou a função que a guarda.

Dava número errado sem aviso: com f(b) := integral(1/(x² + b²); x; 0; ∞) →, f(−1) dava −1,57 (o certo é +1,57); com e^(−b·x), f(−1) dava −1, e a
integral não existe. Os valores certos daqui vêm de fórmula conhecida, calculada no mpmath."""
import mpmath
import pytest
from mc_motor import calculo as C
from mc_motor import condicoes
from mc_motor.calculo import calcular_formulas

mp = mpmath.mp.clone()
mp.dps = 30


def folha(*linhas):
    return calcular_formulas([(str(k), t) for k, t in enumerate(linhas)])


@pytest.mark.parametrize("conta, formula, conds", [
    ("integral(exp(-b*x); x; 0; ∞)", "1 / b", ["b > 0"]), ("integral(1/(x^2+b^2); x; 0; ∞)", "π / (2 * b)", ["b > 0"]),
    ("integral(sin(a*x)/x; x; 0; ∞)", "π / 2", ["a > 0"]), ("integral(x^n; x)", "x^(n + 1) / (n + 1)", ["n ≠ -1"]),
    ("integral(1/x^p; x; 1; ∞)", "1 / (p - 1)", ["p > 1"]), ("sum(k; 0; ∞; q^k)", "1 / (1 - q)", ["abs(q) < 1"]),
    ("sum(k; 1; n; k)", "n^2 / 2 + n / 2", ["n inteiro", "n ≥ 1"]), ("integral(x^2; x; 0; L)", "L^3 / 3", None),
    ("integral(sin(x)/x; x; 0; ∞)", "π / 2", None),
])
def test_a_condicao_aparece_ao_lado(conta, formula, conds):
    r, = folha(conta + " ->")
    assert (r.valor, r.condicoes, r.erro) == (formula, conds, None)
    assert ("\\text{se }" in r.valor_latex) == bool(conds)
    g, = folha(f"r := {conta} ->")
    assert (g.valor, g.condicoes) == (formula, conds)


@pytest.mark.parametrize("conta, conds", [  # o SymPy não diz a condição destas: a rede acha o zero dentro do intervalo
    ("integral(1/(x+b); x; 0; 1)", ["b + x ≠ 0 para x de 0 a 1"]), ("integral(1/(x+b)^2; x; 0; 1)", ["b + x ≠ 0 para x de 0 a 1"]),
    ("integral(1/(x-b); x; 1; 2)", ["x - b ≠ 0 para x de 1 a 2"]), ("integral(x/(x^2-b); x; 0; 1)", ["x^2 - b ≠ 0 para x de 0 a 1"]),
    ("integral(1/(x+b)^2; x; 0; ∞)", ["b + x ≠ 0 para x de 0 a ∞"]), ("integral(ln(x+b); x; 0; 1)", ["b + x ≥ 0 para x de 0 a 1"]),
    ("integral(1/sqrt(b-x); x; 0; 1)", ["b - x > 0 para x de 0 a 1"]), ("integral(1/x; x; a; b)", ["x ≠ 0 para x de a a b"]),
    ("sum(k; 1; ∞; 1/((k+b)*(k+b+1)))", ["b + k ≠ 0 para k de 1 a ∞", "b + k + 1 ≠ 0 para k de 1 a ∞"]), ("integral(x*q/L; x; 0; L)", None),
    ("integral(x^b; x; 0; 1)", ["b > -1"]), ("integral(x^n; x; 1; 2)", ["n ≠ -1"]),
])
def test_a_rede_diz_a_condicao_que_o_sympy_nao_diz(conta, conds):
    r, = folha(conta + " ->")
    assert (r.condicoes, r.erro) == (conds, None) and r.valor
    assert not any(" para " in c for c in conds or []) or "\\text{ para }" in r.valor_latex


def test_a_condicao_do_intervalo_acompanha_a_funcao():
    linhas = ["f(b) := integral(1/(x+b); x; 0; 1) ->", "f(-0,5) ->", "f(-0,5) =", "f(2) ->", "f(c) ->", "f(-2) ="]
    r = folha(*linhas)
    assert "não vale a condição b + x ≠ 0" in r[1].erro and r[2].valor is None
    assert r[3].valor == "-ln(2) + ln(3)" and r[4].condicoes == ["c + x ≠ 0 para x de 0 a 1"] and r[5].valor == "-0,6931471806"


@pytest.mark.parametrize("rel, meio, de, ate, inteiro, vale", [
    ("≠", "x + 1/2", 0, 1, False, True), ("≠", "x - 1/2", 0, 1, False, False), ("≠", "x - 1/2", 0, 3, True, True), ("≠", "x - 2", 0, 3, True, False),
    ("≠", "x", 0, 1, False, False), ("≠", "x - 5", 0, "oo", False, False), ("≠", "x^2 + 1", "-oo", "oo", False, True), ("≥", "x - 1", 0, 2, False, False),
    ("≥", "x", 0, 2, False, True), ("≥", "(x - 1)^2", 0, 2, False, True), (">", "(x - 1)^2", 0, 2, False, False), ("≠", "x + b", 0, 1, False, None),
])
def test_onde_a_expressao_zera_ou_fica_negativa(rel, meio, de, ate, inteiro, vale):
    sp = condicoes.sp
    x = sp.Symbol("x")
    c = condicoes.EmTodo(rel, sp.sympify(meio.replace("^", "**")), x, sp.sympify(de), sp.sympify(ate), inteiro)
    assert c.vale() is vale


@pytest.mark.parametrize("conta", ["integral(cos(a*x)*sin(b*x); x; 0; π)", "lim(x^b; x; ∞)", "lim(exp(-b*x); x; ∞)", "lim(b*x; x; ∞)"])
def test_muitos_casos_recusa_e_pede_o_valor(conta):
    r, = folha(conta + " ->")
    assert r.valor is None and "defin" in r.erro


# conta em b, e o valor certo dela: None onde ela não existe
CONTAS = {
    "integral(exp(-b*x); x; 0; ∞)": lambda b: 1 / b if b > 0 else None,
    "integral(x*exp(-b*x); x; 0; ∞)": lambda b: 1 / b ** 2 if b > 0 else None,
    "integral(exp(-b*x^2); x; -∞; ∞)": lambda b: mp.sqrt(mp.pi / b) if b > 0 else None,
    "integral(1/(x^2+b^2); x; 0; ∞)": lambda b: mp.pi / (2 * abs(b)) if b else None,
    "integral(1/(x+b); x; 0; 1)": lambda b: mp.log(abs((b + 1) / b)) if b > 0 or b < -1 else None,
    "integral(1/(x+b)^2; x; 0; 2)": lambda b: 1 / b - 1 / (b + 2) if b > 0 or b < -2 else None,
    "integral(x/(x^2-b); x; 0; 1)": lambda b: mp.log(abs((1 - b) / b)) / 2 if b < 0 or b > 1 else None,
    "integral(sqrt(x+b); x; 0; 1)": lambda b: mp.quad(lambda x: mp.sqrt(x + b), sorted({0, 1, min(max(-b, 0), 1)})),
    "integral(ln(x+b); x; 0; 1)": lambda b: mp.quad(lambda x: mp.log(x + b), sorted({0, 1, min(max(-b, 0), 1)})),
    "integral(1/(x*b+1); x; 0; 1)": lambda b: mp.log(1 + b) / b if b > -1 and b else mp.mpf(1) if not b else None,
    "sum(k; 1; 4; 1/(k+b))": lambda b: mp.fsum(1 / (k + b) for k in range(1, 5)) if b not in (-1, -2, -3, -4) else None,
    "integral(x^b; x; 1; 2)": lambda b: mp.log(2) if b == -1 else (mp.mpf(2) ** (b + 1) - 1) / (b + 1),
    "integral(sin(b*x)^2; x; 0; π)": lambda b: mp.pi / 2 - mp.sin(2 * b * mp.pi) / (4 * b) if b else mp.mpf(0),
    "integral(abs(x-b); x; 0; 1)": lambda b: b - mp.mpf(1) / 2 if b >= 1 else mp.mpf(1) / 2 - b if b <= 0 else (b ** 2 + (1 - b) ** 2) / 2,
    "sum(k; 0; ∞; b^k)": lambda b: 1 / (1 - b) if abs(b) < 1 else None,
    "sum(k; -2; ∞; k*b^k)": lambda b: b / (1 - b) ** 2 - 1 / b - 2 / b ** 2 if 0 < abs(b) < 1 else None,
    "sum(k; 0; 4; b^k)": lambda b: mp.fsum(b ** k for k in range(5)),
    "lim(sin(b*x)/x; x; 0)": lambda b: b,
    "derivada(abs(x)*x; x; b)": lambda b: 2 * abs(b),
    "(b^2-1)/(b-1)": lambda b: b + 1 if b != 1 else None,
    "sqrt(b)^2/b": lambda b: mp.mpf(1) if b else None,
}


@pytest.mark.parametrize("b", ["-2", "-1", "-0,5", "0", "0,5", "1", "2,5"])
@pytest.mark.parametrize("conta", CONTAS)
def test_numero_diferente_nunca_sai_calado(conta, b):
    certo = CONTAS[conta](mp.mpf(b.replace(",", ".")))
    nome = [f"f(b) := {conta} ->"]
    for linhas in (nome + [f"f({b}) ="], nome + [f"f({b}) ->"], nome + ["g(t) := 2*f(t) ->", f"g({b})/2 ="],
                   [f"r := {conta} ->", f"b := {b}", "s := r ->", "s ="], [f"b := {b}", f"r := {conta} ->", "r ="], [f"b := {b}", f"{conta} ->"]):
        r = folha(*linhas)[-1]
        if r.valor is None or r.aviso or certo is None and r.valor in ("∞", "-∞"):
            continue
        v = r.preciso if r.preciso is not None else folha(f"{r.valor} =")[0].preciso
        if isinstance(certo, mp.mpc) and certo.imag:  # √ e ln de número negativo no meio da integral: o = recusa, e a seta dá o valor complexo
            assert abs(mp.mpmathify(complex(C.sp.N(C.sp.sympify(str(v).replace("i", "*I").replace(" *I", " I")), 15))) - certo) < 1e-9, (linhas, r.valor)
            continue
        assert certo is not None, (linhas, r.valor, "a conta não existe")
        assert abs(mp.mpf(v) - certo) <= mp.mpf("1e-9") * max(1, abs(certo)), (linhas, r.valor, mp.nstr(certo, 12))


def test_o_caso_bom_continua_dando_numero():
    assert folha("f(b) := integral(exp(-b*x); x; 0; ∞) ->", "f(2) =")[1].valor == "0,5"
    assert folha("r := integral(exp(-b*x); x; 0; ∞) ->", "b := 4", "s := r + 1 ->", "s =")[3].valor == "1,25"
    assert folha("f(b) := integral(exp(-b*x); x; 0; ∞) ->", "f(c+1) ->")[1].condicoes == ["c > -1"]


def test_formula_errada_nao_aparece(monkeypatch):
    """Se o SymPy errar a fórmula, a conta direta acusa, com sorteio nas letras."""
    monkeypatch.setattr(condicoes.sp, "integrate", lambda *_a, **_k: condicoes.sp.Symbol("b", real=True) ** 2 + 7)
    for linhas in (["integral(x*b; x; 0; 1) ->"], ["f(b) := integral(x*b; x; 0; 1) ->"], ["b := 3", "integral(x*b; x; 0; 1) ->"]):
        r = folha(*linhas)[-1]
        assert r.valor is None and r.erro == condicoes.DIFERENTE


@pytest.mark.parametrize("erro", [KeyError("x"), NotImplementedError(), RuntimeError("x"), AssertionError(), StopIteration(), C._TempoEsgotado()])
@pytest.mark.parametrize("linha", ["x + 1 =", "y := x + 1", "x + 1 ->", "y := x + 1 ->", "f(t) := t + 1 ->", "v_[1] := x"])
def test_nenhuma_linha_derruba_as_outras(monkeypatch, erro, linha):
    from mc_motor import simbolico
    certa = C.avaliar_grandeza

    def cai(no, *a, **k):
        if any(isinstance(n, C.L.Nome) and n.nome in ("x", "t") for n in C._nos(no)):
            raise erro
        return certa(no, *a, **k)
    monkeypatch.setattr(C, "avaliar_grandeza", cai)
    for nome in ("calcular_simbolico_completo", "elemento_simbolico"):
        monkeypatch.setattr(simbolico, nome, lambda *_a, **_k: (_ for _ in ()).throw(erro) if not isinstance(erro, StopIteration) else [][0])
    antes, meio, depois = folha("1 + 1 =", linha, "2 + 2 =")
    assert (antes.valor, depois.valor) == ("2", "4") and meio.erro


@pytest.mark.parametrize("conta, de, certo", [
    ("integral(exp(-b*x); x; 0; ∞)", -1, lambda b: 1 / b if b > 0 else None), ("integral(1/(x^2+b^2); x; 0; ∞)", -2, lambda b: mp.pi / (2 * abs(b)) if b else None),
    ("integral(1/(x+b); x; 0; 1)", -2, lambda b: mp.log(abs((b + 1) / b)) if b > 0 or b < -1 else None),
])
def test_grafico_da_funcao_guardada_e_certo_e_rapido(monkeypatch, conta, de, certo):
    """Dentro da condição vale a fórmula, sem uma integral por ponto; fora dela, a conta direta, que dá o valor certo ou nada."""
    vezes, direta = [], condicoes.direta
    monkeypatch.setattr(condicoes, "direta", lambda *a, **k: vezes.append(1) or direta(*a, **k))
    r = calcular_formulas([("a", f"f(b) := {conta} ->"), ("g", f"variavel: t\nde: {de}\nate: 3\ncurva: f(t)", "grafico")])[1]
    s = r.grafico["series"][0]
    vistos = 0
    for x, y in zip(s["x"], s["y"]):
        v = certo(mp.mpf(x))
        if y is None or abs(x) < 1e-9 and "x^2" in conta:  # em 0, a condição b > 0 não separa "não existe" de "falta a fórmula"
            continue
        assert v is not None and abs(y - v) <= 1e-6 * max(1, abs(v)), (x, y, v)
        vistos += x > 0.05
    assert vistos > 40 and len(vezes) < 260


GUARDADOS = [  # funções guardadas com a seta, chamadas onde a conta não existe
    ("P(a; b) := integral(1/x^2; x; a; b) ->", "P(-1; 1)"), ("P(b) := integral(1/cos(x)^2; x; 0; b) ->", "P(3)"), ("P(b) := integral(1/(x-b)^2; x; 0; 1) ->", "P(0,5)"),
    ("P(b) := integral(tan(x); x; 0; b) ->", "P(2)"), ("P(m) := sum(k; m; ∞; 1/(k*(k+1))) ->", "P(-3)"),
    ("P(a) := integral(1/(1+a*x); x; 0; 1) ->", "P(-2)"), ("P(m) := sum(k; 1; ∞; 1/((k+m)*(k+m+1))) ->", "P(-3)"),
]


@pytest.mark.parametrize("rede", [True, False])
@pytest.mark.parametrize("funcao, chamada", GUARDADOS)
def test_guardar_nao_sabe_menos_que_mostrar(monkeypatch, funcao, chamada, rede):
    """v := P(−1; 1) → e v = dava −2, sem aviso, e a integral de 1/x² passa pelo zero. Vale também com a rede desligada: basta a conta direta recusar."""
    if not rede:
        monkeypatch.setattr(condicoes, "em_todo", lambda *_a, **_k: [])
    for linhas in ([f"v := {chamada} ->", "v ="], [f"v := 2*{chamada} + 1 ->", "v ="], [f"w_[1] := {chamada} ->", "w ="], [f"v := {chamada} ->", "u := v + 1 ->", "u ="],
                   [f"v := {chamada} ->", "2*v ="], [f"{chamada} ="])[slice(None) if rede else slice(1, 3)]:
        r = folha(funcao, *linhas)
        assert r[-1].valor is None and (r[-1].erro or r[-1].aviso), (linhas, r[-1].valor)
        if len(linhas) > 1:
            assert r[1].erro or r[1].aviso, (linhas, r[1].valor)


@pytest.mark.parametrize("conta, valor", [("integral(sin(x)/x; x; 0; ∞)", "1,570796327"), ("integral(sin(2*x)/x; x; 0; ∞)", "1,570796327"), ("integral(cos(x^2); x; 0; ∞)", "0,6266570687")])
def test_a_integral_que_oscila_vale_com_prova(monkeypatch, conta, valor):
    r = folha(f"r := {conta} ->", "r =")
    assert (r[1].valor, r[0].aviso) == (valor, None)
    monkeypatch.setattr(condicoes.mpmath, "quadosc", lambda *_a, **_k: mpmath.mpf(9))  # a prova não bate: não sai número
    r = folha(f"r := {conta} ->", "r =")
    assert r[1].valor is None and r[0].aviso


def test_formula_do_sympy_que_nao_bate_nao_se_guarda():
    """∫ 1/(a + cos x) de 0 a 2π: a primitiva salta no meio, e a fórmula dava 0 com a = 1, onde a integral diverge."""
    r = folha("P(a) := integral(1/(a+cos(x)); x; 0; 2*π) ->", "v := P(1) ->", "v =", "integral(1/(2+cos(x)); x; 0; 2*π) ->")
    assert r[0].valor is None and r[0].erro and r[2].valor is None and r[3].valor == "(2 * sqrt(3) * π) / 3"
