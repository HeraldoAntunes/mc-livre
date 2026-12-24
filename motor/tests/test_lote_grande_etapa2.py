# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
""" (a atribuição a elemento): faixas e tabela, elemento a
elemento, ± e ∞, sistemas e raízes, estatística contra o NIST StRD, funções do usuário com vetores. Dados
sintéticos, fora os conjuntos públicos do NIST (tests/nist_strd_dados.txt)."""
from pathlib import Path

import mpmath
import pytest
import sympy as sp

from mc_motor import calculo as C
from mc_motor import linear as L
from mc_motor.arquivo import ler_texto
from mc_motor.calculo import calcular_formulas
from mc_motor.cli import calcular_memorial
from mc_motor.escrita import latex, linear
from mc_motor.formato import canonico, folha_para_texto, texto_para_folha
from mc_motor.latex import ler_latex


def _r(*formulas):
    return calcular_formulas([(f"r{k}", t, "formula", {}) for k, t in enumerate(formulas)])


def _ultimo(*formulas):
    return _r(*formulas)[-1]


def _erro(*formulas) -> str:
    r = _ultimo(*formulas)
    assert r.valor is None, r.valor
    return r.erro or r.aviso


def _preciso(*formulas):
    return sp.Float(_ultimo(*formulas).preciso, 30)


# ---------- leitura e escrita (linear, LaTeX) ----------

@pytest.mark.parametrize("texto", [
    "x := 0..10", "x := 0; 0,5..10", "t := 0 [s]; 0,5 [s]..2 [s]", "y := (0; 0,5..2)^2", "s := sum(i; 1..10; i^2)",
    "s := sum(i; (1; 3..9); i)", "s := sum(i; v; i^2)", "s := sum(v)", "p := prod(v)",
    "x := (-b ± sqrt(b^2 - 4 * a * c)) / (2 * a)", "x := ±3", "x := 1 ± 2 ± 3",
    "s := sum(n; 1; ∞; 1 / n^2)", "i_1 := integral(e^(-x); x; 0; ∞)", "i_2 := integral(1 / (1 + x^2); x; -∞; ∞)",
    "v_[2] := 5", "M_[1; 2] := 3 [V]", "x := resolver([x^2 + y^2 = 4 | x - y = 0]; [x | y]; [1 | 1])",
    "x := resolverlin(A; b)", "r := raizes(x^2 - 5 * x + 6; x)", "m := media(v)", "q := quartil(v; 1)",
])
def test_ida_e_volta_linear_e_latex(texto):
    f = L.ler_formula(texto)
    assert linear(f) == texto
    assert ler_latex(latex(f)) == f
    assert linear(ler_latex(latex(f))) == texto


@pytest.mark.parametrize("lat, texto", [
    ("x:=0..10", "x := 0..10"), ("x:=0\\ldots10", "x := 0..10"), ("x:=0\\dots 10", "x := 0..10"),
    ("x:=0;0{,}5\\ldots 10", "x := 0; 0,5..10"), ("x:=0;0.5..10", "x := 0; 0,5..10"), ("x:=0…10", "x := 0..10"),
    ("s:=\\sum_{n=1}^\\infty\\frac{1}{n^2}", "s := sum(n; 1; ∞; 1 / n^2)"),
    ("s:=\\sum_{i\\in v}i", "s := sum(i; v; i)"), ("s:=\\sum v", "s := sum(v)"),
    ("x:=1\\pm2", "x := 1 ± 2"), ("x:=\\pm 2", "x := ±2"), ("x:=1\\mp2", "x := 1 ± 2"),
    ("I:=\\int_0^\\infty e^{-x}\\,dx", "I := integral(e^(-x); x; 0; ∞)"),
    ("v_{[3]}:=5", "v_[3] := 5"), ("M_{\\left\\lbrack 1;2\\right\\rbrack}:=7", "M_[1; 2] := 7"),
])
def test_latex_de_fora(lat, texto):
    assert linear(ler_latex(lat)) == texto


def test_linear_aceita_ponto_e_reticencias():
    assert linear(L.ler_formula("x := 0; 0.5..10")) == "x := 0; 0,5..10"
    assert linear(L.ler_formula("x := 0…10")) == "x := 0..10"
    assert linear(L.ler_formula("x := 1 ∓ 2")) == "x := 1 ± 2"


