# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Sinal das razões trigonométricas. Referência independente: mpmath com 80 casas, sen/cos no círculo unitário."""
import mpmath as mp
import pytest

from mc_motor.calculo import calcular_formulas


def conferir(texto, esperado):
    r, = calcular_formulas([("medida", texto + " =")])
    assert r.valor is not None and r.tipo_valor == "real", (texto, r.valor, r.erro, r.aviso)
    assert r.unidade is None
    assert r.numero == pytest.approx(float(esperado), rel=1e-11, abs=0), (texto, r.valor, esperado)


@pytest.mark.parametrize("angulo", ["414.69", "315.73", "8944.11", "-414.69", "493.23", "1814.27", "1836.26"])
@pytest.mark.parametrize("nome,funcao", [("tg", mp.tan), ("cotg", mp.cot), ("sec", mp.sec), ("cossec", mp.csc)])
def test_sinal_em_operacoes_compostas(angulo, nome, funcao):
    with mp.workdps(80):
        v = funcao(mp.mpf(angulo))
        x = f"{nome}({angulo.replace('.', ',')})"
        conferir(f"ln(abs({x})+2)", mp.log(abs(v)+2))
        conferir(f"se({x}>0;1;0)", int(v > 0))
        conferir(f"sqrt({x}^2)+1", abs(v)+1)
        conferir(f"max({x};0)", max(v, 0))
        conferir(f"sign({x})", mp.sign(v))


@pytest.mark.parametrize("graus", ["89.99999999", "90.00000001", "179.99999999", "180.00000001", "225", "315"])
def test_lados_em_graus(graus):
    x = graus.replace(".", ",") + "°"
    with mp.workdps(80):
        v = mp.tan(mp.radians(mp.mpf(graus)))
        conferir(f"abs(tg({x}))", abs(v))
        conferir(f"se(tg({x})<0;-1;1)", mp.sign(v))


@pytest.mark.parametrize("f", ["tg(90°)", "cotg(0)", "sec(π/2)", "cossec(180°)"])
def test_polo_continua_recusado(f):
    r, = calcular_formulas([("r", f + " =")])
    assert r.valor is None and (r.erro or r.aviso)


def test_folha_e_deslocamentos_exatos():
    linhas = ["x := 414,69", "f(t) := tg(t)", "a := f(x)", "ln(abs(a)+2) =", "se(a<0;1;0) =",
              "se(tg(π/2+10^(-100))<0;1;0) =", "se(tg(π/2-10^(-100))>0;1;0) ="]
    resultados = calcular_formulas([(str(i), t) for i, t in enumerate(linhas)])
    assert [r.valor for r in resultados[3:]] == ["0,6932623109", "1", "1", "1"]


@pytest.mark.parametrize("fator", ["i", "exp(i)", "1", "-1"])
def test_modulo_de_rotacao_real_ou_complexa(fator):
    with mp.workdps(80):
        conferir(f"ln(abs(tg(414,69)*({fator}))+2)", mp.log(abs(mp.tan(mp.mpf("414.69"))) + 2))


@pytest.mark.parametrize("angulo", ["46585.106663756249046543307408960109", "89158.399508878432107569819217472292"])
@pytest.mark.parametrize("nome,funcao", [("tg", mp.tan), ("cotg", mp.cot), ("sec", mp.sec), ("cossec", mp.csc)])
def test_sinal_da_soma_perto_do_polo(angulo, nome, funcao):
    with mp.workdps(80):
        v = abs(funcao(mp.mpf(angulo))) + 2
        x = f"(abs({nome}({angulo.replace('.', ',')}))+2)"
        conferir(f"ln({x})", mp.log(v))
        conferir(f"ln(sqrt({x}^2))", mp.log(v))
        conferir(f"log(2;{x})", mp.log(2)/mp.log(v))
        conferir(f"se({x}>0;1;0)", 1)


@pytest.mark.parametrize("forma", ["abs(i*{x})", "abs(exp(i)*{x})", "hypot({x};0)",
                                     "sqrt({x}^2)", "({x}^2)^0,5", "({x}^2)^(1/2)", "root({x}^2;2)", "({x}^2)^(-0,5)"])
def test_potencias_equivalentes_perto_de_um_polo(forma):
    a = "46585.106663756249046543307408960109"
    x = forma.format(x="(abs(tg(" + a.replace(".", ",") + "))+2)")
    with mp.workdps(80):
        v = mp.log(abs(mp.tan(mp.mpf(a))) + 2)
        if "-0,5" in forma:
            v = -v
        conferir(f"ln({x})", v)
        conferir(f"log(2;{x})", mp.log(2)/v)
        conferir(f"Im(ln(-({x})))", mp.pi)


def test_raiz_impar_negativa_permanece_real():
    with mp.workdps(80):
        conferir("root(-abs(tg(414,69));3)", -mp.root(abs(mp.tan(mp.mpf("414.69"))), 3))


@pytest.mark.parametrize("raiz", ["sqrt({x}^2)", "root({x}^4;4)", "({x}^2)^0,5", "sqrt((-{x})^2)"])
def test_potencia_reutilizada_no_produto_e_divisor(raiz):
    a = "46585.106663756249046543307408960109"
    w = raiz.format(x="(abs(tg(" + a.replace(".", ",") + "))+2)")
    with mp.workdps(80):
        x = abs(mp.tan(mp.mpf(a))) + 2
        conferir(f"ln(3*{w})", mp.log(3*x))
        conferir(f"ln(1/{w})", -mp.log(x))


@pytest.mark.parametrize("coef", ["4", "2/7", "3/4", "1/3", "13"])
def test_raiz_de_produto_com_potencia_par(coef):
    a = "46585.106663756249046543307408960109"
    x = "(abs(tg(" + a.replace(".", ",") + "))+2)"
    with mp.workdps(80):
        c = mp.mpf(coef)
        v = abs(mp.tan(mp.mpf(a))) + 2
        conferir(f"ln(3*sqrt(({coef})*{x}^2))", mp.log(3*mp.sqrt(c)*v))
        conferir(f"ln(1/root(({coef})*{x}^4;4))", -mp.log(mp.root(c, 4)*v))
        conferir(f"Im(ln(-3*sqrt(({coef})*{x}^2)))", mp.pi)
