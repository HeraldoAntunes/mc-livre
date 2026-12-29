# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Linha de comando: `mc-motor calcular memorial.mcl` devolve resultados e erros em JSON.

Com "-" no lugar do arquivo, lê o memorial da entrada padrão (é assim que a janela vai falar com o motor).
Saída: 0 calculou (mesmo com erro em alguma região); 1 arquivo inválido; 2 uso errado.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from . import VERSAO
from .mensagens import diz, frase, para_json
from .em_json import em_json
from .arquivo import ArquivoInvalido, ler_arquivo, ler_texto
from .calculo import Resultado, calcular_formulas, ler_opcoes, ordem_com_secoes, sem_pedido
from .prazo import PRAZO_PADRAO, Cancelado, MotorFalhou, Trabalhadores, calcular_com_prazo, trabalhar


def _posicao(bloco) -> dict | None:
    try:
        q = {"bloco": bloco, "pagina": int(bloco.atributos.get("pagina", "1")),
             "x": float(bloco.atributos["x"].replace(",", ".")), "y": float(bloco.atributos["y"].replace(",", "."))}
    except (KeyError, ValueError):
        return None
    # a linha da seção e quem está dentro dela (atributo secao=<id>)
    if bloco.tipo == "secao":
        q["id_secao"] = bloco.id
    elif bloco.atributos.get("secao"):
        q["secao"] = bloco.atributos["secao"]
    return q


# Mesmos espaços de String.trim() da janela, inclusive a marca U+FEFF.
_ESPACOS = "\t\n\v\f\r \u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"


def _participa(tipo: str, escrita: str) -> bool:
    """O título ancora a seção. Texto só entra pelos trechos de fórmula."""
    return tipo == "secao" or (tipo in ("formula", "grafico") and bool(escrita.strip(_ESPACOS)))


def _opcoes_do_pedido(r: dict) -> dict:
    """Mesmas escolhas explícitas de opcoesDoPedido na folha, inclusive campos do aluno."""
    op = {k: r[k] for k in ("casas", "notacao", "complexo", "angulo") if k in r}
    if "simbolico" in r or op:
        op.setdefault("notacao", "automatica")
    if r.get("simbolico") == "decimal":
        op["simbolico"] = "decimal"
    if "substituir" in r:
        op["substituir"] = r["substituir"]
    if r.get("desligada"):
        op["desligada"] = True
    extra = r.get("opcoes_extra", {})
    if extra.get("campo") in ("livre", "lista"):
        op["campo"] = extra["campo"]
        if extra["campo"] == "lista" and extra.get("opcoes"):
            op.update(opcoes=extra["opcoes"], escolha=extra.get("escolha", ""))
    return op


def _opcoes_da_folha(cabecalho: dict) -> dict:
    """Espelho de folhaDoPedido: cabeçalho antigo pode ter valores ainda não normalizados."""
    op = {"substituir": ler_opcoes(cabecalho).get("substituir", False)}
    try:
        # O editor usa Number() para cabeçalhos antigos, sem separadores
        # de dígitos de Python nem números escritos em outros alfabetos.
        s = str(cabecalho.get("casas", "")).strip(_ESPACOS)
        if s.isascii() and "_" not in s:
            casas = int(s, 0) if s[:2].lower() in ("0x", "0b", "0o") else float(s)
            if -6 <= casas <= 15 and casas == int(casas):
                op["casas"] = int(casas)
    except ValueError:
        pass
    if cabecalho.get("notacao") in ("fixa", "cientifica", "engenharia"):
        op["notacao"] = cabecalho["notacao"]
    if cabecalho.get("complexo") == "polar":
        op["complexo"] = "polar"
    if cabecalho.get("angulo") == "radiano":
        op["angulo"] = "radiano"
    return op


# As duas correções de abertura de arquivos antigos (arquivo.ts e textoLivre.ts).
_EXPOENTE_VAZIO = re.compile(r"\^\{\s*(?:\{\}|\\placeholder\{\})?\s*\^(?:\{((?:[^{}]|\{[^{}]*\})*)\}|([^\s{}\\]))\s*\}")
_FUNCOES = frozenset("sen sin cos tg tan cot cotg sec csc cossec senh sinh cosh tgh tanh asin arcsen acos arccos atan arctg ln log exp sqrt raiz".split())


