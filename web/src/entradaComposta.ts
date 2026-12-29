// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O texto que chega à fórmula sem passar por uma tecla: o teclado chinês, o painel Win + ponto, o ditado. O editor joga fora, calado, o sinal que não conhece, e 3．5*2 virava 35*2.
// Aqui cada sinal vira o do teclado e entra como se fosse digitado; o que mesmo assim não entrar aparece como texto recusado. Testes: testes/entrada-composta.test.mjs.
import { cru } from './folha/textoCru.ts';

const SINAIS: Record<string, string> = { '×': '*', '·': '*', '∙': '*', '⋅': '*', '•': '*', '∗': '*', '÷': '/', '∕': '/', '⁄': '/', '−': '-', '‐': '-', '‑': '-', '–': '-', '—': '-', '。': '.', '、': ',',
  '【': '[', '】': ']', '《': '<', '》': '>', '“': '"', '”': '"', '〞': '"', '\u00a0': ' ', '\u3000': ' ' };
const EM_LATEX: Record<string, string> = { '≤': '\\le ', '≥': '\\ge ', '≠': '\\ne ', '±': '\\pm ', '→': '\\to ', '∞': '\\infty ', '≡': '\\equiv ', '½': '\\frac{1}{2}', '¼': '\\frac{1}{4}', '¾': '\\frac{3}{4}', '√': '\\sqrt{#?}' };

/** Os sinais largos do teclado chinês, ．（）－１２, e os que têm par no teclado comum. */
export function comoNoTeclado(texto: string): string {
  return [...texto.normalize('NFC').replace(/[\u200b-\u200d\u2060\ufeff\ufe0e\ufe0f]/g, '').replace(/[\uff01-\uff5e]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0xfee0))].map((c) => SINAIS[c] ?? c).join('');
}

/** O que uma tecla comum também escreve segue pelo caminho de sempre. O â que chega pronto passa pela regra do expoente (letraDoExpoente, em teclasFormula.ts). */
export function deTeclaComum(texto: string): boolean { return !/^\p{L}\u0302$/u.test(texto.normalize('NFD')) && /^(?:[\x20-\x7e]|[\p{L}°²³¹]|\p{L}\p{M})?$/u.test(texto); }

export interface CampoQueRecebe { valor(): string; digitar(c: string): void; inserir(latex: string): void }
/** Põe o texto na fórmula, sinal por sinal. Nenhum some: o que o editor não aceita entra como texto recusado, e a linha diz. */
export function porTextoComposto(campo: CampoQueRecebe, texto: string) {
  for (const c of comoNoTeclado(texto)) {
    if (EM_LATEX[c]) { campo.inserir(EM_LATEX[c]); continue; }
    const antes = campo.valor();
    campo.digitar(c);
    // o espaço e o fecha-parênteses podem só andar com o cursor; o resto tem de mudar a fórmula
    if (campo.valor() === antes && !/[\x20-\x7e]/.test(c)) campo.inserir(cru(c));
  }
}
