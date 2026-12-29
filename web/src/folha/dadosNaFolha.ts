// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Os dados da tabela na folha: onde entram as fórmulas e como a coluna comprida aparece. Uma coluna de cem valores tomaria
// quatro páginas; ela entra resumida (os três primeiros valores, os três pontos e o último), com um botão que abre a lista. O
// resumo é só da tela, do papel e da imagem: a fórmula guarda todos os valores, o cálculo usa todos e a edição mostra todos.
// A escolha mora nas opções da região (`dados: recolhidos` ou `dados: abertos`; docs/FORMATO.md 3.1), como a `tabela: toda`.
// Funções puras; testes em testes/dados-na-folha.test.mjs.
import { t } from '../textos.ts';
import { criarRegiao, tamanhoPagina, type Folha, type Ponto } from './modelo.ts';
import type { FormulaDeDados } from './tabelaDados.ts';

/** Até aqui a coluna aparece inteira. */
export const LINHAS_A_VISTA = 8;
const DO_COMECO = 3;
const LINHA_MM = 7;

export type VistaDosDados = 'recolhidos' | 'abertos' | null;

type Opcoes = Record<string, Record<string, any>>;
const opcoesDe = (f: Folha): Opcoes => ((f.extras as any)?.regioes ?? {}) as Opcoes;

export function vistaDosDados(f: Folha, id: string): VistaDosDados {
  const v = String(opcoesDe(f)[id]?.opcoes_extra?.dados ?? '').trim().toLowerCase();
  return v === 'recolhidos' || v === 'abertos' ? v : null;
}

export function comVistaDosDados(f: Folha, id: string, vista: 'recolhidos' | 'abertos'): Folha {
  const todas = opcoesDe(f), r = todas[id] ?? {};
  return { ...f, extras: { ...f.extras, regioes: { ...todas, [id]: { ...r, opcoes_extra: { ...(r.opcoes_extra ?? {}), dados: vista } } } } };
}

export function alternarDados(f: Folha, id: string): Folha {
  return comVistaDosDados(f, id, vistaDosDados(f, id) === 'recolhidos' ? 'abertos' : 'recolhidos');
}

/** A fórmula resumida e quantas linhas ficaram de fora; null se não é uma lista de dados comprida. */
export function resumoDosDados(latex: string): { latex: string; escondidas: number } | null {
  const m = /^([\s\S]*?\\begin\{bmatrix\})([\s\S]*?)(\\end\{bmatrix\}[\s\S]*)$/.exec(latex);
  if (!m || m[3].includes('\\begin{bmatrix}')) return null;
  const linhas = m[2].split('\\\\');
  if (linhas.length <= LINHAS_A_VISTA) return null;
  const colunas = linhas[0].split('&').length;
  const pontos = Array(colunas).fill('\\vdots').join('&');
  return { latex: m[1] + [...linhas.slice(0, DO_COMECO), pontos, linhas[linhas.length - 1]].join('\\\\') + m[3], escondidas: linhas.length - DO_COMECO - 1 };
}

/** O texto das linhas que não aparecem: "mais 96 linhas". */
export function textoDoResumo(n: number): string { return t('resultado.mais_linhas', { n }); }

/** Uma estimativa, em mm, até a tela medir. */
function tamanhoDe(d: FormulaDeDados): [number, number] {
  const linhas = d.linhas > LINHAS_A_VISTA ? DO_COMECO + 2 : d.linhas;
  const corpo = /\\begin\{bmatrix\}([\s\S]*?)\\end/.exec(d.latex)?.[1] ?? '';
  const maior = Math.max(...corpo.split('\\\\').map((l) => l.replace(/[{}]/g, '').length));
  const resto = d.latex.replace(/\\begin[\s\S]*\\end\{bmatrix\}/, '').replace(/\\(left|right|lbrack|rbrack|mathrm)|[{}\s]/g, '').length;
  return [Math.round(16 + 2.9 * (maior + resto) + (d.legenda ? 2 + 1.8 * d.legenda.length : 0) + (d.linhas > LINHAS_A_VISTA ? 24 : 0)), linhas * LINHA_MM + 4];
}

/** As fórmulas lado a lado, a partir do ponto; a que não cabe na largura vai para a linha de baixo, e a que não cabe na
 *  página, para a página seguinte. Um passo só no Desfazer. */
export function inserirDados(f: Folha, ponto: Ponto, dados: FormulaDeDados[]): [Folha, string[]] {
  const [largura, altura] = tamanhoPagina(f);
  let [pagina, x, y] = ponto;
  let maisAlta = 0, folha = f;
  const ids: string[] = [], x0 = x;
  for (const d of dados) {
    const [w, h] = tamanhoDe(d);
    if (x > x0 && x + w > largura - f.margem) { x = x0; y += maisAlta + f.grade; maisAlta = 0; }
    if (y + h > altura - f.margem && y > f.margem) { pagina++; x = x0; y = f.margem; maisAlta = 0; }
    const [nova, id] = criarRegiao(folha, 'formula', pagina, x, y, d.latex, [w, h]);
    if (!id) return [f, []];
    folha = { ...nova, regioes: nova.regioes.map((r) => (r.id === id && d.legenda ? { ...r, legenda: d.legenda.slice(0, 200) } : r)) };
    if (d.linhas > LINHAS_A_VISTA) folha = comVistaDosDados(folha, id, 'recolhidos');
    ids.push(id);
    maisAlta = Math.max(maisAlta, h);
    x = Math.ceil((x + w + f.grade) / f.grade) * f.grade;
  }
  return [folha, ids];
}

/** Os nomes desta lista que a folha já define (em LaTeX, sem os espaços). */
export function nomesQueJaExistem(f: Folha, nomesLatex: string[]): string[] {
  const limpo = (t: string) => t.replace(/[\s{}]/g, '');
  const ja = new Set(f.regioes.filter((r) => r.tipo === 'formula').map((r) => /^([^=]*?)(?<!\\):=/.exec(r.conteudo)?.[1]).filter(Boolean).map((n) => limpo(n!)));
  return nomesLatex.filter((n) => ja.has(limpo(n)));
}