def _ao_abrir(latex: str) -> str:
    while "^" in latex:
        novo = _EXPOENTE_VAZIO.sub(lambda m: "^{" + (m[1] if m[1] is not None else m[2]) + "}", latex)
        if novo == latex:
            break
        latex = novo
    return latex


def _era_texto(latex: str) -> bool:
    palavras = re.split(r"(?:\\[:,; ]|~)+", latex.strip())
    if palavras and not palavras[-1]:
        palavras.pop()
    if len(palavras) < 2 or not all(p.isalnum() for p in palavras):
        return False
    if len(palavras) == 2 and palavras[0] in _FUNCOES and not (palavras[1].isalpha() and len(palavras[1]) >= 5):
        return False
    if palavras[0].isdigit() and palavras[1] in _FUNCOES:
        return False
    return any(re.search(r"[^\W\d_]{2}", p) for p in palavras)


def _paginas(blocos):
    """A abertura elimina saltos maiores que mil páginas. Imagens e quebras também ocupam página."""
    numeros = {q["pagina"] for b in blocos if b.tipo in ("formula", "grafico", "texto", "imagem", "secao", "quebra")
               and (q := _posicao(b))}
    mapa, ultima, tirar = {}, 0, 0
    for pagina in sorted(numeros):
        if pagina - ultima > 1000:
            tirar += pagina - ultima - 1
        mapa[pagina] = pagina - tirar
        ultima = pagina
    return mapa


def pedido_do_memorial(memorial) -> dict:
    """O mesmo pedido de cálculo da janela a partir da mesma leitura de arquivo."""
    from dataclasses import replace
    from .formato import memorial_para_folha
    from .latex import texto_cru
    from .texto_formulas import formulas_do_texto, id_da_formula, PASSO_X_MM

    # O cálculo não precisa carregar imagens. Blocos sem posição recebem
    # diagnóstico próprio em calcular_memorial, como nas versões anteriores.
    validos = [b for b in memorial.blocos if b.tipo in ("formula", "grafico", "texto", "secao") and _posicao(b)]
    tela = memorial_para_folha(replace(memorial, blocos=validos), conferir_gravacao=False)
    folha = _opcoes_da_folha(tela["cabecalho_extra"])
    paginas = _paginas(memorial.blocos)
    regioes = tela["regioes"]
    ids_secoes = {r["id"] for r in regioes if r["tipo"] == "secao"}
    contas, secoes, trechos = [], [], []
    for r in regioes:
        tipo, escrita = r["tipo"], r["conteudo"]
        pos = {k: r[k] for k in ("id", "x", "y")}
        pos["pagina"] = paginas[r["pagina"]]
        if tipo == "secao":
            secoes.append(dict(pos, tipo="secao"))
            continue
        if r.get("secao") in ids_secoes:
            pos["secao"] = r["secao"]
        if tipo == "texto":
            for k, latex in enumerate(formulas_do_texto(escrita), 1):
                if _participa("formula", latex):
                    trecho = dict(pos, id=id_da_formula(r["id"], k), x=r["x"] + k * PASSO_X_MM, latex=latex)
                    if texto_cru(latex) is not None:
                        trecho["em_texto"] = True
                    trechos.append(trecho)
        elif _participa(tipo, escrita):
            item = dict(pos, **_opcoes_do_pedido(r))
            item["grafico" if tipo == "grafico" else "latex"] = escrita if tipo == "grafico" else _ao_abrir(escrita)
            contas.append(item)
    pedido = contas + secoes + trechos
    # A conversão de fórmulas antigas em texto só é permitida quando não
    # reordena as demais contas. A janela aplica a mesma verificação.
    livres = {r["id"] for r in contas if "latex" in r and _era_texto(r["latex"])}
    if livres:
        simples = [r for r in pedido if r["id"] not in livres]
        if [r for r in ordem_do_pedido(pedido) if r["id"] not in livres] == ordem_do_pedido(simples):
            pedido = simples
    return {"regioes": pedido, "folha": folha}


