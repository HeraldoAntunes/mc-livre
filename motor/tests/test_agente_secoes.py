# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O bloco que o agente põe, muda de lugar ou restaura perto de uma seção se calcula onde aparece, e a ordem das contas que já estavam na folha não muda. A ordem é a do cálculo (ordem_com_secoes, a
mesma de ordemDeLeitura na tela), e não só a posição."""
import random

import pytest

from mc_motor.arquivo import ler_texto
from mc_motor.calculo import ordem_com_secoes
from mc_motor.formato import _ler_mm, memorial_para_texto
from mc_motor.mcp import memoriais as M
from mc_motor.mcp.guardas import Recusa


def f(i, x, y, texto, h=8, w=40, mais="", tipo="formula"):
    return f"::: {tipo} {{id={i} x={x} y={y} w={w} h={h}{mais}}}\n{texto}\n:::\n\n"


def s(i, y, mais=""):
    return f"::: secao {{id={i} x=15 y={y} w=180 h=7{mais}}}\nS\n:::\n\n"


def folha(*blocos):
    return ler_texto("mc-livre 1\ntitulo: p\npapel: A4 retrato\n\n" + "".join(blocos))


def itens(m):
    saida = []
    for b in m.blocos:
        a = b.atributos
        if b.tipo in ("formula", "texto", "grafico", "imagem", "secao") and "y" in a:
            saida.append({"id": a["id"], "tipo": b.tipo, "pagina": int(a.get("pagina", "1")), "x": _ler_mm(a["x"]), "y": _ler_mm(a["y"]), "h": _ler_mm(a["h"]), "w": _ler_mm(a["w"]),
                          "secao": a.get("secao"), "fechada": a.get("fechada") == "sim", **({"id_secao": a["id"]} if b.tipo == "secao" else {})})
    return saida


def lida(m):
    return [i["id"] for i in ordem_com_secoes(itens(m)) if i["tipo"] not in ("secao", "imagem")]


def vista(m):
    """O que se lê na folha com os olhos, de cima para baixo, sem o que está escondido."""
    todos = itens(m)
    fechadas = {i["id"] for i in todos if i["fechada"]}
    return [i["id"] for i in ordem_com_secoes([{**i, "secao": None, "id_secao": None} for i in todos if i["secao"] not in fechadas]) if i["tipo"] not in ("secao", "imagem")]


def regravada(m):
    return ler_texto(memorial_para_texto(m))


SECAO = (f("b1", 20, 20, "q := 1"), s("s1", 30), f("b2", 20, 40, "t := 3", mais=" secao=s1"), f("b3", 20, 60, "2 * q =", mais=" secao=s1"), f("b4", 20, 80, "3 * q ="))


def valor(m, i):
    from mc_motor.cli import calcular_memorial
    return str(next(b for b in calcular_memorial(m)["blocos"] if b["id"] == i)["valor"])


def test_depois_de_uma_conta_da_secao_entra_nela_logo_depois():
    m = folha(*SECAO)
    (n,) = M.inserir(m, [{"tipo": "formula", "conteudo": "q := 5", "depois_de": "b2"}])
    m = regravada(m)
    assert lida(m) == vista(m) == ["b1", "b2", n, "b3", "b4"]
    assert next(b for b in m.blocos if b.atributos.get("id") == n).atributos["secao"] == "s1"
    assert (valor(m, "b3"), valor(m, "b4")) == ("10", "15")


def test_depois_da_ultima_da_secao_e_a_de_baixo_encostada():
    # a de baixo começa a 2 mm da indicada: o lugar da nova (5 mm abaixo) cairia depois dela
    m = folha(f("b1", 20, 20, "q := 1"), f("b2", 20, 40, "t := 3", h=10), f("b3", 20, 52, "2 * q ="))
    (n,) = M.inserir(m, [{"tipo": "formula", "conteudo": "q := 5", "depois_de": "b2"}])
    assert lida(m) == vista(m) == ["b1", "b2", n, "b3"]


def test_o_lote_em_cadeia_fica_na_ordem():
    m = folha(*SECAO)
    a = M.inserir(m, [{"tipo": "formula", "conteudo": "q := 5", "depois_de": "b2"}])[0]
    b, c = M.inserir(m, [{"tipo": "formula", "conteudo": "k := q", "depois_de": a}, {"tipo": "texto", "conteudo": "fim"}])
    assert lida(m) == ["b1", "b2", a, b, "b3", "b4", c]


def test_secao_trancada_recusa_e_diz_por_que():
    m = folha(*(x.replace("id=s1 x", "id=s1 trancada=sim x") for x in SECAO))
    antes = memorial_para_texto(m)
    with pytest.raises(Recusa, match="trancada"):
        M.inserir(m, [{"tipo": "formula", "conteudo": "q := 5", "depois_de": "b2"}])
    m = ler_texto(antes)
    with pytest.raises(Recusa, match="seção"):
        M.inserir(m, [{"tipo": "formula", "conteudo": "q := 5", "x": 20, "y": 50}])


def test_secao_fechada_a_nova_fica_escondida_com_as_outras_e_nada_a_vista_se_move():
    m = folha(f("b1", 20, 20, "q := 1"), s("s1", 30, " fechada=sim"), f("b2", 20, 40, "t := 3", mais=" secao=s1"), f("b3", 20, 60, "2 * q =", mais=" secao=s1"), f("b4", 20, 40, "3 * q ="))
    (n,) = M.inserir(m, [{"tipo": "formula", "conteudo": "q := 5", "depois_de": "b2"}])
    assert lida(m) == ["b1", "b2", n, "b3", "b4"]
    assert {i["id"]: i["y"] for i in itens(m)}["b4"] == 40
    # à vista, abaixo da linha da seção fechada: não entra nela, e não mexe no que está escondido
    escondidas = {i["id"]: i["y"] for i in itens(m) if i["secao"]}
    (k,) = M.inserir(m, [{"tipo": "formula", "conteudo": "q := 7", "x": 20, "y": 40}])
    assert lida(m) == ["b1", "b2", n, "b3", k, "b4"]
    assert {i["id"]: i["y"] for i in itens(m) if i["secao"]} == escondidas


def test_x_e_y_na_faixa_da_secao_aberta_entra_nela():
    m = folha(*SECAO)
    (n,) = M.inserir(m, [{"tipo": "formula", "conteudo": "q := 5", "x": 100, "y": 50}])
    assert lida(m) == vista(m) == ["b1", "b2", n, "b3", "b4"]


def test_empurrar_leva_o_titulo_da_secao_e_o_grafico():
    m = folha(f("b1", 20, 20, "q := 1"), f("b2", 20, 30, "q := 2"), s("s1", 45), f("b3", 20, 55, "q := 3", mais=" secao=s1"), f("g1", 20, 80, "variavel: x\nde: 0\nate: q\ncurva: x", h=60, w=90, tipo="grafico"), f("b5", 20, 145, "q := 9"))
    antes = lida(m)
    M.inserir(m, [{"tipo": "formula", "conteudo": "z := 5", "depois_de": "b1", "h": 60}])
    depois = [i for i in lida(m) if i in antes]
    assert depois == antes and lida(m) == vista(m)


def test_empurrar_nao_deixa_para_tras_a_conta_ao_lado():
    m = folha(f("b1", 20, 20, "t := 1"), f("b2", 20, 35, "a := 2"), f("b3", 100, 40, "2 * a ="))
    M.inserir(m, [{"tipo": "formula", "conteudo": "z := 5", "x": 20, "y": 30, "h": 20}])
    assert [i for i in lida(m) if i in ("b2", "b3")] == ["b2", "b3"]


def test_restaurar_da_lixeira_volta_para_a_secao():
    m = folha(*SECAO)
    M.para_lixeira(m, ["b2"])
    M.restaurar_blocos(m, ["b2"])
    assert lida(m) == vista(m) == ["b1", "b2", "b3", "b4"]
    # a seção foi apagada nesse meio-tempo: fica solta, sem apontar para ela
    M.para_lixeira(m, ["b2"])
    m.blocos = [b for b in m.blocos if b.tipo != "secao" and b.atributos.get("id") != "b3"]
    M.restaurar_blocos(m, ["b2"])
    assert "secao" not in next(b for b in m.blocos if b.atributos.get("id") == "b2").atributos


def test_mudar_de_lugar_entra_na_secao_ou_recusa():
    m = folha(*SECAO)
    b = next(b for b in m.blocos if b.atributos.get("id") == "b4")
    b.atributos["y"] = "50"
    M.assentar(m, [b])
    assert b.atributos["secao"] == "s1" and lida(m) == vista(m) == ["b1", "b2", "b4", "b3"]
    m = folha(*(x.replace("id=s1 x", "id=s1 trancada=sim x") for x in SECAO))
    b = next(b for b in m.blocos if b.atributos.get("id") == "b4")
    b.atributos["y"] = "50"
    with pytest.raises(Recusa, match="no meio de uma seção"):
        M.assentar(m, [b])


def _sorteada(sorte):
    blocos, n, y, pagina = [], 0, 15, 1
    for k in range(sorte.randint(2, 4)):
        sec = f"s{k}" if sorte.random() < .6 else None
        if sec:
            estado = sorte.choice(["", "", " fechada=sim", " trancada=sim"])
            blocos.append(s(sec, y, estado + (f" pagina={pagina}" if pagina > 1 else "")))
            y += 10

        for _ in range(sorte.randint(1, 3)):
            linha = 0
            for x in sorte.choice([(20,), (20, 100), (100, 20)]):
                n += 1
                h = sorte.choice([8, 10, 15, 30])
                blocos.append(f(f"b{n}", x, y + sorte.choice([0, 0, 1, 5]), f"v{n} := {n}", h=h, tipo=sorte.choice(["formula", "formula", "texto"]),
                                mais=(f" pagina={pagina}" if pagina > 1 else "") + (f" secao={sec}" if sec else "")))
                linha = max(linha, h + 5)
            y += (linha + 4) // 5 * 5
        if y > 200:
            y, pagina = 15, pagina + 1
    return folha(*blocos)


def test_300_folhas_sorteadas_a_ordem_das_contas_fica():
    recusas = feitas = 0
    for semente in range(300):
        sorte = random.Random(semente)
        m = _sorteada(sorte)
        for _ in range(4):
            antes, texto, direita = lida(m), memorial_para_texto(m), lida(m) == vista(m)
            ref = sorte.choice([i for i in itens(m) if i["tipo"] in ("formula", "texto")])
            pedido = {"tipo": "formula", "conteudo": "z := 5", "h": sorte.choice([8, 10, 40])}
            pedido |= {"depois_de": ref["id"]} if sorte.random() < .6 else {"x": sorte.choice([20, 100]), "y": sorte.randrange(15, 250, 5), "pagina": sorte.choice([1, 1, 2])}
            try:
                (novo,) = M.inserir(m, [pedido])
            except Recusa:
                recusas += 1
                m = ler_texto(texto)
                continue
            feitas += 1
            depois = lida(m)
            assert [i for i in depois if i != novo] == antes, (semente, pedido)
            if "depois_de" in pedido:
                assert depois.index(novo) > depois.index(ref["id"])
            v = vista(m)
            if direita and novo in v:
                quem = set(v)
                assert v == [i for i in depois if i in quem], (semente, pedido)
    assert feitas > 800 and recusas < 250, (feitas, recusas)


# ---------- a faixa de 2,5 mm ----------

TORTA = (f("b1", 20, 15, "a := 1", h=10, w=30), f("b2", 115, 22, "a := 2", h=10, w=30), f("b3", 65, 23, "a =", h=10, w=30))


def test_o_bloco_novo_ao_lado_nao_troca_duas_contas_desalinhadas():
    # a linha de leitura junta o que está a menos de 2,5 mm: com um bloco em y = 20 ela começava antes, e a = passava de 1 para 2
    m = folha(*TORTA)
    antes = lida(m)
    (n,) = M.inserir(m, [{"tipo": "formula", "conteudo": "10+5 =", "x": 150, "y": 20, "w": 25, "h": 10}])
    assert [i for i in lida(m) if i != n] == antes


def test_tirar_e_mudar_de_lugar_tambem_nao_trocam():
    for semente in range(400):
        sorte = random.Random(semente)
        postos = []
        for _ in range(sorte.randint(4, 7)):
            x, y = sorte.choice([20, 65, 110, 155]), sorte.randint(20, 60)
            if all(abs(x - a) >= 35 or abs(y - b) >= 9 for a, b in postos):
                postos.append((x, y))
        m = folha(*(f(f"b{k}", x, y, f"v{k} := {k}", w=30) for k, (x, y) in enumerate(postos)))
        antes, quem = lida(m), f"b{sorte.randrange(len(postos))}"
        if semente % 2:
            M.para_lixeira(m, [quem])
        else:
            b, ordem = next(b for b in m.blocos if b.atributos["id"] == quem), M.ordem_dos_blocos(m)
            b.atributos["y"] = str(sorte.randint(20, 60))
            M.assentar(m, [b], ordem_antes=ordem)
        assert [i for i in lida(m) if i != quem] == [i for i in antes if i != quem], semente
