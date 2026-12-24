# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Oráculos de Pitágoras, identidades hiperbólicas, recíproco e d(ln x)/dx."""
import pytest
import sympy as sp

from mc_motor import calculo as C
from mc_motor import dominio as D


@pytest.mark.parametrize("a,b", [(1,1),(2,3),(-1,2),(4,-5),(2,-7),(2,50),(7,1000)])
def test_invariancia_por_translacao_no_logaritmo(a,b):
    for p in ("1","9999/10000","10001/10000"):
        r, = C.calcular_formulas([("r", f"derivada(({a})*ln(x)+({b});x;{p}) =")])
        assert r.selo=="conferido" and not r.erro and not r.aviso
        assert r.numero==pytest.approx(float(a/sp.Rational(p)),rel=1e-14,abs=0)


@pytest.mark.parametrize("digitos", [80,125,250])
def test_log_estavel_preserva_a_precisao_pedida(digitos):
    t=sp.Float(1,digitos)+sp.Float('1e-24',digitos)
    n=D.ln_perto_de_um(t)
    assert n._prec>=t._prec
    assert abs(n-sp.log(t))<sp.Float(10,digitos)**(-digitos+3)


@pytest.mark.parametrize("f,base", [("log(x;2)",2),("log2(x)",2),("log10(x)",10)])
@pytest.mark.parametrize("p", ["1","1001/1000","2"])
def test_a_mudanca_de_base_nao_perde_precisao_nas_amostras(f, base, p):
    # d log_b(x)/dx = 1/(x ln(b)). A escrita com base não está no contrato do selo.
    import math
    q, = C.calcular_formulas([("r",f"derivada({f};x;{p}) =")])
    assert q.numero == pytest.approx(1 / (float(sp.Rational(p))*math.log(base)), rel=1e-14, abs=0)
    assert q.selo.startswith("⚠") and not q.erro
