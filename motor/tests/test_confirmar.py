# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A conferência do valor (mc_motor/confirmar.py).

As listas de funções saem do próprio motor. Função nova entra sozinha nos testes, pelo número de argumentos dela; se nenhuma
chamada de exemplo servir, o teste reprova até ela ganhar uma em CHAMADAS. O que cada função tem de garantir:

- calcular com a precisão pedida: uma mudança de 10^-80 no argumento aparece no resultado de uma conta de 240 algarismos;
- no meio de uma cadeia que perde algarismos aos poucos, dar os 10 algarismos certos ou recusar;
- com um argumento que só se afasta do certo por ruído de arredondamento, dar o certo ou recusar.

A referência das cadeias é a mesma conta com 400 algarismos, sem ruído. O valor de cada função tem conferência própria, com
fonte independente, nos outros testes."""
from decimal import Decimal, localcontext
from functools import lru_cache

import pytest
import sympy as sp

from mc_motor import calculo as C
from mc_motor import confirmar as K
from mc_motor import dominio as D
from mc_motor import estatistica as E
from mc_motor import matrizes as M
from mc_motor.catalogo import FUNCOES as CATALOGO
from mc_motor.textos import FUNCOES as TEXTO

QUASE = "(ln(root(sqrt(5)+2;3)-root(sqrt(5)-2;3)+7)/ln(2))"  # vale 3, mas nenhuma regra do motor prova isso
RUIDOS = (QUASE + "-3", "ln(8)/ln(2)-3", "sqrt(5+2*sqrt(6))-sqrt(2)-sqrt(3)", "4*atan(1/2)+4*atan(1/3)-π")

# (chamada, ponto). {} é o argumento. Só o que o número de argumentos não resolve.
CHAMADAS = {
    "sum": ("sum(k;1;5;1/(k+{}))", "1/2"), "prod": ("prod(k;1;5;k+{})", "1/2"),
    "se": ("se({0}>1/10;{0}^2;7)", "1/2"), "derivada": ("derivada(sin(t*{});t;2)", "1/2"),
    "integral": ("integral(exp(-t*{});t;0;1)", "1/2"), "resolver": ("resolver(t^3=2+{};t;1)", "1/2"), "isolar": ("isolar(t^3=2+{};t)", "1/2"),
    "raizes": ("max(raizes(t^2-5*t+{};t))", "2"), "matriz": ("soma(matriz(2;2;f)*{})", "1/2"),
    "lim": ("lim(sin(t*{})/t;t;0)", "1/2"), "polar": ("Im(polar(2;{}))", "1/2"),
    "arg": ("arg({}+2*i)", "1/2"), "Im": ("Im(({}+2*i)^2)", "1/2"), "conj": ("Im(conj(({}+2*i)^2))", "1/2"),
    "Jn": ("Jn(2;{})", "1/2"), "Yn": ("Yn(2;{})", "1/2"), "quartil": ("quartil([{};2;5;9];1)", "1/2"),
    "percentil": ("percentil([{};2;5;9];1/5)", "1/2"), "correlacao": ("correlacao([{};2;5];[1;4;3])", "1/2"),
    "regressao": ("soma(regressao([{};2;5];[1;4;3]))", "1/2"), "media": ("media([{};2;5])", "1/2"),
    "ajusteparabola": ("soma(ajusteparabola([{};2;5;6];[1;4;3;2]))", "1/2"), "ajusteexp": ("soma(ajusteexp([{};2;5];[1;4;3]))", "1/2"),
    "mediana": ("mediana([{};2;5;-3])", "1/2"), "moda": ("moda([{0};{0};5])", "1/2"),
    "identidade": ("soma(identidade(2)*{})", "1/2"), "submatriz": ("soma(submatriz([{};2|3;4];1;1;1;2))", "1/2"),
    "aumentar": ("soma(aumentar([{};2];[3;4]))", "1/2"), "empilhar": ("soma(empilhar([{};2];[3;4]))", "1/2"),
    "autovalores": ("max(autovalores([{};2|2;4]))", "1/2"), "resolverlin": ("soma(resolverlin([{};2|3;4];[1|5]))", "1/2"),
    "transposta": ("soma(transposta([{};2|3;4]))", "1/2"), "inversa": ("soma(inversa([{};2|3;4]))", "1/2"),
    "fact": ("fact({})", "5"), "gcd": ("gcd({};12)", "8"), "lcm": ("lcm({};12)", "8"), "nCr": ("nCr({};2)", "5"),
    "nPr": ("nPr({};2)", "5"),
    "max": ("max({};1/10)", "1/2"), "min": ("min({};9)", "1/2"),
}
# O resultado não acompanha o argumento: contagens e degraus. Têm teste próprio.
# a derivada e a integral no nível partem do valor do motor: a referência delas é a forma fechada
FECHADAS = {"derivada": "x*cos(2*x)", "integral": "(1-exp(-x))/x"}
PARADAS = K.DEGRAUS | {"round", "linhas", "colunas", "posto", "identidade"}


def registro() -> list:
    """Todas as funções numéricas que o programa conhece, lidas das tabelas dele."""
    return sorted((set(CATALOGO) | set(C.FUNCOES_PRONTAS) | set(E.FUNCOES) | set(M.FUNCOES) | set(C.FUNCOES_ESPECIAIS)
                   | set(C.NUMERICAS)) - set(TEXTO) - {"if"})


FUNCOES = registro()
LISAS = [n for n in FUNCOES if n not in PARADAS]


def folha(*formulas):
    return C.calcular_formulas([(f"r{k}", f) for k, f in enumerate(formulas)])


PREPARO = ("f(i;j) := i+2*j",)


@lru_cache(maxsize=None)
def chamada(nome):
    """A chamada de exemplo e um ponto em que ela dá um número."""
    if nome in CHAMADAS:
        candidatas = [CHAMADAS[nome]]
    else:
        pontos = ("1/2", "2", "5")
        if nome in C.FUNCOES_PRONTAS:
            n = C.FUNCOES_PRONTAS[nome][0]
            formas = [f"{nome}({{}})", f"{nome}({{}};2)"] if n != 2 else [f"{nome}({{}};2)"]
        elif nome in E.FUNCOES:
            formas = [f"{nome}([{{}};2;5])"]
        elif nome in M.FUNCOES:
            formas = [f"{nome}([{{}};2|3;4])", f"soma({nome}([{{}};2|3;4]))"]
        else:
            formas = [f"{nome}({{}})"]
        candidatas = [(f, p) for f in formas for p in pontos]
    for forma, ponto in candidatas:
        pontos = (ponto,) if nome in PARADAS else (ponto, f"{ponto}+1/7")
        r = folha(*PREPARO, *(forma.format(f"({p})") + " =" for p in pontos))
        if all(q.preciso and not set(q.preciso) & set("i|\n") for q in r[1:]):  # um número real só
            return forma, ponto
    pytest.fail(f"{nome}: dê um exemplo dela em CHAMADAS")


def referencia(monkeypatch, formulas):
    """As fórmulas (nome, expressão) uma a uma com 400 algarismos, sem o motor de 30 e sem ruído."""
    amb = C.Ambiente()
    with monkeypatch.context() as m, D.durante(D.nivel, 400):
        m.setattr(K, "arredondar", lambda v: sp.N(v, 400))
        K.abrir()
        for nome, expr in formulas:
            q = C._num(C.avaliar_grandeza(C.L.ler_expressao(expr), amb))
            amb.nomes[nome] = nome, q
    return q.valor


def igual(r, certo) -> bool:
    if r.preciso is None:
        assert r.erro or r.aviso, r
        return False
    certo = sp.N(certo, 40)
    with localcontext() as c:
        c.prec = 50
        a, b = Decimal(r.preciso), Decimal(str(certo))
        assert abs(a - b) <= abs(b) * Decimal("1e-10"), (r.formula, r.preciso, str(certo))
    return True


@pytest.mark.parametrize("nome", FUNCOES)
def test_toda_funcao_tem_chamada(nome):
    assert chamada(nome)


@pytest.mark.parametrize("nome", LISAS)
def test_a_funcao_calcula_com_a_precisao_pedida(nome, monkeypatch):
    if nome in FECHADAS:
        pytest.skip("no nível, parte do valor do motor e do erro dele")
    forma, ponto = chamada(nome)
    monkeypatch.setattr(K, "arredondar", lambda v: sp.N(v, D.nivel.get()))
    amb = C.Ambiente()
    for texto in PREPARO:
        no = C.L.ler_formula(texto)
        amb.definir(no.nome, C._Funcao(no.params, no.expr, amb.copia()))
    v = []
    with D.durante(D.nivel, 240):
        for desvio in ("0", "10^(-80)"):
            no = C.L.ler_expressao(forma.format(f"({ponto}+sin(1)/9+{desvio})"))
            v.append(C._num(C.avaliar_grandeza(no, amb)).valor)
        mudou = abs(sp.N(v[1] - v[0], 30))
    assert sp.Float("1e-84") < mudou < sp.Float("1e-76"), f"{nome}: a precisão dela não acompanha calculo.precisao()"


@pytest.mark.parametrize("nome", LISAS)
def test_o_erro_da_funcao_encolhe_com_os_algarismos(nome, monkeypatch):
    """Com o dobro de algarismos, o erro cai junto. Quem trabalha com um número fixo deles erra igual em 60 e em 120."""
    if nome in FECHADAS:
        pytest.skip("no nível, parte do valor do motor e do erro dele")
    forma, ponto = chamada(nome)
    monkeypatch.setattr(K, "arredondar", lambda v: sp.N(v, D.nivel.get()))
    amb = C.Ambiente()
    for texto in PREPARO:
        no = C.L.ler_formula(texto)
        amb.definir(no.nome, C._Funcao(no.params, no.expr, amb.copia()))
    v = {}
    for p in (60, 120, 240):
        with D.durante(D.nivel, p):
            v[p] = C._num(C.avaliar_grandeza(C.L.ler_expressao(forma.format(f"({ponto}+sin(1)/9)")), amb)).valor
    for p in (60, 120):
        erro = abs(sp.N(v[p] - v[240], 30))
        # o argumento é irracional: um erro nulo quer dizer que a conta de 240 algarismos parou no mesmo lugar que a de 60
        assert 0 < erro < abs(sp.N(v[240], 30)) * sp.Float(10) ** (10 - p), f"{nome}: erro fixo em {p}"


# Por onde o valor chega à função. O nome x já perdeu 12 algarismos.
CANAIS = {
    "lista": (["w := [7;x;9]"], "w_[2]"), "matriz": (["m := [1;2|x;4]"], "m_[2;1]"),
    "elemento": (["w := [7;8;9]", "w_[2] := x"], "w_[2]"), "transposta": (["m := transposta([1;x|3;4])"], "m_[2;1]"),
    "unidade": (["u := x*3 [m]"], "(u/(3 [m]))"), "complexo": (["z := (x+2*i)*(1+i)"], "Re(z/(1+i))"),
    "função": (["g(t) := t+0"], "g(x)"), "soma": ([], "sum(q;1;2;x/2)"),
}


@pytest.mark.parametrize("canal", CANAIS)
@pytest.mark.parametrize("nome", LISAS)
def test_perda_que_chega_por_outro_caminho(nome, canal, monkeypatch):
    if nome == "matriz":
        pytest.skip("a mesma multiplicação da identidade")
    forma, ponto = chamada(nome)
    preparo, arg = CANAIS[canal]
    a, x = "sin(1)-0,84147098480", f"{ponto}+a*10^10"
    certo = [("a", a), ("x", x), ("y", FECHADAS.get(nome, forma.format("x")))]
    k = sp.Rational(str(sp.N(referencia(monkeypatch, certo), 13)))
    resto = referencia(monkeypatch, certo + [("b", f"y-({k})")])
    k2 = sp.Rational(str(sp.N(resto, 9)))
    fim = referencia(monkeypatch, certo + [("b", f"y-({k})"), ("c", f"b-({k2})")])
    r = folha(f"a := {a}", f"x := {x}", *preparo, f"b := {forma.format(arg)}-({k})", f"c := b-({k2})", "b =", "c =", "sign(c) =")
    igual(r[-3], resto)
    igual(r[-2], fim)
    igual(r[-1], sp.sign(fim))


@pytest.mark.parametrize("canal", ["nome", *CANAIS])
def test_decisao_depois_da_perda(canal, monkeypatch):
    """x perdeu 24 algarismos aos poucos. Dois limites, um pouco abaixo e um pouco acima do valor certo, separam as respostas."""
    cadeia = [("a", "sin(1)-0,84147098480"), ("b", "sqrt(a^2)-7,8965066525*10^(-12)")]
    certo = referencia(monkeypatch, cadeia)
    abaixo, acima = (sp.Rational(str(sp.N(certo * (1 + s * sp.Rational(1, 10 ** 9)), 20))) for s in (-1, 1))
    preparo, arg = CANAIS.get(canal, ([], "x"))
    e, j = f"({abaixo})", f"({acima})"
    casos = [(f"se({{}}>{e};1;0)", 1), (f"se({{}}>{j};1;0)", 0), (f"{{}}<={e}", 0), (f"{{}}<{j}", 1), (f"{{}}=={e}", 0),
             (f"sign({{}}-{e})", 1), (f"sign({{}}-{j})", -1), (f"floor({{}}/{e})", 1), (f"floor({{}}/{j})", 0),
             (f"ceil({{}}/{e})", 2), (f"ceil({{}}/{j})", 1), (f"trunc({{}}/{j})", 0), (f"round({{}}/{e}/2;0)", 1),
             (f"div({{}};{e})", 1), (f"mod({{}};{j})", certo), (f"mod({{}};{e})", certo - abaixo), (f"max({{}};{j})", acima),
             (f"min({{}};{j})", certo), (f"mediana([{{}};{e};{j}])", certo), (f"moda([{{}};{e};{e}])", abaixo),
             (f"quartil([{j};{{}};{e}];2)", certo), (f"abs({{}}-{j})", acima - certo)]
    r = folha(*[f"{n} := {x}" for n, x in cadeia], "x := b", *preparo, *[f.format(arg) + " =" for f, _v in casos])[-len(casos):]
    for q, (_f, v) in zip(r, casos):
        igual(q, v)


@pytest.mark.parametrize("nome", LISAS)
def test_perda_aos_poucos_pelo_meio_da_funcao(nome, monkeypatch):
    if nome == "matriz":
        pytest.skip("a mesma multiplicação da identidade")
    forma, ponto = chamada(nome)
    a, x = "sin(1)-0,84147098480", f"{ponto}+a*10^10"
    y = forma.format("x")
    inicio = [("a", a), ("x", x), ("y", FECHADAS.get(nome, y))]
    k = sp.N(referencia(monkeypatch, inicio), 60)
    # tira os 13 primeiros algarismos do resultado, e depois mais 9 do que sobrou
    corta = lambda v, n: sp.Rational(str(sp.N(v, n)))
    k1 = corta(k, 13)
    resto = referencia(monkeypatch, inicio + [("b", f"y-({k1})")])
    k2 = corta(resto, 9)
    fim = inicio + [("b", f"y-({k1})"), ("c", f"b-({k2})")]
    r = folha(f"a := {a}", f"x := {x}", f"y := {y}", *[f"{n} := {e}" for n, e in fim[3:]], "b =", "c =", "sign(c) =", "abs(c)*10^20 =", f"{y}-({k1}) =")
    c = referencia(monkeypatch, fim)
    igual(r[5], resto)
    igual(r[6], c)
    igual(r[7], sp.sign(c))
    igual(r[8], abs(c) * 10 ** 20)
    igual(r[9], resto)


@pytest.mark.parametrize("ruido", RUIDOS)
@pytest.mark.parametrize("nome", LISAS)
def test_ruido_pelo_meio_da_funcao(nome, ruido):
    forma, ponto = chamada(nome)
    com, sem = forma.format(f"({ponto}+n)"), forma.format(f"({ponto})")
    r = folha(*PREPARO, f"x := {ruido}+3", "n := x-3", f"d := {com}-{sem}", "d =", "d^2 =", "sign(d) =", "se(d>0;1;0) =",
              "1/d =", f"({forma.format(f'({ponto}+x-3)')}-{sem})^2 =", f"desvio([{com};{sem}]) =")
    for q in r[4:8] + r[9:]:
        igual(q, 0)
    assert r[8].preciso is None and (r[8].erro or r[8].aviso), r[8]


@pytest.mark.parametrize("ruido", RUIDOS)
@pytest.mark.parametrize("expr, certo", [
    ("floor(3+{})", 3), ("ceil(3+{})", 3), ("trunc(3+{})", 3), ("sign({})", 0), ("mod(3+{};3)", 0), ("div(3+{};3)", 1),
    ("round(5/2+{};0)", 3), ("mround(3+{};3)", 3), ("fact(3+{})", 6), ("nCr(5;3+{})", 10), ("nPr(5;3+{})", 60),
    ("gcd(12;3+{})", 3), ("lcm(4;3+{})", 12), ("posto([1;1|1;1+{}])", 1), ("ceil(({})^2)", 0),
    ("moda([1;1+{};2])", 1), ("se({};1;2)", 2), ("se({}==0;1;2)", 1), ("se({}<0;1;2)", 2), ("sqrt(({})^2)", 0),
    ("max({};0)", 0), ("({})*10^300", 0), ("({})^(1/2)", 0),
])
def test_degraus_e_decisoes_sobre_ruido(ruido, expr, certo):
    r = folha(f"n := {ruido}", expr.format("n") + " =", expr.format(f"({ruido})") + " =", f"y := {expr.format('n')}", "y+1 =")
    igual(r[1], certo)
    igual(r[2], certo)
    igual(r[4], certo + 1)


def test_paradas_sao_mesmo_degraus():
    for nome in PARADAS - {"round", "linhas", "colunas", "posto", "identidade"}:
        assert nome in C.FUNCOES_PRONTAS


# ---------- o que não pode ser recusado ----------

@pytest.mark.parametrize("p", [29, 40, 100, 200, 230, 300, 400])
def test_quase_zero_de_verdade(p):
    r = folha(f"x := {QUASE}+10^(-{p})", "(x-3) =", "(x-3)^2 =", "sign(x-3) =", "se(x>3;1;0) =", "x==3 =", "ceil(x) =",
              f"(1+10^(-{p})-1)^2 =", f"d := sin(1)+10^(-{p})-sin(1)", "sign(d) =", "sin(d) =")
    certos = (Decimal(f"1e-{p}"), Decimal(f"1e-{2 * p}"), 1, 1, 0, 4)
    lidos = [igual(q, sp.Rational(str(c))) for q, c in zip(r[1:7], certos)]
    if p <= 200:
        assert all(lidos), [q.erro for q in r[1:7]]
    for q, c in zip((r[7], r[9], r[10]), (Decimal(f"1e-{2 * p}"), 1, Decimal(f"1e-{p}"))):
        assert igual(q, sp.Rational(str(c))), q


@pytest.mark.parametrize("p", [40, 100, 200, 400])
@pytest.mark.parametrize("expr", ["sin(1)+{}-sin(1)", "soma([sin(1);{};-sin(1)])", "media([sin(1);3*{};-sin(1)])",
                                  "det([sin(1)+{};1|sin(1);1])", "[sin(1)+{};1]*[1|-sin(1)]", "sum(k;1;3;v_[k])",
                                  "max(sin(1)+{};0)-sin(1)", "se(1;sin(1)+{};0)-sin(1)", "g({})-g(0)"])
def test_parcela_pequena_nao_vira_zero(expr, p):
    h = f"10^(-{p})"
    r = folha(f"v := [sin(1);{h};-sin(1)]", "g(t) := sin(1)+t", f"d := {expr.format(h)}", "d =", "sign(d) =", "d*2 =")
    igual(r[3], sp.Rational(10) ** -p)
    igual(r[4], 1)
    igual(r[5], 2 * sp.Rational(10) ** -p)


@pytest.mark.parametrize("p", [40, 99, 142, 230])
def test_complexo_exato_no_meio_da_conta(p):
    r = folha("k := -11+14*i", "v := (sin(4)^2+cos(4)^2)*(-11+14*i)", f"d := v-k-7*i*10^(-{p})", "se(d==0;1/0;5) =", "Im(d) =")
    assert r[3].valor == "5" and igual(r[4], -7 * sp.Rational(10) ** -p)


def test_cadeia_comprida_que_se_cancela_no_fim():
    n = 200
    r = folha("x0 := sin(1)", *[f"x{k} := x{k - 1}+sqrt({k})" for k in range(1, n)], f"y := x{n - 1}-x{n - 2}-sqrt({n - 1})", "y =",
              f"(x{n - 1}-x{n - 2}-sqrt({n - 1})+10^(-40))*10^40 =")
    assert [q.valor for q in r[-2:]] == ["0", "1"]


def test_raizes_numericas_tem_todos_os_algarismos():
    # x^2 - 5x + c pela fórmula de Bhaskara
    r = folha("c := 2+sin(1)/9", "raizes(x^2-5*x+c;x) =")
    menor = Decimal(r[1].preciso.strip("[]").split("|")[0].strip())
    certo = sp.N((5 - sp.sqrt(25 - 4 * (2 + sp.sin(1) / 9))) / 2, 40)
    assert abs(menor - Decimal(str(certo))) < Decimal("1e-28")


@pytest.mark.parametrize("p", [0, 12, 39, 45, 100])
def test_integral_de_funcao_muito_pequena(p):
    # integral de v de 0 a 1 é v; de v·(1+t), 3v/2; de v·cos(t), v·sin(1)
    r = folha(f"v := sin(1)*10^(-{p})", "integral(v;t;0;1) =", "integral(v*(1+t);t;0;1) =", "integral(v*cos(t);t;0;1) =")
    v = sp.sin(1) * sp.Rational(10) ** -p
    for q, certo in zip(r[1:], (v, 3 * v / 2, v * sp.sin(1))):
        certo = Decimal(str(sp.N(certo, 40)))
        assert abs(Decimal(q.preciso) - certo) <= abs(certo) * Decimal("1e-25"), (q.formula, q.preciso)


def test_cadeia_de_integrais():
    # 20ª auditoria: cada etapa tira os cinco primeiros algarismos de π
    cortes = ["314159*10^(-5)", "26535*10^(-10)", "89793*10^(-15)", "23846*10^(-20)", "26433*10^(-25)", "83279*10^(-30)",
              "50288*10^(-35)", "41971*10^(-40)", "69399*10^(-45)"]
    r = folha("v_0 := π", *[f"v_{k + 1} := integral(v_{k};t;0;1)-{c}" for k, c in enumerate(cortes)], "v_9 =")
    assert igual(r[-1], sp.N(sp.pi - sp.Rational(sp.floor(sp.pi * 10 ** 45), 10 ** 45), 60))


def test_nome_recusado_nao_alimenta_dependente():
    r = folha(f"x := {QUASE}", "d := (x-3)*10^40", "sign(d) =", "e := d+1", "e =", "e*0+5 =", "2+3 =")
    if r[1].erro:
        assert all(q.preciso is None for q in r[2:6])
    assert r[6].valor == "5"


def test_regressao_pontual_da_auditoria():
    r = folha("x := sin(1)-0,84147098480", "y := sqrt(x^2)-7,8965066525*10^(-12)",
              "z := sqrt(y^2)-(sin(1)-0,84147098480-7,8965066525*10^(-12))", "z =", "z==0 =", "sign(z) =")
    assert [q.valor for q in r[3:]] == ["0", "1", "0"]


def test_as_duas_escritas_da_auditoria_dao_o_mesmo():
    r = folha("a := ln(7)-1,94591014905", "b := abs(a)-5,31330510535*10^(-12)", "b_2 := a-5,31330510535*10^(-12)", "b =",
              "b_2 =", "b==b_2 =")
    certo = sp.N(sp.log(7) - sp.Rational("1.94591014905") - sp.Rational("5.31330510535e-12"), 40)
    assert igual(r[3], certo) and igual(r[4], certo) and r[5].valor == "1"


def test_sem_a_conferencia_os_casos_da_auditoria_voltam(monkeypatch):
    """O teste enxerga o erro que ele guarda."""
    monkeypatch.setattr(K, "regiao", lambda no, amb, q, avaliar: q)
    r = folha(f"x := {QUASE}", "(x-3)^2 =")
    assert r[1].preciso and Decimal(r[1].preciso) != 0


PROPRIO, HERDADO = K.SEM_TEMPO, K.VEM_DE_SEM_TEMPO


def parar(monkeypatch, *passos):
    """A conferência encontra um nível de cada tipo, nesta ordem: "sim" (termina), "falha" (não dá número) ou "fim" (o prazo acaba)."""
    de_verdade = K._no_nivel

    def nivel(avaliar, p):
        passo = passos[min(K.NIVEIS.index(p), len(passos) - 1)]
        if passo == "fim":
            raise K._SemPrazo
        return de_verdade(avaliar, p) if passo == "sim" else None
    monkeypatch.setattr(K, "_no_nivel", nivel)


@pytest.mark.parametrize("expr", ["(x-3)^2", "1/desviop([x;3;3])", "sin(1)+2", "sign(sin(1))", "integral(sin(t);t;0;1)", "[1;x]"])
def test_sem_tempo_o_valor_sai_com_aviso(expr, monkeypatch):
    monkeypatch.setattr(K, "PRAZO", 0.0)
    r = folha(f"x := {QUASE}", f"{expr} =")[-1]
    assert r.preciso and not r.erro and r.aviso == PROPRIO and r.selo != "conferido"
    assert r.como_dict()["aviso"] == PROPRIO  # o que a janela e o agente recebem


def test_o_aviso_segue_para_quem_depende(monkeypatch):
    """Só `s` fica sem tempo. Tudo abaixo é conferido, ou exato, e ainda assim se apoia nele."""
    formulas = ["s := sin(1)", "a := se(s>0;1;0)", "a+1 =", "sign(s) =", "s==2 =", "f(t) := se(t>s;1;0)", "f(5) =", "g(s) := s+1",
                "g(1) =", "v_[1] := s", "v_[2] := 5", "v_[2] =", "[1;2]*a =", "a*1 [m] =", "h := s ->", "h*2 =", "max(a;7) =",
                "2+3 =", "s := 4", "s+1 =", "a =", "f(6) ="]
    de_verdade = K._confirmar

    def confirmar(q, do_motor, avaliar):
        if K.folha().nomes:
            return de_verdade(q, do_motor, avaliar)
        K.folha().sem_tempo = True
        return q
    monkeypatch.setattr(K, "_confirmar", confirmar)
    r = folha(*formulas)
    assert not [q for q in r if q.erro], r
    assert {q.formula: q.aviso for q in r} == {
        x: PROPRIO if x == "s := sin(1)" else None if x in ("f(t) := se(t>s;1;0)", "g(s) := s+1", "g(1) =", "2+3 =", "s := 4", "s+1 =")
        else HERDADO for x in formulas}


def test_o_aviso_chega_ao_grafico_e_se_junta_ao_que_ja_existe(monkeypatch):
    monkeypatch.setattr(K, "PRAZO", 0.0)
    r = C.calcular_formulas([("a", "k := sin(1)"), ("b", "variavel: x\nde: 0\nate: 1\ncurva: k*x", "grafico"),
                             ("c", "variavel: x\nde: 0\nate: 1\ncurva: x", "grafico"), ("d", "T := 20 [°C]"), ("e", "T*k =")])
    assert r[1].grafico and r[1].aviso == HERDADO and r[2].aviso is None
    assert r[4].aviso == f"{C.U.AVISO_KELVIN}; {PROPRIO}"


def test_um_nivel_so_nao_basta_para_a_decisao(monkeypatch):
    """Sem decisão, um nível que concorda encerra a conferência. Com decisão são precisos dois: se o tempo acaba entre eles, avisa."""
    parar(monkeypatch, "sim", "fim")
    r = folha("sin(1)+2 =", "se(sin(1)>0;sin(2);0) =", "floor(10*sin(1)) =")
    assert [q.aviso for q in r] == [None, PROPRIO, PROPRIO] and all(q.preciso for q in r)


@pytest.mark.parametrize("passos", [("sim", "fim"), ("sim", "falha", "fim")])
def test_nivel_que_desmente_recusa_mesmo_sem_tempo(passos, monkeypatch):
    """O nível que não deu número não apaga o que o anterior já tinha desmentido."""
    parar(monkeypatch, *passos)
    r = folha(f"x := {QUASE}", "(x-3)^2 =")
    assert r[1].preciso is None and "confirmar o valor" in r[1].erro


def test_conta_exata_nao_leva_aviso(monkeypatch):
    monkeypatch.setattr(K, "PRAZO", 0.0)
    assert [q.aviso for q in folha("a := 2/3", "a*3+1 =", "(a-1)/7 =")] == [None] * 3


@pytest.mark.parametrize("formula", ["integral(sin(x);x;0;1)", "derivada(sin(x)*x;x;1)", "resolver(x^3=2;x;1)"])
def test_a_conferencia_nao_promove_o_selo(formula, monkeypatch):
    com = folha(f"{formula} =", f"k := {formula}", "k+1 =")
    monkeypatch.setattr(K, "regiao", lambda no, amb, q, avaliar: q)
    assert [q.selo for q in com] == [q.selo for q in folha(f"{formula} =", f"k := {formula}", "k+1 =")]


def test_funcao_de_precisao_fixa_reprova(monkeypatch):
    """Uma função nova que faça a conta com 30 algarismos não passa pelo teste da precisão."""
    monkeypatch.setitem(C.FUNCOES_PRONTAS, "sin", (1, lambda a: sp.N(sp.sin(a), 30)))
    with pytest.raises(AssertionError, match="não acompanha"):
        test_a_funcao_calcula_com_a_precisao_pedida("sin", monkeypatch)
    with pytest.raises(AssertionError, match="erro fixo em 60"):
        test_o_erro_da_funcao_encolhe_com_os_algarismos("sin", monkeypatch)


def test_funcao_nova_entra_sozinha_no_registro(monkeypatch):
    monkeypatch.setitem(C.FUNCOES_PRONTAS, "nova", (1, lambda a: a))
    assert "nova" in registro()


# O sinal de um valor pequeno que o motor não prova. Os níveis recusam; se o tempo acabasse antes deles, saía 0, com aviso, no lugar de -1.
SINAIS_SEM_PROVA = [("c := -10^(-13)*J0(1)", "c"), ("c := integral(-10^(-19)*exp(-x^2); x; 0; 1)", "c"), ("c := 10^(-15)*(gama(1/3)-3)", "c")]


@pytest.mark.parametrize("prazo", [0.0, K.PRAZO])
@pytest.mark.parametrize("preparo, nome", SINAIS_SEM_PROVA)
def test_sinal_sem_prova_recusa_tambem_quando_o_tempo_acaba(preparo, nome, prazo, monkeypatch):
    monkeypatch.setattr(K, "PRAZO", prazo)
    r = folha(preparo, f"sign({nome}) =", f"2*sign({nome})+5 =", f"s := sign({nome})", "s =")
    assert [q.preciso for q in r[1:]] == [None] * 4, [(q.formula, q.valor, q.aviso) for q in r]
    assert all("Não foi possível confirmar" in q.erro for q in r[1:4])


def test_sinal_com_prova_ou_longe_do_zero_nao_depende_do_tempo(monkeypatch):
    monkeypatch.setattr(K, "PRAZO", 0.0)
    r = folha("sign(-1,602*10^(-19)) =", "sign(sqrt(2)^2-2) =", "sign(-J0(1)) =", "sign(sin(30°)-0,5) =", "sign(-1,602*10^(-19)*cos(1)) =")
    assert [q.valor for q in r] == ["-1", "0", "-1", "0", "-1"], [(q.formula, q.valor, q.erro) for q in r]
