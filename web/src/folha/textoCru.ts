// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A fórmula escrita à mão no arquivo que o motor não lê, como `3*x^2 + 2x =`. Ela não passa pelo editor de fórmulas, que troca sinais só de montar: aparece e se corrige num campo
// de letras, e o arquivo guarda o texto letra por letra. No conteúdo da região ela vai como `\\texttt{...}`, com a mesma escrita de motor/mc_motor/latex.py (cru, texto_cru).
// Funções puras; testes em testes/texto-cru.test.mjs.

const ESCAPES: Record<string, string> = { '\\': '\\textbackslash{}', '{': '\\{', '}': '\\}', $: '\\$', '&': '\\&', '#': '\\#', _: '\\_', '%': '\\%', '^': '\\textasciicircum{}',
  '~': '\\textasciitilde{}', '"': '\\textquotedbl{}' };
const VOLTA = new Map(Object.entries(ESCAPES).map(([letra, escrita]) => [escrita, letra]));
const ESCRITAS = new RegExp([...VOLTA.keys()].sort((a, b) => b.length - a.length).map((e) => e.replace(/[\\{}$^]/g, '\\$&')).join('|'), 'g');

export function cru(texto: string): string {
  return `\\texttt{${[...texto].map((c) => ESCAPES[c] ?? c).join('')}}`;
}

/** A região não tem nada escrito? O campo de letras apagado inteiro guarda `\\texttt{}`, que não é uma fórmula. */
export function conteudoVazio(conteudo: string): boolean {
  return !(textoCru(conteudo) ?? conteudo).trim();
}

/** As teclas guardadas enquanto o campo de letras abria, aplicadas ao texto dele: antes ficavam na fila para sempre, e a região apagada não saía da folha. */
export function aplicarNoTexto(texto: string, passos: Iterable<unknown>, cursor = texto.length, inicio = cursor): { texto: string; cursor: number; inicio?: number } {
  let de = inicio, ate = cursor;
  const por = (t: string) => { texto = texto.slice(0, de) + t + texto.slice(ate); de = ate = de + t.length; };
  for (const p of passos) {
    if (typeof p === 'string') { por(p); continue; }
    if (p && typeof p === 'object' && 'colar' in p) { por(String(p.colar).replace(/[\r\n]+/g, ' ')); continue; }
    const comando = p && typeof p === 'object' && 'comando' in p ? p.comando : null;
    if (comando === 'deleteBackward') { if (de === ate) de = Math.max(0, de - 1); por(''); }
    else if (comando === 'deleteForward') { if (de === ate) ate = Math.min(texto.length, ate + 1); por(''); }
    else if (comando === 'selectAll') { de = 0; ate = texto.length; }
    else if (comando === 'moveToMathfieldStart') de = ate = 0;
    else if (comando === 'moveToMathfieldEnd') de = ate = texto.length;
    else if (comando === 'moveToPreviousChar') de = ate = de === ate ? Math.max(0, de - 1) : de;
    else if (comando === 'moveToNextChar') de = ate = de === ate ? Math.min(texto.length, ate + 1) : ate;
  }
  // Se o lote acaba no Ctrl+A, a seleção pertence à próxima tecla.
  return de === ate ? { texto, cursor: ate } : { texto, inicio: de, cursor: ate };
}

/** O texto, letra por letra, ou null se o conteúdo é uma fórmula comum. */
export function textoCru(conteudo: string): string | null {
  const m = /^\\texttt\{([\s\S]*)\}$/.exec(conteudo);
  return m ? m[1].replace(ESCRITAS, (e) => VOLTA.get(e)!).replaceAll('{,}', ',') : null; // a tela em inglês já gravou 3{,}0·108
}
