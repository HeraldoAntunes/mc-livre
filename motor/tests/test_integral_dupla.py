# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A integral dentro de outra (rota rápida, com regras de Gauss) e a integral num trecho que atravessa muitas décadas. Referência: a primitiva, à mão."""
import time

import mpmath
import pytest
import sympy as sp

from mc_motor import calculo as C
from mc_motor import linear as L
from mc_motor import unidades as U


def _preciso(texto):
    r = C.calcular_formulas([("a", f"{texto} =")])[0]
    assert r.preciso, r
    return mpmath.mpf(r.preciso), r


@pytest.mark.parametrize("texto, certo, conferido", [
    ("integral(integral(x*y; y; 0; 1); x; 0; 1)", "0.25", True), ("integral(integral(x^2+y^2; y; 0; x); x; 0; 2)", "5.33333333333333333333", True),
    ("integral(integral(6-2*x-3*y; y; 0; 2-2*x/3); x; 0; 3)", "6", True), ("integral(integral(r; r; 0; 2+cos(θ)); θ; 0; 2*π)", "14.1371669411540695730818952248", False),
    ("integral(integral(5 [kPa]*x*y/(4 [m^2]); y; 0 [m]; 2 [m]); x; 0 [m]; 3 [m])", "11250", False)])
def test_integral_dupla_de_polinomio_responde_certo_e_logo(texto, certo, conferido):
    inicio = time.process_time()
    v, r = _preciso(texto)
    assert abs(v - mpmath.mpf(certo)) <= mpmath.mpf("1e-10") * abs(v), r
    # Só o polinômio racional com limites internos afins tem a nova prova.
    assert r.selo == ("conferido" if conferido else C.selos.ALERTA), r
    assert time.process_time() - inicio < 6  # antes, de 7 a 10 s, ou recusa


def _dentro(corpo, a, b, x):
    no = L.ler_expressao(f"integral({corpo}; y; {a}; {b})")
    antes = {k: getattr(C._relogio, k, None) for k in ("fim", "parede", "reserva")}
    C._relogio.fim, C._relogio.parede, C._relogio.reserva = time.process_time() + 60, time.monotonic() + 60, (None, 0)  # os dois prazos: o do processador e o do relógio
    try:
        r = C._integral_de_dentro(no, C.Ambiente(), {"x": U.Grandeza(sp.Rational(x), U.SEM)}, "y")
    except (C.ErroDeCalculo, ArithmeticError, ValueError, TypeError):
        r = None
    finally:
        for k, v in antes.items():
            setattr(C._relogio, k, v)
    return None if r is None else mpmath.mpf(sp.N(r.valor, 30)._mpf_)


@pytest.mark.parametrize("corpo, a, b", [("1/(y-1/3)", "0", "1"), ("1/(y-1/2)", "0", "1"), ("x/(y-1/3)^2", "0", "1"), ("exp(-(10^4*(y-1/3))^2)", "0", "1"), ("1/(1+(10^5*(y-x))^2)", "0", "1"),
                                         ("abs(y-x)", "0", "1"), ("max(x; y)", "0", "1"), ("se(y>x; 1; 0)", "0", "1"), ("floor(3*y)", "0", "1"), ("tan(4*y)", "0", "1"), ("sqrt(y)", "0", "1"), ("sin(1000*y)", "0", "1")])
def test_a_rota_rapida_desiste_onde_nao_tem_prova(corpo, a, b):
    assert _dentro(corpo, a, b, "2/7") is None


@pytest.mark.parametrize("corpo, a, b, certo", [
    ("exp(-x*y)", "0", "1", lambda x: (1 - mpmath.exp(-x)) / x), ("sin(x+y)", "0", "1", lambda x: mpmath.cos(x) - mpmath.cos(1 + x)), ("1/(1+x+y)", "0", "1", lambda x: mpmath.log((2 + x) / (1 + x))),
    ("(y-x)^7*y", "-1", "2", lambda x: ((2 - x)**9 - (-1 - x)**9) / 9 + x * ((2 - x)**8 - (-1 - x)**8) / 8), ("x-x", "0", "1", lambda x: mpmath.mpf(0))])
def test_a_rota_rapida_acerta_quando_responde(corpo, a, b, certo):
    with mpmath.workdps(40):
        v, c = _dentro(corpo, a, b, "2/7"), certo(mpmath.mpf(2) / 7)
        assert v is None and corpo == "x-x" or abs(v - c) <= mpmath.mpf("1e-25") * max(1, abs(c)), (v, c)