@pytest.mark.parametrize("texto", ["x := 0; 1", "x := 0; 1..", "∞ := 2", "v_[1; 2; 3] := 1"])
def test_erros_de_leitura(texto):
    with pytest.raises(L.ErroDeLeitura):
        L.ler_formula(texto)


def test_mcl_ida_e_volta():
    texto = ("mc-livre 1\ntitulo: Exemplo sintético\n\n"
             "::: formula {id=a x=20 y=20}\nt := 0 [s]; 0,5 [s]..2 [s]\n:::\n"
             "::: formula {id=b x=20 y=30}\nv := 3 [m/s] * t\n:::\n"
             "::: formula {id=c x=20 y=40}\nx := (1 ± sqrt(25)) / 2\n:::\n"
             "::: formula {id=d x=20 y=50}\nw_[3] := 2 [V]\n:::\n"
             "::: formula {id=e x=20 y=60}\nsum(n; 1; ∞; 1 / n^2) =\n:::\n")
    c = canonico(texto)
    assert canonico(c) == c
    for linha in ("t := 0 [s]; 0,5 [s]..2 [s]\n", "x := (1 ± sqrt(25)) / 2\n", "w_[3] := 2 [V]\n",
                  "sum(n; 1; ∞; 1 / n^2) =\n"):
        assert linha in c
    assert canonico(folha_para_texto(texto_para_folha(c))) == c
    blocos = {x["id"]: x for x in calcular_memorial(ler_texto(c))["blocos"]}
    assert blocos["b"]["valor"] == "[0 | 1,5 | 3 | 4,5 | 6]" and blocos["b"]["unidade"] == "m"
    assert blocos["b"]["tabela"]["colunas"][0]["titulo"] == "t"
    assert blocos["c"]["mais_menos"] is True and blocos["c"]["valores_latex"] == ["3", "-2"]
    assert blocos["d"]["valor"] == "[0 | 0 | 2]" and blocos["d"]["unidade"] == "V"
    assert blocos["e"]["valor"] == "1,644934067"


# ---------- faixas ----------

@pytest.mark.parametrize("texto, valores", [
    ("x := 0..4", "[0 | 1 | 2 | 3 | 4]"), ("x := 4..1", "[4 | 3 | 2 | 1]"), ("x := 0; 0,5..2", "[0 | 0,5 | 1 | 1,5 | 2]"),
    ("x := 0; 0.25..1", "[0 | 0,25 | 0,5 | 0,75 | 1]"), ("x := 0; 0,3..1", "[0 | 0,3 | 0,6 | 0,9]"),
    ("x := 10; 8..3", "[10 | 8 | 6 | 4]"), ("x := 2..2", "[2;]"), ("x := -1..1", "[-1 | 0 | 1]"),
    ("x := 0; π/2..π", "[0 | 1,570796327 | 3,141592654]"),
])
def test_faixa_valores(texto, valores):
    r = _ultimo(texto)
    assert r.erro is None and r.valor == valores
    assert r.tipo_valor == "matriz" and r.tabela is not None


def test_faixa_com_unidade_e_tabela():
    r = _r("t := 0 [s]; 0,5 [s]..2 [s]", "d := 3 [m/s] * t", "d = [cm]")
    assert r[0].unidade == "s" and r[0].valor == "[0 | 0,5 | 1 | 1,5 | 2]"
    assert [c["titulo"] for c in r[0].tabela["colunas"]] == ["t"]
    tab = r[1].tabela
    assert tab["linhas"] == 5 and [c["titulo"] for c in tab["colunas"]] == ["t", "d"]
    assert tab["colunas"][0]["unidade"] == "s" and tab["colunas"][1]["unidade"] == "m"
    assert tab["colunas"][1]["valores"] == ["0", "1,5", "3", "4,5", "6"]
    assert r[2].valor == "[0 | 150 | 300 | 450 | 600]" and r[2].unidade == "cm"
    assert [c["titulo"] for c in r[2].tabela["colunas"]] == ["t", "d"]


def test_tabela_da_pergunta_tem_a_expressao_no_titulo():
    r = _ultimo("x := 0..3", "x^2 + 1 =")
    cols = r.tabela["colunas"]
    assert [c["titulo"] for c in cols] == ["x", "x^2 + 1"] and cols[1]["titulo_latex"] == "x^{2}+1"
    assert cols[1]["valores"] == ["1", "2", "5", "10"] and cols[1]["valores_latex"] == ["1", "2", "5", "10"]


