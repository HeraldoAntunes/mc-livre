# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A mesma folha deve calcular na mesma ordem pela janela e pelo arquivo."""
import pytest

from mc_motor.arquivo import ler_texto
from mc_motor.cli import calcular_memorial, calcular_regioes_latex
from mc_motor.formato import folha_para_texto, texto_para_folha


def bloco(i, x, y, corpo, tipo="formula", extra=""):
    return f"::: {tipo} {{id={i} x={x} y={y}{extra}}}\n{corpo}\n:::\n\n"


def conferir(texto, pedido, ordem, valor):
    janela = calcular_regioes_latex(pedido, None)["blocos"]
    assert [b["id"] for b in janela] == ordem
    assert next(b["valor"] for b in janela if b["id"] == "produto") == valor

    def leituras(blocos):
        return [(b["id"], b["valor"], bool(b["erro"]), bool(b["aviso"])) for b in blocos]

    for arquivo in (texto, folha_para_texto(texto_para_folha(texto))):
        cli = calcular_memorial(ler_texto(arquivo))["blocos"]
        assert leituras(cli) == leituras(janela)
    return {b["id"]: b for b in janela}


@pytest.mark.parametrize("tipo, corpo, extra, item", [
    ("formula", "", "", None),
    ("formula", "   ", ' latex="  "', None),
    ("grafico", "   ", "", None),
    ("texto", "Uma observação", "", None),
    ("texto", "[]{formula} [  ]{formula}", "", None),
    ("formula", "", ' latex="2+2="', dict(latex="2+2=")),
    ("formula", "", ' latex="2+="', dict(latex="2+=")),
    ("formula", "q := 99\ndesligada: sim", "", dict(latex="q:=99", desligada=True)),
    ("grafico", "desligada: sim\ncurva: x", "", dict(grafico="curva: x", desligada=True)),
    ("texto", "[]{formula} [2+=]{formula}", "", dict(latex="2+=")),
    ("texto", "[ ]{formula} [2+2=]{formula}", "", dict(latex="2+2=")),
])
@pytest.mark.parametrize("secao", [False, True])
def test_so_itens_enviados_pela_folha_abrem_faixa(tipo, corpo, extra, item, secao):
    # Sem item em y=50, a faixa começa em 51 e a redefinição à esquerda vem antes
    # do produto. Com o item, y=52,5 já é outra faixa e vale o q anterior.
    dentro = " secao=s" if secao else ""
    texto = "mc-livre 1\n\n" + bloco("a", 20, 15, "q := 17") + bloco("b", 20, 28, "h := 4")
    pedido = [dict(id="a", x=20, y=15, latex="q:=17"), dict(id="b", x=20, y=28, latex="h:=4")]
    if secao:
        texto += bloco("s", 20, 40, "Contas", "secao", " fechada=sim")
        pedido.append(dict(id="s", x=20, y=40, tipo="secao"))
    texto += (bloco("c", 130, 50, corpo, tipo, extra + dentro)
              + bloco("produto", 75, 51, "q*h =", extra=dentro)
              + bloco("novo", 20, "52,5", "q := 6", extra=dentro))
    pos = {"secao": "s"} if secao else {}
    pedido.extend([dict(id="produto", x=75, y=51, latex=r"q\cdot h=", **pos),
                   dict(id="novo", x=20, y=52.5, latex="q:=6", **pos)])
    if item is None:
        conferir(texto, pedido, ["a", "b", "novo", "produto"], "24")
    else:
        i = "c~f2" if tipo == "texto" else "c"
        pedido.append(dict(id=i, x=130.002 if tipo == "texto" else 130, y=50, **item, **pos))
        r = conferir(texto, pedido, ["a", "b", "produto", i, "novo"], "68")
        if item.get("latex") == "2+=":
            assert r[i]["erro"]
        if item.get("latex") == "2+2=":
            assert r[i]["valor"] == "4"


@pytest.mark.parametrize("em_texto", [False, True])
@pytest.mark.parametrize("quebrada_primeiro", [False, True])
def test_em_empate_vale_a_ultima_definicao_mesmo_quebrada(em_texto, quebrada_primeiro):
    if em_texto:
        boa = bloco("a", 20, 20, "[q:=7]{formula}", "texto")
        ruim = bloco("b", 20, 20, "[q:=2+]{formula}", "texto")
        a, b, x = "a~f1", "b~f1", 20.001
    else:
        boa = bloco("a", 20, 20, "q := 7")
        ruim = bloco("b", 20, 20, "", extra=' latex="q:=2+"')
        a, b, x = "a", "b", 20
    caixas = ruim + boa if quebrada_primeiro else boa + ruim
    texto = "mc-livre 1\n\n" + caixas + bloco("produto", 20, 40, "q*2 =")
    pedido = [dict(id=a, x=x, y=20, latex="q:=7"), dict(id=b, x=x, y=20, latex="q:=2+")]
    if quebrada_primeiro:
        pedido.reverse()
    pedido.append(dict(id="produto", x=20, y=40, latex=r"q\cdot 2="))
    ordem = [b, a, "produto"] if quebrada_primeiro else [a, b, "produto"]
    r = conferir(texto, pedido, ordem, "14" if quebrada_primeiro else None)
    assert r[b]["erro"]
    if not quebrada_primeiro:
        assert b in r["produto"]["aviso"]

