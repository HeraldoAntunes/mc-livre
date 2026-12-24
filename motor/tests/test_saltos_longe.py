# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""mod, floor, ceil, trunc, div, mround e round de número irracional muito grande, ou colado num salto. O motor cortava o argumento em 30 algarismos antes de
procurar o inteiro vizinho, e mod(exp(100); 2) dava 173496616300, sem aviso."""
import time

import mpmath as mp
import pytest

from mc_motor.calculo import calcular_formulas


def ultima(*folha):
    return calcular_formulas([(str(i), x) for i, x in enumerate(folha)])[-1]


def confere(r, certo):
    with mp.workdps(60):
        assert r.preciso is not None and not r.aviso and abs(mp.mpf(r.preciso) - certo) <= mp.mpf("1e-9") * max(abs(certo), mp.mpf("1e-9")), (r.valor, r.erro, r.aviso, certo)


GRANDES = [("exp(100)", lambda: mp.exp(100)), ("exp(10^4)", lambda: mp.exp(10000)), ("sqrt(2)*10^50", lambda: mp.sqrt(2) * mp.mpf(10) ** 50), ("-π*10^45", lambda: -mp.pi * mp.mpf(10) ** 45),
           ("sinh(3000)", lambda: mp.sinh(3000)), ("1,5^3000", lambda: mp.mpf(1.5) ** 3000)]


@pytest.mark.parametrize("texto, valor", GRANDES)
@pytest.mark.parametrize("g", [2, 7, 360])
def test_resto_de_numero_grande(texto, valor, g):
    with mp.workdps(6000):
        certo = +(valor() % g)
    confere(ultima(f"mod({texto}; {g}) ="), certo)
    confere(ultima(f"mod(({texto}) [m]; {g} [m]) ="), certo)


@pytest.mark.parametrize("formula, certo", [("floor({x})-{x}", lambda x: mp.floor(x) - x), ("ceil({x})-{x}", lambda x: mp.ceil(x) - x), ("round({x}; 0)-{x}", lambda x: mp.nint(x) - x),
                                           ("{x}-7*div({x}; 7)", lambda x: x % 7)])
def test_arredondado_menos_o_proprio(formula, certo):
    with mp.workdps(300):
        confere(ultima(formula.format(x="sqrt(2)*10^50") + " ="), +certo(mp.sqrt(2) * mp.mpf(10) ** 50))


@pytest.mark.parametrize("formula, certo", [
    ("round(((8*sqrt(3+2*sqrt(2))/(1+sqrt(2))-1*(cosh(2)^2-sinh(2)^2))-3*10^(-45))+1/2)", 7), ("floor(0,5+8*sqrt(3+2*sqrt(2))/(1+sqrt(2))-(cosh(2)^2-sinh(2)^2)/2-10^(-45))", 7),
    ("round(sqrt(2)*10^20; 40)*10^20 - sqrt(2)*10^40", 0)])
def test_colado_num_salto(formula, certo):
    """O −0,5 aproximado e o 1/2 se cancelavam, e o que sobrava parecia exato."""
    r = ultima(formula + " =")
    assert r.valor is None or abs(r.numero - certo) < 1e-9 and not r.aviso, r


def test_valor_de_serie_ou_integral():
    confere(ultima("s := sum(k; 1; ∞; 1/k^2)", "floor(6*s) ="), 9)
    confere(ultima("s := integral(3*x^2; x; 0; 2)", "floor(7*s) ="), 56)  # provada: vale 8, exato
    confere(ultima("s := integral(3*x^2; x; 0; 2)", "floor(round(7*s; 10)) ="), 56)


@pytest.mark.parametrize("formula", ["floor(exp(10^9))", "mod(exp(10^9); 2)", "round(π; 10^6)"])
def test_grande_demais_recusa_logo_e_diz_por_que(formula):
    t = time.process_time()
    r = ultima(formula + " =")
    assert r.valor is None and "grande demais" in r.erro and time.process_time() - t < 5, r


def test_o_grafico_nao_desenha_o_que_nao_sabe():
    r = calcular_formulas([("g", "variavel: x\nde: 0\nate: 200\npontos: 21\ncurva: mod(exp(x); 2)", "grafico")])[0]
    s = r.grafico["series"][0]
    with mp.workdps(200):
        for x, y in zip(s["x"], s["y"]):
            assert y is None or abs(y - mp.exp(mp.mpf(x)) % 2) < 1e-6, (x, y)
    assert sum(y is not None for y in s["y"]) >= 4
