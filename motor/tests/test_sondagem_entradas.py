# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Contas de mão. abs(3+4i)=5, ln(8)/ln(2)=3 e a derivada de t² é 2t."""
import pytest

from mc_motor.calculo import calcular_formulas


@pytest.mark.parametrize("expr,esperado", [
    ("derivada(t^2;t;floor(abs(3+4i)))", "10"),
    ("derivada(t^2;t;ceil(100*ln(8)/ln(2)))", "600"),
    ("resolver(t=mod(ln(8)/ln(2);1);t;1)", "0"),
    ("lim(t;t;round(ln(8)/ln(2)+0,5))", "4"),
    ("lim(t+1;t;round(ln(8)/ln(2)+0,5))", "5"),
    ("sum(k;1;3;floor(ln(8)/ln(2)))", "9"),
    ("prod(k;1;3;floor(ln(8)/ln(2)))", "27"),
    ("integral(t;t;0;floor(ln(8)/ln(2)))", "4,5"),
])
def test_entrada_fixa(expr, esperado):
    r, = calcular_formulas([("a", expr+" =")])
    assert r.valor == esperado, (r.valor, r.erro, r.aviso)


@pytest.mark.parametrize("expr,esperado", [
    ("floor(ln(8)/ln(2)-10^(-35))", "2"),
    ("ceil(ln(8)/ln(2)+10^(-35))", "4"),
    ("mod(ln(8)/ln(2);3)", "0"),
])
def test_seta_e_igual_concordam(expr, esperado):
    a, b = calcular_formulas([("a", expr+" ="), ("b", expr+" ->")])
    assert a.valor == b.valor == esperado, (a.valor, b.valor, b.erro)

@pytest.mark.parametrize("expr", [
    "lim(t^2;t;floor(3))", "derivada(t^2;t;ceil(2))", "resolver(t=mod(7;4);t;1)",
    "integral(t;t;0;se(3>1;2;1))", "sum(k;1;trunc(3);k)", "prod(k;1;mdc(3;6);k)",
    "lim(t;t;[2;3]_[2])", "lim(t;t;round(2,5))", "lim(t;t;mround(3;1))",
])
def test_dois_niveis_nao_podem_substituir_resultado_distinto(monkeypatch, expr):
    from mc_motor import confirmar as K
    import sympy as sp

    # Os dois níveis concordam entre si e contradizem o resultado inicial.
    monkeypatch.setattr(K, "_no_nivel", lambda avaliar, p: ([sp.Integer(77)], [], [], False))
    r, = calcular_formulas([("r", expr + " =")])
    assert r.valor is None and r.erro, (expr, r.valor, r.erro)


def test_salto_em_funcao_da_folha(monkeypatch):
    from mc_motor import confirmar as K
    import sympy as sp

    monkeypatch.setattr(K, "_no_nivel", lambda avaliar, p: ([sp.Integer(77)], [], [], False))
    _, r = calcular_formulas([("f", "f(x) := floor(x)"), ("a", "lim(t;t;f(3)) =")])
    assert r.valor is None and r.erro


@pytest.mark.parametrize("sinal", [1, -1])
@pytest.mark.parametrize("exp", [-24, 0, 24])
def test_resto_apos_retirar_blocos_de_pi(sinal, exp):
    from decimal import Decimal

    # Os primeiros 20 decimais de π são 14159265358979323846.
    cortes = [314159, 26535, 89793, 23846]
    linhas = [f"v_0 := {sinal}*π*10^({exp})"]
    for i, c in enumerate(cortes, 1):
        parcela = f"({sinal}*{c})*10^({exp - i*5})"
        linhas.append(f"v_{i} := integral(v_{i-1};t;0;1)-{parcela}")
    r = calcular_formulas([(str(k), s) for k, s in enumerate(linhas)])[-1]
    alvo = Decimal("2.6433832795028841971693993751e-21") * sinal * Decimal(10)**exp
    assert r.preciso and abs(Decimal(r.preciso)-alvo) <= abs(alvo)*Decimal("1e-10"), r
