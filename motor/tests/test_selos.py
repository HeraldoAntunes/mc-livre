# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""O classificador pode recusar uma conferência. Nunca pode mudar a conta."""
import pytest

from mc_motor import calculo as C, linear as L


ALERTA = "⚠ não conferido: divida o intervalo ou confira à mão"


def calcular(*formulas):
    return C.calcular_formulas([(str(i), f) for i, f in enumerate(formulas)])


@pytest.mark.parametrize(("formula", "esperado"), [
    ("derivada(x^2;x;3) =", 6),
    ("derivada(x^2;x;0) =", 0),
    ("derivada((2*x-1)^4/2;x;2) =", 108),
    ("integral(x^2;x;0;3) =", 9),
    # Cancelamentos exatos em todo o contrato, inclusive C23 do oráculo externo.
    ("integral((1-2*x)^3;x;0;1) =", 0),
    ("integral(1-2*x;x;0;1) =", 0),
    ("integral((1-2*x)^3;x;1;0) =", 0),
    ("derivada(5*x^2-2*x;x;1/5) =", 0),
    ("integral(x;x;1;0) =", -0.5),
    ("a := integral(x;x;0;1)", 0.5),
    ("derivada(sen(x);x;0) =", 1),
    ("derivada(cos(x);x;0) =", 0),
    ("derivada(ln(x);x;1/10) =", 10),
    ("derivada(exp(x);x;0) =", 1),
    ("integral(sen(x)+3*cos(x);x;1;2) =", 1.1599284679),
    ("integral(ln(x);x;1;2) =", 0.38629436111989),
])
def test_conferido_so_no_contrato(formula, esperado):
    r, = calcular(formula)
    assert float(r.preciso) == pytest.approx(esperado)
    assert r.como_dict()["selo"] == "conferido"


@pytest.mark.parametrize("formula", [
    "integral(se(sin(x)<0;1;2);x;0;1) =",
    "derivada(se(sin(x)>0;x;2*x);x;1) =",
    "derivada(10000000000*x;x;2) =",
    "derivada(x/10000000000;x;3) =",
    "derivada(1/100000*x+100000;x;2) =",
    "integral(abs(sin(t/(1 [s])));t;0 [s];2 [s]) =",
    "integral(x;x;0;1) + sin(1) =",
])
def test_fora_do_contrato_mantem_numero_ou_expressao_e_avisa(formula):
    r, = calcular(formula)
    assert r.valor is not None and not r.erro
    assert r.selo == ALERTA


def test_soma_com_constante_racional():
    # A área 1/2 e o inteiro 2 têm cercos exatos. A vizinha com seno acima não tem essa prova.
    r, = calcular("integral(x;x;0;1) + 2 =")
    assert r.valor == "2,5" and r.selo == "conferido"


# Dezesseis contas que saíam certas e com aviso, e passaram a conferidas. O valor esperado é o de antes; só o estado mudou. O aviso não dizia que
# o número estava errado: a conta era só de um tipo que o contrato antigo não sabia garantir. O motivo da mudança é um só, em todas: a conta por
# intervalos (intervalos.py) contém o valor verdadeiro, e as duas pontas dela, escritas com as casas da tela, dão o número mostrado.
AGORA_CONFERIDAS = [
    # G05, 9ª rodada: função ou expoente fora das classes simples
    ("derivada(sen(200*x);x;0) =", 200), ("derivada(x^5;x;2) =", 80), ("derivada(exp(x);x;7) =", 1096.6331584284585),
    ("derivada(ln(x);x;1/100) =", 100), ("integral(1/(1+x);x;0;1) =", 0.6931471805599453),
    # G05: resposta em letras. A igualdade é provada por álgebra e conferida por intervalos em pontos
    ("derivada(3*x;x) ->", "3"),
    # G01, 9ª rodada: termos altos que se cancelam. O intervalo é calculado sobre a expressão escrita, com os termos extremos dentro
    ("derivada((x^2-x^2)*x^2+x;x;178) =", 1),
    # H01, 10ª rodada: potência com expoente fora de 1 a 4 no corpo. O intervalo multiplica a base, sem depender do expoente
    ("derivada(2^0*x;x;1) =", 1), ("derivada(2^5*x;x;1) =", 32), ("derivada(2^12*x;x;1) =", 4096), ("derivada(2^13*x;x;1) =", 8192),
    ("integral(2^5*x;x;0;1) =", 16), ("derivada(2^5*x-32*x+x;x;1) =", 1), ("derivada(x^5-x^5+x;x;1) =", 1), ("derivada(x/(2^5);x;1) =", 1/32),
    ("derivada(2^5*sen(x);x;0) =", 32),
]


