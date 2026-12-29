// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// C2: `d:=5 m`, com m:=2 na folha, dá 10. Número, espaço e um nome que é variável e unidade ao mesmo tempo: a conta fica como está, e a tela diz qual valor usou e como se escreve a unidade. Sem o
// espaço (5m) é a multiplicação de sempre, e não há o que dizer. Testes: testes/unidade-sem-colchete.test.mjs.

/** Na forma neutra: o número, o espaço que a pessoa digitou e o nome inteiro: em 5 m2, o nome é m2. Dentro de colchetes já é unidade. */
const NUMERO_ESPACO_NOME = /(?<![\w}.,^_])(\d+(?:\{,\}\d+)?)\s*(?:\\:\s*)+(\\Omega(?![A-Za-z])|[A-Za-zµμΩ]+)(?![\p{L}\d])(?!\s*(?:[A-Za-z_({]|\\left\(|:=))/gu;

export interface UsouVariavel { numero: string; nome: string; valor: string }
/** `valorDe`: o que o nome vale naquela altura da folha, ou null se não é variável. */
export function usouVariavel(latex: string, unidades: ReadonlySet<string>, valorDe: (nome: string) => string | null): UsouVariavel | null {
  const sem = latex.replace(/\\left\\lbrack.*?\\right\\rbrack/g, (x) => ' '.repeat(x.length));
  for (const [, numero, escrito] of sem.matchAll(NUMERO_ESPACO_NOME)) {
    const nome = escrito === '\\Omega' ? 'Ω' : escrito, valor = nome === 'e' || nome === 'i' || !unidades.has(nome) ? null : valorDe(nome);
    if (valor) return { numero: numero.replace('{,}', ','), nome, valor };
  }
  return null;
}
