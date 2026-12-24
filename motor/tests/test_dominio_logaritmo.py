# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Identidades e frações como oráculos, sem consultar o plano do MC."""
from decimal import Decimal, localcontext
from fractions import Fraction
from random import Random

import pytest

from mc_motor.calculo import calcular_formulas


def folha(*linhas):
    return calcular_formulas([(str(i), f) for i, f in enumerate(linhas)])


def recusa(q):
    assert (q.valor, q.numero, q.preciso, q.valor_latex) == (None,)*4, q
    assert q.erro or q.aviso


@pytest.mark.parametrize("t", ["1", "6", "8", "1/3", "-1", "2/7", "4/9"])
@pytest.mark.parametrize("deslocar", ["", "-1"])
def test_identidade_antes_de_arredondar(t, deslocar):
    # Pitágoras no círculo unitário, com parâmetros e redefinição posterior.
    linhas = folha(f"x := {t}", "s := sin(x)", "v := [s;cos(x)]",
                   "q(t) := t^2", f"b := q(v_[1])+v_[2]^2{deslocar}", "x := 4",
                   "f(z) := log(2;z)", "a := log(2;b)", "a + 7 =", "log(2;[2;b;4]) =",
                   "f(b) =", "log(2;b) ->", f"f(sin({t})^2+cos({t})^2{deslocar}) =",
                   "log(2;b)+1 =", "2 + 3 =")
    for q in linhas[:7]:
        assert not q.erro and not q.aviso
    for q in linhas[7:-1]:
        recusa(q)
    assert linhas[-1].valor == "5"


@pytest.mark.parametrize("expr", [
    "sin(1)^2+cos(1)^2", "cos(1)^2+sin(1)^2", "cosh(1)^2-sinh(1)^2",
    "exp(1/3)*exp(-1/3)", "2*sin(1/2)^2+cos(1)", "ln(exp(1))",
])
def test_equivalencias_sem_residuo_em_contas_intermediarias(expr):
    for q in folha(f"log(2;{expr}) =", f"log(2;({expr})-1) =",
                   f"log(2;1+10^25*(({expr})-1)) ="):
        recusa(q)


def test_identidade_em_elemento_e_parametros_capturados():
    r = folha("t := 1", "f(u) := log(2;sin(t)^2+u)", "v := [2;3]",
              "v_[2] := cos(t)^2", "t := 2", "f(v_[2]) =", "log(2;v_[2]) =")
    for q in r[:5]:
        assert not q.erro and not q.aviso
    recusa(r[-2])
    assert r[-1].numero < 0


@pytest.mark.parametrize("p", [9, 30, 40, 60, 80, 140, 301])
def test_bases_e_argumentos_proximos_sem_faixa_de_exclusao(p):
    # Mudança de base em Decimal independente do avaliador SymPy/mpmath.
    with localcontext() as ctx:
        ctx.prec = p+65
        for sinal in ("+", "-"):
            d = Decimal(sinal+"1e-"+str(p))
            x = f"1{sinal}10^(-{p})"
            esperado = Decimal(2).ln() / (1+d).ln()
            r = folha(f"b := {x}", "log(2;b) =", f"log({x};2) =", "log(b;b) =",
                      f"log(2;sin(1)^2+cos(1)^2{sinal}10^(-{p})) =")
            for q, alvo in zip(r[1:], (esperado, 1/esperado, Decimal(1), esperado), strict=True):
                assert not q.erro and q.preciso and not q.aviso, q
                assert abs(Decimal(q.preciso)/alvo-1) < Decimal("1e-20"), (q, alvo)


def test_bases_muito_pequenas_e_complexos_continuam_validos():
    for q in folha("log(2;10^(-60)) =", "log(2;-1) =", "log(2;i) =", "ln(-2) ="):
        assert not q.erro and not q.aviso and q.valor_latex


def grafico(expr, n=37, a="-1", b="1", antes=(), tipo="curva"):
    g = f"variavel: x\nde: {a}\nate: {b}\npontos: {n}\n{tipo}: {expr}"
    r = calcular_formulas([(str(i), f) for i, f in enumerate(antes)] + [("g",g,"grafico",{"angulo": "radiano"})])[-1]
    assert r.grafico and r.grafico["series"], (r.erro, r.aviso)
    return r.grafico["series"][0]


def conferir(s, validos, ligacoes):
    plano = s["tracado"]
    assert not plano["incerto"], plano
    assert {i for i, v in enumerate(s["y"]) if v is not None} == validos
    assert {i for a, b in plano["trechos"] for i in range(a, b)} == ligacoes


