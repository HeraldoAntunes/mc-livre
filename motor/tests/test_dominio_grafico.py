# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Referências por identidade algébrica e raízes conhecidas, sem usar o detector."""
import math
import random

import pytest

from mc_motor.calculo import calcular_formulas


def curva(expr, antes=(), n=100, a="-1", b="1", opcoes="", tipo="curva"):
    texto = f"variavel: x\nde: {a}\nate: {b}\npontos: {n}\n{tipo}: {expr}\n{opcoes}"
    res = calcular_formulas([(f"d{i}", t) for i, t in enumerate(antes)] + [("g", texto, "grafico")])[-1]
    assert res.grafico and res.grafico["series"], (res.erro, res.aviso)
    return res.grafico["series"][0]


def ligacoes(s):
    return [i for a, b in s["tracado"]["trechos"] for i in range(a, b)]


def conferir(s, polos):
    x = s["x"]
    alvo = [i for i in range(len(x)-1) if None not in (x[i], x[i+1], s["y"][i], s["y"][i+1])
            and not any(min(x[i], x[i+1]) < p < max(x[i], x[i+1]) for p in polos)]
    assert ligacoes(s) == alvo
    assert not s["tracado"]["incerto"]


@pytest.mark.parametrize("a", ["0.50", "0.99", "0.02", "0.003"])
@pytest.mark.parametrize("sentido", [1, -1])
def test_quadratica_mesmos_polos_nas_duas_escritas_e_nos_parametros(a, sentido):
    antes = [f"a := {a}", "f(t) := 1/((t-a)*(t+a))"]
    for expr in ("1/(x^2-a^2)", "f(x)", "(x^2-a^2)^(-1)"):
        s = curva(expr, antes, a=str(-sentido), b=str(sentido))
        conferir(s, [-float(a), float(a)])
        assert len(s["tracado"]["descontinuidades"]) == 2
        if a == "0.003":
            assert 49 in s["tracado"]["refinar"]


def test_escopo_real_da_funcao_antecede_a_redefinicao():
    antes = ["a := 1/4", "f(t) := 1/(t-a)", "g(u) := f(2*u)+sen(u)", "a := -1/2"]
    conferir(curva("g(x)", antes), [.125])
    conferir(curva("1/(x-a)+sen(x)", antes), [-.5])
    conferir(curva("f(x)", antes + ["f(z) := z/(z*z+10^(-48))"]), [])


@pytest.mark.parametrize("expr", ["x/(x^2+e_1)", "f(x)", "f(x)+x", "x*(x*x+e_1)^(-1)", "atan(10^9*x)"])
def test_denominador_positivo_ou_inclinacao_nao_bastam_para_cortar(expr):
    s = curva(expr, ["e_1 := 10^(-60)", "f(u) := u/(u^2+e_1)"])
    conferir(s, [])
    assert s["tracado"]["trechos"] == [[0,99]]


def test_polos_pares_furo_e_ponto_indefinido():
    conferir(curva("1/((x-1/7)^2*(x+2/7)^4)"), [1/7, -2/7])
    f = curva("(x^2-1/9)/(x-1/3)")
    conferir(f, [1/3])
    assert f["tracado"]["descontinuidades"][0]["tipo"] == "removivel"
    f = curva("1/x", n=101)
    assert f["tracado"]["indefinidos"] == [50] and f["y"][50] is None
    conferir(f, [0])
    conferir(curva("1/(x-1.01)"), [])
    conferir(curva("1/(x-1)"), [])


def test_se_ligacao_depende_dos_dois_lados_e_do_valor_no_ponto():
    conferir(curva("se(x<0;-x;x)"), [])
    conferir(curva("se(x<0;-1;1)"), [0])
    assert curva("se(x<0;-1;1)", n=101)["tracado"]["trechos"] == [[0,49],[50,100]]
    assert curva("se(x<=0;-1;1)", n=101)["tracado"]["trechos"] == [[0,50],[51,100]]
    conferir(curva("se(x<0;1;1/(x+1/2))", n=100), [0])
    conferir(curva("se(x<0;1;1/(x+1))", n=100), [])
    conferir(curva("se(x<0;0;se(x<1/1000;2;0))"), [0,.001])