def ordem_do_pedido(regioes: list) -> list:
    """Janela, memorial e agente. Filtrar vazias antes de definir o começo das faixas."""
    blocos, secoes, vistos = [], [], set()
    for r in regioes:
        if not isinstance(r, dict) or not isinstance(r.get("id"), str):
            raise ValueError('cada região é {"id", "x", "y", "latex"} ou {"id", "x", "y", "grafico"}')
        secao = r.get("tipo") == "secao"
        if not secao:
            tipo = "grafico" if isinstance(r.get("grafico"), str) else "formula"
            escrita = r["grafico"] if tipo == "grafico" else r.get("latex")
            if not isinstance(escrita, str):
                raise ValueError('cada região é {"id", "x", "y", "latex"} ou {"id", "x", "y", "grafico"}')
            if not _participa(tipo, escrita):
                continue
            if r["id"] in vistos:
                raise ArquivoInvalido(f"região repetida: {r['id']}")
            vistos.add(r["id"])
        pos = {"bloco": r, "pagina": int(r.get("pagina", 1)), "x": float(r["x"]), "y": float(r["y"])}
        if secao:
            secoes.append(dict(pos, id_secao=r["id"]))
        else:
            if isinstance(r.get("secao"), str):
                pos["secao"] = r["secao"]
            blocos.append(pos)
    return [q["bloco"] for q in ordem_com_secoes(blocos + secoes) if not q.get("id_secao")]


def calcular_memorial(memorial, prazo: float | None = None, trabalhadores: Trabalhadores | None = None) -> dict:
    """Arquivo, agente e editor passam pelo mesmo cálculo, inclusive no campo de letras."""
    r = calcular_regioes_latex(**pedido_do_memorial(memorial), prazo=prazo, trabalhadores=trabalhadores)
    for b in r["blocos"]:
        for k in ("linear", "lido", "leitura"):
            b.pop(k, None)
    for b in memorial.blocos:
        if b.tipo in ("formula", "grafico") and _posicao(b) is None:
            r["blocos"].append(Resultado(b.id, b.conteudo, erro="região sem posição (x e y em mm)").como_dict())
            r["erros"] += 1
    return {**r, "versao_arquivo": memorial.versao, "titulo": memorial.cabecalho.get("titulo")}


OPCOES_DA_FOLHA = ("casas", "notacao", "substituir", "complexo", "angulo")
MAX_LINHA = 25 * 1024 * 1024
MAX_REGIOES = 10_000
def _com_partes(nome: str, erro: Exception) -> dict:
    """O erro do pedido e, ao lado, as partes com o código, para a tela traduzir."""
    partes = para_json(frase(erro))
    return {nome: str(erro), **({f"{nome}_partes": partes} if partes else {})}


# prova da rc.1 na VM, achado 4: dizer que são regiões demais e o limite (a página reconhece o começo do texto)
REGIOES_DEMAIS = diz("cli.regioes_demais", "regiões demais (o limite é 10.000)")


def valor_latex(valor: str | None, unidade: str | None = None) -> str | None:
    """O resultado em LaTeX, para o editor mostrar em 2D: vírgula decimal, potência de 10 e a unidade. Na notação de
    engenharia sem unidade o valor traz o prefixo depois de um espaço (`4,7 k`)."""
    if valor is None:
        return None
    valor, _, prefixo = valor.partition(" ")
    if prefixo and not unidade:
        unidade = prefixo
    mantissa, _, expoente = valor.partition("e")
    texto = mantissa.replace(",", "{,}")
    texto = f"{texto}\\cdot10^{{{int(expoente)}}}" if expoente else texto
    if unidade:
        from .escrita import unidade_latex
        from .linear import ler_unidade
        texto += "\\," + unidade_latex(ler_unidade(unidade))
    return texto


def fonte_da_constante(descricao: str) -> str:
    """A etiqueta do quadro: exata, CODATA 2022, IAU ou convenção (o que não é constante da natureza)."""
    if "convenção" in descricao:
        return "convenção"
    if "exata" in descricao:
        return "exata"
    if "IAU" in descricao:
        return "IAU 2015"
    return "CODATA 2022" if "CODATA" in descricao else ""


