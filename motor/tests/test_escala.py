# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O tamanho dos números não muda a resposta: a mesma conta em 10^±200 dá o mesmo valor na escala dela, ou recusa. Nunca um número errado sem aviso."""
import math
import re

import mpmath
import pytest

from mc_motor import calculo as C

mp = mpmath.mp.clone()
mp.dps = 60


def um(formula):
    r, = C.calcular_formulas([("a", formula + " =")])
    return r


def certo(r, valor, folga="1e-9"):
    assert r.valor is not None, r.erro
    assert abs(mp.mpf(r.preciso) - mp.mpf(valor)) <= abs(mp.mpf(valor)) * mp.mpf(folga), (r.formula, r.valor)


ESCALAS = (0, -20, -45, -70, -200, 45, 200)


@pytest.mark.parametrize("k", ESCALAS)
@pytest.mark.parametrize("equacao, chute, raiz", [
    ("x^2-2", "1", lambda: mp.sqrt(2)), ("exp(x)-1000", "1", lambda: mp.log(1000)), ("x^3-x-1", "2", lambda: mp.findroot(lambda t: t ** 3 - t - 1, 1.3)),
    ("cos(x)-x", "1", lambda: mp.findroot(lambda t: mp.cos(t) - t, 0.7)), ("(x-3)^2", "1", lambda: 3), ("tan(x)-1", "0,5", lambda: mp.pi / 4),
])
def test_resolver_em_qualquer_escala_da_equacao(equacao, chute, raiz, k):
    r = um(f"resolver(10^({k})*({equacao}) = 0; x; {chute})")
    certo(r, raiz())
    assert not r.aviso or r.aviso == C.confirmar.SEM_TEMPO  # num computador ocupado


@pytest.mark.parametrize("k", ESCALAS)
def test_resolver_em_qualquer_escala_da_incognita(k):
    certo(um(f"resolver((x/10^({k}))^2 = 2; x; 10^({k}))"), mp.sqrt(2) * mp.mpf(10) ** k)


@pytest.mark.parametrize("ks, forma, raiz", [
    ("8*10^(-51)", "4*s^3", lambda: mp.cbrt(mp.mpf("2e-51"))), ("1,6*10^(-54)", "s^2", lambda: mp.sqrt(mp.mpf("1.6e-54"))),
    ("1,8*10^(-10)", "s^2", lambda: mp.sqrt(mp.mpf("1.8e-10"))), ("1,3*10^(-33)", "27*s^4", lambda: mp.root(mp.mpf("1.3e-33") / 27, 4)),
])
@pytest.mark.parametrize("chute", ["1", "0,001", "10^(-5)", "10^(-10)", "10^(-15)", "10^(-20)"])
def test_produto_de_solubilidade_com_qualquer_chute(ks, forma, raiz, chute):
    r = um(f"resolver({forma} = {ks}; s; {chute})")
    certo(r, raiz())
    assert not r.aviso


@pytest.mark.parametrize("equacao, chute", [
    ("x^2+1 = 0", "1"), ("exp(x) = 0", "1"), ("1/x = 0", "1"), ("se(x<1;-1;1)*(0,1+abs(x-1)) = 0", "2"), ("se(x<1;-1;1) = 0", "2"), ("1/(x-2) = 0", "1"),
    ("(x-3)^2+10^(-60) = 0", "1"), ("x^2+10^(-60) = 0", "1"), ("abs(x)+1 = 0", "1"), ("sqrt(x)+1 = 0", "1"),
])
@pytest.mark.parametrize("k", (0, -45, -200))
def test_sem_raiz_nao_ganha_numero(equacao, chute, k):
    esquerda = equacao.split(" = ")[0]
    r = um(f"resolver(10^({k})*({esquerda}) = 0; x; {chute})")
    assert r.valor is None and r.erro, r.valor