def test_trigonometria_escalas_e_unidades():
    for texto in ("tan(x)+1","1/cos(x)","sec(x)"):
        conferir(curva(texto, a="-5", b="5"), [k*math.pi/2 for k in (-3,-1,1,3)])
    conferir(curva("1/(x-2)", a="1", b="100", opcoes="escala_x: log"), [2])
    conferir(curva("1/(x-2)", a="100", b="1", opcoes="escala_x: log"), [2])
    conferir(curva("1/(x-25 [cm])", a="0 [m]", b="100 [cm]", opcoes="unidade_x: cm"), [25])
    s = curva("x^2-1/1000000", opcoes="escala_y: log")
    assert 49 not in ligacoes(s)
    s = curva("x", opcoes="escala_y: log")
    assert len(s["tracado"]["fora_escala"]) == 50


def test_parametrica_polar_e_ligacao_explicita():
    for expr, tipo in [("(x;1/x)", "curva"), ("1/x","polar")]:
        s = curva(expr, tipo=tipo)
        assert s["tracado"]["trechos"] == [[0,49],[50,99]]
    s = curva("u;v", ["u := [-1;1]", "v := [-1;1]"], tipo="pontos", opcoes="traco: continuo")
    assert ligacoes(s) == [0]


def test_custo_limitado_e_limite_de_resolucao_explicito():
    t = curva("1/sen(10000*x)")["tracado"]
    assert t["incerto"] and t["refinar"] and t["aviso"]
    assert all(a == b for a, b in t["trechos"])  # não desenhar retas por milhares de polos


def test_base_positiva_com_expoente_variavel_e_fronteira_da_escala():
    conferir(curva("2^x"), [])
    conferir(curva("1/(2^x)"), [])
    s = curva("1/(x^2+10^(-60))", a="-1", b="1", opcoes="escala_y: log")
    conferir(s, [])


@pytest.mark.parametrize("expr", ["sqrt(x^2)", "sqrt((x-1/7)^2)", "sqrt((x^2-1/4)^2)"])
def test_raiz_par_de_quadrado_tem_quina_sem_furo(expr):
    conferir(curva(expr), [])


def test_polo_que_arredonda_para_o_mesmo_float_de_uma_amostra_nao_a_isola():
    s = curva("1/(x-p)", ["p := 1+10^(-30)"], n=3, a="0", b="2")
    assert s["y"][1] is not None
    assert ligacoes(s) == [0]
    assert ligacoes(curva("1/(x-p)", ["p := 1+10^(-30)"], n=3, a="2", b="0")) == [1]


def test_dominio_nao_real_entre_duas_amostras_validas():
    s = curva("sqrt(x^2-1/1000000)")
    assert None not in s["y"] and 49 not in ligacoes(s)


def test_dominio_de_funcao_alias_com_salto_e_ramos_que_se_encontram():
    antes = ["a := 1/7", "h(z) := se(z<a;-2;3)", "k(z) := h(2*z)"]
    conferir(curva("k(x)", antes), [1/14])
    conferir(curva("se(x<0;-x;x)", n=101), [])
    conferir(curva("se(x<0;1;1/(x+1/2))", n=100), [0])


def test_regiao_com_duas_variaveis_locais_e_valor_indefinido():
    g = "variavel: t\nde: -1\nate: 1\npontos: 100\ncurva: 1/t\ncurva: 1/(u-1/2)\nvariavel: u\nde: 1\nate: -1"
    res = calcular_formulas([("a", "u := 65"), ("g", g, "grafico")])[-1]
    p,q = res.grafico["series"]
    assert p["tracado"]["parametro"] == "t" and q["tracado"]["parametro"] == "u"
    conferir(p, [0])
    conferir(q, [0.5])