def test_faixa_direto_na_conta():
    assert _ultimo("(0..3)^2 =").valor == "[0 | 1 | 4 | 9]"
    assert _ultimo("y := 2 * (1; 3..7)").valor == "[2 | 6 | 10 | 14]"


@pytest.mark.parametrize("texto, trecho", [
    ("x := 0; 0..5", "zero"), ("x := 0; -1..5", "lado errado"), ("x := 0..100001", "100000"),
    ("x := 0 [m]..2 [m]", "passo"), ("x := 0 [m]; 1 [s]..3 [m]", "unidades"), ("x := 0..i", "complexo"),
    ("x := [1 | 2]..3", "números"),
])
def test_faixa_erros(texto, trecho):
    assert trecho in _erro(texto)


def test_faixa_de_cem_mil_cabe():
    r = _ultimo("s := sum(i; 1..100000; i)")
    assert r.valor == "5000050000"


def test_somatorio_e_produtorio_com_faixa_e_vetor():
    assert _ultimo("sum(i; 1..10; i^2) =").valor == "385"
    assert _ultimo("prod(k; 1..5; k) =").valor == "120"
    assert _ultimo("v := [1 | 2 | 3]", "sum(x; v; x^2) =").valor == "14"
    assert _ultimo("v := [1 [m] | 2 [m]]", "sum(v) =").valor == "3"
    assert _ultimo("x := 1..4", "prod(x) =").valor == "24"
    assert _ultimo("sum(i; (0; 0,5..1); i) =").valor == "1,5"
    assert "faixa" in _erro("sum(i; 5; i) =")


# ---------- elemento a elemento ----------

def test_funcoes_de_numero_valem_elemento_a_elemento():
    r = _ultimo("v := [0 | π / 2 | π]", "sin(v) =")
    assert r.valor == "[0 | 1 | 0]" and r.tabela is None  # vetor comum: sem tabela
    assert _ultimo("M := [1; 4 | 9; 16]", "sqrt(M) =").valor == "[1; 2 | 3; 4]"
    assert _ultimo("round([1,25 | 2,35]; 1) =").valor == "[1,3 | 2,4]"
    assert _ultimo("sqrt([4 [m^2] | 9 [m^2]]) =").unidade == "m"
    assert _ultimo("x := 0..2", "exp(x) =").tabela["colunas"][0]["titulo"] == "x"
    assert _ultimo("x := -2..0", "abs(x) =").valor == "[2 | 1 | 0]"


def test_agregadas_juntam_os_elementos():
    assert _ultimo("max([4 | 9 | 2]) =").valor == "9"
    assert _ultimo("min([4 | 9 | 2]; 1) =").valor == "1"
    assert _ultimo("hypot([3 | 4]) =").valor == "5"
    assert _ultimo("mdc([12 | 18 | 30]) =").valor == "6"


def test_potencia_de_faixa_e_de_vetor():
    assert _ultimo("x := 1..3", "x^2 =").valor == "[1 | 4 | 9]"
    assert _ultimo("x := 1..3", "2^x =").valor == "[2 | 4 | 8]"
    assert "faixa" in _erro("v := [1 | 2 | 3]", "v^2 =")
    assert _ultimo("A := [1; 1 | 0; 1]", "A^2 =").valor == "[1; 2 | 0; 1]"  # matriz quadrada continua potência


def test_indice_com_faixa():
    r = _ultimo("v := [10 | 20 | 30]", "i := 1..3", "w := v_[i]^2")
    assert r.valor == "[100 | 400 | 900]" and [c["titulo"] for c in r.tabela["colunas"]] == ["i", "w"]


def test_se_com_faixa_vale_valor_a_valor():
    assert _ultimo("x := 0..4", "se(x > 2; 1; 0) =").valor == "[0 | 0 | 0 | 1 | 1]"
    assert _ultimo("x := 0..2", "q := se(x <> 0; 1 / x; 0)").valor == "[0 | 1 | 0,5]"  # sem dividir por zero


