// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Como os números se escrevem na tela: o sinal decimal e o de milhar. "Automática" segue o idioma (1.000,00 em português, 1,000.00 em inglês e chinês, 1 000,00 em
// espanhol e russo); a pessoa também escolhe à mão, em Exibir → Números. O decimal decide ainda o separador de argumentos, que não pode ser o mesmo sinal: com
// ponto decimal, os argumentos vão com vírgula. O milhar só aparece no que o programa calculou; o que a pessoa digita, copia e salva não o leva, e assim
// 1.000 nunca volta como outro número. O arquivo e o motor usam sempre a vírgula, sem milhar. A escolha vale ao abrir a página. Testes: testes/notacao.test.mjs.
import IDIOMAS from '../../idiomas/idiomas.json' with { type: 'json' };

type Idioma = keyof typeof IDIOMAS.idiomas;
export interface Notacao { decimal: 'auto' | ',' | '.'; milhar: boolean }
export interface Sinais { decimal: string; argumento: string; milhar: string }

export const CHAVE_NOTACAO = 'mclivre-notacao'; // sem o começo `mclivre.`, como a do idioma
export function lerNotacao(texto: string | null | undefined): Notacao {
  let v: any = null;
  try { v = JSON.parse(texto ?? 'null'); } catch { /* escolha estragada: a automática */ }
  return { decimal: v?.decimal === ',' || v?.decimal === '.' ? v.decimal : 'auto', milhar: v?.milhar !== false };
}
function guardada(): string | null { try { return globalThis.localStorage?.getItem(CHAVE_NOTACAO) ?? null; } catch { return null; } }
/** A que vale nesta página. */
export const NOTACAO: Notacao = lerNotacao(guardada());

const ESPACO = '\u00a0'; // não quebra a linha
export function sinais(idioma: Idioma, n: Notacao = NOTACAO): Sinais {
  const { decimal, argumento } = IDIOMAS.idiomas[idioma];
  if (n.decimal === 'auto') return { decimal, argumento, milhar: decimal === '.' ? ',' : idioma === 'es' || idioma === 'ru' ? ESPACO : '.' };
  return n.decimal === ',' ? { decimal: ',', argumento: ';', milhar: '.' } : { decimal: '.', argumento: ',', milhar: ',' };
}
/** A tela escreve como o arquivo: português com vírgula decimal. */
export const comoNoArquivo = (idioma: Idioma): boolean => idioma === IDIOMAS.padrao && sinais(idioma).decimal === ',';

const emGrupos = (inteiro: string, sinal: string): string => inteiro.replace(/\B(?=(?:\d{3})+$)/g, sinal);
/** Um número já escrito para mostrar ("-1234,5"), com o milhar. O que não é um número sozinho, e o que tem expoente, fica como veio. */
export function comMilhar(texto: string, idioma: Idioma, n: Notacao = NOTACAO): string {
  return n.milhar ? texto.replace(/^([-−]?)(\d{4,})(?=$|[.,]\d+$)/, (_t, s: string, i: string) => s + emGrupos(i, sinais(idioma, n).milhar)) : texto;
}
/** Uma contagem numa frase: 12.000. */
export const contagemEmGrupos = (n: number, idioma: Idioma, e: Notacao = NOTACAO): string => (e.milhar ? emGrupos(String(n), sinais(idioma, e).milhar) : String(n));

function fimDaChave(t: string, i: number): number {
  let nivel = 0;
  for (let j = i; j < t.length; j++) { if (t[j] === '\\') { j++; continue; } if (t[j] === '{') nivel++; else if (t[j] === '}' && --nivel === 0) return j + 1; }
  return t.length;
}
const NO_LATEX: Record<string, string> = { '.': '{.}', ',': '{,}', [ESPACO]: '\\,' };
/** Comandos cujo conteúdo não é número de resultado: texto, unidade, nome de função e o título sublinhado da tabela, que é a fórmula da pessoa. */
const FORA = /\\(?:text[a-z]*|mathrm|mathit|operatorname|underline|begin|end)\s*\{/y;
/** O resultado em LaTeX, já na escrita da tela, com o milhar na parte inteira. Expoente, índice, nome, texto e unidade não mudam. */
export function resultadoComMilhar(latex: string, idioma: Idioma, n: Notacao = NOTACAO): string {
  if (!n.milhar || !/\d{4}/.test(latex)) return latex;
  const { milhar } = sinais(idioma, n);
  // com argumentos à vista, max(a, 1000), a vírgula do milhar se confundiria com o separador: o resultado inteiro fica sem ela
  if (milhar === ',' && /,/.test(latex.replace(/\{,\}|\\,/g, '').replace(/\\text\s*\{[^{}]*\}/g, ''))) return latex;
  let saida = '', i = 0;
  while (i < latex.length) {
    FORA.lastIndex = i;
    const f = FORA.exec(latex);
    if (f) { const fim = fimDaChave(latex, i + f[0].length - 1); saida += latex.slice(i, fim); i = fim; continue; }
    if (latex[i] === '^' || latex[i] === '_') {
      const m = /^[\^_]\s*(?:\\[a-zA-Z]+|[^{])?/.exec(latex.slice(i))!, abre = i + m[0].length, fim = latex[abre] === '{' && /^[\^_]\s*$/.test(m[0]) ? fimDaChave(latex, abre) : abre;
      saida += latex.slice(i, fim); i = fim; continue;
    }
    if (latex[i] === '\\') { const m = /^\\(?:[a-zA-Z]+|.)/s.exec(latex.slice(i))!; saida += m[0]; i += m[0].length; continue; }
    const m = /^\d+(?:(?:\{,\}|[.,])\d+)?/.exec(latex.slice(i));
    if (m) { saida += /[a-zA-Z]$/.test(saida) && !/\\[a-zA-Z]+$/.test(saida) ? m[0] : m[0].replace(/^\d{4,}/, (x) => emGrupos(x, NO_LATEX[milhar])); i += m[0].length; continue; }
    saida += latex[i++];
  }
  return saida;
}
/** O que se copia de um resultado que saiu com milhar, inteiro ou um pedaço: sem ele. O MathLive pode devolver {.} como um ponto só. Um pedaço como 1.23, de 1.234, também o perde:
 *  colado, seria 1,23. Só para o resultado que resultadoComMilhar mudou: ali não há vírgula de argumento. */
export function semMilhar(latex: string, idioma: Idioma, n: Notacao = NOTACAO): string {
  if (!n.milhar) return latex;
  const s = { '.': '(?:\\{\\.\\}|\\.)', ',': '(?:\\{,\\}|,)', [ESPACO]: '(?:\\\\,|~|\\u00a0)' }[sinais(idioma, n).milhar]!;
  return latex.replace(new RegExp(`(?<=\\d)${s}(?=\\d|$)|^${s}(?=\\d)`, 'g'), '');
}