def test_metamorfico_de_polos_e_continuidade():
    # A forma fatorada define as raízes de referência em Q. A forma expandida
    # usa soma e produto de inteiros, independentemente do código do gráfico.
    alea = random.Random(19122026)
    for _ in range(16):
        u,v = alea.sample(range(-88,89),2)
        n = alea.choice([22,34,46,70])
        a,b = alea.choice([("-1","1"),("1","-1")])
        den = f"(101*x-({u}))*(101*x-({v}))"
        formas = [f"1/({den})", f"1/(10201*x^2-({101*(u+v)})*x+({u*v}))", "f(x)"]
        antes = [f"a := {u}",f"b := {v}","f(t) := ((101*t-a)*(101*t-b))^(-1)"]
        for expr in formas:
            conferir(curva(expr, antes, n, a, b), [u/101,v/101])
        conferir(curva(f"(101*x-({u}))/((101*x-({u}))^2+10^(-40))",n=n,a=a,b=b), [])


@pytest.mark.parametrize("n", [32, 51, 100, 101])
@pytest.mark.parametrize("sentido", [-1, 1])
def test_k02_logaritmo_e_mudanca_de_base_tem_o_mesmo_dominio(n, sentido):
    a,b = ("1/2","3/2") if sentido == 1 else ("3/2","1/2")
    for base, equivalente in [("x","ln(2)/ln(x)"),("exp(x-1)","ln(2)/(x-1)")]:
        direto = curva(f"log(2;{base})",n=n,a=a,b=b)
        ref = curva(equivalente,n=n,a=a,b=b)
        conferir(direto,[1])
        assert ligacoes(direto) == ligacoes(ref)
        assert direto["tracado"]["indefinidos"] == ref["tracado"]["indefinidos"]
    s = curva("log(2;x^2)",n=n,a=str(-2*sentido),b=str(2*sentido))
    conferir(s,[-1,0,1])


def test_k02_base_capturada_e_raiz_apenas_no_argumento():
    antes = ["a := 1/7", "f(t) := log(3; (t-a)^2)", "a := 1"]
    conferir(curva("f(x)",antes,a="-2",b="2"),[-6/7,1/7,8/7])
    conferir(curva("log(x;2)",n=80,a="1/2",b="3/2"),[])
    conferir(curva("log(2;1+x^2)",n=80),[0])


@pytest.mark.parametrize("n", [32,51,100,101])
@pytest.mark.parametrize("sentido", [-1,1])
def test_k03_truncamento_todo_o_patamar_central(n, sentido):
    for e in ("x+trunc(x)", "x+trunc(-x)", "x+trunc(x/2)"):
        s = curva(e, n=n, a=f"{-sentido}/2", b=f"{sentido}/2")
        assert s["x"] == s["y"]
        conferir(s, [])
        assert s["tracado"]["descontinuidades"] == []


@pytest.mark.parametrize("a,b", [("-3/2","3/2"),("3/2","-3/2")])
def test_k03_truncamento_une_a_igualdade_ao_lado_certo(a,b):
    s = curva("x+trunc(x)", n=7, a=a, b=b)
    assert s["tracado"]["trechos"] == [[0,1],[2,4],[5,6]]
    assert {e["em"] for e in s["tracado"]["descontinuidades"]} == {-1,1}


def test_k03_nao_apagar_degraus_de_piso_e_teto_em_zero():
    assert curva("floor(x)", n=3, a="-1/2", b="1/2")["tracado"]["trechos"] == [[0,0],[1,2]]
    assert curva("ceil(x)", n=3, a="-1/2", b="1/2")["tracado"]["trechos"] == [[0,1],[2,2]]


@pytest.mark.parametrize("f,valor", [
    ("sen(x)^2/x", "0"), ("(1-cos(x))/x", "0"), ("sin(x)/x", "1"),
    ("(exp(x)-1)/x", "1"), ("ln(1+x)/x", "1"), ("(1-cos(2*x))/x^2", "2"),
    ("(sqrt(1+x)-1)/x", "1/2"),
])
def test_k04_prolongamento_na_origem_e_furo_sem_preenchimento(f,valor):
    # Limites fundamentais de sen(x)/x, exp, ln e racionalização da raiz.
    for n,a,b in [(32, "-1/2", "1/2"), (51, "1/2", "-1/2")]:
        s = curva(f"se(x==0;{valor};{f})", n=n, a=a, b=b)
        conferir(s, [])
        assert not s["tracado"]["descontinuidades"]
    aberta = curva(f, n=32, a="-1/2", b="1/2")
    conferir(aberta, [0])
    assert aberta["tracado"]["descontinuidades"][0]["tipo"] == "removivel"


