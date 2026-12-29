// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// o que aparece depois da fórmula, num lugar só. A tela (RegiaoFolha.svelte, MathLive), o PDF
// e a impressão (que imprimem a tela) e a cópia como imagem (copiaImagem.ts, MathJax) desenham o mesmo LaTeX daqui:
// matriz em 2D (o `bmatrix` que o motor manda), tabela da faixa (até 50 linhas e "mostrar tudo"), complexo nas duas
// formas (o motor já manda na forma escolhida), `±` como "x = 2 e x = −3", `→` (também numa definição e com matriz
// simbólica) e texto. Campos do motor: docs/FORMATO.md 3.4 a 3.7. Funções puras; testes em testes/resultado.test.mjs.
import { t } from '../textos.ts';

export interface ColunaTabela {
  titulo?: string; titulo_latex?: string; unidade?: string | null; valores?: string[]; valores_latex?: string[];
}
export interface BlocoResultado {
  selo?: string;
  tipo?: string; nome?: string | null; tipo_valor?: string | null; valor_latex?: string | null; erro?: string | null;
  mais_menos?: boolean; valores_latex?: string[] | null;
  tabela?: { linhas: number; colunas: ColunaTabela[] } | null;
}

/** Linhas da tabela da faixa mostradas antes do "mostrar tudo" (plano seção 3). */
export const LINHAS_DA_TABELA = 50;

export interface Desenho {
  /** LaTeX que vai depois da fórmula, na mesma linha (null: nada). */
  latex: string | null;
  /** Linhas da tabela que ficaram recolhidas (0: nenhuma). */
  escondidas: number;
}

const NADA: Desenho = { latex: null, escondidas: 0 };