def listar_constantes() -> list:
    """Constantes embutidas para o quadro de constantes: LaTeX para inserir, descrição, área, fonte
    e o valor já formatado em LaTeX com a unidade (expoente e fração, como o resultado de uma fórmula)."""
    from .calculo import CONSTANTES_DESCRICAO, calcular_formulas
    from .escrita import expr_latex
    from .linear import Nome
    from .unidades import (CONSTANTES_AREAS, CONSTANTES_FISICAS, CONSTANTES_UNIDADE_QUADRO, INCERTEZA_PADRAO,
                           incerteza_relativa, natureza_da_constante, nome_por_dimensao)
    area_de = {n: a for a, nomes in CONSTANTES_AREAS.items() for n in nomes}
    nomes = list(CONSTANTES_DESCRICAO) + list(CONSTANTES_FISICAS)
    resultados = {r.id: r for r in calcular_formulas([(n, f"{n} = [{CONSTANTES_UNIDADE_QUADRO[n]}]" if n in CONSTANTES_UNIDADE_QUADRO else f"{n} =") for n in nomes])} if nomes else {}
    saida = []
    for n in nomes:
        fisica = n in CONSTANTES_FISICAS
        d = CONSTANTES_FISICAS[n][2] if fisica else CONSTANTES_DESCRICAO[n]
        r = resultados.get(n)
        fonte = fonte_da_constante(d)
        saida.append({"nome": n, "latex": expr_latex(Nome(n)), "descricao": d.split(" (")[0] if fisica else d,
                      "unidade": nome_por_dimensao(CONSTANTES_FISICAS[n][1]) if fisica else "",
                      "area": area_de.get(n, "Matemáticas"), "fonte": fonte,
                      "valor_latex": valor_latex(r.valor, r.unidade) if r and n not in ("i", "j") else
                      (f"\\mathrm{{{n}}}" if n in ("i", "j") else None)})
        if fisica:  # achado 20: exata, medida (com a incerteza padrão em SI), nominal ou convenção
            saida[-1]["natureza"] = natureza_da_constante(n)
            if n in INCERTEZA_PADRAO:
                saida[-1]["incerteza"] = f"{float(INCERTEZA_PADRAO[n]):.2g}"
                saida[-1]["incerteza_relativa"] = f"{incerteza_relativa(n):.2g}"
        else:
            saida[-1]["natureza"] = "exata"  # π, e, i, j
    return saida


def _nomes_da_folha(formulas) -> frozenset:
    """Os nomes que as fórmulas (LaTeX do editor) definem. A que não se lê não define nada."""
    from .latex import nomes_da_folha
    return nomes_da_folha(formulas if isinstance(formulas, list) else ())


def simplificar_latex(texto: str, folha: list | None = None) -> dict:
    """Botão "simplificar": LaTeX do editor -> LaTeX e linear simplificados. `folha`: as fórmulas da folha, que dizem que nomes
    têm valor da pessoa."""
    from .escrita import expr_latex, expr_linear, latex, linear
    from .latex import ler_expressao_latex, ler_latex
    from .simplificar import simplificar

    from .linear import ErroDeLeitura
    nomes = _nomes_da_folha(folha)
    try:
        arvore, formula = ler_expressao_latex(texto, nomes), False
    except ErroDeLeitura:
        arvore, formula = ler_latex(texto, nomes), True
    arvore = simplificar(arvore, nomes)
    if formula:
        return {"latex": latex(arvore), "linear": linear(arvore)}
    return {"latex": expr_latex(arvore), "linear": expr_linear(arvore)}


# a função escrita por extenso que tem desenho próprio: ao reabrir, ∫ ocupa mais altura que a palavra, e o que vinha embaixo descia
_POR_EXTENSO = re.compile(r"(?<![A-Za-z\\])(?:\\(?:operatorname|mathrm)\{)?(?:integral|sum|prod|root|abs)\}?\s*(?:\\left)?\s*\(")