def test_raiz_que_so_encosta():
    for f, v in (("(x-3)^2", 3), ("(x^2-2)^2", mp.sqrt(2)), ("x^2", 0), ("(x-1,2345678912345)^2", "1.2345678912345")):
        r = um(f"resolver({f} = 0; x; 1)")
        assert abs(mp.mpf(r.preciso) - mp.mpf(v)) < mp.mpf("1e-25") and not r.aviso
    r = um("resolver((cos(x)-1/2)^2 = 0; x; 1)")
    assert r.valor is None and "sem trocar de sinal" in r.erro and "raizes" in r.erro


def test_o_sinal_trocado_se_diz():
    r = um("resolver(x+5 = 0; x; 1)")
    assert r.valor == "-5" and "sinal contrário" in r.aviso
    assert um("resolver(x^2 = 2; x; -1)").valor == "-1,414213562"
    assert not um("resolver(x^3 = -8; x; 0)").aviso


def test_o_que_o_intervalo_nao_avalia_sai_com_aviso():
    r = um("resolver(integral(exp(sin(t));t;0;x) = 1; x; 1)")
    assert r.valor is None or r.aviso


@pytest.mark.parametrize("k", (0, -45, -120))
def test_sistema_em_qualquer_escala(k):
    r = um(f"resolver([10^({k})*(x^2+y^2-25) = 0 | x*y-12 = 0]; [x | y]; [1 | 5])")
    assert r.valor == "[3 | 4]" and not r.aviso
    assert um(f"resolver([10^({k})*(x^2+y^2+1) = 0 | x*y-12 = 0]; [x | y]; [1 | 5])").valor is None


# ---------- séries ----------

@pytest.mark.parametrize("k", ESCALAS)
@pytest.mark.parametrize("termo, soma", [
    ("1/k!", lambda: mp.e - 1), ("1/(k^3+k+1)", lambda: mp.nsum(lambda k: 1 / (k ** 3 + k + 1), [1, mp.inf])),
    ("sin(k)/(2^k+1)", lambda: mp.fsum(mp.sin(k) / (mp.mpf(2) ** k + 1) for k in range(1, 260))),
    ("50^k/k!", lambda: mp.exp(50) - 1), ("k^20/(2^k+1)", lambda: mp.fsum(mp.mpf(k) ** 20 / (mp.mpf(2) ** k + 1) for k in range(1, 500))),
])
def test_serie_em_qualquer_escala_e_que_cresce_antes_de_cair(termo, soma, k):
    r = um(f"sum(k; 1; ∞; 10^({k})*{termo})")
    certo(r, soma() * mp.mpf(10) ** k)
    assert not r.aviso


def test_serie_sem_prova_avisa_ou_recusa():
    r = um("sum(k;1;∞;mod(k;3)/2^k)")  # 8/7: 1 + 1/8 + 1/64 + ...
    assert r.valor == "1,142857143" and r.aviso is None
    certo(um("sum(k;0;∞;300^k/(k!*(k+1/2)))"), mp.nsum(lambda k: mp.mpf(300) ** int(k) / mp.factorial(int(k)) / (k + 0.5), [0, 1500], method="d"))
    assert um("sum(k;1;∞;1/k)").valor is None


def test_o_limite_do_resto_e_maior_que_o_resto():
    import sympy as sp

    from mc_motor import serie
    k = sp.Symbol("k_da_serie", integer=True, positive=True)
    for t in (1 / sp.factorial(k), 50 ** k / sp.factorial(k), sp.sin(k) / (2 ** k + 1), k ** 5 / (3 ** k - k), 1 / (k ** 3 + k + 1), k ** -k, sp.log(k) / 3 ** k,
              sp.exp(-k ** 2), (k + 3) / (k ** 4 - k), sp.factorial(k + 2) / sp.factorial(2 * k)):
        for n in (60, 150):
            f = sp.lambdify(k, sp.Abs(t), "mpmath")
            with mpmath.workdps(40):
                falta = mpmath.fsum(f(mpmath.mpf(j)) for j in range(n + 1, n + 400))
                assert falta <= serie.resto(t, k, n), (t, n)


# ---------- matrizes, raízes e limites ----------

