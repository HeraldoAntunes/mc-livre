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
import sys
from pathlib import Path

from . import VERSAO
from .arquivo import ArquivoInvalido, ler_arquivo, ler_texto
from .calculo import Resultado, calcular_formulas, ordem_com_secoes, sem_pedido
from .prazo import PRAZO_PADRAO, Cancelado, Trabalhadores, calcular_com_prazo, trabalhar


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


def calcular_memorial(memorial, prazo: float | None = None, trabalhadores: Trabalhadores | None = None) -> dict:
    """A ordem vem só da posição: a ordem dos blocos no arquivo é ignorada. Fórmula sem posição
    válida não calcula e recebe erro só nela."""
    formulas = [b for b in memorial.blocos if b.tipo in ("formula", "grafico")]
    # as fórmulas em linha dos textos entram na posição do texto (texto_formulas.py)
    nomes = _nomes_do_memorial(memorial.blocos)
    em_linha, erros_em_linha = _formulas_dos_textos(memorial.blocos, nomes)
    formulas += em_linha
    # a definição que o motor não entende não calcula, mas invalida o nome dela dali para baixo
    quebradas = {b.id: (nome, erro) for b, nome, erro in erros_em_linha if nome}
    formulas += [b for b, nome, _ in erros_em_linha if nome]
    for b in memorial.blocos:
        if b.tipo == "formula" and not b.conteudo.strip() and b.atributos.get("latex") and not b.opcoes.get("desligada"):
            if (q := _definicao_quebrada(b.atributos["latex"], nomes)) is not None:
                quebradas[b.id] = q
    secoes = [b for b in memorial.blocos if b.tipo == "secao"]  # só dão o lugar do conteúdo na ordem
    com_posicao = [q for q in map(_posicao, formulas + secoes) if q]
    ordem = [q["bloco"] for q in ordem_com_secoes(com_posicao) if q["bloco"].tipo != "secao"]
    # opções da folha no cabeçalho, as da região por cima
    da_folha = {k: memorial.cabecalho[k] for k in OPCOES_DA_FOLHA if k in memorial.cabecalho}
    pares = [(b.id, quebradas[b.id][0], "quebrada", {}) if b.id in quebradas else
             (b.id, b.conteudo, b.tipo, {**da_folha, **b.opcoes}) for b in ordem]
    calc = calcular_formulas(pares) if prazo is None else calcular_com_prazo(pares, prazo, trabalhadores)
    resultados = [Resultado(r.id, None, erro=quebradas[r.id][1]).como_dict() if r.id in quebradas else r.como_dict()
                  for r in calc]
    resultados += [Resultado(b.id, None, erro=e).como_dict() for b, nome, e in erros_em_linha if not nome]
    for b in formulas:
        if _posicao(b) is None:
            resultados.append(Resultado(b.id, b.conteudo, erro="região sem posição (x e y em mm)").como_dict())
    return {
        "motor": VERSAO,
        "versao_arquivo": memorial.versao,
        "titulo": memorial.cabecalho.get("titulo"),
        "blocos": resultados,
        "erros": sum(1 for r in resultados if r["erro"]),
        "avisos": sum(1 for r in resultados if r["aviso"]),
    }


def _nomes_do_memorial(blocos) -> frozenset:
    """Os nomes que a folha define, nas fórmulas e no meio dos textos: com d e dt entre eles, d/dt é uma divisão."""
    from .latex import nomes_da_folha
    from .linear import nome_definido
    from .texto_formulas import blocos_do_texto
    latex = [b.atributos.get("latex") for b in blocos if b.tipo == "formula" and not b.conteudo.strip()]
    latex += [t for b in blocos if b.tipo == "texto" for _bloco, t in blocos_do_texto(b)]
    return nomes_da_folha(latex) | {n for b in blocos if b.tipo == "formula" and (n := nome_definido(b.conteudo))}


def _definicao_quebrada(latex: str, nomes=frozenset()) -> tuple[str, str] | None:
    """(nome, motivo) de uma definição do editor que o leitor não entende; None para o resto."""
    from .latex import ler_latex, nome_definido
    from .linear import ErroDeLeitura
    try:
        ler_latex(latex, nomes)
    except ErroDeLeitura as e:
        nome = nome_definido(latex)
        return (nome, str(e)) if nome else None
    return None


def _formulas_dos_textos(blocos, nomes=frozenset()) -> tuple[list, list]:
    """os blocos de fórmula das fórmulas em linha dos textos, já em texto linear, e os erros de leitura (bloco, nome
    que a fórmula queria definir e motivo) das que o leitor não entendeu (essas não calculam, como na janela)."""
    from .escrita import linear as escrever_linear
    from .latex import ler_latex, nome_definido
    from .linear import ErroDeLeitura
    from .texto_formulas import blocos_do_texto

    saida, erros = [], []
    for t in blocos:
        if t.tipo != "texto":
            continue
        for bloco, latex in blocos_do_texto(t):
            try:
                bloco.conteudo = latex if sem_pedido(latex) else escrever_linear(ler_latex(latex, nomes))
            except ErroDeLeitura as e:
                erros.append((bloco, nome_definido(latex), str(e)))
                continue
            saida.append(bloco)
    return saida, erros