@pytest.mark.parametrize(("formula", "valor"), AGORA_CONFERIDAS)
def test_conta_certa_que_tinha_aviso_passa_a_conferida(formula, valor, monkeypatch):
    r, = calcular(formula)
    assert not r.erro and r.selo == "conferido"
    assert r.valor == valor if isinstance(valor, str) else float(r.preciso) == pytest.approx(valor, rel=1e-14)
    # sem os intervalos, o contrato antigo continua valendo e o aviso volta
    from mc_motor import intervalos

    def fora(*_a, **_k):
        raise intervalos.Fora
    monkeypatch.setattr(intervalos, "envolver", fora)
    monkeypatch.setattr(intervalos, "mesma_formula", fora)
    assert calcular(formula)[0].selo == ALERTA


@pytest.mark.parametrize(("formula", "valor", "selo"), [
    # G01, a garantia vale para os termos que estavam escritos antes do cancelamento.
    ("derivada(x^4-x^4+x;x;177)", 1, "conferido"),
    ("derivada(x^4-x^4+x;x;178)", 1, ALERTA),
    ("integral(x^4-x^4+1;x;0;200)", 200, ALERTA),
    ("derivada(1000000000*x-1000000000*x+x;x;5)", 1, ALERTA),
    ("derivada(1000000*x^4-1000000*x^4+x;x;10)", 1, ALERTA),
    ("derivada(x-x^4+x^4;x;-178)", 1, ALERTA),
    ("integral(1-x^4+x^4;x;200;0)", -200, ALERTA),
    ("derivada((2*x)^4-(2*x)^4+x;x;89)", 1, ALERTA),
    ("derivada(500000000/3*x-500000000/3*x+x;x;7)", 1, ALERTA),
    ("derivada(200000000*x-200000000*x+x;x;5)", 1, "conferido"),
    ("derivada(x^4/2-x^4/2+x;x;200)", 1, "conferido"),
])
def test_escala_antes_de_reunir_termos(formula, valor, selo):
    r, = calcular(formula + " =")
    assert float(r.preciso) == valor and not r.erro
    assert r.selo == selo


@pytest.mark.parametrize(("pedido", "valor", "selo"), [
    ("derivada(2^1*x;x;1)", 2, "conferido"),
    ("derivada(2^4*x;x;1)", 16, "conferido"),
    ("derivada(32*x;x;1)", 32, "conferido"),
    ("derivada(x^(2^0);x;1)", 1, ALERTA),
    ("derivada(3*x;x;2^5)", 3, "conferido"),
    ("integral(x;x;2^0;2^5)", 511.5, "conferido"),
])
def test_h01_potencias_no_corpo_e_nos_limites(pedido, valor, selo):
    r, = calcular(pedido + " =")
    assert not r.erro and float(r.preciso) == valor
    assert r.selo == selo


@pytest.mark.parametrize("formula,alvo", [
    # Antes ALERTA. Um corte racional e duas áreas exatas.
    ("integral(se(x < 1; 2; 0); x; 0; 2) =", 2),
    # Antes ALERTA. Derivada local em um trecho provado.
    ("derivada(se(x<0;x;x);x;1) =", 1),
    # Antes ALERTA. Duas áreas triangulares depois da conversão dimensional.
    ("integral(abs(t-1 [s]);t;0 [s]; 2 [s]) =", 1),
])
def test_fronteira_racional_provada(formula, alvo):
    r, = calcular(formula)
    assert r.selo == "conferido" and r.numero == alvo


def test_dependencia_funcao_redefinicao_e_regiao_desligada():
    rs = calcular("a := integral(se(x<1;2;0);x;0;2)", "a =", "b := a + 1", "f(t) := b*t",
                  "a := 7", "a =", "f(3) =", "f(t) := t", "f(3) =", "2+2 =")
    assert [r.valor for r in rs] == ["2", "2", "3", None, "7", "7", "9", None, "3", "4"]
    assert [r.selo for r in rs] == ["conferido"] + [None]*9
    vizinhas = calcular("a := integral(se(sin(x)<0;1;2);x;0;1)", "a =", "b := a+1", "f(t) := b*t", "f(3) =")
    assert [r.selo for r in vizinhas] == [ALERTA, ALERTA, ALERTA, None, ALERTA]
    r, = C.calcular_formulas([("a", "derivada(x;x;0) =", "formula", {"desligada": True})])
    assert r.selo is None
    assert "selo" not in r.como_dict()