def calcular_regioes_latex(regioes: list, prazo: float | None, trabalhadores: Trabalhadores | None = None,
                           folha: dict | None = None) -> dict:
    """Regiões vindas da janela: [{"id", "x", "y", "latex"}]. Cada LaTeX vira árvore e texto linear; a ordem
    vem da posição; o resultado de cada região volta também em LaTeX ("valor_latex"). Cada região pode trazer as
    opções `casas`, `notacao`, `substituir` e `desligada`; `folha` traz as da folha (casas, notacao, substituir)."""
    from .escrita import latex as escrever_latex, linear as escrever_linear
    from .latex import ler_latex, nome_definido, nomes_da_folha, texto_cru
    from .linear import ErroDeLeitura

    if not isinstance(regioes, list):
        raise ValueError("regiões inválidas")
    if len(regioes) > MAX_REGIOES:
        raise ValueError(REGIOES_DEMAIS)
    sem_leitura: dict = {}
    erros_de_leitura, lineares, opcoes, nomes_quebrados, corrigidos = {}, {}, {}, {}, {}
    da_folha = {k: v for k, v in folha.items() if k in OPCOES_DA_FOLHA} if isinstance(folha, dict) else {}
    itens = ordem_do_pedido(regioes)
    nomes = nomes_da_folha([r.get("latex") for r in itens])
    for r in itens:
        opcoes[r["id"]] = {**da_folha, **{k: r[k] for k in ("casas", "notacao", "substituir", "desligada",
                                                                "complexo", "angulo", "simbolico", "campo", "opcoes", "escolha") if k in r}}
        if isinstance(r.get("grafico"), str):
            lineares[r["id"]] = ("grafico", r["grafico"])
            continue
        if sem_pedido(r["latex"]) or r.get("desligada") is True:  # escrita livre; região desligada
            lineares[r["id"]] = r["latex"]
            if r.get("desligada") is not True and r["latex"].strip():  # não calcula nem leva erro; a tela só sublinha o que parece conta e não se lê
                try:
                    ler_latex(r["latex"], nomes, em_texto=r.get("em_texto") is True)
                except ErroDeLeitura as e:
                    sem_leitura[r["id"]] = frase(e)
            continue
        try:
            arvore = ler_latex(r["latex"], nomes, em_texto=r.get("em_texto") is True)
            lineares[r["id"]] = escrever_linear(arvore)
            if texto_cru(r["latex"]) is not None or _POR_EXTENSO.search(r["latex"]):
                corrigidos[r["id"]] = {"de": r["latex"], "latex": escrever_latex(arvore)}
        except ErroDeLeitura as e:
            erros_de_leitura[r["id"]] = frase(e)
            lineares[r["id"]] = None
            nomes_quebrados[r["id"]] = nome_definido(r["latex"])
    ordem = [r["id"] for r in itens]
    # região que o leitor não entendeu fica fora da conta, com o erro dela; se era uma definição, o nome deixa de valer
    pares = [(i, nomes_quebrados[i], "quebrada", {}) if nomes_quebrados.get(i) else
             (i, lineares[i][1], "grafico", opcoes[i]) if isinstance(lineares[i], tuple) else
             (i, lineares[i], "formula", opcoes[i]) for i in ordem
             if lineares[i] is not None or nomes_quebrados.get(i)]
    calc = calcular_formulas(pares) if prazo is None else calcular_com_prazo(pares, prazo, trabalhadores)
    por_id = {r.id: r.como_dict() for r in calc}
    saida = []
    for i in ordem:
        if i in erros_de_leitura:
            saida.append(Resultado(i, None, erro=erros_de_leitura[i]).como_dict())
        else:
            saida.append(por_id[i])
        saida[-1]["linear"] = lineares[i] if not isinstance(lineares[i], tuple) else None
        if i in sem_leitura:
            d = Resultado(i, None, erro=sem_leitura[i]).como_dict()
            saida[-1]["leitura"] = {"erro": d["erro"], "erro_partes": d.get("erro_partes")}
        if i in corrigidos:  # o texto que o motor não lia foi corrigido na tela, ou a função por extenso ganha o desenho dela
            saida[-1]["lido"] = corrigidos[i]
        # o motor já manda o LaTeX pronto (complexo e matriz); senão, monta do valor e da unidade
        saida[-1]["valor_latex"] = saida[-1].get("valor_latex") or valor_latex(saida[-1]["valor"],
                                                                               saida[-1].get("unidade"))
    return {"motor": VERSAO, "blocos": saida, "erros": sum(1 for b in saida if b["erro"]),
            "avisos": sum(1 for b in saida if b["aviso"])}