@pytest.mark.parametrize("formulas, trecho", [
    (("x := 0..2", "y := 0..3", "x + y ="), "tamanhos diferentes"),
    (("x := 0..2", "v := [1 | 2 | 3]", "x + v ="), "não se misturam"),
    (("abs([1 | -2]) =",), "norma"),
    (("sin([1 | 2]; 1) =",), "argumento"),
])
def test_elemento_a_elemento_erros(formulas, trecho):
    assert trecho in _erro(*formulas)


def test_soma_de_faixas_do_mesmo_tamanho():
    r = _ultimo("x := 0..2", "t := 10..12", "x + t =")
    assert r.valor == "[10 | 12 | 14]" and r.tabela["colunas"][0]["titulo"] == "x"


# ---------- ± e ∞ ----------

def test_bhaskara():
    r = _r("a := 1", "b := 1", "c := -6", "x := (-b ± sqrt(b^2 - 4 * a * c)) / (2 * a)", "x_[2] =", "x^2 =")
    assert r[3].valor == "[2 | -3]" and r[3].mais_menos is True and r[3].valores_latex == ["2", "-3"]
    assert r[3].tabela is None and r[3].dimensao == [2, 1]
    assert r[4].valor == "-3" and r[4].mais_menos is None
    assert r[5].valor == "[4 | 9]" and r[5].mais_menos is True


def test_mais_menos_com_unidade_e_varios():
    r = _ultimo("10 [V] ± 0,5 [V] =")
    assert r.valor == "[10,5 | 9,5]" and r.unidade == "V" and r.mais_menos
    assert _ultimo("1 ± 2 ± 3 =").valor == "[6 | -4]"  # os ± andam juntos
    assert _ultimo("±2 =").valor == "[2 | -2]"
    assert "±" in _erro("[1 | 2] ± 1 =")


def test_somatorio_infinito_exato():
    r = _ultimo("s := sum(n; 1; ∞; 1 / n^2)")
    assert r.valor == "1,644934067"
    assert abs(sp.Float(r.preciso, 30) - sp.pi ** 2 / 6) < sp.Float("1e-28")
    assert _ultimo("sum(n; 0; ∞; 1 / 2^n) =").valor == "2"
    assert abs(_preciso("sum(n; 0; ∞; 1 / fact(n)) =") - sp.E) < sp.Float("1e-28")


def test_somatorio_infinito_numerico():
    # Σ sin(n)/n² = Cl₂(1), a função de Clausen (mpmath.clsin(2, 1)), com 50 algarismos
    with mpmath.workdps(50):
        clausen = sp.Float(str(mpmath.clsin(2, 1)), 30)
    assert abs(_preciso("sum(n; 1; ∞; sin(n) / n^2) =") - clausen) < sp.Float("1e-25")
    assert abs(_preciso("prod(n; 2; ∞; 1 - 1 / n^2) =") - sp.Rational(1, 2)) < sp.Float("1e-25")


def test_serie_que_nao_converge():
    assert "não converge" in _erro("sum(n; 1; ∞; 1 / n) =")
    assert "limite" in _erro("sum(n; ∞; 1; 1 / n^2) =")


def test_integral_ate_o_infinito():
    assert _ultimo("integral(e^(-x); x; 0; ∞) =").valor == "1"
    assert abs(_preciso("integral(1 / (1 + x^2); x; -∞; ∞) =") - sp.pi) < sp.Float("1e-25")
    assert abs(_preciso("integral(e^(-x^2); x; -∞; ∞) =") - sp.sqrt(sp.pi)) < sp.Float("1e-25")
    r = _ultimo("integral(2 [N] * e^(-x / (1 [m])); x; 0 [m]; ∞) =")
    assert r.valor == "2" and r.unidade == "J"


def test_infinito_fora_de_limite():
    assert "∞ só vale" in _erro("∞ + 1 =")
    assert "∞ só vale" in _erro("x := ∞")


# ---------- sistemas e raízes ----------