@pytest.mark.parametrize("matriz, posto", [
    ("[1;0|0;10^(-70)]", 2), ("[sin(1);0|0;10^(-70)]", 2), ("[10^(-120)*sqrt(2);10^(-120)|10^(-120);10^(-120)*sqrt(3)]", 2), ("[sqrt(2);2|1;sqrt(2)]", 1),
    ("[10^(-200)*sin(1);0|0;10^200]", 2), ("[sqrt(2);sqrt(3);sqrt(5)|2*sqrt(2);2*sqrt(3);2*sqrt(5)|1;1;1]", 2),
])
def test_posto_por_prova(matriz, posto):
    r = um(f"posto({matriz})")
    assert r.valor == str(posto) and not r.aviso


def test_posto_e_inversa_sem_prova():
    m = "[sin(1);2*sin(1)|3*sin(1);6*sin(1)]"
    assert "sem prova" in um(f"posto({m})").aviso
    assert "não dá para saber" in um(f"inversa({m})").erro
    assert um("inversa([sin(1);0|0;10^(-70)])").valor == "[1,188395106; 0 | 0; 1e70]"
    assert um("resolverlin([10^(-80)*sin(1);10^(-80)|1;sin(2)];[10^(-80)|1])").valor == "[0,386210643 | 0,6750149499]"
    assert um("det([sin(1);0|0;10^(-70)])").valor == "8,414709848e-71"


@pytest.mark.parametrize("k", ESCALAS)
def test_raizes_em_qualquer_escala(k):
    r = um(f"raizes((x/10^({k}))^5-x/10^({k})-1; x)")
    v = mp.mpf(re.match(r"\[(\S+) \|", r.valor).group(1).replace(",", "."))
    assert abs(v / mp.mpf(10) ** k - mp.findroot(lambda t: t ** 5 - t - 1, 1.2)) < 1e-8 and not r.aviso


def test_raizes_repetidas_misturadas_e_quase_reais():
    assert um("raizes((x^2-2)^3; x)").valor.count("1,414213562") == 6
    assert um("raizes((x-1)*(x-10^(-30))*(x^3+x+1); x)").valor.startswith("[-0,6823278038 | 1e-30 | 1 | ")
    assert um("raizes((x^2+10^(-50))*(x^3-x-1); x)").valor.endswith("-1e-25i | 1e-25i]")
    assert "real ou complexa" in um("raizes((x-sin(1))^2*(x^3-x-1); x)").aviso


@pytest.mark.parametrize("k", (0, -9, -60, 60))
def test_limite_numerico_na_escala_da_funcao(k):
    assert "não existe" in um(f"lim(10^({k})*floor(x); x; 1)").erro
    certo(um(f"lim(10^({k})*(round(x)+sin(x)/x); x; 0)"), mp.mpf(10) ** k)
    certo(um(f"lim(10^({k})*(round(x)+(1-cos(x))/x^2); x; 0)"), mp.mpf(10) ** k / 2)
    certo(um(f"lim(10^({k})*floor(x)/x; x; ∞)"), mp.mpf(10) ** k)


def test_limite_que_chega_devagar_ou_nao_existe():
    for f in ("round(x)*0+1/x^2; x; 0", "mod(x;1); x; ∞", "round(x)*0+sin(1/x); x; 0"):
        assert um(f"lim({f})").valor is None
    for f, v in (("round(x)+abs(x)^(1/3); x; 0", "0"), ("round(x)+sqrt(abs(x))+2; x; 0", "2")):
        r = um(f"lim({f})")
        assert r.valor == v and "por aproximação" in r.aviso


@pytest.mark.parametrize("k", ESCALAS)
def test_integral_na_escala_da_funcao(k):
    certo(um(f"integral(10^({k})*max(sin(x);1/2); x; 0; 1)"), (mp.pi / 12 + mp.cos(mp.pi / 6) - mp.cos(1)) * mp.mpf(10) ** k)
    certo(um(f"integral(10^({k})*exp(-x^2)*cos(sin(x)); x; 0; ∞)"), mp.quad(lambda t: mp.exp(-t * t) * mp.cos(mp.sin(t)), [0, 1, 2, 4, 8, 16]) * mp.mpf(10) ** k)


