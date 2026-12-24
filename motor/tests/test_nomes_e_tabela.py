# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A resposta em letras usa o nome de função que a pessoa escreveu, e a tabela de valores traz a coluna da variável."""
import re

import pytest

from mc_motor import calculo as C
from mc_motor import linear as L
from mc_motor.escrita import expr_linear
from mc_motor.simplificar import simplificar


def folha(*formulas):
    return C.calcular_formulas([(str(i), f) for i, f in enumerate(formulas)])


@pytest.mark.parametrize("pedido, resposta", [
    ("derivada(x^3*sen(x);x) ->", "x^3 * cos(x) + 3 * x^2 * sen(x)"),
    ("derivada(x^3*sin(x);x) ->", "x^3 * cos(x) + 3 * x^2 * sin(x)"),
    ("derivada(tg(x);x) ->", "tg(x)^2 + 1"),
    ("derivada(tan(x);x) ->", "tan(x)^2 + 1"),
    ("integral(sen(x)-sen(x)+1/(1+x^2);x) ->", "arctg(x)"),  # a função que só a resposta tem segue o português da conta
    ("integral(1/(1+x^2);x) ->", "atan(x)"),
    ("sin(x)+tg(x) ->", "sin(x) + tg(x)"),
    ("2*senh(x) ->", "2 * senh(x)"),
])
def test_a_resposta_usa_o_nome_escrito(pedido, resposta):
    r, = folha(pedido)
    assert r.valor == resposta
    for nome in ("sen", "tg", "arctg", "senh"):
        assert (f"\\operatorname{{{nome}}}" in r.valor_latex) == bool(re.search(rf"\b{nome}\(", resposta))


def test_o_nome_vem_da_definicao_usada():
    r = folha("f(x) := sen(x)^2", "derivada(f(x);x) ->", "g(x) := derivada(f(x);x) ->", "g(x) ->", "g(1) =")
    assert [q.valor for q in r[1:4]] == ["2 * sen(x) * cos(x)"] * 3
    assert r[4].valor == "0,9092974268"  # a forma guardada continua calculando


def test_nome_que_a_folha_usa_para_outra_coisa_nao_vira_funcao():
    r = folha("sen := 5", "integral(tg(x)-tg(x)+cos(x);x) ->", "sen*tg(x) ->")
    assert [q.valor for q in r[1:]] == ["sin(x)", "5 * tg(x)"]


@pytest.mark.parametrize("escrita, pronta", [("2*sen(x)*cos(x)", "sen(2 * x)"), ("2*sin(x)*cos(x)", "sin(2 * x)"),
                                             ("sen(x)/cos(x)", "tg(x)"), ("sin(x)/cos(x)", "tan(x)")])
def test_simplificar_tambem(escrita, pronta):
    assert expr_linear(simplificar(L.ler_expressao(escrita))) == pronta


def test_todo_nome_em_portugues_se_le_de_volta():
    for oficial, nome in C.EM_PORTUGUES.items():
        assert C.nome_oficial(nome) == oficial


@pytest.mark.parametrize("pedido", ["f(x) =", "x^2+1 =", "2*f(x) =", "g(x;2) =", "f(2*x) =", "y ="])
def test_a_tabela_traz_a_coluna_de_x(pedido):
    r = folha("f(x) := x^2+1", "g(a;b) := a+b", "x := 1..5", "y := f(x)", pedido)[-1]
    colunas = r.tabela["colunas"]
    assert [c["titulo"] for c in colunas][0] == "x" and len(colunas) == 2
    assert colunas[0]["valores"] == ["1", "2", "3", "4", "5"]


def test_a_coluna_e_a_da_faixa_certa():
    r = folha("f(t) := t^2", "t := 0; 0,5..1", "a := 3", "f(t)*a =", "f(1..3) =")
    assert [(c["titulo"], c["valores"]) for c in r[3].tabela["colunas"]] == [("t", ["0", "0,5", "1"]), ("f(t) * a", ["0", "0,75", "3"])]
    assert len(r[4].tabela["colunas"]) == 1  # a faixa escrita na conta não tem nome para dar à coluna


CIRCULO = "variavel: t\nde: 0\nate: 2*π\npontos: 9\ncurva: (cos(t); sin(t))"


def test_folha_de_versao_de_teste_mantem_os_valores():
    """Uma folha salva antes muda de desenho (coluna de x, sen, escala), e não de número: os valores são os que a rc.21 gravava."""
    from mc_motor.arquivo import ler_texto
    from mc_motor.cli import calcular_memorial
    formulas = ["f(x) := x^2+1", "x := 1..3", "f(x) =", "derivada(sen(y)*y; y) ->", "2*sen(1) =", "integral(sen(t);t;0;1) ="]
    corpo = "".join(f"\n::: formula {{id=b{i} pagina=1 x=20 y={20 + 15 * i}}}\n{f}\n:::\n" for i, f in enumerate(formulas))
    for cabecalho in ("", "substituir: sim\n", "aspecto: 2\n"):  # chave desconhecida não atrapalha
        b = calcular_memorial(ler_texto(f"mc-livre 1\ntitulo: T\n{cabecalho}{corpo}"))["blocos"]
        assert b[2]["tabela"]["colunas"][-1]["valores"] == ["2", "5", "10"]
        assert b[3]["valor"].replace("sen", "sin") == "y * cos(y) + sin(y)"
        assert [b[4]["valor"], b[5]["valor"]] == ["1,68294197", "0,4596976941"]


def test_escala_igual_so_onde_foi_pedida():
    def escala(texto, **op):
        return C.calcular_formulas([("g", texto, "grafico", op)])[0].grafico.get("mesma_escala")
    assert escala(CIRCULO) is True and escala(CIRCULO + "\nmesma_escala: nao") is None
    assert escala("variavel: x\nde: 0\nate: 1\ncurva: x") is None