def test_dominios_equivalentes_em_malhas_aleatorias():
    gen = Random(141219)
    for _ in range(10):
        n = gen.choice([23, 32, 49, 68])
        p = Fraction(gen.randrange(-8, 9), 13)
        a, b = gen.sample([-2, 2], 2)
        malha = [a+Fraction((b-a)*i, n-1) for i in range(n)]
        antes = [f"a := {p}", "f(t) := t-a", "u(t) := log(1;f(t))"]
        for e in ["log(1;x-a)", "log(f(x);f(x))-1", "ln(f(x))/ln(f(x))-1", "u(x)"]:
            s = grafico(f"{e}+x-a+1/2", n, str(a), str(b), antes)
            v = {i for i, x in enumerate(malha) if x>p and x!=1+p}
            l = {i for i in v if i+1 in v and (malha[i]-1-p)*(malha[i+1]-1-p)>0}
            conferir(s, v, l)


@pytest.mark.parametrize("expr", ["x+log(1;-2)", "ln(-1)-ln(-1)+x", "0*log2(-1)+x",
                                  "x+log10(-2)^0", "x+log(-2;-2)", "log(1;0)+x"])
def test_log_real_invalido_antes_do_cancelamento(expr):
    s = grafico(expr)
    assert not any(v is not None for v in s["y"])
    assert not s["tracado"]["trechos"]


def test_apenas_o_ramo_ativo_restringe_o_dominio():
    for expr in ["se(x<0;x;x+log(1;x+2))", "se(x<=0;x;x+log(1;x/2))",
                 "se(x==0;0;x+log(1;abs(x)/2))", "se(x<2;x;x+log(1;-3))"]:
        conferir(grafico(expr), set(range(37)), set(range(36)))
    s = grafico("se(x<0;log(1;-2);x)")
    conferir(s, set(range(18,37)), set(range(18,36)))


def test_ilha_invalida_entre_amostras_e_sentido_inverso():
    for a,b in [("-1","1"),("1","-1")]:
        s = grafico("log(1;((x-1/100)^2-1/10^6)/2)+x", 32, a, b)
        conferir(s, set(range(32)), set(range(31))-{15})


@pytest.mark.parametrize("tipo,expr", [("curva","(x; x+log(1;x))"), ("polar","2+log(1;x)")])
def test_dominios_das_coordenadas(tipo,expr):
    s = grafico(expr, tipo=tipo)
    conferir(s, set(range(19,36)), set(range(19,35)))


@pytest.mark.parametrize("d", ["exp(-180)", "sqrt(2)*10^(-60)", "-pi*10^(-90)", "sin(10^(-60))"])
def test_deslocamento_irracional_tambem_conserva_a_escala(d):
    # ln(1+d)/d tende a um. O erro relativo neste domínio é menor que 10^-55.
    a, b = folha(f"log(2;1+({d}))*({d}) =", f"ln(1+({d}))/({d}) =")
    assert a.numero == pytest.approx(0.6931471805599453, rel=1e-15, abs=0)
    assert b.numero == pytest.approx(1, rel=1e-15, abs=0)


def test_restricao_de_definicao_anterior_e_contexto_complexo():
    antes = ["u := log(1;-2)", "v := u+1", "log(2;v+1) ="]
    assert folha(*antes)[-1].valor == "1"
    s = grafico("v+x", antes=antes)
    assert not any(y is not None for y in s["y"])
    assert folha("log(2;-2) =")[0].valor_latex


def test_restricao_em_ramo_nao_amostrado_e_em_argumento_condicional():
    s = grafico("se(abs(x-1/100)<1/1000;log(1;-2);x)",32)
    conferir(s,set(range(32)),set(range(31))-{15})
    s = grafico("log(1;se(x<0;2;1/2+x))+x",33)
    conferir(s,set(range(33))-{24},set(range(32))-{23,24})


def test_contexto_de_exatidao_na_forma_simbolica():
    a, b, c = folha("s := sin(1)^2+cos(1)^2", "log(2;1+10^(-60)+s-1) ->", "log(100) ->")
    assert a.numero == 1
    assert b.valor_latex and not b.erro
    assert c.valor == "2"


@pytest.mark.parametrize("e,limite", [
    ("log(2;exp(10^(-300)))*10^(-300)", 0.6931471805599453),
    ("log(2;cos(10^(-120)))*10^(-240)", -2*0.6931471805599453),
    ("log(2;sqrt(1+10^(-230)))*10^(-230)", 2*0.6931471805599453),
])
def test_diferenca_pequena_so_aparece_apos_subtrair(e,limite):
    # Limites de ln(exp(t))/t, ln(cos(t))/t² e ln(sqrt(1+t))/t.
    q, = folha(e+" =")
    assert q.numero == pytest.approx(limite, rel=1e-15, abs=0)


def test_separacao_sem_prova_interrompe_a_dependencia_e_avisa_no_grafico():
    # Não declarar válida nem arredondar para 1 uma diferença além do orçamento.
    a, b, c = folha("z := log(2;cos(10^(-800)))", "z+7 =", "1+3 =")
    recusa(a)
    recusa(b)
    assert "confirmar" in a.erro and c.valor == "4"
    p = grafico("log(2;cos(10^(-800)))+x", n=5)["tracado"]
    assert p["incerto"] and p["aviso"] and not p["trechos"]