@pytest.mark.parametrize("e", [-200, -80, -30, -12, 12, 80, 200])
@pytest.mark.parametrize("formula, a, b, certo", [
    ("exp(-(x/k)^2)", "0", "∞", math.sqrt(math.pi) / 2), ("exp(-x/k)*sin(x/k)", "0", "∞", 0.5), ("1/(1+(x/k)^2)", "-∞", "∞", math.pi), ("exp(-abs(x/k))", "-∞", "∞", 2),
    ("se(x/k<1;1;0)", "0", "∞", 1), ("exp(-(x/k)^2)", "0", "10^6*k", math.sqrt(math.pi) / 2)])
def test_integral_com_a_variavel_em_qualquer_escala(e, formula, a, b, certo):
    """Com x em 10^-80, a cauda sumia e as duas quadraturas erravam igual (0,7468 no lugar de 0,8862)."""
    r = C.calcular_formulas([("0", f"k := 10^({e})"), ("1", f"integral({formula}; x; {a}; {b})/k =")])[-1]
    assert not r.erro and not r.aviso and r.numero == pytest.approx(certo, rel=1e-9)


@pytest.mark.parametrize("e", [-12, -20, 12])
@pytest.mark.parametrize("formula, a, b, certo", [("exp(-x/k)/k+exp(-x)", "0", "∞", 2), ("exp(-(x/k)^2)/k+exp(-x^2)", "-∞", "∞", 2 * math.sqrt(math.pi)), ("k*x^2/(x^2+k^2)^2", "0", "∞", math.pi / 4)])
def test_integral_com_duas_escalas(e, formula, a, b, certo):
    r = C.calcular_formulas([("0", f"k := 10^({e})"), ("1", f"integral({formula}; x; {a}; {b}) =")])[-1]
    assert not r.erro and not r.aviso and r.numero == pytest.approx(certo, rel=1e-9)


@pytest.mark.parametrize("e", [-200, -70, -45, 45, 200])
def test_integral_com_se_em_qualquer_escala_responde_logo(e):
    """O valor saía, mas o selo não acabava de tentar a prova, e a região ia até o corte do prazo."""
    import time
    t = time.process_time()
    r = C.calcular_formulas([("0", f"integral(se(x<10^({e})/3;1;x/10^({e})); x; 0; 10^({e}))/10^({e}) ="), ("1", f"integral(se(x<10^({e})/3;1;x/10^({e})); x; 0; 10^({e})) =")])
    assert time.process_time() - t < 6 and r[0].numero == pytest.approx(7 / 9, rel=1e-9)
    assert r[1].valor is not None and r[1].selo == "⚠ não conferido: divida o intervalo ou confira à mão"


@pytest.mark.parametrize("d", [-2, -4, -6, -7, -12, 3, 6])
def test_area_que_quase_se_cancela_em_qualquer_escala(d):
    """Com x em 10⁻⁷, a área de 10⁻⁴⁶ saía como −3,7·10⁻⁴¹."""
    import mpmath
    r = C.calcular_formulas([("0", f"integral(exp(-(x/10^({d}))^2)*cos(19*x/10^({d})); x; -∞; ∞) ="), ("1", f"integral(exp(-x/(4*10^({d})))*cos(9*x/10^({d})); x; 0; ∞) =")])
    with mpmath.workdps(40):
        certos = mpmath.sqrt(mpmath.pi) * mpmath.exp(-mpmath.mpf(361) / 4), mpmath.mpf(1) / 4 / (mpmath.mpf(1) / 16 + 81)
        for q, certo in zip(r, certos, strict=True):
            assert q.valor is not None and abs(mpmath.mpf(q.preciso) / (certo * mpmath.mpf(10) ** d) - 1) < 1e-10, q
