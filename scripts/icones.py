# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""ícones próprios do MC Livre e a folha de conferência `docs/icones.html`.

Desenhados aqui, do zero: grade de 24 × 24, um traço só de 2 px, pontas e cantos arredondados, sem preenchimento,
cor `currentColor` (segue o tema). Um arquivo por ícone em `web/icones/`. Nada copiado de outro programa.
Rodar: `python -I -X utf8 scripts/icones.py` (reescreve os SVG e a folha; a saída é sempre a mesma).
"""
from __future__ import annotations

import html
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PASTA = RAIZ / "web" / "icones"
FOLHA = RAIZ / "docs" / "icones.html"

CABECALHO = ("<!-- MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE) -->\n"
             "<!-- SPDX-FileCopyrightText: 2026 Heraldo Antunes -->\n"
             "<!-- SPDX-License-Identifier: MIT -->\n")

PAGINA = "M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8zM14 3v5h5"


def p(d: str) -> str:
    return f'<path d="{d}"/>'


def c(cx, cy, r) -> str:
    return f'<circle cx="{cx}" cy="{cy}" r="{r}"/>'


def r(x, y, w, h, rx=2) -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/>'


# (grupo, nome do arquivo, rótulo, o que o desenho mostra, elementos)
ICONES = [
    ("Arquivo", "novo", "Novo", "folha com canto dobrado e um +", [p(PAGINA), p("M12 11v6M9 14h6")]),
    ("Arquivo", "abrir", "Abrir", "pasta aberta", [p("M3 19V6a1 1 0 0 1 1-1h5l2 2h7a1 1 0 0 1 1 1v3"), p("M3 19l3-8h15l-3 8z")]),
    ("Arquivo", "salvar", "Salvar", "folha com seta para baixo (sem disquete)", [p(PAGINA), p("M12 10v7M9 14l3 3 3-3")]),
    ("Arquivo", "imprimir", "Imprimir", "impressora simples",
     [p("M7 9V3h10v6"), p("M7 17H5a2 2 0 0 1-2-2v-4a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2h-2"), r(7, 14, 10, 7, 1)]),
    ("Arquivo", "exportar-pdf", "Exportar PDF", "folha com a sigla PDF em traço",
     [p("M14 3H7a2 2 0 0 0-2 2v6M19 11V8l-5-5M14 3v5h5M5 21h14"),
      p("M5 18v-5h1.5a1.5 1.5 0 0 1 0 3H5M10 13v5h1a2 2 0 0 0 2-2v-1a2 2 0 0 0-2-2zM16 18v-5h3M16 15.5h2.5")]),
    ("Editar", "desfazer", "Desfazer", "seta curva para a esquerda", [p("M9 14L4 9l5-5"), p("M4 9h10a6 6 0 0 1 0 12h-3")]),
    ("Editar", "refazer", "Refazer", "seta curva para a direita", [p("M15 14l5-5-5-5"), p("M20 9H10a6 6 0 0 0 0 12h3")]),
    ("Editar", "recortar", "Recortar", "tesoura", [c(6, 18, 3), c(18, 18, 3), p("M8.1 15.9L18 4M15.9 15.9L6 4")]),
    ("Editar", "copiar", "Copiar", "duas folhas", [r(9, 9, 12, 12), p("M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1")]),
    ("Editar", "colar", "Colar", "prancheta", [p("M9 4H6a1 1 0 0 0-1 1v15a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V5a1 1 0 0 0-1-1h-3"), r(9, 2, 6, 4, 1)]),
    ("Editar", "copiar-imagem", "Copiar como imagem", "moldura de foto com uma fração pequena dentro",
     [r(3, 3, 18, 18), p("M11 6.5l1.2-1v4.5M8.5 12h7"), p("M10.3 15a1.6 1.6 0 1 1 2.8 1.1L10.3 19h3.4")]),
    ("Editar", "procurar", "Procurar", "lupa", [c(11, 11, 7), p("M20 20l-4-4")]),
    # alinhar e distribuir (barras encostadas numa linha-guia; desenho nosso)
    ("Editar", "alinhar-esquerda", "Alinhar à esquerda", "linha à esquerda com duas barras encostadas",
     [p("M4 3v18"), r(7, 6, 13, 4, 1), r(7, 14, 8, 4, 1)]),
    ("Editar", "alinhar-direita", "Alinhar à direita", "linha à direita com duas barras encostadas",
     [p("M20 3v18"), r(4, 6, 13, 4, 1), r(9, 14, 8, 4, 1)]),
    ("Editar", "alinhar-topo", "Alinhar ao topo", "linha em cima com duas barras penduradas",
     [p("M3 4h18"), r(6, 7, 4, 13, 1), r(14, 7, 4, 8, 1)]),
    ("Editar", "alinhar-base", "Alinhar pela base", "linha embaixo com duas barras apoiadas",
     [p("M3 20h18"), r(6, 4, 4, 13, 1), r(14, 9, 4, 8, 1)]),
    ("Editar", "centralizar-h", "Centralizar na horizontal", "duas barras centradas numa linha vertical",
     [p("M12 3v3M12 10v4M12 18v3"), r(5, 6, 14, 4, 1), r(8, 14, 8, 4, 1)]),
    ("Editar", "centralizar-v", "Centralizar na vertical", "duas barras centradas numa linha horizontal",
     [p("M3 12h3M10 12h4M18 12h3"), r(6, 5, 4, 14, 1), r(14, 8, 4, 8, 1)]),
    ("Editar", "distribuir-v", "Distribuir na vertical", "três barras com o mesmo vão, uma sobre a outra",
     [p("M3 3h18M3 21h18"), r(7, 6, 10, 2.5, 1), r(7, 10.75, 10, 2.5, 1), r(7, 15.5, 10, 2.5, 1)]),
    ("Editar", "distribuir-h", "Distribuir na horizontal", "três barras com o mesmo vão, lado a lado",
     [p("M3 3v18M21 3v18"), r(6, 7, 2.5, 10, 1), r(10.75, 7, 2.5, 10, 1), r(15.5, 7, 2.5, 10, 1)]),
    ("Inserir", "formula", "Fórmula", "fração a/b em traço",
     [p("M5 12h14"), c(12, 7, 2), p("M14 5v4M10 14v6"), c(12, 18, 2)]),
    ("Inserir", "texto", "Texto", "letra T com linhas", [p("M4 5h10M9 5v14"), p("M15 11h5M15 15h5M15 19h5")]),
    ("Inserir", "imagem", "Imagem", "moldura com montanha e sol", [r(3, 4, 18, 16), c(8.5, 9.5, 1.5), p("M21 16l-5-5L5 20")]),
    ("Inserir", "grafico", "Gráfico", "eixos com uma curva", [p("M4 3v17h17"), p("M7 16c3-8 6-9 12-11")]),
    ("Inserir", "quebra-pagina", "Quebra de página", "duas folhas com tracejado entre elas",
     [p("M6 3v5h12V3"), p("M6 21v-5h12v5"), p("M3 12h2M8 12h2M14 12h2M19 12h2")]),
    # seções recolhíveis (desenho nosso: colchete com linhas, seta de abrir e fechar, cadeado)
    ("Inserir", "secao", "Seção", "seta para baixo sobre um colchete com três linhas",
     [p("M3 4l3 3 3-3"), p("M12 5h9"), p("M5 11v9h2"), p("M11 13h10M11 18h7")]),
    ("Inserir", "seta-aberta", "Seção aberta", "seta para baixo", [p("M6 9l6 6 6-6")]),
    ("Inserir", "seta-fechada", "Seção fechada", "seta para a direita", [p("M9 6l6 6-6 6")]),
    ("Inserir", "cadeado", "Trancar a seção", "cadeado fechado", [r(5, 11, 14, 10, 2), p("M8 11V7a4 4 0 0 1 8 0v4")]),
    # barrinha do texto (letras e marcas em traço único, desenho nosso)
    ("Texto", "negrito", "Negrito", "letra B de traço grosso",
     [p("M7 4h6a4 4 0 0 1 0 8H7zM7 12h7a4 4 0 0 1 0 8H7z")]),
    ("Texto", "italico", "Itálico", "letra I inclinada com as serifas", [p("M10 4h8M6 20h8M15 4L9 20")]),
    ("Texto", "sublinhado", "Sublinhado", "letra U com um traço embaixo", [p("M7 4v6a5 5 0 0 0 10 0V4"), p("M5 21h14")]),
    ("Texto", "cor-texto", "Cor do texto", "letra A sobre uma faixa", [p("M6 16L12 3l6 13M8.3 11h7.4"), p("M4 21h16")]),
    ("Texto", "tamanho-texto", "Tamanho do texto", "letra T grande e t pequeno",
     [p("M3 5h11M8.5 5v14"), p("M14 12h7M17.5 12v7")]),
    ("Texto", "titulo-1", "Título 1", "letra T com o número 1", [p("M3 5h10M8 5v14"), p("M16 9l3-2v12")]),
    ("Texto", "titulo-2", "Título 2", "letra T com o número 2", [p("M3 5h10M8 5v14"), p("M15 9a2.5 2.5 0 0 1 5 0c0 2-5 6-5 10h5")]),
    ("Texto", "titulo-3", "Título 3", "letra T com o número 3",
     [p("M3 5h10M8 5v14"), p("M15 7h5l-3 4a3 3 0 1 1-2.5 5.5")]),
    ("Texto", "paragrafo", "Parágrafo", "linhas de texto corrido", [p("M4 6h16M4 11h16M4 16h10")]),
    ("Texto", "lista", "Lista com marcadores", "três pontos com linhas",
     [c(5, 6, 1), c(5, 12, 1), c(5, 18, 1), p("M10 6h10M10 12h10M10 18h10")]),
    ("Texto", "lista-numerada", "Lista numerada", "números 1 e 2 com linhas",
     [p("M4 5l2-1v5"), p("M4 14a1.5 1.5 0 0 1 3 0c0 1-3 3-3 5h3"), p("M10 6h10M10 12h10M10 18h10")]),
    ("Texto", "texto-esquerda", "Alinhar o texto à esquerda", "linhas encostadas à esquerda", [p("M4 6h16M4 10h10M4 14h16M4 18h10")]),
    ("Texto", "texto-centro", "Centralizar o texto", "linhas centradas", [p("M4 6h16M7 10h10M4 14h16M7 18h10")]),
    ("Texto", "texto-direita", "Alinhar o texto à direita", "linhas encostadas à direita", [p("M4 6h16M10 10h10M4 14h16M10 18h10")]),
    ("Texto", "texto-justificado", "Justificar o texto", "linhas da mesma largura", [p("M4 6h16M4 10h16M4 14h16M4 18h16")]),
    # editar o cabeçalho e o rodapé na própria página
    ("Texto", "campo", "Inserir campo", "um par de chaves com um ponto no meio",
     [p("M8 4H7a2 2 0 0 0-2 2v4l-2 2 2 2v4a2 2 0 0 0 2 2h1"), p("M16 4h1a2 2 0 0 1 2 2v4l2 2-2 2v4a2 2 0 0 1-2 2h-1"), c(12, 12, 1)]),
    ("Texto", "remover-faixa", "Remover cabeçalho ou rodapé", "folha com a faixa de cima separada e um X embaixo",
     [r(4, 3, 16, 18), p("M4 8h16"), p("M9.5 12.5l5 5M14.5 12.5l-5 5")]),
    ("Fórmula", "fracao", "Fração", "dois espaços com a barra no meio", [p("M5 12h14"), r(9, 3, 6, 5, 1), r(9, 16, 6, 5, 1)]),
    ("Fórmula", "potencia", "Potência", "base com o espaço do expoente em cima", [r(4, 10, 9, 10, 1), r(15, 4, 5, 5, 1)]),
    ("Fórmula", "subscrito", "Subscrito", "nome com o espaço do índice embaixo", [r(4, 4, 9, 10, 1), r(15, 15, 5, 5, 1)]),
    ("Fórmula", "raiz", "Raiz", "sinal de raiz", [p("M3 13h3l3 7 5-16h7")]),
    ("Fórmula", "somatorio", "Somatório", "Σ em traço", [p("M18 5H6l6 7-6 7h12")]),
    ("Fórmula", "produtorio", "Produtório", "Π em traço", [p("M5 5h14M8 5v14M16 5v14")]),
    ("Fórmula", "parenteses", "Parênteses", "par de parênteses", [p("M9 4c-3 4-3 12 0 16"), p("M15 4c3 4 3 12 0 16")]),
    ("Inserir", "tabela", "Tabela de dados", "quadro com a linha do título cheia e duas colunas",
     [r(3, 4, 18, 16), p("M3 9h18M12 9v11M3 14.5h18M6 6.5h3M15 6.5h3")]),
    ("Inserir", "campo-aluno", "Campo do aluno", "caixa de preencher com o cursor dentro", [r(3, 7, 18, 10), p("M7 10v4M11 12h6")]),
    # matriz (colchetes com quatro pontos) e o → simbólico (seta sobre um x)
    ("Fórmula", "matriz", "Matriz", "colchetes com quatro pontos dentro",
     [p("M7 4H4v16h3M17 4h3v16h-3"), p("M9 9h.01M15 9h.01M9 15h.01M15 15h.01")]),
    ("Fórmula", "simbolico", "Resultado simbólico", "seta para a direita seguida de um x",
     [p("M3 12h9M9 8l3 4-3 4"), p("M15 8l6 8M21 8l-6 8")]),
    ("Fórmula", "gregas", "Letras gregas", "α em traço",
     [p("M18 7c-1.5 6-3.5 12-7.5 12A4.5 4.5 0 0 1 6 14.5C6 11.5 8 9 10.5 9c3 0 4.5 5 7.5 10")]),
    ("Fórmula", "unidades", "Unidades", "régua curta com a letra m",
     [r(2, 14, 20, 6, 1), p("M6 14v3M10 14v2M14 14v3M18 14v2"), p("M7 11V6M7 7.5a2 2 0 0 1 4 0V11M11 7.5a2 2 0 0 1 4 0V11")]),
    ("Fórmula", "simplificar", "Simplificar", "linha longa virando curta, com seta", [p("M4 6h16"), p("M12 9v6M9.5 12.5L12 15l2.5-2.5"), p("M8 19h8")]),
    ("Fórmula", "recalcular", "Recalcular", "seta circular com = no meio", [p("M20 12a8 8 0 1 1-2.3-5.6"), p("M20 3.5V8h-4.5"), p("M9 10.5h6M9 13.5h6")]),
    ("IA", "agente", "Agente de IA", "balão de conversa com uma faísca",
     [p("M21 12a8 8 0 0 1-11.6 7.1L4 20.5l1.4-4.8A8 8 0 1 1 21 12z"), p("M13 7.5l.9 2.6 2.6.9-2.6.9-.9 2.6-.9-2.6-2.6-.9 2.6-.9z")]),
    ("IA", "mudancas-agente", "Mudanças do agente", "balão com um relógio pequeno (histórico)",
     [p("M12 4.3A7 7 0 0 0 3.6 14.2L3 18l3.8-.9"), c(16.5, 15.5, 5), p("M16.5 13v2.5l1.8 1.2")]),
    ("Exibir", "grade", "Grade", "quadriculado", [r(3, 3, 18, 18), p("M3 9h18M3 15h18M9 3v18M15 3v18")]),
    ("Exibir", "zoom", "Zoom", "lupa com +", [c(11, 11, 7), p("M20 20l-4-4"), p("M11 8v6M8 11h6")]),
    # barra arrumada
    ("Exibir", "reduzir", "Diminuir", "lupa com −", [c(11, 11, 7), p("M20 20l-4-4"), p("M8 11h6")]),
    ("Fórmula", "constantes", "Constantes", "ficha com a letra c e um ponto no índice",
     [r(3, 4, 18, 16), p("M13.5 9.5a3 3 0 1 0 0 5"), c(16.5, 15.5, 0.6)]),
    ("Arquivo", "configurar-pagina", "Configurar página", "folha com as margens marcadas",
     [p(PAGINA), p("M8 9h3M8 13h8M8 17h8")]),
    ("Exibir", "projetor", "Modo projetor", "tela grande", [r(2, 3, 20, 13, 1), p("M12 16v4M8 21h8")]),
    ("Exibir", "paleta", "Paleta de funções", "painel com botões em grade",
     [r(3, 3, 18, 18), p("M3 8h18"), p("M7.5 12.5h3M13.5 12.5h3M7.5 16.5h3M13.5 16.5h3")]),
    ("Exibir", "nivel", "Nível básico ou completo", "degraus", [p("M3 20h5v-5h5v-5h5V5h3")]),
    ("Ajuda", "ajuda", "Ajuda", "ponto de interrogação",
     [c(12, 12, 9), p("M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6V14"), p("M12 17.5v.01")]),
    ("Ajuda", "sobre", "Sobre", "letra i", [c(12, 12, 9), p("M12 11v6"), p("M12 7.5v.01")]),
    # estilo da interface, estado do documento (Profissional) e a Aula
    ("Exibir", "estilo", "Estilo da interface", "janela com uma coluna à esquerda", [r(3, 4, 18, 16), p("M9 4v16")]),
    ("Documento", "salvo", "Salvo", "folha com um tique", [p(PAGINA), p("M9 15l2 2 4-4")]),
    ("Documento", "pendente", "Alterações pendentes", "lápis", [p("M4 20h4L19 9l-4-4L4 16z"), p("M13 7l4 4")]),
    ("Documento", "calculando", "Calculando", "ampulheta",
     [p("M7 3h10M7 21h10"), p("M8 3c0 5 8 5 8 9s-8 4-8 9M16 3c0 5-8 5-8 9s8 4 8 9")]),
    ("Documento", "erro", "Erro", "triângulo com exclamação", [p("M12 3L2 20h20z"), p("M12 9v5M12 17h.01")]),
    ("Aula", "anterior", "Etapa anterior", "seta para a esquerda", [p("M15 6l-6 6 6 6")]),
    ("Aula", "proxima", "Próxima etapa", "seta para a direita", [p("M9 6l6 6-6 6")]),
    ("Aula", "substituicao", "Mostrar substituição", "olho aberto",
     [p("M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"), c(12, 12, 3)]),
    ("Aula", "sair-aula", "Sair da aula", "porta com seta para fora",
     [p("M14 4h5a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1h-5"), p("M10 8l-4 4 4 4M6 12h10")]),
    ("Cursor", "cursor-criar", "Cursor: clique para criar região", "cruz com o centro aberto", [p("M12 3v6M12 15v6M3 12h6M15 12h6")]),
    ("Cursor", "cursor-arrastar", "Cursor: arrastar região", "setas para os quatro lados",
     [p("M12 3v18M3 12h18"), p("M9 6l3-3 3 3M9 18l3 3 3-3M6 9l-3 3 3 3M18 9l3 3-3 3")]),
    ("Cursor", "cursor-encaixe", "Cursor: encaixe na grade", "seta com os pontos da grade",
     [p("M5 3l13 7-6 1.5L9 18z"), p("M16 16h.01M20 16h.01M16 20h.01M20 20h.01")]),
]


def svg(rotulo: str, elementos: list) -> str:
    return (CABECALHO + '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" '
            'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            f"<title>{html.escape(rotulo)}</title>{''.join(elementos)}</svg>\n")


def folha() -> str:
    """Folha de conferência: todos os ícones em 16, 24, 32 e 48 px, nos temas claro, escuro e projetor."""
    temas = [("claro", "#ffffff", "#1d1d1b"), ("escuro", "#1f2326", "#e8e6e1"), ("projetor", "#000000", "#ffff66")]
    linhas = []
    grupo_atual = None
    for grupo, nome, rotulo, ideia, elementos in ICONES:
        if grupo != grupo_atual:
            linhas.append(f'<tr><th colspan="{2 + len(temas)}" class="grupo">{html.escape(grupo)}</th></tr>')
            grupo_atual = grupo
        miolo = svg(rotulo, elementos).split("\n")[-2]
        celulas = []
        for tema, fundo, cor in temas:
            tamanhos = "".join(f'<span style="width:{t}px;height:{t}px">{miolo.replace("width=\"24\" height=\"24\"", f"width=\"{t}\" height=\"{t}\"")}</span>'
                               for t in (16, 24, 32, 48))
            celulas.append(f'<td style="background:{fundo};color:{cor}" class="tema">{tamanhos}'
                           f'<span class="rotulo">{html.escape(rotulo)}</span></td>')
        linhas.append(f"<tr><td><code>{nome}.svg</code></td><td>{html.escape(ideia)}</td>{''.join(celulas)}</tr>")
    return f"""<!doctype html>