def servir(prazo: float) -> int:
    """Modo da janela: o motor fica aberto e conversa por linhas JSON na entrada e na saída padrão, sem
    porta nem rede. Pedido: {"id": n, "memorial": "<texto .mcl>"} ou, vindo do editor, {"id": n, "regioes":
    [{"id", "x", "y", "latex"}]}. Resposta: {"id": n, "resultado": {...}} ou
    {"id": n, "erro_arquivo": "..."}. Termina quando a entrada fecha.

    Cancelar (achado 14): a linha {"cancelar": n} chega durante o cálculo do pedido n e não tem resposta própria; o
    cálculo n responde {"id": n, "cancelado": true}. Um cancelar de outro pedido (já respondido) é ignorado."""
    import queue
    import threading

    trabalhadores = Trabalhadores()
    out = sys.stdout.buffer
    pedidos: queue.Queue = queue.Queue()
    em_andamento = [None]  # id do cálculo que está rodando

    def ler_entrada():
        # a entrada é lida à parte para o cancelar chegar com o cálculo em andamento
        for bruta in sys.stdin.buffer:
            # a busca da palavra é só o pré-filtro: sai da fila apenas o objeto {"cancelar": n} inteiro, no nível
            # principal e com n inteiro; um pedido comum com "cancelar" no título ou na fórmula segue para a resposta
            # (reauditoria, achado 8)
            if len(bruta) < 200 and b'"cancelar"' in bruta:
                try:
                    comando = json.loads(bruta.decode("utf-8"))
                except ValueError:
                    comando = None
                if (isinstance(comando, dict) and set(comando) == {"cancelar"}
                        and type(comando["cancelar"]) is int):
                    if comando["cancelar"] == em_andamento[0]:
                        trabalhadores.cancelar.set()
                    continue
            pedidos.put(bruta)
        pedidos.put(None)

    threading.Thread(target=ler_entrada, daemon=True).start()
    try:
        for linha in iter(pedidos.get, None):
            ident = None
            try:
                if len(linha) > MAX_LINHA:
                    raise ValueError("pedido grande demais")
                pedido = json.loads(linha.decode("utf-8"))
                if isinstance(pedido, dict) and pedido.get("catalogo") is True:  # autocompletar
                    from .catalogo import catalogo
                    out.write(json.dumps({"id": pedido.get("id"), "catalogo": list(catalogo())},
                                         ensure_ascii=False).encode("utf-8") + b"\n")
                    out.flush()
                    continue
                if isinstance(pedido, dict) and pedido.get("ajuda") is True:  # Ajuda → Funções prontas e Unidades
                    from .mcp.servidor import dados_funcoes, dados_unidades
                    out.write(json.dumps({"id": pedido.get("id"), "funcoes": dados_funcoes(),
                                          "unidades": dados_unidades()}, ensure_ascii=False).encode("utf-8") + b"\n")
                    out.flush()
                    continue
                if isinstance(pedido, dict) and pedido.get("constantes") is True:
                    out.write(json.dumps({"id": pedido.get("id"), "constantes": listar_constantes()},
                                         ensure_ascii=False).encode("utf-8") + b"\n")
                    out.flush()
                    continue
                if isinstance(pedido, dict) and ("abrir" in pedido or "salvar" in pedido):
                    from .formato import folha_para_texto, texto_para_folha
                    ident = pedido.get("id")
                    try:
                        if "abrir" in pedido:
                            if not isinstance(pedido["abrir"], str) or len(pedido["abrir"]) > MAX_LINHA:
                                raise ValueError("arquivo inválido")
                            resposta = {"id": ident, "folha": texto_para_folha(pedido["abrir"])}
                            motivo = para_json(resposta["folha"].get("motivo_somente_leitura"))
                            if motivo:  # à parte da folha, que volta inteira no salvar
                                resposta["motivo_partes"] = motivo
                        else:
                            if not isinstance(pedido["salvar"], dict):
                                raise ValueError("folha inválida")
                            resposta = {"id": ident, "texto": folha_para_texto(pedido["salvar"])}
                    except (ValueError, KeyError, TypeError, ArquivoInvalido) as e:
                        resposta = {"id": ident, **_com_partes("erro_arquivo", e)}
                    out.write(em_json(resposta).encode("utf-8") + b"\n")
                    out.flush()
                    continue
                if isinstance(pedido, dict) and isinstance(pedido.get("ia"), str):
                    from .mcp.janela_ia import atender  # menu IA da janela
                    resposta = {"id": pedido.get("id"), **atender(pedido["ia"], pedido.get("dados"))}
                    out.write(em_json(resposta).encode("utf-8") + b"\n")
                    out.flush()
                    continue
                if isinstance(pedido, dict) and isinstance(pedido.get("simplificar"), str):
                    from .calculo import ErroDeCalculo
                    from .linear import ErroDeLeitura
                    ident = pedido.get("id")
                    try:
                        resposta = {"id": ident, "resultado": simplificar_latex(pedido["simplificar"], pedido.get("folha"))}
                    except (ErroDeLeitura, ErroDeCalculo) as e:
                        resposta = {"id": ident, **_com_partes("erro", e)}
                    out.write(em_json(resposta).encode("utf-8") + b"\n")
                    out.flush()
                    continue
                if not isinstance(pedido, dict) or not (isinstance(pedido.get("memorial"), str) or "regioes" in pedido):
                    raise ValueError('o pedido é {"id": n, "memorial": "..."} ou {"id": n, "regioes": [...]}')
                ident = pedido.get("id")
                trabalhadores.cancelar.clear()
                em_andamento[0] = ident
                try:
                    if "regioes" in pedido:
                        resultado = calcular_regioes_latex(pedido["regioes"], prazo, trabalhadores, pedido.get("folha"))
                    else:
                        resultado = calcular_memorial(ler_texto(pedido["memorial"]), prazo, trabalhadores)
                    resposta = {"id": ident, "resultado": resultado}
                except Cancelado:
                    resposta = {"id": ident, "cancelado": True}
                finally:
                    em_andamento[0] = None
            except (ValueError, TypeError, KeyError, ArquivoInvalido, MotorFalhou) as e:
                resposta = {"id": ident, **_com_partes("erro_arquivo", e)}
            except Exception as e:  # noqa: BLE001 - o motor que cai deixa a folha sem calcular e sem salvar
                resposta = {"id": ident, "erro_arquivo": f"erro interno do motor ({type(e).__name__})"}
            out.write(em_json(resposta).encode("utf-8") + b"\n")
            out.flush()
    finally:
        trabalhadores.fechar()
    return 0