OPCOES_DA_FOLHA = ("casas", "notacao", "substituir", "complexo", "angulo")
MAX_LINHA = 25 * 1024 * 1024
MAX_REGIOES = 10_000
# prova da rc.1 na VM, achado 4: dizer que são regiões demais e o limite (a página reconhece o começo do texto)
REGIOES_DEMAIS = "regiões demais (o limite é 10.000)"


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
    blocos, erros_de_leitura, lineares, opcoes, nomes_quebrados, corrigidos = [], {}, {}, {}, {}, {}
    da_folha = {k: v for k, v in folha.items() if k in OPCOES_DA_FOLHA} if isinstance(folha, dict) else {}
    nomes = nomes_da_folha([r.get("latex") for r in regioes if isinstance(r, dict)])
    def lugar(r: dict) -> dict:
        q = {"bloco": r["id"], "pagina": int(r.get("pagina", 1)), "x": float(r["x"]), "y": float(r["y"])}
        if isinstance(r.get("secao"), str):  # região dentro de uma seção
            q["secao"] = r["secao"]
        return q

    secoes = []
    for r in regioes:
        if isinstance(r, dict) and r.get("tipo") == "secao" and isinstance(r.get("id"), str):
            # a linha da seção só dá o lugar do conteúdo na ordem; não calcula nem devolve bloco
            secoes.append({**lugar(r), "id_secao": r["id"]})
            continue
        if isinstance(r, dict) and isinstance(r.get("id"), str):
            opcoes[r["id"]] = {**da_folha, **{k: r[k] for k in ("casas", "notacao", "substituir", "desligada",
                                                                     "complexo", "angulo", "simbolico", "campo", "opcoes", "escolha") if k in r}}
        if isinstance(r, dict) and isinstance(r.get("grafico"), str) and isinstance(r.get("id"), str):
            if r["id"] in lineares:
                raise ValueError(f"região repetida: {r['id']}")
            lineares[r["id"]] = ("grafico", r["grafico"])
            blocos.append(lugar(r))
            continue
        if not isinstance(r, dict) or not isinstance(r.get("latex"), str) or not isinstance(r.get("id"), str):
            raise ValueError('cada região é {"id", "x", "y", "latex"} ou {"id", "x", "y", "grafico"}')
        if r["id"] in lineares:
            raise ValueError(f"região repetida: {r['id']}")
        if sem_pedido(r["latex"]) or r.get("desligada") is True:  # escrita livre; região desligada
            lineares[r["id"]] = r["latex"]
            blocos.append(lugar(r))
            continue
        try:
            arvore = ler_latex(r["latex"], nomes)
            lineares[r["id"]] = escrever_linear(arvore)
            if texto_cru(r["latex"]) is not None:
                corrigidos[r["id"]] = {"de": r["latex"], "latex": escrever_latex(arvore)}
        except ErroDeLeitura as e:
            erros_de_leitura[r["id"]] = str(e)
            lineares[r["id"]] = None
            nomes_quebrados[r["id"]] = nome_definido(r["latex"])
        blocos.append(lugar(r))
    ordem = [q["bloco"] for q in ordem_com_secoes(blocos + secoes) if not q.get("id_secao")]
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
        if i in corrigidos:  # o texto que o motor não lia foi corrigido na tela, e pode virar fórmula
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
                        else:
                            if not isinstance(pedido["salvar"], dict):
                                raise ValueError("folha inválida")
                            resposta = {"id": ident, "texto": folha_para_texto(pedido["salvar"])}
                    except (ValueError, KeyError, TypeError, ArquivoInvalido) as e:
                        resposta = {"id": ident, "erro_arquivo": str(e)}
                    out.write(json.dumps(resposta, ensure_ascii=False).encode("utf-8") + b"\n")
                    out.flush()
                    continue
                if isinstance(pedido, dict) and isinstance(pedido.get("ia"), str):
                    from .mcp.janela_ia import atender  # menu IA da janela
                    resposta = {"id": pedido.get("id"), **atender(pedido["ia"], pedido.get("dados"))}
                    out.write(json.dumps(resposta, ensure_ascii=False).encode("utf-8") + b"\n")
                    out.flush()
                    continue
                if isinstance(pedido, dict) and isinstance(pedido.get("simplificar"), str):
                    from .calculo import ErroDeCalculo
                    from .linear import ErroDeLeitura
                    ident = pedido.get("id")
                    try:
                        resposta = {"id": ident, "resultado": simplificar_latex(pedido["simplificar"], pedido.get("folha"))}
                    except (ErroDeLeitura, ErroDeCalculo) as e:
                        resposta = {"id": ident, "erro": str(e)}
                    out.write(json.dumps(resposta, ensure_ascii=False).encode("utf-8") + b"\n")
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
            except (ValueError, TypeError, KeyError, ArquivoInvalido) as e:
                resposta = {"id": ident, "erro_arquivo": str(e)}
            except Exception as e:  # noqa: BLE001 - o motor que cai deixa a folha sem calcular e sem salvar
                resposta = {"id": ident, "erro_arquivo": f"erro interno do motor ({type(e).__name__})"}
            out.write(json.dumps(resposta, ensure_ascii=False).encode("utf-8") + b"\n")
            out.flush()
    finally:
        trabalhadores.fechar()
    return 0


def _escrever(dados: dict) -> None:
    sys.stdout.buffer.write(json.dumps(dados, ensure_ascii=False, indent=2).encode("utf-8") + b"\n")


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
    except (ArquivoInvalido, OSError, UnicodeDecodeError) as e:
        _escrever({"motor": VERSAO, "erro_arquivo": str(e)})
        return 1
    _escrever(calcular_memorial(memorial, args.prazo if args.prazo > 0 else None))
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
