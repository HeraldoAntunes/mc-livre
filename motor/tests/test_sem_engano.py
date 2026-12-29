# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Três respostas que enganavam sem aviso: a parte inteira com zeros no lugar dos algarismos, o R² = 1 de um y constante (0/0) e a derivada de um nome que já é número."""
import pytest

from mc_motor.calculo import calcular_formulas, formatar


def _folha(*formulas):
    return calcular_formulas([(f"r{k}", t) for k, t in enumerate(formulas)])


@pytest.mark.parametrize("formula, valor", [("12345678901,5 =", "12345678902"), ("round(12345678901,56; 2) =", "12345678902"), ("media([45678901234 | 45678901236]) =", "45678901235"), ("123456789012345,6 =", "123456789012346"),
    ("-98765432109,7 =", "-98765432110"), ("1234567890,5 =", "1234567891"), ("99999999999,9 =", "100000000000"), ("[12345678901,5 | 2] =", "[12345678902 | 2]"), ("sqrt(2)*10^14 =", "141421356237310"), ("0,1+0,2 =", "0,3"), ("12345678901,5*10^5 =", "1,23456789e15")])
def test_a_parte_inteira_sai_inteira(formula, valor):
    assert _folha(formula)[0].valor == valor


def test_valor_aproximado_grande_vai_em_potencia_de_10_e_nao_com_zeros_que_parecem_exatos():
    valor = _folha("exp(30)*10 =")[0].valor  # e^30 = 10686474581524,46 (tabela de e^x)
    assert valor == "1,068647458e14"


def test_nenhum_inteiro_ate_15_algarismos_perde_algarismo():
    import random

    import sympy as sp
    sorte = random.Random(24)
    for _ in range(400):
        n = sorte.randrange(10 ** 9, 10 ** 15)
        assert formatar(sp.Rational(10 * n + 3, 10))[0] == str(n)


@pytest.mark.parametrize("formula", ["regressao([1|2|3]; [5|5|5]) =", "ajusteparabola([1|2|3|4]; [5|5|5|5]) =", "ajusteexp([1|2|3]; [5|5|5]) =", "regressao([1|2|3]; [sqrt(2)|sqrt(2)|sqrt(2)]) ="])
def test_r2_de_y_constante_avisa(formula):
    r, = _folha(formula)
    assert "o R² não tem valor (0/0)" in r.aviso


def test_o_aviso_e_so_do_r2_e_nao_da_inclinacao():
    r = _folha("r := regressao([1|2|3]; [5|5|5])", "r_[1] =", "r_[2] =", "r_[3] =", "p := ajusteparabola([1|2|3|4]; [5|5|5|5])", "p_[3] =", "p_[4] =")
    assert [(q.valor, bool(q.aviso)) for q in r[1:4] + r[5:]] == [("0", False), ("5", False), ("1", True), ("5", False), ("1", True)]


def test_r2_de_dados_que_variam_nao_avisa():
    assert [r.aviso for r in _folha("regressao([1|2|3]; [5|6|8]) =", "ajusteparabola([1|2|3|4]; [5|6|8|9]) =", "ajusteexp([1|2|3]; [5|6|8]) =")] == [None] * 3


@pytest.mark.parametrize("formula, valor", [("derivada(y; x; x) =", "0"), ("integral(y; x; 0; 3) =", "12"), ("derivada(z; x) →", "0"), ("integral(x*y; x; 0; 3) =", "18"), ("lim(y; x; 3) =", "4"), ("sum(x; 1; 3; y) =", "12")])
def test_o_nome_que_ja_e_numero_avisa_e_ensina_a_funcao(formula, valor):
    r = _folha("x := 2", "y := x^2", "z := 3*y", formula)[-1]
    assert r.valor == valor and "já é um número" in r.aviso and "(x) := …" in r.aviso and r.selo != "conferido"


@pytest.mark.parametrize("formula, valor", [("derivada(y(x); x; x) =", "4"), ("derivada(k*x^2; x; x) =", "20"), ("integral(k*t; t; 0; 2) =", "10"), ("integral(m*t; t; 0; 1) =", "2")])
def test_a_funcao_e_a_constante_de_verdade_nao_avisam(formula, valor):
    r = _folha("x := 2", "k := 5", "m := x^2", "y(x) := x^2", formula)[-1]
    assert (r.valor, r.aviso) == (valor, None)


def test_a_constante_com_o_nome_da_variavel_nao_e_a_variavel():
    r = _folha("a := 2*π", "derivada(a*π^3; π; 2) =")[-1]
    assert r.aviso is None and r.valor == "75,39822369"  # 3·2π·2² = 24π


@pytest.mark.parametrize("k", ["resolver(cos(x) = x; x; 1)", "integral(x^2; x; 0; 3)", "sum(x; 1; 3; x)", "derivada(x^3; x; 2)", "max(raizes(x^2-5*x+6; x))"])
def test_o_x_de_dentro_de_uma_conta_nao_e_o_da_folha(k):
    r = _folha("x := 2", f"k := {k}", "derivada(k*x^2; x; 1) =")[-1]
    assert r.valor is not None and "já é um número" not in (r.aviso or "")


def test_mas_o_limite_que_usa_o_x_da_folha_conta():
    assert "já é um número" in _folha("x := 2", "k := integral(t^2; t; 0; x)", "derivada(k; x; x) =")[-1].aviso
