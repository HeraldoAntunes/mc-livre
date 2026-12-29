# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Na raiz: motor/.venv/Scripts/python.exe -I -B -X utf8 web/testes/apoio/ordem-motor.py

Aceita o número de folhas sorteadas além das dirigidas. Em cópia da rc.4, --referencia
dispensa só a comparação com funções ainda inexistentes. Inversão sempre reprova.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys

ARQUIVO = Path(__file__).resolve()
sys.path.insert(0, str(ARQUIVO.parents[3] / "motor"))
from mc_motor.calculo import ordem_com_secoes
from mc_motor.cli import calcular_regioes_latex

SEMENTE = 20261228


def ordem(itens):
    # cli.calcular_regioes_latex põe as seções depois dos demais blocos e lê sua posição.
    blocos = [i for i in itens if i.get("tipo") != "secao"]
    secoes = [dict(i, id_secao=i["id"]) for i in itens if i.get("tipo") == "secao"]
    return [i["id"] for i in ordem_com_secoes(blocos + secoes) if "id_secao" not in i]


def analisar(quantidade, referencia):
    cmd = ["node", str(ARQUIVO.with_suffix(".mjs")), str(quantidade), str(SEMENTE)]
    if referencia:
        cmd.append("--referencia")
    folhas = controles = recusas = erros = 0
    operacoes, inversoes, por_tipo, recusadas = Counter(), Counter(), Counter(), Counter()
    amostras, valores = {}, {}
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, encoding="utf-8") as gerador:
        for linha in gerador.stdout:
            caso = json.loads(linha)
            folhas += 1
            nome, estados = caso["nome"], caso["estados"]
            por_tipo[caso["tipo"]] += 1
            controles += caso["controle"]
            if caso["recusada"]:
                recusas += 1
                recusadas[caso["tipo"]] += 1
                if caso["controle"]:
                    erros += 1
                    amostras[nome] = "seção comum recusada"
            ordens = {}
            for etapa, estado in estados.items():
                ids = ordens[etapa] = ordem(estado["itens"])
                if len(set(ids)) != len(ids) or (not referencia and estado["ordem"] != ids):
                    erros += 1
                    amostras.setdefault("projecao", [nome, etapa, ids, estado["ordem"]])
                if nome == "ordem-legenda" and etapa in ("inicio", "criar", "recolher", "abrir", "abrirComRecuo"):
                    resposta = calcular_regioes_latex(estado["itens"], None)
                    valores[etapa] = next(b["numero"] for b in resposta["blocos"] if b["id"] == "d")
                    if valores[etapa] != 21 or resposta["erros"] or resposta["avisos"]:
                        erros += 1
            for origem, etapa in caso["passos"]:
                operacoes[etapa] += 1
                a, b = ordens[origem], ordens[etapa]
                # Inserir e apagar podem mudar o conjunto. A sequência de quem ficou é invariante.
                if [i for i in a if i in b] != [i for i in b if i in a]:
                    inversoes[etapa] += 1
                    amostras.setdefault(etapa, [nome, caso["tipo"], caso["selecao"], a, b])
        if gerador.wait():
            raise RuntimeError("Falha ao gerar as folhas no modelo")
    if folhas != quantidade + 10 or controles != 7 or "inicio" not in valores:
        raise RuntimeError("Bateria incompleta")
    print(json.dumps(dict(semente=SEMENTE, referencia=referencia, folhas=folhas, porTipo=por_tipo,
                          controles=controles, recusas=recusas, recusadasPorTipo=recusadas,
                          operacoes=operacoes, passos=operacoes.total(), inversoes=inversoes.total(),
                          porOperacao=inversoes, outrosErros=erros, ordemLegenda=valores, amostras=amostras),
                     ensure_ascii=False, indent=2))
    return int(bool(inversoes or erros))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("quantidade", nargs="?", type=int, default=1000)
    parser.add_argument("--referencia", action="store_true")
    args = parser.parse_args()
    sys.exit(analisar(args.quantidade, args.referencia))