def test_resolverlin_exato_contra_o_sympy():
    A = sp.Matrix([[2, 1, -1], [-3, -1, 2], [-2, 1, 2]])
    b = sp.Matrix([8, -11, -3])
    x = A.LUsolve(b)
    r = _ultimo("A := [2; 1; -1 | -3; -1; 2 | -2; 1; 2]", "b := [8 | -11 | -3]", "resolverlin(A; b) =")
    assert r.valor == "[" + " | ".join(str(int(v)) for v in x) + "]"
    r = _ultimo("resolverlin([3; 1 | 1; 2]; [1 | 1]) =")
    assert r.preciso.startswith("[0.2") and r.valor == "[0,2 | 0,4]"
    assert _ultimo("resolverlin([1; 1; 1 | 1; 2; 3 | 1; 3; 6]; [1; 2; 3]) =").dimensao == [3, 1]  # b em linha


def test_resolverlin_unidades_e_erros():
    r = _ultimo("R := [10; 0 | 0; 5] [Ω]", "resolverlin(R; [1 | 2] [V]) =")
    assert r.valor == "[0,1 | 0,4]" and r.unidade == "A"
    assert "solução única" in _erro("resolverlin([1; 2 | 2; 4]; [1 | 2]) =")
    assert "linhas" in _erro("resolverlin([1; 2 | 3; 4]; [1 | 2 | 3]) =")


def test_resolver_sistema():
    r = _ultimo("s := resolver([x^2 + y^2 = 4 | x - y = 0]; [x | y]; [1 | 1])")
    assert r.valor == "[1,414213562 | 1,414213562]"
    assert abs(sp.Float(r.preciso.strip("[]").split(";")[0].split("|")[0], 30) - sp.sqrt(2)) < sp.Float("1e-25")
    r = _ultimo("resolver([x + y = 3 [m] | x - y = 1 [m]]; [x | y]; [0 [m] | 0 [m]]) =")
    assert r.valor == "[2 | 1]" and r.unidade == "m"
    r = _ultimo("resolver([x * y = 6 [m^2] | x + y = 5 [m]]; [x | y]; [1 [m] | 4 [m]]) =")
    assert r.valor == "[2 | 3]" and r.unidade == "m"


def test_resolver_sistema_erros():
    assert "número de equações" in _erro("resolver([x + y = 3 | x - y = 1]; [x | y]; [0 | 0 | 0]) =")
    assert "unidade" in _erro("resolver([x + y = 3 [m] | x - y = 1]; [x | y]; [0 [m] | 0 [m]]) =")
    assert "não convergiu" in _erro("resolver([x^2 + y^2 = -1 | x = y]; [x | y]; [1 | 1]) =")


def test_raizes():
    assert _ultimo("raizes(x^2 - 5 * x + 6; x) =").valor == "[2 | 3]"
    assert _ultimo("raizes(x^2 + 1; x) =").valor == "[-i | i]"
    assert _ultimo("raizes((x - 1)^2; x) =").valor == "[1 | 1]"
    r = _ultimo("raizes(x^3 - 1; x) =")
    assert r.valor == "[1 | -0,5 - 0,8660254038i | -0,5 + 0,8660254038i]"


def test_raizes_contra_o_mpmath():
    r = _ultimo("raizes(x^5 - x - 1; x) =")
    chave = lambda z: (round(z.real, 10), round(z.imag, 10))  # noqa: E731
    calculadas = sorted((complex(sp.N(sp.sympify(p.replace(" ", "").replace("i", "*I")), 30)) for p in
                         r.preciso.strip("[]").split(" | ")), key=chave)
    referencia = sorted((complex(z) for z in mpmath.polyroots([1, 0, 0, 0, -1, -1], maxsteps=200, extraprec=200)),
                        key=chave)
    assert len(calculadas) == 5
    assert all(abs(a - b) < 1e-14 for a, b in zip(calculadas, referencia))
    assert _ultimo("raizes(x^3 - 3 * x + 1; x) =").valor == "[-1,879385242 | 0,3472963553 | 1,532088886]"


def test_raizes_erros():
    assert "polinômio" in _erro("raizes(sin(x); x) =")
    assert "grau 0" in _erro("raizes(5; x) =")
    assert "ainda não foi definido" in _erro("raizes(x^2 - q; x) =")


# ---------- estatística ----------

def _nist() -> dict:
    secoes, atual = {}, None
    for linha in (Path(__file__).parent / "nist_strd_dados.txt").read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#"):
            continue
        if linha.startswith("["):
            atual = linha[1:-1]
            secoes[atual] = []
        else:
            secoes[atual] += linha.split()
    return secoes


def _vetor(valores) -> str:
    return "[" + " | ".join(v.replace(".", ",") for v in valores) + "]"