def test_k04_limite_deslocado_captura_o_valor_da_definicao():
    antes = ["a := 1/7", "f(t) := se(t==a;3;sen(3*(t-a))/(t-a))", "a := 1/2"]
    conferir(curva("f(x)", antes), [])


def test_k04_salto_polo_e_preenchimento_incorreto_nao_sao_continuidade():
    conferir(curva("se(x==0;2;sen(x)/x)"), [0])
    conferir(curva("se(x==0;0;abs(x)/x)"), [0])
    s = curva("se(x<0;1/x;0)", n=101)
    assert s["tracado"]["trechos"] == [[0,49],[50,100]]
    assert s["tracado"]["descontinuidades"][0]["tipo"] == "polo"


def test_k04_oscilacao_sem_limite_nao_vira_salto_comprovado():
    t = curva("se(x==0;0;sen(1/x))")["tracado"]
    assert t["incerto"] and t["aviso"]
    assert not any(d["tipo"] == "salto" for d in t["descontinuidades"])
    assert all(a==b for a,b in t["trechos"])


@pytest.mark.parametrize("n", [32,51,80,100,101,128])
@pytest.mark.parametrize("sentido", [-1,1])
def test_k05_zero_excluido_independe_da_escrita(n, sentido):
    for expr in ["x^2", "se(x==0;0;x^2)", "se(x<0;x*x;x^2)"]:
        xy = curva(expr, n=n, a=str(-sentido), b=str(sentido))
        escala = curva(expr, n=n, a=str(-sentido), b=str(sentido), opcoes="escala_y: log")
        conferir(xy, [])
        conferir(escala, [0])
        assert escala["tracado"]["fora_escala"] == ([n//2] if n%2 else [])


def test_k05_nao_restringir_o_ramo_inativo_e_preservar_lado_da_igualdade():
    # O quadrado só é usado à esquerda. Seu zero estaria à direita.
    s = curva("se(x<0;(x-1/4)^2;1/16)", opcoes="escala_y: log")
    conferir(s, [])
    # O valor em 0 pertence ao ramo da esquerda. O da direita tende a 0.
    s = curva("se(x<=0;1;x^2)", n=101, opcoes="escala_y: log")
    assert s["tracado"]["trechos"] == [[0,50],[51,100]]


def test_k05_parametrica_e_log_em_x():
    s = curva("(se(x==0;0;x^2);x)", opcoes="escala_x: log")
    assert s["tracado"]["trechos"] == [[0,49],[50,99]]
    assert not s["tracado"]["incerto"]


def test_elemento_de_vetor_e_constante_na_curva():
    """v_[1]·x saía só em pontinhos: o elemento de um vetor que não muda com a variável não tira a prova de continuidade."""
    antes = ["v := [3|5]", "A := [1; 2|3; 4]"]
    for expr, igual in (("v_[1]*x", "3*x"), ("v_[2]*x^2+v_[1]", "5*x^2+3"), ("A_[2; 1]*sin(x)", "3*sin(x)"), ("1/(x-v_[1]/6)", "1/(x-1/2)")):
        com, sem = curva(expr, antes), curva(igual, antes)
        assert com["tracado"] == sem["tracado"] and com["y"] == sem["y"] and not com["tracado"]["incerto"], expr


def test_elemento_que_muda_com_a_variavel_continua_sem_prova():
    for expr in ("[1|2|3]_[floor(x)+2]", "[x|1/x]_[2]"):
        assert curva(expr, a="-0.9", b="0.9")["tracado"]["incerto"], expr
