# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Sétima auditoria externa, reproduzida no motor com os quatro memoriais novos: derivada de uma parábola em que a
constante apaga a inclinação (E01), bicos aceitos como número (E02), integral que perde o pico ao deslocar o eixo
(E03) e retângulos por condições que somem com o limite infinito (E04).

Regra de todos os casos: o número certo, ou uma recusa explícita sem número; nunca o número errado. Os valores
certos vêm de identidades que não dependem do motor (regra da soma, troca de variável, partir ou ampliar o intervalo
por onde a função é zero, inverter os limites troca o sinal). A comparação numérica usa erro relativo de 10^-9 e
zero exato quando o certo é zero, como no verificador do auditor.

Os controles r6 e r7 do E03 usam a primitiva no corte exato, conferida abaixo."""
from decimal import Decimal, InvalidOperation

import mpmath
import pytest

from mc_motor.calculo import calcular_formulas

NAO_EXISTE = "N"


@pytest.fixture(autouse=True)
def _precisao_do_programa():
    """O programa calcula com a precisão padrão do mpmath (15 algarismos), a mesma que o conftest fixa para cada
    teste. Aqui vale a do programa; a dependência da global tem teste próprio, no fim."""
    with mpmath.workdps(15):
        yield


def _uma(formula):
    return calcular_formulas([("a", formula)])[0]


def _igual(valor, certo):
    if valor is None:
        return False
    try:
        a = Decimal(str(valor).replace(",", "."))
    except InvalidOperation:
        return False
    b = Decimal(certo)
    return a.is_finite() and abs(a - b) <= Decimal("1e-9") * abs(b)


def _recusa_explicita(r):
    """Sem número e com o motivo escrito: inconclusivo (ou não convergiu) ou a derivada não existe."""
    if r.valor is not None or not r.erro:
        return False
    return any(k in r.erro for k in ("inconclusivo", "não existe", "não convergiu"))


def _conferir(formula, certo, recusa_permitida):
    r = _uma(formula)
    if certo == NAO_EXISTE:
        assert r.valor is None, (formula, r.valor, r.erro)
        if recusa_permitida:
            assert _recusa_explicita(r), (formula, r.erro)
        else:
            assert r.erro and "não existe" in r.erro, (formula, r.erro)
        return
    if r.erro is None:
        assert _igual(r.valor, certo), (formula, r.valor, "esperado", certo)
        return
    assert recusa_permitida, (formula, r.erro, "esperado", certo)
    assert _recusa_explicita(r), (formula, r.valor, r.erro)


# ---------- E01 · quadrado.mcl ----------
# Fonte: d/dx (c + a·x + b·x²) = a + 2·b·x, que vale a em x = 0 para quaisquer c e b (regra da soma e da potência).
# A coluna "recusa" diz se o auditor aceita inconclusivo no lugar do número (r2, r6 e r7).

@pytest.mark.parametrize("regiao, formula, certo, recusa", [
    ("r0", "derivada(10^50+x;x;0) =", "1", False),
    ("r1", "derivada(10^30*x^2+x;x;0) =", "1", False),
    pytest.param("r2", "derivada(10^50+x+10^30*x^2;x;0) =", "1", True),
    ("r3", "derivada(10^30*x^2;x;0) =", "0", False),
    ("r4", "derivada(1+10^(-50)*x;x;0)*10^50 =", "1", False),
    ("r5", "derivada(10^(-50)*x+x^2;x;0)*10^50 =", "1", False),
    pytest.param("r6", "derivada(1+10^(-50)*x+x^2;x;0)*10^50 =", "1", True),
    pytest.param("r7", "derivada(1+10^(-50)*x+x^2;x;0) =", "1e-50", True),
    ("r8", "derivada(1+10^(-50)*x+10^(-50)*x^2;x;0)*10^50 =", "1", False),
])
def test_e01_quadrado(regiao, formula, certo, recusa):
    _conferir(formula, certo, recusa)


@pytest.mark.parametrize("formula, certo", [
    pytest.param("derivada(10^50+x-10^30*x^2;x;0) =", "1"),
    ("derivada(10^40+x+10^20*x^2;x;0) =", "1"),
    ("derivada(10^50+2*x+10^30*x^2;x;0) =", "2"),
    ("derivada(x-10^30*x^2;x;0) =", "1"),
    pytest.param("derivada(1+10^(-50)*x-x^2;x;0) =", "1e-50"),
])
def test_e01_variar_coeficientes_e_sinal(formula, certo):
    """Pedido do auditor: coeficientes independentes, sem a constante e com o sinal do termo de grau dois trocado."""
    _conferir(formula, certo, True)


# ---------- E02 · bicos.mcl ----------
# Fonte: a·x + |x| tem inclinações a − 1 à esquerda e a + 1 à direita em 0 (distância 2 para todo a), e o termo
# b·x² tem derivada zero em 0; somar uma constante não muda nada. Logo a derivada não existe em r0 a r6, r8 e r9.

@pytest.mark.parametrize("regiao, formula, certo, recusa", [
    ("r0", "derivada(abs(x);x;0) =", NAO_EXISTE, False),
    ("r1", "derivada(x+abs(x);x;0) =", NAO_EXISTE, False),
    ("r2", "derivada(x+abs(x)+10^18*x^2;x;0) =", NAO_EXISTE, False),
    pytest.param("r3", "derivada(x+abs(x)+10^25*x^2;x;0) =", NAO_EXISTE, True),
    ("r4", "derivada(10^50*x+abs(x);x;0) =", NAO_EXISTE, False),
    ("r5", "derivada(10^64*x+abs(x);x;0) =", NAO_EXISTE, False),
    pytest.param("r6", "derivada(10^65*x+abs(x);x;0) =", NAO_EXISTE, True),
    ("r7", "derivada(10^65*x;x;0) =", "1e65", False),
    pytest.param("r8", "derivada(10^80+abs(x);x;0) =", NAO_EXISTE, True),
    ("r9", "derivada(10^80+x+abs(x);x;0) =", NAO_EXISTE, False),
    ("r10", "derivada(10^25*x^2+x;x;0) =", "1", False),
    ("r11", "derivada(10^25*x^2;x;0) =", "0", False),
])
def test_e02_bicos(regiao, formula, certo, recusa):
    _conferir(formula, certo, recusa)


@pytest.mark.parametrize("formula", [
    pytest.param("derivada(-10^65*x+abs(x);x;0) ="),
    "derivada(x-abs(x)+10^25*x^2;x;0) =",
    pytest.param("derivada(x+abs(x)+10^30*x^2;x;0) ="),
    pytest.param("derivada(10^80+abs(x-1);x;1) ="),
    pytest.param("derivada(-10^80+abs(x);x;0) ="),
])
def test_e02_bico_nunca_vira_numero(formula):
    """Mesmo bico com o sinal trocado, outro ponto e outra constante: nenhum número."""
    _conferir(formula, NAO_EXISTE, True)


# ---------- quina lisa num ponto que não é exato em binário ----------
# Fonte: |x − a|^p com p > 1 tem derivada p·sign(x − a)·|x − a|^(p−1), que vai a 0 dos dois lados em x = a; somar
# x soma 1. Já |x − a| tem inclinações −1 e +1 em a: não existe. O ponto 1/3 (ou −1/7) não cabe num número binário,
# e a conta perto dele não pode tomar o ponto arredondado pelo ponto pedido. "Não existe" falso é erro.

@pytest.mark.parametrize("formula, certo", [
    pytest.param("derivada(abs(x-1/3)^(3/2);x;1/3) =", "0"),
    pytest.param("derivada(x+abs(x-1/3)^(3/2);x;1/3) =", "1"),
    pytest.param("derivada(abs(x+1/7)^(5/2);x;-1/7) =", "0"),
    pytest.param("derivada(abs(x-1/3);x;1/3) =", NAO_EXISTE),
    ("derivada(abs(x-1/2)^(3/2);x;1/2) =", "0"),
])
def test_quina_lisa_em_ponto_que_nao_e_binario(formula, certo):
    _conferir(formula, certo, False)


@pytest.mark.parametrize("corpo, ponto, certo", [
    ("10^80+se(x>0;x;x)", "0", "1"),
    ("10^80+se(x>0;x;-x)", "0", NAO_EXISTE),
    ("10^80+se(x>1/3;x;2*x-1/3)", "1/3", NAO_EXISTE),
    ("10^80+se(x>0;1;0)", "0", NAO_EXISTE),
    ("10^80+se(x<5;x;0)", "0", "1"),
    ("10^(-500)*x+x^3", "0", "1e-500"),
    ("abs(x)+10^250*x^2", "0", NAO_EXISTE),
    ("10^250*x^2+max(x;0)", "0", NAO_EXISTE),
])
def test_e02_inclinacoes_encobertas(corpo, ponto, certo):
    """Em x0 ± h, o termo linear de cada polinômio determina a derivada lateral, seja qual for a
    escala do termo constante, quadrático ou cúbico. Um salto ou dois coeficientes diferentes impedem derivar."""
    _conferir(f"derivada({corpo};x;{ponto}) =", certo, False)


@pytest.mark.parametrize("corpo, certo", [
    ("abs(x-10^(-300))", "-1"),
    ("x+abs(x+10^(-200))", "2"),
    ("sign(x-10^(-300))", "0"),
    ("1/(1+10^80*x)", "-1e80"),
    ("abs(x)+10^200*sin(x)^2", NAO_EXISTE),
])
def test_e02_escala_menor_que_o_passo(corpo, certo):
    """Na origem, antes do bico o módulo tem inclinação −1 e depois +1, sign é constante fora
    do salto, (1+kx)⁻¹ tem derivada −k e o termo em sen² tem derivada nula pela regra da cadeia."""
    _conferir(f"derivada({corpo};x;0) =", certo, False)


def test_e02_potencia_quase_linear_nao_prova_bico():
    # Para p > 1, |h|^(p-1) converge a zero mesmo quando a diferença para 1 é menor que a precisão.
    r = _uma("derivada(abs(x)^(1+1/10^35);x;0) =")
    assert r.valor is None and "inconclusivo" in (r.erro or ""), r


# ---------- E03 · origem.mcl ----------
# Fonte: com u = x − c, a integral de u² de −1 a 1 é 2/3 e a do pico 10^4·exp(−(10^4·(u − 1/3))²) é √π com caudas
# abaixo dos algarismos exibidos; total 2/3 + √π = 2,439120518 para todo c. Inverter os limites troca o sinal.
# Em r6 e r7, o corte em u = 1/3 divide a gaussiana ao meio. As áreas valem 28/81 + √π/2 e 26/81 + √π/2.
# Os dois valores antigos do verificador reproduzem o arredondamento antecipado de c+1/3 para c+0,3333740234375.

@pytest.mark.parametrize("regiao, formula, certo", [
    ("r0", "integral(x^2+10^4*exp(-(10^4*(x-1/3))^2);x;-1;1) =", "2.439120518"),
    ("r1", "integral((x-10^11)^2+10^4*exp(-(10^4*(x-10^11-1/3))^2);x;10^11-1;10^11+1) =", "2.439120518"),
    ("r2", "integral((x-10^12)^2+10^4*exp(-(10^4*(x-10^12-1/3))^2);x;10^12-1;10^12+1) =",
     "2.439120518"),
    ("r3", "integral((x-10^12)^2+10^4*exp(-(10^4*(x-10^12-1/3))^2);x;10^12+1;10^12-1) =",
     "-2.439120518"),
    ("r4", "integral((x-10^12)^2;x;10^12-1;10^12+1) =", "0.6666666667"),
    ("r5", "integral(10^4*exp(-(10^4*(x-10^12-1/3))^2);x;10^12-1;10^12+1) =", "1.772453851"),
    ("r6", "integral((x-10^12)^2+10^4*exp(-(10^4*(x-10^12-1/3))^2);x;10^12-1;10^12+1/3) =",
     "1.231905937798437"),
    ("r7", "integral((x-10^12)^2+10^4*exp(-(10^4*(x-10^12-1/3))^2);x;10^12+1/3;10^12+1) =",
     "1.207214579773746"),
])
def test_e03_origem(regiao, formula, certo):
    _conferir(formula, certo, False)


@pytest.mark.parametrize("formula", [
    "integral((x+10^12)^2+10^4*exp(-(10^4*(x+10^12-1/3))^2);x;-10^12-1;-10^12+1) =",
    "integral((x-10^13)^2+10^4*exp(-(10^4*(x-10^13-1/3))^2);x;10^13-1;10^13+1) =",
])
def test_e03_outras_origens(formula):
    """Pedido do auditor: c = −10^12, e mais uma translação."""
    _conferir(formula, "2.439120518", True)


# ---------- E04 · retangulos.mcl ----------
# Fonte: a função vale 1 em (10, 11) ou em (99, 101) e zero fora; a área é a largura (1 ou 2) em qualquer
# intervalo que contenha o trecho, finito ou infinito, e independe de como as condições se escrevem.

@pytest.mark.parametrize("regiao, formula, certo", [
    ("r0", "integral(se(x>10;se(x<11;1;0);0);x;0;20) =", "1"),
    ("r1", "integral(se(x>10;se(x<11;1;0);0);x;0;∞) =", "1"),
    ("r2", "integral(se(x>10;se(x<11;1;0);0);x;10;11) =", "1"),
    ("r3", "integral(se(x>10;se(x<11;1;0);0);x;-∞;∞) =", "1"),
    ("r4", "integral(se(abs(x-10.5)<0.5;1;0);x;0;∞) =", "1"),
    ("r5", "integral(se(x<101;se(x>99;1;0);0);x;0;200) =", "2"),
    ("r6", "integral(se(x<101;se(x>99;1;0);0);x;0;∞) =", "2"),
    ("r7", "integral(se(x<101;se(x>99;1;0);0);x;-∞;∞) =", "2"),
    ("r8", "integral(se(abs(x-100)<1;1;0);x;-∞;∞) =", "2"),
    ("r9", "integral(se(x<101;se(x>99;1;0);0);x;99;101) =", "2"),
])
def test_e04_retangulos(regiao, formula, certo):
    _conferir(formula, certo, False)


@pytest.mark.parametrize("formula, certo", [
    ("integral(se(x<-10;se(x>-11;1;0);0);x;-∞;0) =", "1"),
    ("integral(se(x<-10;se(x>-11;1;0);0);x;-∞;∞) =", "1"),
    ("integral(se(x<=10;0;se(x>=11;0;1));x;0;∞) =", "1"),
    ("integral(se(x>10;se(x<11;1;0);0);x;5;∞) =", "1"),
    ("integral(se(x>10;se(x<11;1;0);0);x;0;100) =", "1"),
    ("integral(se(x>10;0;0);x;0;∞) =", "0"),
])
def test_e04_espelho_ramos_invertidos_e_funcao_nula(formula, certo):
    """Pedido do auditor: o caso espelhado no semieixo negativo, os ramos em outra ordem e a função sempre nula."""
    _conferir(formula, certo, True)


# ---------- o número não pode depender da precisão global do mpmath ----------
# A conversão dos limites só pode ocorrer dentro da precisão de trabalho, inclusive com a global em 15.
@pytest.mark.parametrize("formula, certo", [
    ("integral((x-10^12)^2+10^4*exp(-(10^4*(x-10^12-1/3))^2);x;10^12-1;10^12+1/3) =", "1.231905937798437"),
    ("integral((x-10^12)^2+10^4*exp(-(10^4*(x-10^12-1/3))^2);x;10^12+1/3;10^12+1) =", "1.207214579773746"),
    ("integral(x^2+10^4*exp(-(10^4*(x-1/3))^2);x;-1;1) =", "2.439120518"),
])
@pytest.mark.parametrize("dps", [15, 30, 50])
def test_e03_numero_nao_depende_da_precisao_global(dps, formula, certo):
    with mpmath.workdps(dps):
        _conferir(formula, certo, False)


# ---------- a conta termina dentro do orçamento ----------
# Partir r5 de origem.mcl num ponto qualquer leva a uma cauda de 9,8·10^-14081399; a formatação dela (nsimplify)
# não olha o relógio e a conta passa de minutos. O mesmo com uma gaussiana estreita longe do centro. Resposta
# aceita: o número (o certo aparece como 0) ou a recusa, em menos de 30 s (orçamento de 10 s mais a partida).

@pytest.mark.parametrize("formula", [
    "integral(exp(-(10^4*x)^2);x;1;2) =",
    "integral(10^4*exp(-(10^4*(x-10^12-1/3))^2);x;10^12-1;(10^12-1)+0.381966*2) =",
])
def test_e03_cauda_minuscula_termina_no_orcamento(formula):
    import subprocess
    import sys
    from pathlib import Path
    codigo = ("import sys\nfrom mc_motor.calculo import calcular_formulas\n"
              "r = calcular_formulas([('a', sys.argv[1])])[0]\nprint(repr(r.valor), repr(r.erro))\n")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        p = subprocess.run([sys.executable, "-X", "utf8", "-c", codigo, formula], capture_output=True, text=True,
                           encoding="utf-8", timeout=30, cwd=Path(__file__).resolve().parents[1],
                           creationflags=flags)
    except subprocess.TimeoutExpired:
        pytest.fail(f"passou de 30 s: {formula}")
    assert p.returncode == 0, p.stderr[-500:]
    assert "0" in p.stdout.split()[0] or "inconclusivo" in p.stdout, p.stdout


@pytest.mark.parametrize("formula, certo", [
    ("integral(1;x;10^18;10^18+1) =", "1"),
    ("integral(1;x;-10^18;-10^18-1) =", "-1"),
    ("integral(floor(x);x;0;1) =", "0"),
    ("integral(ceil(x);x;-1;0) =", "0"),
    ("integral(se(x>10^5;se(x<10^5+1/100;-2;0);0);x;-∞;∞) =", "-0.02"),
    ("integral(se(3*x>300000;se(3*x<300003;2;0);0);x;0;∞) =", "2"),
    ("integral(se(x^2>100;se(x^2<121;1;0);0);x;-∞;∞) =", "2"),
])
def test_integral_largura_e_valor_no_interior(formula, certo):
    """Área de retângulo = altura vezes largura orientada. Alterar só a extremidade não muda a área."""
    _conferir(formula, certo, False)


@pytest.mark.parametrize("inicio, area", [("0", "0.353553346399111"), ("-∞", "0.707106692798222")])
def test_e04_divisas_quadraticas_longe_da_origem(inicio, area):
    # No semieixo positivo, 10^6 vezes a diferença entre √2,000001 e √2. Na reta, o dobro.
    ramos = "se((0.000001*x)^2>2;se((0.000001*x)^2<2.000001;1;0);0)"
    _conferir(f"integral({ramos};x;{inicio};∞) =", area, False)


def test_e03_raiz_dupla_e_vertice_sao_um_centro():
    """O quadrado de x−c tem uma única raiz distinta, qualquer que seja c.
    O arredondamento dos coeficientes de x²−2cx+c² não deve inventar outras raízes."""
    from mc_motor import calculo as C

    corpo = C.L.ler_expressao("(x+10^12)^2+10^6*exp(-(10^6*(x+10^12-1/3))^2)")
    with mpmath.workdps(C.DPS_NUMERICO):
        c = mpmath.mpf(-10**12)
        pontos = C._centros_de_picos(corpo, "x", C.U.SEM, C.Ambiente(), {}, c - 1, c + 1)
        esperados = [c, c + mpmath.mpf(1) / 3]
        esperados.extend(esperados[1] + s * mpmath.mpf(10) ** k for k in range(-6, -2) for s in (-1, 1))
        assert len(pontos) == len(esperados)
        assert all(abs(p - q) < mpmath.mpf("1e-25") for p, q in zip(pontos, sorted(esperados)))


@pytest.mark.parametrize("centro", ["0", "7", "10^12"])
def test_conferencia_rele_os_centros_depois_de_deslocar(monkeypatch, centro):
    """Simula a perda de um pico na primeira leitura. Nunca pode sair 2/3: com x perto de 1, a conferência recusa; longe disso, a conta passa pela escala de x, que
    acha o pico por outro caminho, e o valor sai certo, com o aviso."""
    from mc_motor import calculo as C

    original = C._centros_de_picos
    chamadas = []

    def ler(*args, **kwargs):
        chamadas.append(True)
        return [] if len(chamadas) == 1 else original(*args, **kwargs)

    monkeypatch.setattr(C, "_centros_de_picos", ler)
    r = _uma(f"integral((x-{centro})^2+10^4*exp(-(10^4*(x-{centro}-1/3))^2);x;{centro}-1;{centro}+1) =")
    assert len(chamadas) >= 2
    if centro == "10^12":
        assert r.valor == "2,439120518" and "não conferido" in r.selo, r
    else:
        assert r.valor is None and "inconclusivo" in (r.erro or ""), r


def test_conferencia_da_reta_inclui_janelas_e_as_caudas(monkeypatch):
    """Sem os cortes da primeira leitura, a conferência deve redescobrir o intervalo (10,11)."""
    from mc_motor import calculo as C

    monkeypatch.setattr(C, "_pontos_na_reta", lambda *a, **kw: [])
    r = _uma("integral(se(x>10;se(x<11;1;0);0);x;0;∞) =")
    assert r.valor is None and "inconclusivo" in (r.erro or ""), r