@pytest.mark.parametrize("conjunto, media, desvio", [
    ("Michelso", "299.852400000000", "0.0790105478190518"),
    ("Lew", "-177.435000000000", "277.332168044316"),
])
def test_nist_univariada(conjunto, media, desvio):
    v = _vetor(_nist()[conjunto])
    r = _r(f"v := {v}", "media(v) =", "desvio(v) =")
    assert abs(sp.Float(r[1].preciso, 30) - sp.Float(media, 30)) < sp.Float("1e-13") * abs(sp.Float(media))
    assert abs(sp.Float(r[2].preciso, 30) - sp.Float(desvio, 30)) < sp.Float("1e-13") * sp.Float(desvio)


def test_nist_norris():
    dados = _nist()["Norris"]
    y, x = _vetor(dados[0::2]), _vetor(dados[1::2])
    r = _r(f"x := {x}", f"y := {y}", "g := regressao(x; y)", "g_[1] =", "g_[2] =", "g_[3] =", "correlacao(x; y)^2 =")
    for k, certificado in ((3, "1.00211681802045"), (4, "-0.262323073774029"), (5, "0.999993745883712"),
                           (6, "0.999993745883712")):
        assert abs(sp.Float(r[k].preciso, 30) - sp.Float(certificado, 30)) < sp.Float("1e-13"), k


@pytest.mark.parametrize("texto, valor", [
    ("media([1 | 2 | 3 | 4]) =", "2,5"), ("media(1; 2; 3) =", "2"), ("mediana([3 | 1 | 2]) =", "2"),
    ("mediana([3 | 1 | 2 | 4]) =", "2,5"), ("moda([1 | 2 | 2 | 3 | 3]) =", "2"), ("soma([1 | 2 | 3]) =", "6"),
    ("variancia([1 | 2 | 3 | 4]) =", "1,666666667"), ("variancap([1 | 2 | 3 | 4]) =", "1,25"),
    ("desviop([2 | 4 | 4 | 4 | 5 | 5 | 7 | 9]) =", "2"), ("quartil([1 | 2 | 3 | 4 | 5]; 1) =", "2"),
    ("quartil([1 | 2 | 3 | 4]; 1) =", "1,75"), ("quartil([1 | 2 | 3 | 4]; 3) =", "3,25"),
    ("quartil([7 | 1 | 3]; 0) =", "1"), ("quartil([7 | 1 | 3]; 4) =", "7"),
    ("percentil([1 | 2 | 3 | 4 | 5]; 0,9) =", "4,6"), ("percentil([1 | 2 | 3 | 4 | 5]; 90 [%]) =", "4,6"),
    ("correlacao([1 | 2 | 3]; [3 | 2 | 1]) =", "-1"), ("média([2 | 4]) =", "3"),
])
def test_estatistica_casos(texto, valor):
    r = _ultimo(texto)
    assert r.erro is None and r.valor == valor, (r.valor, r.erro)


def test_estatistica_com_unidades():
    assert _ultimo("media([1; 2; 3] [m]) = [cm]").valor == "200"
    r = _ultimo("variancia([1 | 3] [V]) = [V^2]")
    assert r.valor == "2" and r.unidade == "V^2"
    r = _ultimo("regressao([0 | 1 | 2] [s]; [1 | 3 | 5] [m]) =")
    assert r.valor == "[2 m/s | 1 m | 1]"
    assert "unidades" in _erro("media([1 [m] | 2 [s]]) =")


@pytest.mark.parametrize("texto, trecho", [
    ("moda([1 | 2 | 3]) =", "se repete"), ("desvio([5;]) =", "2 valores"), ("quartil([1 | 2]; 5) =", "de 0 a 4"),
    ("quartil([1 | 2]; 1,5) =", "0, 1, 2"), ("percentil([1 | 2]; 2) =", "de 0 a 1"),
    ("correlacao([1 | 2]; [1 | 2 | 3]) =", "iguais"), ("correlacao([1 | 1]; [1 | 2]) =", "todos iguais"),
    ("media([1 | i]) =", "complexo"),
])
def test_estatistica_erros(texto, trecho):
    assert trecho in _erro(texto)


# ---------- funções do usuário ----------