<!-- MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE) -->
<!-- SPDX-FileCopyrightText: 2026 Heraldo Antunes -->
<!-- SPDX-License-Identifier: MIT -->
<!-- Gerado por scripts/icones.py: não edite à mão. -->
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="painel" content="Ícones do MC Livre · MC Livre">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:">
<title>MC Livre: folha de conferência dos ícones</title>
<style>
  body {{ font-family: "Segoe UI", sans-serif; margin: 1.5rem; color: #1d1d1b; }}
  table {{ border-collapse: collapse; }}
  td, th {{ border: 1px solid #d6d6d0; padding: .4rem .6rem; vertical-align: middle; font-size: .9rem; }}
  th.grupo {{ text-align: left; background: #eef1f5; }}
  td.tema span {{ display: inline-flex; margin-right: .6rem; vertical-align: middle; }}
  td.tema span svg {{ width: 100%; height: 100%; }}
  .rotulo {{ font-size: .85rem; white-space: nowrap; }}
  td.tema {{ white-space: nowrap; }}
</style>
</head>
<body>
<h1>Ícones do MC Livre (conferência)</h1>
<p>{len(ICONES)} desenhos próprios ({len([i for i in ICONES if i[0] != "Cursor"])} ícones e
{len([i for i in ICONES if i[0] == "Cursor"])} cursores), em 16, 24, 32 e 48 px, nos temas claro, escuro e de projetor.
Grade de 24 × 24, um traço só de 2 px, pontas arredondadas, sem preenchimento; a cor segue o tema. Na barra, o ícone
vem com o nome ao lado. Confira se cada um se entende em 24 px e numa foto da tela projetada (aceite A15).</p>
<table>
<tr><th>Arquivo</th><th>O que mostra</th><th>Claro</th><th>Escuro</th><th>Projetor</th></tr>
{chr(10).join(linhas)}
</table>
</body>
</html>
"""


def main() -> None:
    PASTA.mkdir(parents=True, exist_ok=True)
    nomes = set()
    for _grupo, nome, rotulo, _ideia, elementos in ICONES:
        (PASTA / f"{nome}.svg").write_text(svg(rotulo, elementos), encoding="utf-8", newline="\n")
        nomes.add(f"{nome}.svg")
    for velho in PASTA.glob("*.svg"):
        if velho.name not in nomes:
            velho.unlink()
    FOLHA.write_text(folha(), encoding="utf-8", newline="\n")
    print(f"{len(nomes)} desenhos em {PASTA.relative_to(RAIZ)}; folha em {FOLHA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
