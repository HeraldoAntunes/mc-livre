# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""funções novas, lógicos, igual lógico, comparação solta e o ponto
que vira índice. Os valores das funções novas estão em tests/referencia/funcoes.csv (mpmath com 50 dígitos ou valor
exato), conferidos por test_referencia.py; aqui ficam as tabelas-verdade, as bordas e a ida e volta.
"""
import pytest

from mc_motor import linear as L
from mc_motor.calculo import calcular_formulas
from mc_motor.escrita import latex, linear
from mc_motor.latex import ler_latex


def _valor(texto: str, antes: tuple = ()):
    regioes = [(f"a{k}", t) for k, t in enumerate(antes)] + [("q", texto)]
    return calcular_formulas(regioes)[-1]


# ---------- tabelas-verdade (1 é sim, 0 é não) ----------

TABELA = [(a, b) for a in (0, 1) for b in (0, 1)]


@pytest.mark.parametrize("a, b", TABELA)
def test_tabela_verdade_e_ou_xor(a, b):
    assert _valor(f"{a} e {b} =").valor == str(a & b)
    assert _valor(f"{a} ou {b} =").valor == str(a | b)
    assert _valor(f"{a} xor {b} =").valor == str(a ^ b)
    assert _valor(f"({a} > 0) ≡ ({b} > 0) =").valor == str(int(a == b))


@pytest.mark.parametrize("a", (0, 1))
def test_tabela_verdade_nao(a):
    assert _valor(f"não {a} =").valor == str(1 - a)
    assert _valor(f"não {a} > 0 =").valor == str(1 - a)


@pytest.mark.parametrize("texto, esperado", [
    ("3 > 2 =", "1"), ("3 < 2 =", "0"), ("2 == 2 =", "1"), ("2 ≡ 3 =", "0"), ("2 <> 3 =", "1"),
    ("(3 > 2) + (5 > 1) =", "2"), ("10 * (2 >= 2) =", "10"), ("max(3 > 2; 0) =", "1"),
    ("se(1; 2; 3) =", "2"), ("se(0; 2; 3) =", "3"),
    ("1 ou 0 e 0 =", "1"),  # o e liga mais forte que o ou
    ("não 0 e 0 =", "0"),   # não (0) e 0
    ("sum(i; 1; 5; i > 2) =", "3"),
])
def test_comparacao_solta_e_precedencia(texto, esperado):
    assert _valor(texto).valor == esperado


def test_logicos_dentro_e_fora_do_se_com_variaveis():
    antes = ("x := 1", "y := -1", "c := x > 0 e y > 0")
    assert _valor("se(x > 0 e y > 0; 1; 0) =", antes).valor == "0"
    assert _valor("se(x > 0 ou y > 0; 1; 0) =", antes).valor == "1"
    assert _valor("se(não y > 0; 1; 0) =", antes).valor == "1"
    assert _valor("se(x ≡ 1; 10; 20) =", antes).valor == "10"
    assert _valor("c =", antes).valor == "0"
    assert _valor("se(c; 1; 2) =", antes).valor == "2"


def test_o_e_para_no_primeiro_nao():
    # o segundo lado dividiria por zero: com o primeiro lado "não", a conta nem chega lá
    assert _valor("se(x <> 0 e 1/x > 2; 1; 0) =", ("x := 0",)).valor == "0"
    assert _valor("se(x == 0 ou 1/x > 2; 1; 0) =", ("x := 0",)).valor == "1"


def test_e_continua_sendo_euler_onde_cabe_um_valor():
    assert _valor("e =").valor == "2,718281828"
    assert _valor("e e e =").valor == "1"  # Euler e Euler: os dois diferentes de zero
    assert _valor("2 * e =").valor == "5,436563657"


def test_logico_com_unidade_da_erro_claro():
    r = _valor("1 [m] e 1 =")
    assert r.valor is None and r.aviso == "o e pede uma comparação ou um número sem unidade"
    r = _valor("se(2 [s]; 1; 0) =")
    assert r.aviso == "a condição do se pede uma comparação ou um número sem unidade"


# ---------- bordas das funções novas ----------

@pytest.mark.parametrize("texto, erro, aviso", [
    ("nCr(2; 3) =", "nCr: k não pode ser maior que n", None),
    ("nCr(5; -1) =", "nCr: n e k são números inteiros e não negativos", None),
    ("nPr(2,5; 1) =", "nPr: n e k são números inteiros e não negativos", None),
    ("nPr(3; 4) =", "nPr: k não pode ser maior que n", None),
    ("Γ(0) =", "Γ não existe em 0 nem nos inteiros negativos", None),
    ("gama(-3) =", "Γ não existe em 0 nem nos inteiros negativos", None),
    ("mdc(2,5; 5) =", "mdc e mmc: só de números inteiros", None),
    ("mmc(4; 1,5) =", "mdc e mmc: só de números inteiros", None),
    ("erf(1 [m]) =", None, "erf pede número sem unidade"),
    ("erfc(2 [s]) =", None, "erfc pede número sem unidade"),
    ("div(5; 0) =", "div por zero", None),
    ("mround(5; 0) =", "mround: o múltiplo não pode ser zero", None),
    ("Jn(1,5; 2) =", "Jn: a ordem é um número inteiro", None),
    ("Y0(0) =", "Y0, Y1 e Yn: só para x maior que zero", None),
    ("Y1(-1) =", "Y0, Y1 e Yn: só para x maior que zero", None),
    ("hypot(3 [m]; 4 [s]) =", None, "hypot: os valores têm unidades que não combinam"),
])
def test_bordas_com_erro_claro(texto, erro, aviso):
    r = _valor(texto)
    assert r.valor is None and r.erro == erro and r.aviso == aviso


@pytest.mark.parametrize("texto, valor, unidade", [
    ("hypot(3 [m]; 4 [m]) =", "5", "m"), ("mround(1234 [mm]; 50 [mm]) =", "1,25", "m"),
    ("div(7 [m]; 2 [m]) =", "3", None), ("hypot(3; 4; 12) =", "13", None),
])
def test_funcoes_que_aceitam_unidade(texto, valor, unidade):
    r = _valor(texto)
    assert (r.valor, r.unidade) == (valor, unidade)


# ---------- leitura do LaTeX do editor e ida e volta ----------

@pytest.mark.parametrize("entrada, esperado", [
    (r"\operatorname{se}\left(x>0\operatorname{e}y>0;1;0\right)=", "se(x > 0 e y > 0; 1; 0) ="),
    (r"x>0\land y>0=", "x > 0 e y > 0 ="),
    (r"x>0\lor y>0=", "x > 0 ou y > 0 ="),
    (r"a\oplus b=", "a xor b ="),
    (r"\neg x>0=", "não x > 0 ="),
    (r"\lnot a=", "não a ="),
    (r"\operatorname{não}a\operatorname{ou}b=", "não a ou b ="),
    (r"a\equiv b=", "a == b ="),
    (r"\Gamma\left(5\right)=", "Γ(5) ="), (r"\Gamma(5)=", "Γ(5) ="),
    (r"\operatorname{mdc}\left(12;18\right)=", "mdc(12; 18) ="),
    (r"\operatorname{J0}\left(1\right)=", "J0(1) ="), (r"J0\left(1\right)=", "J0(1) ="),
    (r"\operatorname{Jn}\left(2;1\right)=", "Jn(2; 1) ="),
    (r"\operatorname{nCr}\left(5;2\right)=", "nCr(5; 2) ="),
    (r"\operatorname{log10}\left(1000\right)=", "log10(1000) ="),
])
def test_latex_do_editor(entrada, esperado):
    assert linear(ler_latex(entrada)) == esperado


@pytest.mark.parametrize("texto", [
    "se(x > 0 e y > 0; 1; 0) =", "não (x > 0 ou y > 2) e z =", "a xor b =", "a == b =", "c := não a",
    "Γ(2,5) =", "gama(0,5) =", "mdc(12; 18; 30) =", "mmc(4; 6) =", "div(-7; 3) =", "hypot(3; 4) =",
    "mround(7,5; 5) =", "nCr(5; 2) =", "comb(5; 2) =", "nPr(5; 2) =", "arranjo(5; 2) =", "log10(2) =",
    "log2(8) =", "graus(π) =", "rad(180) =", "erf(1) =", "erfc(1) =", "J0(1) =", "J1(1) =", "Jn(2; 1) =",
    "Y0(1) =", "Y1(1) =", "Yn(2; 1) =",
])
def test_ida_e_volta_do_mcl(texto):
    arvore = L.ler_formula(texto)
    assert linear(arvore) == texto
    assert ler_latex(latex(arvore)) == arvore  # LaTeX -> linear -> LaTeX: a mesma árvore


def test_igual_logico_aparece_como_equiv_no_editor():
    assert latex(L.ler_formula("a ≡ b =")) == r"a\equiv b="
    assert latex(L.ler_formula("a e b =")) == r"a\operatorname{e}b="


# ---------- o ponto vira índice ----------

def test_ponto_depois_do_nome_e_o_mesmo_nome_que_o_indice():
    assert L.ler_expressao("v.max") == L.Nome("v_max") == L.ler_expressao("v_{max}")
    assert linear(L.ler_formula("v.max := 3 [m/s]")) == "v_{max} := 3 [m/s]"
    assert _valor("v_{max} =", ("v.max := 3",)).valor == "3"
    assert _valor("v.max =", ("v_{max} := 4",)).valor == "4"
    assert ler_latex(r"v.max:=2") == ler_latex(r"v_{max}:=2")
    assert linear(ler_latex(r"R.2=")) == "R_2 ="
    assert _valor("12.5 =").valor == "12,5"  # depois de algarismo, o ponto continua decimal


# ---------- catálogo e listar_funcoes ----------

NOVAS = ["gcd", "lcm", "div", "hypot", "mround", "nCr", "nPr", "log10", "log2", "graus", "rad", "gamma", "erf",
         "erfc", "J0", "J1", "Jn", "Y0", "Y1", "Yn"]


def test_catalogo_tem_as_funcoes_novas_com_exemplo():
    from mc_motor.catalogo import FUNCOES, catalogo
    por_nome = {i["nome"]: i for i in catalogo() if i["tipo"] == "funcao"}
    for n in NOVAS:
        assert n in FUNCOES and "=" in FUNCOES[n][1], n
    assert "mdc" in por_nome["gcd"]["busca"] and "Γ" in por_nome["gamma"]["busca"]
    assert "comb" in por_nome["nCr"]["busca"] and "arranjo" in por_nome["nPr"]["busca"]


def test_listar_funcoes_lista_as_novas_com_exemplo(monkeypatch):
    from mc_motor.mcp import servidor
    monkeypatch.setattr(servidor, "_cfg_nivel", lambda *a: None)
    r = servidor.listar_funcoes({})
    nomes = {f["nome"]: f for g in r["grupos"].values() for f in g}
    for n in NOVAS:
        assert n in nomes and nomes[n].get("exemplo"), n
    assert {"e", "ou", "xor", "não", "≡"} <= set(nomes)
    assert "mdc" in nomes["gcd"]["apelidos"]