def test_funcoes_do_usuario_completas():
    r = _r("f(x; y; z; w) := x + y * z - w", "f(1; 2; 3; 4) =", "g(v) := v^T * v", "g([3 | 4]) =",
           "h(M) := M^T", "h([1; 2]) =", "k(x) := f(x; 1; 1; 0) * 2", "k(3) =", "u(d; t) := d / t",
           "u(10 [m]; 2 [s]) =", "q(x) := x^2", "x := 0..3", "q(x) =", "n(v) := norma(v) / linhas(v)", "n([3 | 4]) =")
    assert r[1].valor == "3"
    assert r[3].valor == "25"
    assert r[5].valor == "[1 | 2]"
    assert r[7].valor == "8"
    assert r[9].valor == "5" and r[9].unidade == "m/s"
    assert r[12].valor == "[0 | 1 | 4 | 9]" and r[12].tabela is not None
    assert r[14].valor == "2,5"


def test_recursao_recusada():
    r = _r("p(n) := se(n <= 1; 1; n * p(n - 1))", "p(3) =")
    assert "recursão" in r[0].erro
    assert r[1].valor is None and r[1].aviso


def test_funcao_redefinida_usa_a_de_cima():
    r = _r("f(x) := x + 1", "g(x) := f(x) * 10", "f(x) := x + 2", "g(1) =", "f(1) =")
    assert r[3].valor == "20" and r[4].valor == "3"


# ---------- atribuir a um elemento ----------

def test_atribuir_elemento_redefine_dali_para_baixo():
    r = _r("v := [1 | 2 | 3]", "a := v_[2]", "v_[2] := 20", "b := v_[2]", "a =", "v =")
    assert r[2].valor == "[1 | 20 | 3]" and r[2].nome == "v"
    assert r[1].valor == "2" and r[3].valor == "20" and r[4].valor == "2" and r[5].valor == "[1 | 20 | 3]"
    assert r[0].nome_interno != r[2].nome_interno


def test_atribuir_elemento_cria_e_cresce_com_zeros():
    r = _r("w_[3] := 5", "w_[5] := 1", "M_[2; 3] := 7", "M_[3; 1] := 2", "u := [1; 2]", "u_[4] := 9")
    assert r[0].valor == "[0 | 0 | 5]"
    assert r[1].valor == "[0 | 0 | 5 | 0 | 1]"
    assert r[2].valor == "[0; 0; 0 | 0; 0; 7]"
    assert r[3].valor == "[0; 0; 0 | 0; 0; 7 | 2; 0; 0]"
    assert r[5].valor == "[1; 2; 0; 9]"  # vetor linha cresce para o lado


def test_atribuir_elemento_com_unidade():
    r = _ultimo("v := [1 | 2] [V]", "v_[2] := 5 [mA]")
    assert r.valor == "[1 V | 0,005 A]"
    r = _ultimo("v := [1 | 2] [V]", "v_[3] := 3 [V]")
    assert r.valor == "[1 | 2 | 3]" and r.unidade == "V"


@pytest.mark.parametrize("formulas, trecho", [
    (("n := 3", "n_[1] := 1"), "é um número"), (("f(x) := x", "f_[1] := 1"), "função"),
    (("M := [1; 2 | 3; 4]", "M_[1] := 0"), "dois índices"), (("v_[0] := 1",), "começa em 1"),
    (("v_[1] := [1 | 2]",), "recebe um número"), (("v_[1,5] := 1",), "inteiro"),
])
def test_atribuir_elemento_erros(formulas, trecho):
    assert trecho in _erro(*formulas)


def test_atribuir_elemento_que_falha_avisa_abaixo():
    r = _r("v_[0] := 1", "v =")
    assert r[0].erro and r[1].aviso and "não pôde ser calculado" in r[1].aviso


# ---------- campos do resultado no JSON ----------

def test_campos_novos_no_json():
    d = _ultimo("x := 0..2").como_dict()
    assert d["tabela"]["linhas"] == 3 and d["mais_menos"] is None
    d = _ultimo("1 ± 1 =").como_dict()
    assert d["mais_menos"] is True and d["tabela"] is None and d["valores_latex"] == ["2", "0"]
    d = _ultimo("2 + 2 =").como_dict()
    assert d["tabela"] is None and d["mais_menos"] is None and d["valores_latex"] is None
