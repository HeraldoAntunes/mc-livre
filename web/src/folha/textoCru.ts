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

/** O texto, letra por letra, ou null se o conteúdo é uma fórmula comum. */
export function textoCru(conteudo: string): string | null {
  const m = /^\\texttt\{([\s\S]*)\}$/.exec(conteudo);
  return m ? m[1].replace(ESCRITAS, (e) => VOLTA.get(e)!) : null;
}
