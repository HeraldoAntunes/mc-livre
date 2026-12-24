# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Oráculos algébricos: exp(x) exp(-x) = 1, i² = -1 e (a+bi)(a-bi) = a²+b²."""
from decimal import Decimal
from fractions import Fraction

import pytest
import sympy as sp

from mc_motor import calculo as C
from mc_motor.arquivo import ler_texto
from mc_motor.cli import calcular_memorial
from mc_motor.mcp.servidor import _resultados


def folha(*exprs, **opcoes):
    return C.calcular_formulas([(f"r{i}", f, "formula", opcoes) for i, f in enumerate(exprs)])


def real(r, valor):
    assert not r.erro and not r.aviso and r.tipo_valor == "real", r
    assert Fraction(r.preciso) == Fraction(valor), r


@pytest.mark.parametrize("k", ["i", "-2*j", "(1+i)", "(3-4*i)"])
@pytest.mark.parametrize("p", [6, 15, 32, 40, 120, 210])
@pytest.mark.parametrize("s", [-1, 1])
def test_cancelamento_das_duas_componentes(k, p, s):
    r = folha(f"b := {k}*exp(1)*exp(-1)", f"d := b-({k})+({s})*10^(-{p})", "d =", "c := 1/d",
              "u := d/d", "u+2 =", "c*d =", "d*c =", f"d*10^{p} =", f"b-({k}) =",
              f"1/(b-({k})) =", "3+4 =", substituir=True)
    for q, alvo in zip(r[1:10], (f"{s}e-{p}", f"{s}e-{p}", f"{s}e{p}", 1, 3, 1, 1, s, 0), strict=True):
        real(q, alvo)
    assert r[4].latex_substituida and "InvalidOperation" not in str(r)
    assert r[10].valor is None and "divisão por zero" in r[10].erro
    real(r[11], 7)


@pytest.mark.parametrize("p", [6, 40, 110])
@pytest.mark.parametrize("expr", ["v-q+h", "h+(v-q)", "(v+h)-q", "f(v)+h", "f(v+h)"])
def test_componente_pequena_no_outro_eixo(expr, p):
    r = folha("q := 3+4*i", "v := q*exp(-1)*exp(1)", "f(x) := x-q", f"h := i*10^(-{p})",
              f"d := {expr}", "q := 8", "Re(d) =", "Im(d) =", "d/h =", "d/d =", "se(d==h;2;1/0) =")
    for q, valor in zip(r[6:], (0, f"1e-{p}", 1, 1, 2), strict=True):
        real(q, valor)


@pytest.mark.parametrize("eixo", ["1+i*h", "h+i", "1-i*h", "-h+i"])
def test_nao_apagar_dados_pequenos_pelo_tamanho_da_outra_componente(eixo):
    r = folha("h := 10^(-80)", f"z := {eixo}", "z =", "Re(z) =", "Im(z) =",
              "w := conj(z)", "Im(w) =", "z*conj(z) =", "ret(z) =")
    a, b = {"1+i*h": (1,"1e-80"), "1-i*h": (1,"-1e-80"), "h+i": ("1e-80",1),
            "-h+i": ("-1e-80",1)}[eixo]
    for q in (r[1], r[2], r[8]):
        assert q.tipo_valor == "complexo" and q.partes == [float(a),float(b)]
        assert "1e-80" in q.valor and "i" in q.valor
    real(r[3], a)
    real(r[4], b)
    real(r[6], -Decimal(b))
    real(r[7], 1)


def test_perda_so_na_parte_real_e_valor_valido_na_imaginaria():
    # Re(v-q) = 0, Im(v-q) = 20. O módulo da diferença não é pequeno.
    r = folha("v := (1+21*i)*exp(1)*exp(-1)", "q := 1+i", "d := v-q",
              "Re(d) =", "Im(d) =", "d/20 =", "1/Re(d) =")
    real(r[3], 0)
    real(r[4], 20)
    assert r[5].valor=="i" and r[6].erro


def test_produto_e_divisao_nao_reintroduzem_parcela_fantasma():
    r = folha("a := exp(1)*exp(-1)", "z := (a+i)*(1+i)", "Re(z) =", "Im(z) =",
              "v := (a+i)/(1+i)", "Re(v) =", "Im(v) =", "1/Im(v) =")
    real(r[2], 0)
    real(r[3], 2)
    real(r[5], 1)
    real(r[6], 0)
    assert r[7].erro and r[7].valor is None


def test_grandeza_matriz_substituicao_e_texto():
    r = folha("b := i*exp(-1)*exp(1)", "d := (b-i+10^(-6)) [m]", "d = [mm]",
              "z := [d; 2*d]", "z_[1]/d =", "texto(d) =", "d+3 [m] =", substituir=True)
    assert all(not b.aviso and not b.erro for b in r)
    assert r[1].unidade=="m" and r[2].unidade=="mm"
    real(r[2], "0.001")
    real(r[4], 1)
    assert "0,000001" in r[5].valor
    real(r[-1], "3.000001")
    assert r[-1].latex_substituida


@pytest.mark.parametrize("p", [6, 40])
def test_mesma_resposta_no_agente_na_folha_e_no_salvo(p):
    exprs = ["b := i*exp(1)*exp(-1)", f"d := b-i+10^(-{p})", "u := d/d", "u+2 =", "1/(b-i) ="]
    arq = "mc-livre 1\n\n" + "\n\n".join(
        f"::: formula {{id=r{i} x=20 y={20+i*20}}}\n{s}\n:::" for i,s in enumerate(exprs)) + "\n"
    doc = ler_texto(arq)
    for itens in (calcular_memorial(doc)["blocos"], _resultados(doc)["blocos"]):
        assert itens[2]["valor"] == "1" and itens[3]["valor"] == "3"
        assert not itens[4].get("valor") and itens[4].get("erro")
        assert "InvalidOperation" not in str(itens)


def test_perda_de_precisao_bloqueia_o_dependente():
    r = folha("d := i*exp(1)*exp(-1)-i+(cos(10^(-800))-1)*i", "a := 1/d", "a+2 =", "3+4 =")
    for q in r[1:3]:
        assert q.valor is None and (q.erro or q.aviso)
    real(r[-1], 7)


def test_zero_aproximado_nao_e_prova_de_anulacao():
    v=sp.Rational(1,10**90)
    assert C.partes(7+v*sp.I) == (7, v)
    assert C.partes(v+7*sp.I) == (v, 7)

@pytest.mark.parametrize("expressao", [
    "([b;2] - [i;1])_[1]", "[b;-i] * [1;1]", "Re((a+i)^2)", "Re((a+i)*(1+i))",
    "Im([b;1] * [1;-i])",
])
def test_operacoes_que_somam_parcelas_internamente(expressao):
    r = folha("a := exp(1)*exp(-1)", "b := a*i", f"t := {expressao}", "t =",
              "d := t+10^(-40)", "d/d =", "1/t =", "3+4 =")
    real(r[3], 0)
    real(r[4], "1e-40")
    real(r[5], 1)
    assert r[6].valor is None and (r[6].erro or r[6].aviso)
    real(r[7], 7)


def test_subtracao_feita_no_vetor_antes_da_leitura():
    r = folha("b := i*exp(1)*exp(-1)", "v := [b;2] - [i;1]", "v_[1] =",
              "d := v_[1]+10^(-40)", "d/d =", "v_[2] =")
    for q, alvo in zip(r[2:], (0, "1e-40", 1, 1), strict=True):
        real(q, alvo)