def test_funcao_da_folha_com_fronteira_provada():
    r = calcular("g(t) := se(t<0;0;t)", "derivada(g(x);x;1) =")[-1]
    assert r.valor == "1" and r.selo == "conferido"
    vizinha = calcular("g(t) := se(sin(t)<0;0;t)", "derivada(g(x);x;1) =")[-1]
    assert vizinha.valor == "1" and vizinha.selo == ALERTA


def test_nao_confunde_inexistencia_com_tempo_esgotado():
    r, = calcular("derivada(abs(x);x;0) =")
    assert "não existe" in r.erro and r.selo is None and r.valor is None
    r, = C.calcular_regioes([("a", "integral(x;x;0;1) =")], frozenset({"a"}))
    assert r.valor is None and r.erro == C.DEMOROU and r.selo == "inconclusivo"


def test_grafico_dependente_traz_aviso():
    r = C.calcular_formulas([("a", "a := integral(abs(x);x;0;1)"),
                             ("g", "variavel: t\nde: 0\nate: 1\npontos: 10\ncurva: a*t", "grafico")])[-1]
    assert r.grafico and r.selo is None  # o módulo afim tem área exata 1/2
    r = C.calcular_formulas([("a", "a := integral(abs(sin(x));x;0;1)"),
                             ("g", "variavel: t\nde: 0\nate: 1\npontos: 10\ncurva: a*t", "grafico")])[-1]
    assert r.grafico and r.selo == ALERTA


def test_resultado_divergente_ou_falha_na_segunda_via_nao_altera_o_valor(monkeypatch):
    from mc_motor import selos
    r, = calcular("derivada(x^2;x;3) =")
    r.preciso = "6.00000000007"
    assert not selos.conferir(L.ler_formula(r.formula), r, {})
    r.preciso = "6.0000000000007"
    assert selos.conferir(L.ler_formula(r.formula), r, {})
    monkeypatch.setattr(selos, "_numerico", lambda *args: 4)
    r, = calcular(r.formula)
    assert r.selo == ALERTA and r.valor == "6"
    def falhar(*args):
        raise ArithmeticError
    monkeypatch.setattr(selos, "_numerico", falhar)
    r, = calcular(r.formula)
    assert r.selo == ALERTA and r.valor == "6" and not r.erro


def test_selo_independe_da_formatacao():
    rs = C.calcular_formulas([(str(i), "integral(x^2;x;0;1) =", "formula", {"casas": i, "notacao": "fixa"})
                             for i in (0, 3, 15)])
    assert [r.valor for r in rs] == ["0", "0,333", "0,333333333333333"]
    assert [r.selo for r in rs] == ["conferido"] * 3


def test_zero_exige_igualdade_mesmo_com_residuo_minimo(monkeypatch):
    from fractions import Fraction
    from mc_motor import selos
    monkeypatch.setattr(selos, "_numerico", lambda *args: Fraction(1, 10**80))
    r, = calcular("integral((1-2*x)^3;x;0;1) =")
    assert r.valor == "0"
    assert r.selo == ALERTA


def test_polinomio_de_grau_quatro_com_residuo_do_motor_continua_com_aviso(monkeypatch):
    from decimal import Decimal
    from mc_motor import selos
    formula = "integral(x^4-1/5;x;1;0) ="
    op = L.ler_formula(formula).expr
    termos, a, b, _ = selos._classe(op, set())
    assert selos._exato(termos, a, b, False) == 0
    assert selos._numerico(op.args[0], a, b, False, True) == 0
    r, = calcular(formula)
    # O motor mostra o zero exato, e as três referências concordam.
    assert r.valor == "0" and Decimal(r.preciso) == 0 and r.selo == "conferido"
    # Se ele voltar a devolver o resíduo da quadratura, a conferência da região não deixa o número sair.
    monkeypatch.setattr(C, "_distinguir_de_zero", lambda no, f, pontos, valor, limites: valor)
    r, = calcular(formula)
    assert r.preciso is None and "confirmar" in r.erro
    # E, se a conferência também faltasse, o selo não o autorizaria.
    monkeypatch.setattr(C.confirmar, "regiao", lambda no, amb, q, avaliar: q)
    r, = calcular(formula)
    assert 0 < abs(Decimal(r.preciso)) < Decimal("1e-40")
    assert r.selo == ALERTA
