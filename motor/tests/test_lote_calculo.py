# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""derivada no ponto, integral definida e resolver, numéricos pelo mpmath,
com unidades. Oráculo: valor exato (derivada de polinômio, ∫ sin de 0 a π = 2, raiz de x² = 2) ou mpmath na
precisão do programa (15 algarismos, folgada para a tolerância). Tolerância do A05: |calculado − referência| ≤ max(1e-12·|referência|, 1e-15).
"""
import mpmath
import pytest

from mc_motor import linear as L
from mc_motor.calculo import calcular_formulas
from mc_motor.escrita import latex, linear
from mc_motor.latex import ler_latex


def _perto(calculado, referencia) -> bool:
    c, r = mpmath.mpf(str(calculado)), mpmath.mpf(str(referencia))
    return abs(c - r) <= max(mpmath.mpf("1e-12") * abs(r), mpmath.mpf("1e-15"))


def _r(texto: str, antes: tuple = ()):
    return calcular_formulas([(f"a{k}", t) for k, t in enumerate(antes)] + [("q", texto)])[-1]


@pytest.mark.parametrize("texto, antes, referencia, fonte", [
    ("derivada(x^3; x; 2) =", (), 12, "valor exato: 3·2² = 12"),
    ("derivada(4*x^4 - 3*x^2 + 7; x; 1,5) =", (), 45, "valor exato: 16·1,5³ − 6·1,5 = 45"),
    ("derivada(x^2; x; x) =", ("x := 3",), 6, "valor exato: no x definido acima"),
    ("derivada(sin(x); x; 0) =", (), 1, "valor exato: cos(0)"),
    ("derivada(exp(x); x; 1) =", (), mpmath.e, "mpmath 50 dígitos"),
    ("derivada(ln(x); x; 4) =", (), mpmath.mpf(1) / 4, "valor exato: 1/x"),
    ("integral(sin(x); x; 0; π) =", (), 2, "valor exato"),
    ("integral(x^2; x; 0; 3) =", (), 9, "valor exato: 3³/3"),
    ("integral(1/x; x; 1; e) =", (), 1, "valor exato: ln(e)"),
    ("integral(exp(-u^2); u; -5; 5) =", (), mpmath.sqrt(mpmath.pi) * mpmath.erf(5), "mpmath 50 dígitos"),
    ("integral(sqrt(1 - t^2); t; -1; 1) =", (), mpmath.pi / 2, "mpmath 50 dígitos (meio círculo)"),
    ("resolver(x^2 = 2; x; 1) =", (), mpmath.sqrt(2), "mpmath 50 dígitos"),
    ("resolver(x^2 = 2; x; -1) =", (), -mpmath.sqrt(2), "mpmath 50 dígitos"),
    ("resolver(cos(x) = x; x; 1) =", (), mpmath.findroot(lambda x: mpmath.cos(x) - x, 1), "mpmath 50 dígitos"),
    ("resolver(x^3 - 2*x - 5 = 0; x; 2) =", (), mpmath.findroot(lambda x: x**3 - 2 * x - 5, 2), "mpmath 50 dígitos"),
])
def test_contra_valores_exatos_e_mpmath(texto, antes, referencia, fonte):
    r = _r(texto, antes)
    assert r.erro is None and r.aviso is None, (r.erro, r.aviso)
    assert _perto(r.preciso, referencia), f"{texto}: {r.preciso} ≠ {referencia} ({fonte})"


@pytest.mark.parametrize("texto, antes, valor, unidade", [
    ("integral(3 [m/s]; t; 0; 2 [s]) =", (), "6", "m"),
    ("integral(3 [m/s]; t; 0 [s]; 2 [s]) =", (), "6", "m"),
    ("integral(2 [N] * x / 1 [m]; x; 0 [m]; 3 [m]) =", (), "9", "J"),
    ("derivada(5 [m] * t^2 / 1 [s^2]; t; 3 [s]) =", (), "30", "m/s"),
    ("derivada(s(t); t; 2 [s]) =", ("s(t) := 4,9 [m/s^2] * t^2",), "19,6", "m/s"),
    ("resolver(R * 2 [A] = 12 [V]; R; 1 [Ω]) =", (), "6", "Ω"),
    ("resolver(x^2 = 2 [m^2]; x; 1 [m]) =", (), "1,414213562", "m"),
    ("integral(1 [W]; t; 0; 1 [h]) = [kWh]", (), "0,001", "kWh"),
])
def test_unidades(texto, antes, valor, unidade):
    r = _r(texto, antes)
    assert (r.valor, r.unidade, r.erro, r.aviso) == (valor, unidade, None, None)


def test_a_variavel_e_local_como_o_indice_do_somatorio():
    antes = ("x := 100", "t := 7")
    assert _r("integral(x; x; 0; 2) =", antes).valor == "2"
    assert _r("derivada(t^2; t; 1) + t =", antes).valor == "9"
    assert _r("x =", antes + ("y := integral(x; x; 0; 1)",)).valor == "100"


@pytest.mark.parametrize("texto, erro, aviso", [
    ("integral(1; t; 0 [m]; 2 [s]) =", None, "os limites da integral têm unidades que não combinam"),
    ("integral(1; t; 1 [m]; 2 [s]) =", None, "os limites da integral têm unidades que não combinam"),
    ("integral(t + 1 [s]; t; 0 [m]; 2 [m]) =", None, "unidades que não combinam: m + s"),
    ("resolver(x^2 = -1; x; 1) =", "resolver não convergiu a partir deste chute; tente outro chute, mais perto da "
                                  "resposta", None),
    ("resolver(x^2 + 2; x; 1) =", "resolver pede uma equação: resolver(f(x) = g(x); x; chute)", None),
    ("resolver(x [m] = 2 [s]; x; 1) =", None, "unidades que não combinam: m − s"),
    ("derivada(x^2; 2; 1) =", "derivada pede derivada(expressão; x; x0)", None),
    ("integral(x; x; 0) =", "integral pede integral(expressão; x; a; b)", None),
    ("integral(1/x; x; -1; 1) =", "a integral não existe: a expressão cresce sem limite em x = 0", None),
    ("derivada(x^2; x; y) =", None, "y ainda não foi definido acima"),
])
def test_erros_claros(texto, erro, aviso):
    r = _r(texto)
    assert r.valor is None and (r.erro, r.aviso) == (erro, aviso)


# ---------- 2D do editor (d/dx e ∫ com limites) e ida e volta ----------

@pytest.mark.parametrize("entrada, esperado", [
    (r"\frac{d}{dx}x^3=", "derivada(x^3; x; x) ="),
    (r"\frac{\mathrm{d}}{\mathrm{d}x}\left(x^3+1\right)=", "derivada(x^3 + 1; x; x) ="),
    (r"\frac{d}{dt}\left(t^2\right)\cdot k=", "derivada((t^2) * k; t; t) ="),
    (r"\frac{d}{d\theta}\sin\left(\theta\right)=", "derivada(sin(θ); θ; θ) ="),
    (r"\frac{d}{x}=", "d / x ="),  # fração comum
    (r"\int_{0}^{\pi}\sin\left(x\right)\,dx=", "integral(sin(x); x; 0; π) ="),
    (r"\int_0^1x^2dx=", "integral(x^2; x; 0; 1) ="),
    (r"\int_{0}^{1}x+1\,\mathrm{d}x=", "integral(x + 1; x; 0; 1) ="),
    (r"\int^{2}_{0}t\,dt=", "integral(t; t; 0; 2) ="),
    (r"\int_{0}^{1}\int_{0}^{2}xy\,dy\,dx=", "integral(integral(xy; y; 0; 2); x; 0; 1) ="),
    (r"\int_{0}^{1}dt\cdot x\,dx=", "integral(dt * x; x; 0; 1) ="),
    (r"\int_{0}^{1}dx=", "integral(1; x; 0; 1) ="),
    (r"\int_{0}^{2\left\lbrack s\right\rbrack }3\left\lbrack \frac{m}{s}\right\rbrack \,dt=",
     "integral(3 [m/s]; t; 0; 2 [s]) ="),
    (r"\operatorname{resolver}\left(x^2=2;x;1\right)=", "resolver(x^2 = 2; x; 1) ="),
    # TeX: sem chaves, o limite é um caractere só (o editor escreve ∫ de 0 a 2 de 3x assim; antes lia o limite 23)
    (r"\int_0^23x\,dx=", "integral(3 * x; x; 0; 2) ="),
    (r"\int_0^{23}x\,dx=", "integral(x; x; 0; 23) ="),
    (r"r:=\operatorname{resolver}\left(\cos\left(x\right)=x;x;1\right)", "r := resolver(cos(x) = x; x; 1)"),
])
def test_latex_do_editor(entrada, esperado):
    assert linear(ler_latex(entrada)) == esperado


@pytest.mark.parametrize("texto", [
    "derivada(x^3; x; x) =", "derivada(x^3; x; 2) =", "integral(sin(x); x; 0; π) =", "integral(x + 1; x; 0; 1) =",
    "resolver(x^2 = 2; x; 1) =", "r := resolver(cos(x) = x; x; 1)", "(derivada(x^2; x; x)) * 2 =",
    "(integral(x; x; 0; 1))^2 =", "integral(integral(x * y; y; 0; 2); x; 0; 1) =",
])
def test_ida_e_volta(texto):
    arvore = L.ler_formula(texto)
    assert linear(arvore) == texto
    assert ler_latex(latex(arvore)) == arvore


def test_desenho_2d():
    assert latex(L.ler_formula("derivada(x^2; x; x) =")) == r"\frac{\mathrm{d}}{\mathrm{d}x}x^{2}="
    assert latex(L.ler_formula("integral(sin(x); x; 0; π) =")) == r"\int_{0}^{\pi}\sin\left(x\right)\,\mathrm{d}x="
    # derivada à esquerda de um produto e integral na base de uma potência ganham parênteses (como o Σ)
    assert linear(L.ler_formula("derivada(x^2; x; x) * 2 =")) == "(derivada(x^2; x; x)) * 2 ="
    assert linear(L.ler_formula("integral(x; x; 0; 1)^2 =")) == "(integral(x; x; 0; 1))^2 ="


def test_catalogo_insere_o_2d_que_o_motor_le():
    from mc_motor.catalogo import catalogo
    por_nome = {i["nome"]: i["inserir"] for i in catalogo() if i["tipo"] == "funcao"}
    d = por_nome["derivada"].replace("#?", "x", 1).replace("#?", "x^{2}")
    i = por_nome["integral"].replace("#?", "0", 1).replace("#?", "3", 1).replace("#?", "x^{2}", 1).replace("#?", "x")
    assert linear(ler_latex(d + "=")) == "derivada(x^2; x; x) ="
    assert linear(ler_latex(i + "=")) == "integral(x^2; x; 0; 3) ="
    assert _r("integral(x^2; x; 0; 3) =").valor == "9"


def test_expoente_sem_chaves_e_um_algarismo():
    # TeX: `2^23` é 2² vezes 3 (o editor escreve assim o 2² seguido de 3); com chaves, 2^{23}
    assert linear(ler_latex(r"2^23=")) == "2^2 * 3 ="
    assert linear(ler_latex(r"2^{23}=")) == "2^23 ="
