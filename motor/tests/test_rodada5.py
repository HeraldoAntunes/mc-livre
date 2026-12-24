# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Quinta auditoria externa, reproduzida no motor: derivada que soma uma parcela de derivada zero (C01), potência
quase linear chamada de bico (C05), integral com se que perde a área (C02) e sete picos que somem juntos (C03).

Princípio "só número confirmado": derivada ou integral numérica só aparece como número se for confirmada,
por dois métodos independentes que concordam na precisão exibida ou por uma forma simbólica conferida com os
números. Senão, "inconclusivo"."""
import pytest

from mc_motor.calculo import calcular_formulas


def _uma(formula):
    return calcular_formulas([("a", formula)])[0]


def _certo_ou_inconclusivo(formula, certo):
    r = _uma(formula)
    if r.erro is None:
        assert r.valor == certo, (formula, r.valor)
    else:
        assert "inconclusivo" in r.erro, (formula, r.erro)


# ---------- C01: a parcela de derivada zero não pode liberar o número do quociente lento ----------
# Fonte dos valores: o quociente de x·|x|^(1/100) em 0 é |h|^(1/100) e o de 10^16·x^3 é 10^16·h^2; os dois tendem a 0
# (definição de derivada como limite do quociente). Somar 2x soma 2; trocar o sinal do primeiro termo dá −|h|^(1/100).

@pytest.mark.parametrize("formula, certo", [
    ("derivada(x*abs(x)^(1/100) + 10^16*x^3; x; 0) =", "0"),
    ("derivada(2*x + x*abs(x)^(1/100) + 10^16*x^3; x; 0) =", "2"),
    ("derivada(-x*abs(x)^(1/100) + 10^16*x^3; x; 0) =", "0"),
    ("derivada(x*abs(x)^(1/100) + 10^16*x*abs(x); x; 0) =", "0"),
    ("derivada(x*abs(x)^(1/100) + 10^20*x^5; x; 0) =", "0"),
    ("derivada(3*x + (x - 1)*abs(x - 1)^(1/100) + 10^16*(x - 1)^3; x; 1) =", "3"),
])
def test_c01_parcela_de_derivada_zero_nao_libera_numero_errado(formula, certo):
    """Nunca 0,3634931293, 2,363493129 nem −0,3634931293: o número certo ou "inconclusivo"."""
    _certo_ou_inconclusivo(formula, certo)


@pytest.mark.parametrize("formula, esperado", [
    ("derivada(10^16*x^3; x; 0) =", "0"),
    ("derivada(x*abs(x); x; 0) =", "0"),
    ("derivada(exp(x) - x; x; 0) =", "0"),
    ("derivada(x^3 - 3*x; x; 1) =", "0"),
])
def test_c01_zero_de_verdade_segue_zero(formula, esperado):
    """O termo cúbico sozinho e outras derivadas nulas: o zero é confirmado e aparece."""
    r = _uma(formula)
    assert r.erro is None and r.valor == esperado, (formula, r.valor, r.erro)


def test_c01_primeiro_termo_sozinho_segue_inconclusivo():
    r = _uma("derivada(x*abs(x)^(1/100); x; 0) =")
    assert r.valor is None and "inconclusivo" in (r.erro or ""), (r.valor, r.erro)


def test_c01_diferenca_lateral_que_chega_ao_ruido_nao_vira_inconclusivo():
    """sin'(x) = cos(x); cos(3,141592653589793) = −1 nos 10 algarismos (o ponto difere de π em 1,2·10^-16). A
    diferença entre as laterais cai mil vezes a cada passo e chega ao ruído no último: as laterais batem."""
    r = _uma("derivada(sin(x); x; 3.141592653589793) =")
    assert r.erro is None and r.valor == "-1", (r.valor, r.erro)


# ---------- C05: tendência lenta não é bico ----------
# Fonte: para |x|^(1+ε) com ε > 0 as laterais são ±|h|^ε e tendem a 0 (derivada 0); com 2x somado, tendem a 2. Em
# |x| as laterais são +1 e −1 em todo passo (bico). Escolha do programa: |x|^1,0001 em 0 responde "inconclusivo".

@pytest.mark.parametrize("formula, certo", [
    ("derivada(abs(x)^(10000001/10000000); x; 0) =", "0"),
    ("derivada(2*x + abs(x)^(10000001/10000000); x; 0) =", "2"),
    ("derivada(abs(x)^(1.0000001); x; 0) =", "0"),
    ("derivada(abs(x)^(1.0000002); x; 0) =", "0"),
    ("derivada(abs(x - 5)^(10000001/10000000); x; 5) =", "0"),
])
def test_c05_potencia_quase_linear_nao_e_bico(formula, certo):
    r = _uma(formula)
    assert "não existe" not in (r.erro or ""), (formula, r.erro)
    _certo_ou_inconclusivo(formula, certo)


@pytest.mark.parametrize("formula", [
    "derivada(abs(x); x; 0) =",
    "derivada(abs(x) + abs(x)^(3/2); x; 0) =",
    "derivada(10^15*x + abs(x); x; 0) =",
    "derivada(10^(-32)*abs(x); x; 0) =",
    "derivada(max(x; 0) + x^2; x; 0) =",
])
def test_c05_bico_demonstrado_segue_nao_existe(formula):
    r = _uma(formula)
    assert r.valor is None and "não existe" in (r.erro or ""), (formula, r.valor, r.erro)


def test_c05_decisao_do_professor_1_0001_segue_inconclusivo():
    r = _uma("derivada(abs(x)^(10001/10000); x; 0) =")
    assert r.valor is None and "inconclusivo" in (r.erro or ""), (r.valor, r.erro)


# ---------- C02: a condição que preserva a área não pode zerar a integral ----------
# Fonte: a gaussiana exp(−((x − c)/w)^2) tem área w·√π na reta (integral de Gauss); com c = 1/3 e w = 0,001 a área
# fora de [0; 0,8] é menor que 10^-40, então se(x < 0,8; g; 0) em [0; 1] tem a mesma área 0,001772453851. O controle
# se(x < 0,8; 1; 0) em [0; 1] vale 0,8.

GAUSS = "exp(-((x - 1/3)/0.001)^2)"


@pytest.mark.parametrize("formula, esperado", [
    (f"integral(se(x < 0.8; {GAUSS}; 0); x; 0; 1) =", "0,001772453851"),
    (f"integral(se(x < 0.8; {GAUSS}; 0); x; 1; 0) =", "-0,001772453851"),
    (f"integral(se(x < 0.8; {GAUSS}; 0); x; 1/3 - 0.01; 1/3 + 0.01) =", "0,001772453851"),
    (f"integral(se(x >= 0.8; 0; {GAUSS}); x; 0; 1) =", "0,001772453851"),
    (f"integral(se(x < 0.8; {GAUSS}; {GAUSS}); x; 0; 1) =", "0,001772453851"),
    (f"integral({GAUSS}; x; 0; 0.8) =", "0,001772453851"),
    ("integral(se(x < 0.8; 1; 0); x; 0; 1) =", "0,8"),
])
def test_c02_se_com_a_mesma_area(formula, esperado):
    r = _uma(formula)
    assert r.erro is None and r.valor == esperado, (formula, r.valor, r.erro)


# ---------- C03: muitos picos juntos não perdem a área ----------
# Fonte: cada exp(−((x − c)/0,0001)^2) tem área 0,0001·√π = 0,0001772453851 (integral de Gauss), e os sete centros
# estão longe das pontas de [0; 1]; pela aditividade, a soma dos sete dá 7·0,0001·√π = 0,001240717696, e com os
# limites invertidos o oposto.

SETE = "+".join(f"exp(-((x - {c})/0.0001)^2)" for c in ("0.131", "0.231", "0.331", "0.431", "0.531", "0.631",
                                                         "0.731"))


@pytest.mark.parametrize("limites, esperado", [("0; 1", "0,001240717696"), ("1; 0", "-0,001240717696")])
def test_c03_sete_picos_juntos_somam_as_areas(limites, esperado):
    r = _uma(f"integral({SETE}; x; {limites}) =")
    assert r.erro is None and r.valor == esperado, (limites, r.valor, r.erro)


@pytest.mark.parametrize("n", [47, 48, 49])
def test_c03_centros_tem_prioridade_e_o_excesso_e_recusado(n):
    """Com n picos estreitos, os n centros entram primeiro nas divisas; acima do teto, a integral é recusada como
    inconclusiva, e nunca sai das divisas em silêncio (a rc.3 descartava todos os pontos e dava 0)."""
    import mpmath
    import sympy as sp

    from mc_motor import calculo as C
    from mc_motor import linear as L

    centros = [sp.Rational(k + 1, n + 2) for k in range(n)]
    corpo = L.ler_formula("+".join(f"exp(-((x - {c})/0.0001)^2)" for c in centros) + " =").expr
    with mpmath.workdps(C.DPS_NUMERICO):
        if n > C._MAX_CENTROS:
            with pytest.raises(C.ErroDeCalculo, match="inconclusivo"):
                C._centros_de_picos(corpo, "x", (0,) * 7, C.Ambiente(), {}, mpmath.mpf(0), mpmath.mpf(1))
            return
        pontos = C._centros_de_picos(corpo, "x", (0,) * 7, C.Ambiente(), {}, mpmath.mpf(0), mpmath.mpf(1))
        assert len(pontos) <= C._MAX_CENTROS
        for c in centros:
            alvo = mpmath.mpf(sp.Float(c, C.DPS_NUMERICO)._mpf_)
            assert any(abs(p - alvo) < mpmath.mpf(10) ** -30 for p in pontos), c


# ---------- princípio: integral numérica só sai confirmada ----------
# Fonte dos valores: com u = x^3 (ou u = e^x), o pico fica em x = c^(1/3) (ou x = ln 1,5) com largura w/g'(x); os
# números de referência foram calculados à parte pelo mpmath, com 30 algarismos e o centro como divisa, e batem nos
# 4 primeiros algarismos com a fórmula de primeira ordem: √π·w/(3·c^(2/3)) para a gaussiana, π·w/(3·c^(2/3)) para
# 1/cosh e √π·w/1,5 para a gaussiana em e^x. Na serra x − floor(n·x)/n, cada dente [k/n; (k+1)/n) tem área
# 1/(2·n^2), e os n dentes de [0; 1] somam 1/(2·n).

@pytest.mark.parametrize("formula, esperado", [
    ("integral(exp(-((x^3 - 0.1)/0.0001)^2); x; 0; 1) =", "0,0002742334763"),
    ("integral(1/cosh((x^3 - 0.2)/0.0001); x; 0; 1) =", "0,0003062025264"),
    ("integral(1/cosh((x^3 - 0.2)/0.0001); x; 1; 0) =", "-0,0003062025264"),
    ("integral(exp(-((exp(x) - 1.5)/0.001)^2); x; 0; 1) =", "0,001181636163"),
])
def test_principio_pico_com_centro_que_nao_e_polinomio_nao_da_zero(formula, esperado):
    """O centro sai de onde a conta de dentro passa por zero; antes, as duas quadraturas não viam o pico e davam 0."""
    r = _uma(formula)
    assert r.erro is None and r.valor == esperado, (formula, r.valor, r.erro)


def test_principio_salto_que_a_quadratura_nao_ve_e_achado_ou_recusado():
    # a serra de 7 dentes leva uns 10 s na busca de quinas: com o orçamento numérico
    # sai "inconclusivo (tempo esgotado)"; o número, se sair, tem de ser o certo
    _certo_ou_inconclusivo("integral(x - floor(7*x)/7; x; 0; 1) =", "0,07142857143")
    _certo_ou_inconclusivo("integral(x - floor(11*x)/11; x; 0; 1) =", "0,04545454545")


def test_principio_segundo_calculo_que_discorda_recusa_o_numero():
    """A conferência refaz a quadratura com outros pontos: número que não bate na precisão exibida não sai."""
    import mpmath

    from mc_motor import calculo as C

    class Quadrado:
        maior = mpmath.mpf(1)

        def __call__(self, x):
            return x * x

    with mpmath.workdps(C.DPS_NUMERICO):
        um, terco = mpmath.mpf(1), mpmath.mpf(1) / 3
        C._confirmar_integral(Quadrado(), [mpmath.mpf(0), um], terco)  # 1/3 confirmado
        with pytest.raises(C.ErroDeCalculo, match="inconclusivo"):
            C._confirmar_integral(Quadrado(), [mpmath.mpf(0), um], terco + mpmath.mpf(10) ** -6)
