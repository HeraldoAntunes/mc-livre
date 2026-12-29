// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Dicas que a tela dá sem mexer na conta nem no selo: a conta que virou texto (C5) e o ângulo inteiro sem unidade (C7). Testes: testes/dicas-da-tela.test.mjs.

const COM_NOME = /^\s*(\p{L}[\p{L}\d]*)((?:\s+\p{L}[\p{L}\d]*)+)\s*:=/u;
const PEDE_RESULTADO = /^(?=.*\d)(?=.*[-+*/^×·−])[\d\s\p{L}_.,()[\]+*/^×·−-]*=\s*$/u, PALAVRA = /\p{L}{4,}/u;

/** `area total:=5` virou texto, com as contas de baixo dentro dele. O nome que serve no lugar, ou '' se a linha é uma conta sem nome; null se é texto mesmo. */
export function contaNoTexto(conteudo: string): string | null {
  if (conteudo.includes('$')) return null; // a fórmula em linha é calculada
  for (const linha of conteudo.replace(/<[^>]*>/g, '\n').split('\n')) {
    const m = COM_NOME.exec(linha);
    if (m) return `${m[1]}_${m[2].trim().split(/\s+/).at(-1)}`; // o nome tem um subscrito só: massa do bloco é massa_bloco
    if (PEDE_RESULTADO.test(linha) && !PALAVRA.test(linha)) return '';
  }
  return null;
}

const ANGULO = /(?:\\(sin|cos|tan)|\\operatorname\{(sen|sin|cos|tg|tan)\}|(?<![A-Za-z\\])(sen|cos|tg|tan))\s*(?:\\left)?\(\s*(\d{2,3})\s*(?:\\right)?\)/g;
/** sen(30) em radiano, quando o número tem cara de grau: inteiro, múltiplo de 15, de 15 a 360. Devolve como se escreve em grau. */
export function anguloSemGrau(latex: string): string | null {
  for (const [, a, b, c, n] of latex.matchAll(ANGULO)) if (+n >= 15 && +n <= 360 && +n % 15 === 0) return `${{ sin: 'sen', tan: 'tg' }[a ?? b ?? c] ?? a ?? b ?? c}(${n}°)`;
  return null;
}

/** A linha sem = que o motor não lê: só vale mostrar se parece conta. Texto livre, nome solto e número não ganham nada. */
export function pareceConta(latex: string): boolean {
  if (!/[-+*/^,√]|\\(?:frac|sqrt|cdot|times|pm)/.test(latex.replace(/\{,\}/g, ''))) return false;
  const letras = latex.replace(/\\(?:operatorname|mathrm)\{([^{}]*)\}/g, '').replace(/\\[A-Za-z]+/g, ' ');
  return !/\p{L}{3,}/u.test(letras.replace(/\\:/g, ' '));
}

/** Um trecho de fórmula numa frase: \frac13 é 1/3, e não 13; \frac{\sqrt{i}}{n} é √i/n. De dentro para fora, até não sobrar grupo. */
export function comBarra(latex: string): string {
  const parte = (x: string) => { const d = x.replace(/^\{(.*)\}$/, '$1').trim(); return /^√?[\w.,]+$/.test(d) || /^√?\([^()]*\)$/.test(d) ? d : `(${d})`; };
  let antes: string;
  latex = latex.replace(/\\[:,;! ]/g, ' ').replaceAll('{,}', ',').replace(/\\(?:mathrm|operatorname|text)\{([^{}]*)\}/g, '$1');
  do {
    antes = latex;
    latex = latex.replace(/\\sqrt\s*(\{[^{}]*\}|\w)/g, (_, a) => `√${parte(a)}`).replace(/([\^_])\{([^{}]*)\}/g, (_, s, a) => s + (/^\s*-?[\w.,]+\s*$/.test(a) ? a.trim() : parte(a)))
      .replace(/\\frac\s*(\{[^{}]*\}|\w)\s*(\{[^{}]*\}|\w)/g, (_, a, b) => `${parte(a)}/${parte(b)}`);
  } while (latex !== antes);
  return latex;
}
