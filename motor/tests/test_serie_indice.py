# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Σ e Π até ∞ com o índice começando em número negativo, em zero ou em −∞. O valor certo se calcula aqui, no mpmath, sem passar pelo motor.

A regressão: o termo era simplificado com o índice positivo (|k| = k, sign(k) = 1) e somado desde o começo negativo. Σ 1/(k² + |k| + 1) de −3 dava 3,27; o certo é 2,35."""
import random
import re
from pathlib import Path

import mpmath
import pytest
from mc_motor import calculo as C
from mc_motor import serie

mp = mpmath.mp.clone()
mp.dps = 40

sinal = lambda k: (k > 0) - (k < 0)  # noqa: E731
q = lambda a, b: mp.mpf(a) / b  # noqa: E731
RAZAO = {  # termo que cai como 1/k²: soma provada pela fração, dos dois lados do zero
    "1/(k^2+abs(k)+1)": lambda k: q(1, k * k + abs(k) + 1), "1/(k^2+sqrt(k^2)+1)": lambda k: q(1, k * k + abs(k) + 1),
    "1/(k^2+max(k;0)+1)": lambda k: q(1, k * k + max(k, 0) + 1), "1/(k^2+max(k;-k)+1)": lambda k: q(1, k * k + abs(k) + 1),
    "1/(k^2-min(k;0)+1)": lambda k: q(1, k * k - min(k, 0) + 1), "sign(k)/(k^2+1)": lambda k: q(sinal(k), k * k + 1),
    "k*sign(k)/(k^4+1)": lambda k: q(abs(k), k ** 4 + 1), "1/(k^2+1)": lambda k: q(1, k * k + 1), "k/(k^4+k^2+1)": lambda k: q(k, k ** 4 + k * k + 1),
}
GEOMETRICA = {  # cai depressa: soma direta e limite do resto
    "min(k;3)/2^abs(k)": lambda k: q(min(k, 3), 2 ** abs(k)), "max(k;2)/2^abs(k)": lambda k: q(max(k, 2), 2 ** abs(k)),
    "sign(k)/2^abs(k)": lambda k: q(sinal(k), 2 ** abs(k)), "abs(k)/3^abs(k)": lambda k: q(abs(k), 3 ** abs(k)),
    "sign(k-3)/2^abs(k)": lambda k: q(sinal(k - 3), 2 ** abs(k)), "abs(k+2)/3^abs(k)": lambda k: q(abs(k + 2), 3 ** abs(k)),
}
SEM_LETRAS = {  # o motor só calcula com número: vai pela aproximação, com aviso
    "floor(k/2)/3^abs(k)": lambda k: q(k // 2, 3 ** abs(k)), "ceil(k/2)/3^abs(k)": lambda k: q(-(-k // 2), 3 ** abs(k)),
    "sign(k)/fact(abs(k))": lambda k: sinal(k) / mp.factorial(abs(k)), "se(k<0;1;2)/3^abs(k)": lambda k: q(1 if k < 0 else 2, 3 ** abs(k)),
    "se(k<0;1;2)/(k^2+1)": lambda k: q(1 if k < 0 else 2, k * k + 1), "floor(k/2)/fact(abs(k))": lambda k: q(k // 2, 1) / mp.factorial(abs(k)),
}
PONTAS = [("-7", "∞"), ("-3", "∞"), ("-1", "∞"), ("0", "∞"), ("1", "∞"), ("2", "∞"), ("-∞", "3"), ("-∞", "0"), ("-∞", "-2"), ("-∞", "∞")]


def certo(g, de, ate, produto=False):
    """Os termos perto do zero, um a um; de 60 em diante, cada lado é uma função lisa do índice."""
    a, b = (-59 if de == "-∞" else int(de)), (59 if ate == "∞" else int(ate))
    v = mp.fprod(g(k) for k in range(a, b + 1)) if produto else mp.fsum(g(k) for k in range(a, b + 1))
    junta = mp.nprod if produto else mp.nsum
    for tem, s in ((ate == "∞", 1), (de == "-∞", -1)):
        if tem:
            r = junta(lambda k, s=s: g(s * int(k)), [60, mp.inf])
            v = v * r if produto else v + r
    return v


def um(conta):
    r, = C.calcular_formulas([("a", conta + " =")])
    return r


def bate(r, valor):
    assert abs(mp.mpf(r.preciso) - valor) <= mp.mpf("1e-9") * max(abs(valor), mp.mpf("1e-9")), (r.formula, r.valor, mp.nstr(valor, 12), r.aviso)


@pytest.mark.parametrize("de, ate", PONTAS)
@pytest.mark.parametrize("termo", [*RAZAO, *GEOMETRICA])
def test_soma_provada_de_qualquer_comeco(termo, de, ate):
    r = um(f"sum(k; {de}; {ate}; {termo})")
    v = certo({**RAZAO, **GEOMETRICA}[termo], de, ate)
    if abs(v) < mp.mpf("1e-20"):  # a soma se anula: zero, ou recusa
        assert r.valor is None or abs(mp.mpf(r.preciso)) < mp.mpf("1e-20"), r.valor
        return
    assert r.valor is not None, (r.formula, r.erro)
    bate(r, v)


@pytest.mark.parametrize("de, ate", PONTAS)
@pytest.mark.parametrize("termo, g", [("1+1/(k^2+abs(k)+1)", lambda k: 1 + q(1, k * k + abs(k) + 1)), ("1+sign(k)/(k^2+3)", lambda k: 1 + q(sinal(k), k * k + 3))])
def test_produto_provado_de_qualquer_comeco(termo, g, de, ate):
    r = um(f"prod(k; {de}; {ate}; {termo})")
    assert r.valor is not None, r.erro
    bate(r, certo(g, de, ate, True))


@pytest.mark.parametrize("de, ate", PONTAS)
@pytest.mark.parametrize("termo", SEM_LETRAS)
def test_o_que_o_motor_nao_le_em_letras_sai_certo_ou_nao_sai(termo, de, ate):
    """Σ sign(k)/|k|! de −5 dava −1,72, só a parte negativa: a extrapolação parava no termo nulo."""
    r = um(f"sum(k; {de}; {ate}; {termo})")
    if r.valor is not None:
        bate(r, certo(SEM_LETRAS[termo], de, ate))


@pytest.mark.parametrize("termo", ["floor(k/2)/3^abs(k)", "ceil(k/2)/3^abs(k)", "sign(k)/fact(abs(k))"])
def test_a_aproximacao_soma_os_dois_lados_do_zero(termo):
    g = SEM_LETRAS[termo]
    for de, ate in PONTAS:
        with mpmath.workdps(40):
            v = serie.aproximar(lambda k: mpmath.mpf(g(int(k))), *(None if "∞" in t else int(t) for t in (de, ate)), False)
        assert abs(v - certo(g, de, ate)) < mp.mpf("1e-25"), (termo, de, ate)


@pytest.mark.parametrize("conta, k", [
    ("sum(k; 1; ∞; (k-3)/((k-3)*k^2))", "3"), ("sum(k; 1; ∞; (k-300)/((k-300)*k^2))", "300"), ("sum(k; 1; ∞; 1/k^2+1/(k-9)-1/(k-9))", "9"),
    ("sum(k; -3; ∞; k/(k*(k^2+1)))", "0"), ("sum(k; -∞; ∞; (k+500)/((k+500)*(k^2+1)))", "−500"), ("prod(k; 2; ∞; (1-1/k^2)*(k-7)/(k-7))", "7"),
    ("sum(k; 1; ∞; (2^k-8)/((2^k-8)*k^2))", "3"), ("sum(k; 1; ∞; 1/(k^2*abs(k-7)))", "7"), ("sum(k; 1; ∞; (k-4)*(k-4)^(-1)/k^2)", "4"),
])
def test_termo_que_nao_existe_recusa_e_diz_qual(conta, k):
    r = um(conta)
    assert r.valor is None and f"no termo k = {k}, divisão por zero" in r.erro, (r.valor, r.erro)


@pytest.mark.parametrize("conta, valor", [
    ("sum(k; 4; ∞; (k-3)/((k-3)*k^2))", lambda: mp.zeta(2) - q(49, 36)), ("sum(k; 1; ∞; (k+3)/((k+3)*k^2))", lambda: mp.zeta(2)),
    ("sum(k; 1; ∞; (2*k-3)/((2*k-3)*k^2))", lambda: mp.zeta(2)), ("sum(k; -∞; -1; (k-3)/((k-3)*k^2))", lambda: mp.zeta(2)),
    ("sum(k; 1; ∞; se(k==3; 0; 1/(k-3)^2))", lambda: mp.zeta(2) + q(5, 4)),
])
def test_o_que_se_corta_fora_da_soma_nao_atrapalha(conta, valor):
    r = um(conta)
    assert r.valor is not None or "não tem valor" not in r.erro, r.erro
    if r.valor is not None:
        bate(r, valor())


@pytest.mark.parametrize("conta, valor", [
    ("sum(k; -2; ∞; k^2/2^k)", "24"), ("sum(k; -1; ∞; k/2^k)", "0"), ("sum(k; -2; ∞; k/3^k)", "-20,25"), ("sum(k; -4; ∞; k/2^k)", "-96"),
    ("sum(k; -∞; 2; k*2^k)", "8"), ("sum(k; -3; ∞; (k-5)*(k+1)/2^k)", "144"), ("sum(k; 0; ∞; k/2^k)", "2"), ("sum(k; -400; ∞; 2^(-k-400))", "2"),
])
def test_a_forma_fechada_nao_para_no_termo_nulo(conta, valor):
    """O SymPy parava a soma no termo nulo em k = 0: Σ k²/2^k de −2 dava 18."""
    r = um(conta)
    assert (r.valor, r.erro) == (valor, None)


@pytest.mark.parametrize("conta, valor", [("sum(n; 0; ∞; 1/fact(n))", "2,718281828"), ("sum(k; -2; ∞; 1/fact(k+2))", "2,718281828"),
                                           ("sum(n; 0; ∞; 2^n/fact(n))", "7,389056099"), ("sum(k; 1; ∞; 10^(-5)*1/k^(3/2))", "0,00002612375349")])
def test_fatorial_escrito_como_funcao_e_escala_pequena_saem_sem_aviso(conta, valor):
    r = um(conta)
    assert r.valor == valor and "série" not in (r.aviso or ""), (r.valor, r.erro, r.aviso)


@pytest.mark.parametrize("conta", ["sum(k; -1; ∞; k/2^k)", "sum(k; 0; ∞; (k-1)/2^k)", "sum(k; -∞; 1; k*2^k)"])
def test_soma_que_se_anula_e_zero_sem_aviso(conta):
    r = um(conta)
    assert (r.valor, r.erro, r.aviso) == ("0", None, None)


@pytest.mark.parametrize("termo", ["k^3/3^abs(k)", "k/2^abs(k)", "k/(k^2+1)^2", "sin(k)/3^abs(k)", "k*fact(abs(k))/fact(2*abs(k))"])
def test_dois_lados_que_se_anulam_dao_zero_exato(termo):
    """Σ k³/3^|k| de −∞ a ∞ dava −1,9·10⁻¹⁵: cada lado trazia o erro dele. Zero só com prova, e a comparação da folha tem de ver zero."""
    r = C.calcular_formulas([("s", f"s := sum(k; -∞; ∞; {termo})"), ("a", "s ="), ("b", "se(s==0; 1; 2) ="), ("c", "1/s =")])
    assert (r[1].valor, r[1].aviso, r[2].valor) == ("0", None, "1") and "divisão por zero" in r[3].erro


@pytest.mark.parametrize("n", [3, 14, 20, 40])
def test_o_pouco_que_sobra_dos_dois_lados_sai_com_todos_os_algarismos(n):
    r = um(f"sum(k; -∞; ∞; (k^3+10^(-{n}))/3^abs(k))")  # Σ 1/3^|k| = 2
    assert r.valor is not None, r.erro
    bate_de_perto = abs(mp.mpf(r.preciso) * mp.mpf(10) ** n - 2)
    assert bate_de_perto < mp.mpf("1e-9"), r.valor


@pytest.mark.parametrize("termo", ["(k-1)/2^abs(k-1)", "(k^3+10^(-90))/3^abs(k)", "floor(k)/2^abs(k)"])
def test_sem_prova_de_zero_nao_sai_numero(termo):
    assert um(f"sum(k; -∞; ∞; {termo})").valor in (None, "0")


@pytest.mark.parametrize("conta, valor", [  # os termos nulos no meio não são o fim da soma
    ("sum(k; 1; ∞; (1-cos(k*π))/k^2)", lambda: mp.pi ** 2 / 4), ("sum(k; 1; ∞; (1-(-1)^k)/k^2)", lambda: mp.pi ** 2 / 4), ("sum(k; 1; ∞; (1-(-1)^k)/k^4)", lambda: mp.pi ** 4 / 48),
    ("sum(k; 1; ∞; (1+(-1)^k)/k^2)", lambda: mp.pi ** 2 / 12), ("sum(k; 1; ∞; sin(k*π/2)/k)", lambda: mp.pi / 4), ("sum(k; 1; ∞; mod(k;2)/k^2)", lambda: mp.pi ** 2 / 8),
    ("sum(k; 1; ∞; (2*(1-cos(k*π))/(k*π))*sin(k*π/2))", lambda: 1), ("sum(k; 1; ∞; (-1)^k/k)", lambda: -mp.log(2)), ("sum(k; 1; ∞; (-1)^k/2^k)", lambda: -q(1, 3)),
    ("sum(k; 1; ∞; (-1)^(k+1)*sin(k)/k)", lambda: q(1, 2)), ("sum(k; 1; ∞; cos(π*(k+1))/k)", lambda: mp.log(2)), ("sum(k; 1; ∞; 1/(2*(k+1))^(3/2))", lambda: (mp.zeta(1.5) - 1) / mp.mpf(2) ** 1.5),
    ("sum(k; -∞; ∞; cos(k*π/4)/(k^2+1))", lambda: mp.pi * mp.cosh(mp.pi * 3 / 4) / mp.sinh(mp.pi)), ("prod(k; 0; ∞; 1+1/2^(2^k))", lambda: 2),
    ("sum(k; 0; ∞; 1/3^(2^k))", lambda: mp.fsum(mp.mpf(3) ** -(2 ** k) for k in range(9))), ("sum(k; 1; ∞; 1/k^(2^k))", lambda: mp.fsum(mp.mpf(k) ** -(2 ** k) for k in range(1, 9))),
    ("sum(k; 1; ∞; 1/2^fact(k))", lambda: mp.fsum(mp.mpf(2) ** -mp.factorial(k) for k in range(1, 8))),
    ("sum(k; 0; ∞; 1/2^(2^k))", lambda: mp.fsum(mp.mpf(2) ** -(2 ** k) for k in range(9))),
])
def test_termo_nulo_no_meio_nao_e_o_fim(conta, valor):
    r = um(conta)
    assert r.valor is not None, r.erro
    bate(r, valor())


# As séries de Fourier da aula, com período 2π: (termo em k e t, o que falta somar, a função de verdade)
FOURIER = {
    "quadrada": ("4/(π*(2*k-1))*sin((2*k-1)*t)", "", lambda t: mp.sign(mp.sin(t))),
    "quadrada, com cos(kπ)": ("2*(1-cos(k*π))/(k*π)*sin(k*t)", "", lambda t: mp.sign(mp.sin(t))),
    "triangular": ("4/(π*(2*k-1)^2)*cos((2*k-1)*t)", "", lambda t: mp.pi / 2 - abs(mp.fmod(t + mp.pi, 2 * mp.pi) - mp.pi)),
    "dente de serra": ("2*(-1)^(k+1)/k*sin(k*t)", "", lambda t: mp.fmod(t + mp.pi, 2 * mp.pi) - mp.pi),
    "retificada onda completa": ("-4/(π*(4*k^2-1))*cos(2*k*t)", "2/π+", lambda t: abs(mp.sin(t))),
    "retificada meia onda": ("-2/(π*(4*k^2-1))*cos(2*k*t)", "1/π+sin(t)/2+", lambda t: max(mp.sin(t), mp.mpf(0))),
}


@pytest.mark.parametrize("t", ["0,1", "0,5", "1", "π/2", "2", "2,9", "π/3", "4", "3*π/2", "6"])
@pytest.mark.parametrize("onda", FOURIER)
def test_series_de_fourier_dao_a_funcao(onda, t):
    termo, resto, funcao = FOURIER[onda]
    r = C.calcular_formulas([("t", f"t := {t}"), ("a", f"{resto}sum(k; 1; ∞; {termo}) =")])[1]
    v = funcao(mp.mpf(eval(t.replace(",", "."), {"π": mp.pi})))
    if abs(v) < mp.mpf(10) ** (3 - mp.dps):  # as parcelas se anulam por inteiro: sem prova de que é zero, recusa. Dava −4,06·10⁻⁶¹
        assert r.valor in (None, "0"), r.valor
        return
    assert r.valor is not None and "série" not in (r.aviso or ""), (r.valor, r.erro, r.aviso)
    assert abs(mp.mpf(r.preciso) - v) < mp.mpf("1e-9"), (r.valor, mp.nstr(v, 12))


@pytest.mark.parametrize("conta", ["sum(k; 1; ∞; (-1)^k)", "sum(k; 1; ∞; cos(k*π/3))", "sum(k; 1; ∞; sin(k))", "sum(k; 1; ∞; (-1)^k*k/(k+1))", "sum(k; 1; ∞; mod(k; 3)-1)"])
def test_termo_que_nao_vai_a_zero_recusa(conta):
    """Σ (−1)^k dava −0,5, com aviso de aproximação: a série não existe."""
    assert um(conta).valor is None


def test_com_letra_da_folha():
    assert C.calcular_formulas([("x", "x := 0,5"), ("a", "sum(k; -2; ∞; k*x^k) =")])[1].valor == "-8"


def test_a_forma_fechada_errada_nao_passa(monkeypatch):
    """Seja qual for o erro do SymPy: vale a soma direta, ou recusa."""
    monkeypatch.setattr(serie.sp, "summation", lambda *_a: serie.sp.Rational(7, 3))
    assert um("sum(k; 1; ∞; k/2^k)").valor == "2"  # soma direta com limite provado
    assert um("sum(k; 1; ∞; 1/k^2)").valor == "1,644934067"
    r = um("sum(k; 1; ∞; ln(k+1)/k^3)")
    assert r.valor is None or r.valor != "2,333333333"


@pytest.mark.parametrize("termo, valor", [  # polo repetido e potência quebrada: o valor vem da função zeta
    ("1/k^4", lambda: mp.zeta(4)), ("1/k^(3/2)", lambda: mp.zeta(1.5)), ("1/k^(11/10)", lambda: mp.zeta(mp.mpf(11) / 10)),
    ("1/(2*k+7)^(5/2)", lambda: mp.mpf(2) ** -2.5 * mp.zeta(2.5, 4.5)), ("1/(k^2*(k+1)^2)", lambda: 2 * mp.zeta(2) - 3),
    ("1/(k^2+1)^2", lambda: (mp.pi / mp.tanh(mp.pi) + (mp.pi / mp.sinh(mp.pi)) ** 2 - 2) / 4),
])
def test_polo_repetido_e_potencia_quebrada(termo, valor):
    r = um(f"sum(k; 1; ∞; {termo})")
    assert r.valor is not None and "série" not in (r.aviso or ""), (r.valor, r.erro, r.aviso)
    bate(r, valor())


def test_sorteio_de_series_com_comeco_negativo():
    g, vistos = random.Random(22), 0
    for _ in range(20):
        a, b, c, d, base, de = g.randint(-3, 3), g.randint(-4, 4), g.randint(-5, 5), g.choice([1, 1, 2]), g.choice([2, 3, 5]), g.randint(-7, 3)
        r = um(f"sum(k; {de}; ∞; (({a})*k^2+({b})*k+({c}))/{base}^({d}*k))")
        v = mp.fsum(mp.mpf(a * k * k + b * k + c) / mp.mpf(base) ** (d * k) for k in range(de, 260))
        if r.valor is None or abs(v) < mp.mpf("1e-20"):
            assert r.valor in (None, "0"), (r.formula, r.valor)
            continue
        vistos += 1
        bate(r, v)
    assert vistos > 14


# Toda suposição de sinal ou de tipo num símbolo do SymPy, e por que ela vale em toda a conta. Símbolo novo com suposição entra aqui com o motivo.
SUPOSICOES = {
    ("calculo.py", '"h", positive=True'): "a distância ao ponto, na derivada pela definição: o outro lado usa x0 − h",
    ("calculo.py", "indice, integer=True"): "Σ e Π só andam em inteiros; nada se diz do sinal",
    ("calculo.py", '"x", real=True'): "a variável da derivada e da integral: a conta só passa por pontos reais",
    ("calculo.py", '"t", real=True'): "a variável de integração, entre limites reais",
    ("condicoes.py", "s.name, real=True"): "a letra de uma integral, soma ou limite; a condição \"letra real\" vai junto, e o valor complexo recusa",
    ("condicoes.py", "n, real=True"): "a mesma letra, na condição guardada",
    ("isolar.py", "n, real=True"): "a letra da equação, na condição \"letra real\"",
    ("derivar.py", '"x", real=True'): "a derivada num ponto real, em que se prova que a função é lisa",
    ("pedacos.py", "no.args[1].nome, real=True"): "a variável da integral por partes, entre limites reais",
    ("segunda.py", "s.name, real=True"): "a variável da integral por partes, entre limites reais",
    ("simbolico.py", '"t", real=True'): "a derivada de root e abs num ponto que já se provou real",
    ("simbolico.py", "i.name, integer=True"): "o índice do Σ em letras",
    ("dominio_grafico.py", '"t", real=True'): "o eixo do gráfico é real",
    ("dominio_grafico.py", "v, real=True"): "a variável do eixo é real; só mede o passo do ângulo, para o aviso da onda rápida e os pontos que ele sugere, e não entra no valor da curva",
    ("isolar.py", "nome, real=True"): "isolar responde nos reais, e recusa a letra de valor complexo",
    ("isolar.py", "c.meio.name, **{tipo: True}"): "só testa outras condições com uma que já está escrita na resposta; não entra no valor",
    ("isolar_sistema.py", "n, real=True"): "as letras que se isolam: a resposta é real, e a letra complexa da folha é recusada",
    ("isolar.py", '"t", real=True'): "o lugar de uma função real da letra (exp, ln, potência)",
    ("isolar.py", 'next((n for n in _INTEIROS if n not in usados), "n_inteiro"), integer=True'): "o n das soluções periódicas, dito inteiro na resposta",
    ("curto.py", '"x", real=True'): "a variável da integral e da derivada, entre pontos reais: só prova um valor que a conta numérica já achou",
    ("curto.py", 'nome, real=True'): "a variável da integral, da derivada e do resolver na diferença que pode ser zero: as pontas e o ponto são conferidos reais, e do polinômio só se olham as raízes reais; também só prova um valor já achado",
    ("selos.py", '"x", real=True'): "a primitiva de quatro funções conhecidas, entre pontos racionais",
    ("serie.py", '"k_da_serie", integer=True'): "o índice, em toda a soma",
    ("serie.py", '"k_da_serie", integer=True, positive=True'): "só a parte de 1 em diante; o resto vai pela conta direta",
    ("simbolico.py", 'f"{_MARCA}{U.normalizar(nome)}⟧", positive=True'): "uma unidade de medida é uma quantidade positiva",
    ("simbolico.py", 'f"{_MARCA}base{k}⟧", positive=True'): "o mesmo, para as unidades de base",
}


def test_toda_suposicao_de_simbolo_tem_motivo_escrito():
    achadas = set()
    for arq in Path(C.__file__).parent.glob("**/*.py"):
        for m in re.finditer(r"sp\.(?:Symbol|Dummy|symbols)\((.*)\)", arq.read_text(encoding="utf-8")):
            dentro, fundo = "", 1
            for c in m.group(1) + ")":
                fundo += (c == "(") - (c == ")")
                if not fundo:
                    break
                dentro += c
            if "=True" in dentro or "**" in dentro or ": True" in dentro:
                achadas.add((arq.name, dentro))
    assert achadas == set(SUPOSICOES)
