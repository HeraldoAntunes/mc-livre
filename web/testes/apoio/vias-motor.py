# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Na raiz, motor/.venv/Scripts/python.exe -I -B -X utf8 web/testes/apoio/vias-motor.py [quantidade] [--raiz ../m41].

O motor, a CLI (calcular - --prazo 0) e a função do agente rodam em memória.
Não abre a janela, servidor MCP ou trabalhadores. O Node lê os mesmos fontes da montagem.
"""
import argparse
from collections import Counter
from io import BytesIO, TextIOWrapper
import json
from pathlib import Path
from random import Random
import subprocess
import sys
from unittest.mock import patch

ARQUIVO = Path(__file__).resolve()
PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAA"
       "C0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")

# A terceira caixa fica à direita do produto. Cada entrada descreve seus
# resultados esperados sem recorrer aos leitores de texto, LaTeX ou do motor.
CAIXAS = {
    "vazia": ("formula", "", {}, []),
    "espacos": ("formula", "  ", {}, []),
    "grafico": ("grafico", "", {}, []),
    "legenda": ("texto", "Uma nota", {}, []),
    "imagem": ("imagem", PNG, {}, []),
    "trechosVazios": ("texto", "[]{formula} [ ]{formula}", {}, []),
    "trechos": ("texto", "[ ]{formula} [2+2=]{formula} [5=]{formula}", {}, [("c~f2", 4), ("c~f3", 5)]),
    "trechoInvalido": ("texto", "[]{formula} [2+=]{formula}", {}, [("c~f2", "erro")]),
    "latex": ("formula", "", {"atributos_extra": {"latex": r"\frac{8}{2}="}}, [("c", 4)]),
    "latexInvalido": ("formula", "", {"atributos_extra": {"latex": "2+="}}, [("c", "erro")]),
    "desligada": ("formula", "q:=99", {"desligada": True}, [("c", None)]),
    "linear": ("formula", "2+2=", {}, [("c", 4)]),
}


def casos(quantidade, semente):
    # Os três primeiros reproduzem a geometria original e a seção só em h.
    for secao in ("sem", "aberta", "fechada"):
        yield "vazia", secao, 263, 10, 30, 17, 4, 6, False
    for tipo in CAIXAS:
        for secao in ("aberta", "fechada"):
            yield tipo, secao, 50, 10, 25, 17, 4, 6, True
    r = Random(semente)
    for _ in range(quantidade):
        yield (r.choice(list(CAIXAS)), r.choice(["sem", "aberta", "fechada"]), r.randint(45, 235),
               r.choice([1, 5, 10, 15, 24]), r.choice([24, 25, 26, 30, 34, 35, 40]),
               r.randint(11, 39), r.randint(2, 8), r.randint(1, 9), True)


    # Casos adicionais depois do sorteio para manter a semente e os casos anteriores.
    for secao in ("sem", "aberta", "fechada"):
        yield "curva", secao, 50, 10, 25, 17, 4, 6, True


def folha(tipo, secao, y, dy, dz, q, h, novo, varias):
    def caixa(i, x, topo, conteudo, tipo="formula", pagina=1, **extras):
        return dict(id=i, tipo=tipo, x=x, y=topo, w=35, h=9, pagina=pagina, conteudo=conteudo, **extras)

    campo = {"campo": "lista", "opcoes": f"Inicial = {h} | Outra = {h + 1}", "escolha": "Inicial"}
    dentro = {"secao": "s"} if secao != "sem" else {}
    regioes = [
        caixa("a", 20, 20, f"q:={q}", opcoes_extra={"campo": "livre"} if varias else {}),
        caixa("b", 20, 35, f"h:={h}", opcoes_extra=campo if varias else {}, **({} if varias else dentro)),
    ]
    if varias:
        regioes.append(caixa("fim", 15, 70, "", "quebra"))
    p = 2 if varias else 1
    if dentro:
        regioes.append(caixa("s", 15, 20 if varias else 28, "Dados", "secao", p, fechada=secao == "fechada"))
    grupo = dentro if varias else {}
    if tipo == "curva":
        classe, extras, contas = "grafico", {}, [("c", None)]
        corpo = "variavel: x\nde: 0\nate: 1\npontos: 10\ncurva: q*h+x"
    else:
        classe, corpo, extras, contas = CAIXAS[tipo]
    regioes.extend([
        caixa("c", 135, y, corpo, classe, p, **extras, **grupo),
        caixa("d", 80, y + dy / 10, "q*h=", pagina=p, **grupo),
        caixa("e", 20, y + dz / 10, f"q:={novo}", pagina=p, **grupo),
    ])
    if varias:
        regioes.extend([caixa("fim2", 15, 265, "", "quebra", 2),
                        caixa("f", 20, 20, "Final [q+h=]{formula}", "texto", 3)])

    # docs/FORMATO.md, Ordem. Em décimos de mm, o início é c se ela pede
    # alguma conta, ou d. Na mesma faixa, e está à esquerda e redefine q.
    antes = dz - (0 if contas else dy) < 25

    def esperado(altura):
        produto = ("d", (novo if antes else q) * altura)
        troca = ("e", novo)
        linha = [troca, produto, *contas] if antes else [produto, *contas, troca]
        final = [("f~f1", novo + altura)] if varias else []
        return [("a", q), ("b", altura), *linha, *final]

    return {"titulo": "Ordem de leitura", "regioes": regioes}, esperado


def abrir(node, texto, trocar=False):
    pedido = {"arquivo": texto_para_folha(texto), "trocar": trocar}
    node.stdin.write(json.dumps(pedido) + "\n")
    node.stdin.flush()
    return json.loads(node.stdout.readline())


def pela_cli(texto):
    entrada = TextIOWrapper(BytesIO(texto.encode("utf-8")))
    saida = TextIOWrapper(BytesIO())
    with patch.object(sys, "stdin", entrada), patch.object(sys, "stdout", saida):
        codigo = cli.principal(["calcular", "-", "--prazo", "0"])
    if codigo:
        raise RuntimeError(saida.buffer.getvalue())
    return json.loads(saida.buffer.getvalue())


def leituras(resposta):
    return [(b["id"], b.get("valor"), b.get("unidade"), bool(b.get("erro")), bool(b.get("aviso")))
            for b in resposta["blocos"]]


def analisar(args, node):
    vias, tipos, falhas, amostras = Counter(), Counter(), Counter(), {}

    def conferir(via, visto, certo):
        vias[via] += 1
        if visto != certo:
            falhas[via] += 1
            amostras.setdefault(via, dict(caso=n, dados=dados, etapa=etapa, esperado=certo, obtido=visto))

    def conferir_curva(via, resposta, altura):
        grafico = next(b for b in resposta["blocos"] if b["id"] == "c")["grafico"]
        serie = grafico["series"][0]
        conferir(via + "-curva", [serie["y"][0], serie["y"][-1]], [17 * altura, 17 * altura + 1])

    for n, dados in enumerate(casos(args.quantidade, args.semente), 1):
        tipos[dados[0]] += 1
        modelo, esperado = folha(*dados)
        texto = folha_para_texto(modelo)
        inicial = texto
        for etapa in ("inicial", "reaberta", "aluno") if dados[-1] else ("inicial", "reaberta"):
            aluno = etapa == "aluno"
            altura = dados[6] + int(aluno)
            valores = esperado(altura)
            certo = [(i, None if v in (None, "erro") else str(v), None, v == "erro", False) for i, v in valores]
            if aluno:
                editada = abrir(node, inicial, trocar=True)
                texto = folha_para_texto(editada["gravar"])
                pedido = editada["pedido"]
                conferir("edicao", leituras(cli.calcular_regioes_latex(
                    pedido["regioes"], None, folha=pedido["opcoes"])), certo)

            tela = abrir(node, texto)
            conferir("ordemTS", tela["ordem"], [i for i, _ in valores])
            if dados[-1]:
                itens = {r["id"]: r for r in tela["pedido"]["regioes"]}
                conferir("campos", [itens["a"].get("campo"), itens["b"].get("campo"), itens["b"].get("escolha")],
                         ["livre", "lista", "Outra" if aluno else "Inicial"])
            for via in ("pedido", "aula"):
                pedido = tela[via]
                resposta = cli.calcular_regioes_latex(pedido["regioes"], None, folha=pedido["opcoes"])
                conferir(via, leituras(resposta), certo)
                if dados[0] == "curva":
                    conferir_curva(via, resposta, altura)
            memorial = cli.ler_texto(texto)
            for via, resposta in (("memorial", cli.calcular_memorial(memorial)), ("cli", pela_cli(texto))):
                conferir(via, leituras(resposta), certo)
                if dados[0] == "curva":
                    conferir_curva(via, resposta, altura)
            conferir("agente", leituras(servidor._resultados(memorial)), certo)
            texto = folha_para_texto(tela["gravar"])
    print(json.dumps(dict(semente=args.semente, raiz=str(args.raiz), folhas=tipos.total(), tipos=tipos,
                          verificacoes=vias, falhas=falhas, amostras=amostras), ensure_ascii=False, indent=2))
    return int(bool(falhas))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("quantidade", type=int, nargs="?", default=30)
    parser.add_argument("--semente", type=int, default=20261228)
    parser.add_argument("--raiz", type=Path, default=ARQUIVO.parents[3])
    args = parser.parse_args()
    args.raiz = args.raiz.resolve()
    sys.path.insert(0, str(args.raiz / "motor"))
    from mc_motor import cli
    from mc_motor.formato import folha_para_texto, texto_para_folha
    from mc_motor.mcp import servidor

    cmd = ["node", str(ARQUIVO.with_suffix(".mjs")), str(args.raiz)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8") as node:
        with patch.object(servidor, "PRAZO_PADRAO", None):
            status = analisar(args, node)
        node.stdin.close()
        sys.exit(node.wait() or status)
