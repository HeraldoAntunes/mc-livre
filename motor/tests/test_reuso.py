# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O reuso das partes repetidas não muda nenhum algarismo, e poupa trabalho onde a expressão se repete."""
import random

import mpmath
import pytest
import sympy as sp

from mc_motor import reuso
from mc_motor.calculo import calcular_formulas

CADEIA = ["d_0 := sqrt(2)"] + [f"d_{k} := d_{k-1}*sin(1)+d_{k-1}*sin(2)+d_{k-1}*sin(3)" for k in range(1, 6)] + ["1/d_5 =", "d_5/d_5 =", "1/(d_5+1)^2 ="]


@pytest.fixture(autouse=True)
def _desliga():
    yield
    reuso.parar()


def _sorteada(r: random.Random, fundo: int, partes: list):
    if fundo == 0 or (partes and r.random() < 0.35):
        x = r.choice(partes) if partes and r.random() < 0.7 else r.choice([sp.sqrt(2), sp.pi, sp.E, sp.Rational(1, 3), sp.sin(1), sp.Integer(-2), sp.I, sp.log(5)])
    else:
        a, b = _sorteada(r, fundo - 1, partes), _sorteada(r, fundo - 1, partes)
        x = r.choice([lambda: a + b, lambda: a - b, lambda: a * b, lambda: sp.sin(a), lambda: a + sp.Rational(1, 10**40), lambda: a**2, lambda: sp.exp(-a**2) - b])()
    partes.append(x)
    return x


@pytest.mark.parametrize("semente", range(60))
def test_mesmos_algarismos(semente):
    x = _sorteada(random.Random(semente), 4, [])
    if not x.is_number or x.has(sp.zoo, sp.nan, sp.oo):
        pytest.skip("sem valor")
    pedidos = [(15, {}), (30, {}), (60, {}), (30, {}), (50, {"maxn": 1000}), (30, {"strict": True, "maxn": 200}), (20, {"chop": True}), (60, {})]

    def rodar():
        saida = []
        for n, op in pedidos:
            try:
                v = x.evalf(n, **op)
                saida.append((sp.srepr(v)))
            except (sp.core.evalf.PrecisionExhausted, OverflowError, NotImplementedError) as e:
                saida.append(type(e).__name__)
        return saida
    reuso.parar()
    sem = rodar()
    reuso.comecar()
    assert rodar() == sem


def test_a_cadeia_faz_poucas_avaliacoes(monkeypatch):
    conta = [0]
    original = reuso._original

    def contada(*a):
        conta[0] += 1
        return original(*a)
    monkeypatch.setattr(reuso, "_original", contada)
    r = calcular_formulas([(f"r{k}", f) for k, f in enumerate(CADEIA)])
    with mpmath.workdps(60):
        d = mpmath.sqrt(2) * (mpmath.sin(1) + mpmath.sin(2) + mpmath.sin(3)) ** 5
        for x, certo in zip(r[-3:], (1 / d, mpmath.mpf(1), 1 / (d + 1) ** 2), strict=True):
            assert abs(mpmath.mpf(x.valor.replace(",", ".")) / certo - 1) < 1e-9, x
    assert conta[0] < 60_000  # sem o reuso passa de um milhão


def test_nada_fica_guardado_depois_da_folha():
    calcular_formulas([("a", "x := sqrt(2)+sqrt(3)"), ("b", "x =")])
    assert reuso._guardados is None


def test_o_limite_esvazia(monkeypatch):
    monkeypatch.setattr(reuso, "MAXIMO", 5)
    reuso.comecar()
    x = sum(sp.sqrt(k) * sp.sin(k) for k in range(1, 20))
    v = x.evalf(40)
    assert len(reuso._guardados) <= 5
    reuso.parar()
    assert sp.srepr(v) == sp.srepr(x.evalf(40))


@pytest.mark.parametrize("z, n", [("3+4*i", 2), ("2-i", -3), ("sqrt(2)+i", 5), ("sin(1)+i*cos(1)", 2), ("ln(2)+i*π", 4), ("-7", 3)])
def test_modulo_de_potencia(z, n):
    com, sem = calcular_formulas([("a", f"abs(({z})^({n})) ="), ("b", f"abs({z})^({n}) =")])
    assert com.valor is not None and com.valor == sem.valor and not com.erro


def test_modulo_de_potencia_de_soma_longa_nao_passa_pelo_logaritmo(monkeypatch):
    from mc_motor import calculo
    chamadas = []
    original = sp.Abs

    class Vigia:
        def __new__(cls, v):
            chamadas.append(v.is_Pow)
            return original(v)
    monkeypatch.setattr(calculo.sp, "Abs", Vigia)
    try:
        valor = calculo._modulo((sp.log(2) + sp.log(3) + 2 * sp.I) ** 2)
    finally:
        monkeypatch.undo()
    # A potência se reduz à base e o módulo complexo usa os dois eixos diretamente.
    assert chamadas == []
    assert valor == (sp.log(2) + sp.log(3)) ** 2 + 4


@pytest.mark.parametrize("extra", ["2*i", "i*sqrt(3)", "i*ln(5)-i", "0", "(1+i)*sin(1)"])
def test_modulo_de_soma_longa(extra):
    a, b = calcular_formulas([("a", f"abs(sum(k;1;30;ln(k+1))+{extra}) ="), ("b", f"sqrt(Re(sum(k;1;30;ln(k+1))+{extra})^2+Im(sum(k;1;30;ln(k+1))+{extra})^2) =")])
    assert a.valor is not None and (a.valor, a.erro) == (b.valor, None)


@pytest.mark.parametrize("folha, fim, limite", [
    (["v_[1] := sqrt(2)"] + [f"v_[{i}] := v_[{i-1}]*1,01+sin({i})" for i in range(2, 61)] + ["soma(v) ="], "124,210959", 6),
    (["a_0 := 2"] + [f"a_{{{i}}} := sqrt(a_{{{i-1}}}+{i})" for i in range(1, 81)], "9,455108644", 6)])
def test_folha_em_cadeia_nao_refaz_a_de_cima(folha, fim, limite):
    """Na rc.22, 12 s e 7 s de processador, com o computador em uso."""
    import time
    t = time.process_time()
    r = calcular_formulas([(str(k), f) for k, f in enumerate(folha)])
    assert r[-1].valor == fim and time.process_time() - t < limite


def test_a_forma_simples_guardada_distingue_a_precisao():
    from mc_motor.calculo import _forma_simples
    curto, longo = sp.Float("0.333333333333333", 15), sp.Float("0.333333333333333", 30)
    assert _forma_simples(curto) == sp.Rational(1, 3) and _forma_simples(longo) != sp.Rational(1, 3)
    assert _forma_simples(curto) == sp.Rational(1, 3)
