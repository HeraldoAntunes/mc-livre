# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Integral com raiz na ponta, em qualquer escala; a que existe e oscila junto da ponta; e a curva da função guardada (24ª auditoria)."""
import mpmath as mp
import pytest

from mc_motor.calculo import calcular_formulas


def conta(texto):
    return calcular_formulas([("a", texto)])[0]


def perto(r, certo):
    return r.preciso is not None and abs(mp.mpf(r.preciso) - certo) <= mp.mpf("1e-9") * abs(certo)


@pytest.mark.parametrize("k, b", [(150, 156), (130, 136), (150, 154), (66, 73), (20, 26), (0, 3), (-30, -24), (-150, -144)])
@pytest.mark.parametrize("forma", ["1/(sqrt(x)*(x+{k}))", "1/sqrt(x*(x+{k}))"])
def test_raiz_na_ponta_em_toda_escala(forma, k, b):
    with mp.workdps(40):
        K, B = mp.mpf(10) ** k, mp.mpf(10) ** b
        certo = 2 / mp.sqrt(K) * mp.atan(mp.sqrt(B / K)) if "x)*" in forma else 2 * mp.asinh(mp.sqrt(B / K))
        r = conta(f"integral({forma.format(k=f'10^({k})')}; x; 0; 10^({b})) =")
        assert perto(r, certo), (r.valor, r.erro, certo)


@pytest.mark.parametrize("b", ["10^3", "10^12", "10^(-40)"])
def test_raiz_simples_em_trecho_comprido(b):
    with mp.workdps(40):
        assert perto(conta(f"integral(1/sqrt(x); x; 0; {b}) ="), 2 * mp.sqrt(mp.mpf(10) ** int(b[3:].strip("()") if "(" in b else b[3:])))


@pytest.mark.parametrize("corpo", ["sin(1/x)/x", "sin(1/x^2)/x", "x^(-0,9999)"])
def test_a_que_existe_nao_e_dada_como_inexistente(corpo):
    r = conta(f"integral({corpo}; x; 0; 1) =")
    assert "não existe" not in (r.erro or "") + (r.aviso or ""), r.erro


@pytest.mark.parametrize("corpo", ["1/x", "1/x^1,0001", "cos(x)/x"])
def test_a_que_nao_existe_continua_recusada(corpo):
    r = conta(f"integral({corpo}; x; 0; 1) =")
    assert r.preciso is None and "não existe" in r.erro, r


@pytest.mark.parametrize("integral, de, ate, certo", [
    ("integral(1/(t-x); x; 0; 1)", "1,1", "4", lambda t: mp.log(t / (t - 1))),
    ("integral(1/(1+t*x^2); x; 0; 1)", "0,1", "4", lambda t: mp.atan(mp.sqrt(t)) / mp.sqrt(t))])
def test_curva_da_funcao_guardada(integral, de, ate, certo):
    r = calcular_formulas([("f", f"f(t) := {integral} →"), ("g", f"variavel: t\nde: {de}\nate: {ate}\npontos: 13\ncurva: f(t)", "grafico")])[-1]
    s = r.grafico["series"][0]
    assert len(s["x"]) == 13 and all(y is not None and abs(y - certo(x)) <= 1e-6 * abs(certo(x)) for x, y in zip(s["x"], s["y"])), s


def test_expoente_enorme_para_no_prazo():
    """Aberto em polinômio, (4x(1−x))^(10^7) tomava dezenas de GB antes de o prazo valer."""
    import time
    t = time.monotonic()
    r = conta("integral(1+(4*x*(1-x))^(10^7); x; 0; 1) =")
    assert time.monotonic() - t < 25 and (r.preciso is None or perto(r, mp.mpf("1.000280249550311")))


@pytest.mark.parametrize("n", [10 ** 5, 10 ** 7])
def test_potencia_enorme_responde(n):
    """O ponto do meio era uma fração exata, e (1/2)^(10^7) exato tomava minutos e gigabytes."""
    assert perto(conta(f"integral((1-x)^({n}); x; 0; 1) ="), mp.mpf(1) / (n + 1))


@pytest.mark.parametrize("k, b", [("3*10^(-60)", 12), ("10^(-80)", 12), ("7*10^(-50)", 12)])
def test_trecho_que_comeca_quase_no_zero(k, b):
    with mp.workdps(40):
        a, e = k.replace("10^(", "").replace(")", "").split("*") if "*" in k else ("1", k[4:-1])
        assert perto(conta(f"integral(1/x^2; x; ({k}); 10^({b})) ="), 1 / (mp.mpf(a) * mp.mpf(10) ** int(e)) - mp.mpf(10) ** -b)