/** A unidade no título da coluna: `[m^2]` em letra reta. */
function unidadeLatex(u: string | null | undefined): string {
  const t = String(u ?? '').trim();
  if (!t) return '';
  const limpo = t.replace(/[\\{}$&#%]/g, '').replace(/\*/g, '\\cdot ').replace(/·/g, '\\cdot ');
  return `\\;\\left\\lbrack\\mathrm{${limpo}}\\right\\rbrack`;
}

/** A tabela da faixa em LaTeX (`array` com um traço entre as colunas; o título sublinhado): o mesmo no MathLive e no
 *  MathJax. Mais de 50 linhas: as primeiras 50 e uma linha de reticências, a não ser com `todas`. */
export function latexDaTabela(tabela: NonNullable<BlocoResultado['tabela']>, todas = false, fatia: Fatia | null = null): Desenho {
  const cols = (tabela.colunas ?? []).filter((c) => Array.isArray(c.valores_latex));
  if (!cols.length) return NADA;
  const total = Math.max(...cols.map((c) => c.valores_latex!.length));
  const mostradas = todas ? total : Math.min(total, LINHAS_DA_TABELA);
  // falta para a 1.0: no papel, a tabela longa sai em pedaços (tabelaPaginas.ts); cada pedaço repete o título
  const de = fatia ? Math.max(0, fatia[0]) : 0;
  const ate = fatia ? Math.min(mostradas, fatia[1]) : mostradas;
  const fim = ate >= mostradas;
  const titulo = cols.map((c) => `\\underline{${c.titulo_latex || c.titulo || '?'}${unidadeLatex(c.unidade)}}`).join('&');
  const linhas: string[] = [titulo];
  for (let i = de; i < ate; i++) linhas.push(cols.map((c) => c.valores_latex![i] ?? '').join('&'));
  if (fim && mostradas < total) linhas.push(cols.map(() => '\\vdots').join('&'));
  return { latex: `\\begin{array}{${cols.map(() => 'c').join('|')}}${linhas.join('\\\\')}\\end{array}`,
    escondidas: fim ? total - mostradas : 0 };
}

/** Um pedaço da tabela: as linhas de `[0]` até antes de `[1]` (contadas a partir de 0, sem o título). */
export type Fatia = [number, number];

/** Quantas linhas a tabela da faixa mostra (as de valor, mais a das reticências quando há recolhidas; 0 sem tabela). */
export function linhasDaTabela(b: BlocoResultado | undefined, todas = false): number {
  if (!b || b.erro || b.tipo !== 'pergunta' || !b.tabela?.colunas?.length) return 0;
  const cols = b.tabela.colunas.filter((c) => Array.isArray(c.valores_latex));
  if (!cols.length) return 0;
  const total = Math.max(...cols.map((c) => c.valores_latex!.length));
  const mostradas = todas ? total : Math.min(total, LINHAS_DA_TABELA);
  return mostradas;
}

/** O nome do lado esquerdo da pergunta (`x=` dá `x`), para o `±`: "x = 2 e x = −3". */
function ladoEsquerdo(conteudo: string): string {
  return conteudo.replace(/\s*=\s*$/, '').trim();
}

/**
 * O que vem depois da fórmula para este resultado. `conteudo` é o LaTeX da fórmula (para o nome do `±`); `todas`
 * abre a tabela inteira ("mostrar tudo").
 * - pergunta (`=` ou `→`): o valor pronto do motor; faixa vira tabela; `±` vira "2 e x = −3" (o "x =" já está na
 *   fórmula);
 * - definição ou função com `→` no fim (`f := expr →`): o resultado simbólico, como na pergunta;
 * - o resto (definição numérica, erro): nada.
 */
export function desenhoDoResultado(b: BlocoResultado | undefined, conteudo = '', todas = false, fatia: Fatia | null = null): Desenho {
  if (!b || b.erro) return NADA;
  const pergunta = b.tipo === 'pergunta';
  const simbolicoNaDefinicao = (b.tipo === 'definicao' || b.tipo === 'funcao') && b.tipo_valor === 'simbolico';
  if (!pergunta && !simbolicoNaDefinicao) return NADA;
  if (pergunta && b.tabela && b.tabela.colunas?.length) return latexDaTabela(b.tabela, todas, fatia);
  if (pergunta && b.mais_menos && Array.isArray(b.valores_latex) && b.valores_latex.length >= 2) {
    const nome = b.nome ? ladoEsquerdo(conteudo) : '';
    const [primeiro, ...resto] = b.valores_latex;
    const ligacao = `\\;\\text{${t('resultado.mais_menos_e')}}\\;${nome ? `${nome}=` : ''}`;
    return { latex: [primeiro, ...resto].join(ligacao), escondidas: 0 };
  }
  return b.valor_latex ? { latex: b.valor_latex, escondidas: 0 } : NADA;
}

/** A resposta em letras que não cabe na página, em linhas: cada solução do isolar numa, e a condição na última. Os pontos de quebra são os que o motor escreve, `\\ \\text{ ou }\\ ` e
 *  `,\\quad\\text{se }`, em qualquer língua. Sem eles, ou se um deles está dentro de um grupo, fica como veio. */
export function emLinhas(latex: string): string {
  const partes = latex.split(/(?=\\ \\text\{ [^{}]+ \}\\ )|,(?=\\quad\\text\{)/);
  const fechada = (p: string) => { let n = 0; for (const c of p.replace(/\\[{}]/g, '')) { if (c === '{') n++; else if (c === '}' && --n < 0) return false; } return n === 0; };
  return partes.length < 2 || !partes.every(fechada) ? latex : `\\begin{array}{l}${partes.map((p) => `\\displaystyle ${p}`).join('\\\\[0.3em]')}\\end{array}`;
}

/** O aviso das linhas recolhidas, igual na tela (no botão) e no papel. */
export function textoDasEscondidas(n: number): string {
  return t('resultado.mais_linhas', { n });
}

/** Desfazer e Refazer (depois): o Ctrl+Z logo depois de abrir um arquivo volta a outro memorial, com os
 *  mesmos ids (b1, b2...) e outro conteúdo. Até o cálculo voltar, o resultado velho de um id (uma tabela longa, por
 *  exemplo) aparecia na região nova e a medida dele empurrava as de baixo, como ao abrir. Fica só o resultado das
 *  regiões que continuam com o mesmo tipo e o mesmo conteúdo; as fórmulas de um texto (`<id>~f<k>`) seguem o texto.
 *  `tirou` diz se algum saiu (aí o cálculo que ainda vinha da folha de antes também não vale). */
export function resultadosQueSeguem<B>(resultados: Record<string, B>,
  antes: { id: string; tipo: string; conteudo: string }[], depois: { id: string; tipo: string; conteudo: string }[],
): { resultados: Record<string, B>; tirou: boolean } {
  const era = new Map(antes.map((r) => [r.id, r]));
  const igual = new Set(depois.filter((r) => { const a = era.get(r.id); return a && a.tipo === r.tipo && a.conteudo === r.conteudo; })
    .map((r) => r.id));
  const saida: Record<string, B> = {};
  let tirou = false;
  for (const [k, b] of Object.entries(resultados)) {
    if (igual.has(k.split('~')[0])) saida[k] = b; else tirou = true;
  }
  return { resultados: tirou ? saida : resultados, tirou };
}