@pytest.mark.parametrize("texto, certo", [
    ("integral(1/x^2; x; 5*10^(-60); ∞)", lambda m: 2 * m(10)**59), ("integral(1/(1+(x/(5*10^(-60)))^2); x; 0; 1)", lambda m: 5 * m(10)**-60 * mpmath.pi / 2),
    ("integral(1/x^2; x; 7*10^(-40); 1000)", lambda m: m(10)**40 / 7 - m(1) / 1000), ("integral(1/(x+4*10^(-45))^3; x; 0; ∞)", lambda m: 1 / (4 * m(10)**-45)**2 / 2),
    ("integral(1/(x+9*10^(-50))^2; x; 0; 10^12)", lambda m: m(10)**50 / 9 - m(10)**-12), ("integral(1/(x+2*10^(-40)); x; 0; 10^12)", lambda m: mpmath.log(m(10)**52 / 2)),
    ("integral(1/(x+10^(-80)); x; 0; 1)", lambda m: 80 * mpmath.log(10)), ("integral(1/(x+10^(-60)); x; 0; 1)", lambda m: 60 * mpmath.log(10))])
def test_trecho_que_atravessa_muitas_decadas(texto, certo):
    with mpmath.workdps(60):
        v, r = _preciso(texto)
        c = certo(mpmath.mpf)
        assert abs(v - c) <= mpmath.mpf("1e-10") * abs(c), (r, c)


def test_a_folga_da_conferencia_nao_cresce_com_o_trecho():
    """Com 10^44 de largura, a folga antiga aceitaria qualquer diferença entre os dois cálculos."""
    f = C._FuncaoNumerica(L.ler_expressao("1/(1+x^2)"), "x", U.SEM, C.Ambiente(), {}, "integral")
    f.escalada = True
    with mpmath.workdps(C.dps_numerico()):
        f(mpmath.mpf(0))
        with pytest.raises(C._Inconclusivo):
            C._confirmar_integral(f, [mpmath.mpf(0), mpmath.mpf(500), mpmath.mpf(10)**44], mpmath.mpf("1.5"))


@pytest.mark.parametrize("dentro", ["y+exp(-10^8*cos(3*x)^2)", "y+exp(-10^4*sqrt(x))", "y+(4*x*(1-x))^(10^7)", "y+10^(-10^4*x)"])
def test_a_regra_rapida_nao_passa_por_cima_do_pico(dentro, monkeypatch):
    """A regra, e não a conta inteira: o `=` para no prazo, e num computador mais rápido o 0,5 apareceria (observação da 24ª)."""
    vistos, antes = [], C._integral_de_dentro
    monkeypatch.setattr(C, "_integral_de_dentro", lambda *a: vistos.append(antes(*a)) or vistos[-1])
    monkeypatch.setattr(C, "_quad", lambda *a: (_ for _ in ()).throw(C.ErroDeCalculo("basta a regra")))
    C.calcular_formulas([("a", f"integral(integral({dentro}; x; 0; 1); y; 0; 1) =")])
    assert vistos and all(v is None for v in vistos)


@pytest.mark.parametrize("conta, certo", [("x+y; x; y^2; y); y; 0; 1", 3 / 20), ("1; x; y; sqrt(y)); y; 0; 1", 1 / 6), ("1; x; y^2; y+2); y; -1; 2", 4.5), ("x*y; x; y^2; 2-y); y; -2; 1", -45 / 8),
                                          ("1; x; sin(y); 1); y; 0; π/2", 0.5707963267948966), ("x; x; 1; 1+10^-40*y); y; 0; 1", 5e-41)])
def test_a_regiao_entre_duas_curvas_que_se_encontram(conta, certo):
    """Onde as curvas se tocam o trecho de dentro tem largura zero, ou quase, e a conta parava com erro."""
    r = C.calcular_formulas([("a", f"integral(integral({conta}) =")])[0]
    assert r.erro is None and abs(r.numero - certo) <= 1e-9 * abs(certo)


def test_a_integral_dupla_de_limites_fixos():
    """∫∫ x·y em [0; 1]² = 1/4, e a área do círculo de raio 3 em polares, ∫∫ r = 9π = 28,27433388."""
    from mc_motor.calculo import calcular_formulas
    r = calcular_formulas([("a", "integral(integral(x*y; y; 0; 1); x; 0; 1) ="), ("b", "integral(integral(r; r; 0; 3); θ; 0; 2*π) =")])
    assert [x.valor for x in r] == ["0,25", "28,27433388"]