@pytest.mark.parametrize("tipo,corpo,extra", [
    ("formula", "", ' latex="\ufeff"'),
    ("texto", "[\ufeff]{formula}", ""),
    ("texto", "[2+\n2=]{formula}", ""),
    ("texto", r"[\\href]{formula}", ""),
    ("texto", r"[\\style]{formula}", ""),
    ("texto", r"[\\class]{formula}", ""),
    ("texto", r"[\\url]{formula}", ""),
])
def test_marcacao_sem_formula_visivel_nao_inicia_faixa(tipo, corpo, extra):
    texto = ("mc-livre 1\n\n" + bloco("a", 20, 20, "q := 17") +
             bloco("c", 135, 263, corpo, tipo, extra) +
             bloco("d", 80, 264, "q * 4 =") + bloco("e", 20, 266, "q := 6"))
    for arq in (texto, folha_para_texto(texto_para_folha(texto))):
        r = calcular_memorial(ler_texto(arq))
        assert [i["id"] for i in r["blocos"]] == ["a", "e", "d"]
        assert r["blocos"][-1]["valor"] == "24"


@pytest.mark.parametrize("desligada,esperado", [("nao", "16"), ("sim", "68")])
def test_latex_separado_respeita_a_opcao_desligada(desligada, esperado):
    texto = ("mc-livre 1\n\n" + bloco("a", 20, 20, "q := 17") +
             bloco("b", 20, 35, "desligada: " + desligada, extra=' latex="q:=2^12"') +
             bloco("produto", 20, 50, "q * 4 ="))
    for arq in (texto, folha_para_texto(texto_para_folha(texto))):
        r = calcular_memorial(ler_texto(arq))
        assert r["blocos"][-1]["valor"] == esperado


def test_colisao_de_id_com_trecho_e_recusada_sem_trocar_resultados():
    from mc_motor.arquivo import ArquivoInvalido

    texto = ("mc-livre 1\n\n" + bloco("t~f1", 20, 20, "2+2 =") +
             bloco("t", 20, 40, "[3+3=]{formula}", "texto"))
    with pytest.raises(ArquivoInvalido, match="região repetida"):
        calcular_memorial(ler_texto(texto))


def test_campo_de_letras_sem_texto_mantem_a_mesma_posicao_ao_reabrir():
    texto = ("mc-livre 1\n\n" + bloco("a", 20, 20, "q := 17") +
             bloco("c", 135, 263, "", extra=r' latex="\\texttt{ }"') +
             bloco("d", 80, 264, "q * 4 =") + bloco("e", 20, 266, "q := 6"))
    for arq in (texto, folha_para_texto(texto_para_folha(texto))):
        r = calcular_memorial(ler_texto(arq))
        assert next(i["valor"] for i in r["blocos"] if i["id"] == "d") == "68"


def test_pedido_de_janela_recebido_com_itens_vazios_tambem_filtra_antes_de_ordenar():
    itens = [dict(id="a", x=20, y=20, latex="q:=17"), dict(id="c", x=135, y=263, latex=" "),
             dict(id="g", x=135, y=263, grafico=""), dict(id="d", x=80, y=264, latex="q*4="),
             dict(id="e", x=20, y=266, latex="q:=6")]
    dados = calcular_regioes_latex(itens, None)
    assert [b["id"] for b in dados["blocos"]] == ["a", "e", "d"]
    assert dados["blocos"][-1]["valor"] == "24"

@pytest.mark.parametrize("letras", ["q: 17", "nota: altura", "casas: 3", "desligada: sim", "\ufeff"])
def test_campo_de_letras_nao_some_nem_vira_opcao_na_gravacao(letras):
    from mc_motor.latex import cru
    regioes = [
        {"id": id_, "tipo": "formula", "x": x, "y": y, "pagina": 1, "w": 35, "h": 9, "conteudo": conteudo}
        for id_, x, y, conteudo in [
            ("a", 20, 20, "q:=17"), ("c", 135, 263, cru(letras)),
            ("d", 80, 264, "q*4="), ("e", 20, 266, "q:=6"),
        ]
    ]
    texto = folha_para_texto({"regioes": regioes})
    for _ in range(2):
        dados = calcular_memorial(ler_texto(texto))
        assert next(b["valor"] for b in dados["blocos"] if b["id"] == "d") == "68"
        aberta = texto_para_folha(texto)
        assert next(b["conteudo"] for b in aberta["regioes"] if b["id"] == "c") == cru(letras)
        texto = folha_para_texto(aberta)


def test_fronteira_da_faixa_em_decimos():
    from mc_motor.calculo import ordem_de_calculo
    # FORMATO.md, Ordem. As 25 distâncias que a subtração binária antiga
    # encurtava são mantidas como controle histórico, sem mudar a régua.
    antigas = []
    for y in range(100, 2800):
        topo = y / 10
        if (y + 25) / 10 - topo < 2.5:
            antigas.append(y)
        for intervalo in (24, 25, 26):
            regioes = [dict(x=80, y=topo), dict(x=20, y=(y + intervalo) / 10)]
            assert ordem_de_calculo(regioes)[0]["x"] == (20 if intervalo < 25 else 80), (y, intervalo)
    assert len(antigas) == 25 and 616 in antigas and 621 in antigas
    assert not any(y % 25 == 0 for y in antigas)