def _escrever(dados: dict) -> None:
    sys.stdout.buffer.write(em_json(dados, indent=2).encode("utf-8") + b"\n")


def principal(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="mc-motor", description="Motor de cálculo do MC Livre")
    sub = p.add_subparsers(dest="comando", required=True)
    c = sub.add_parser("calcular", help="calcula um memorial .mcl e devolve JSON")
    c.add_argument("arquivo", help='caminho do .mcl, ou "-" para ler da entrada padrão')
    c.add_argument("--prazo", type=float, default=PRAZO_PADRAO,
                   help=f"segundos por região (padrão {PRAZO_PADRAO:g}); 0 calcula sem prazo, no mesmo processo")
    sub.add_parser("trabalhador", help="uso interno: processo que calcula com prazo")
    sub.add_parser("mcp", help="servidor MCP por entrada e saída padrão (agente de IA; só a pasta escolhida)")
    fm = sub.add_parser("formatar", help="regrava um .mcl no texto canônico (gravação atômica)")
    fm.add_argument("arquivo")
    fm.add_argument("--saida", help="grava em outro arquivo, em vez de regravar o mesmo")
    s = sub.add_parser("servir", help="fica aberto e calcula pedidos em linhas JSON (usado pela janela)")
    s.add_argument("--prazo", type=float, default=PRAZO_PADRAO, help="segundos por região")
    try:
        args = p.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    if args.comando == "trabalhador":
        return trabalhar()
    if args.comando == "servir":
        return servir(args.prazo)
    if args.comando == "mcp":
        from .mcp.servidor import servir_mcp
        return servir_mcp()
    if args.comando == "formatar":
        from .formato import canonico, gravar_atomico
        try:
            texto = canonico(Path(args.arquivo).read_text(encoding="utf-8-sig"))
        except (ArquivoInvalido, OSError, UnicodeDecodeError) as e:
            _escrever({"motor": VERSAO, "erro_arquivo": str(e)})
            return 1
        gravar_atomico(args.saida or args.arquivo, texto)
        _escrever({"motor": VERSAO, "gravado": str(args.saida or args.arquivo)})
        return 0
    try:
        if args.arquivo == "-":
            memorial = ler_texto(sys.stdin.buffer.read().decode("utf-8-sig"))
        else:
            memorial = ler_arquivo(args.arquivo)
        resultado = calcular_memorial(memorial, args.prazo if args.prazo > 0 else None)
    except (ArquivoInvalido, OSError, UnicodeDecodeError) as e:
        _escrever({"motor": VERSAO, "erro_arquivo": str(e)})
        return 1
    _escrever(resultado)
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
