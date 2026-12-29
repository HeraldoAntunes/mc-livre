// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// texto não é fórmula. Quem digita no ponto de inserção começa uma fórmula; uma palavra (duas letras ou
// mais) seguida de espaço vira texto, e o resto segue no texto. Ao sair, a fórmula que é só palavras separadas por
// espaço também vira texto. Sem := e sem =, o motor não calcula nem avisa (mc_motor.calculo.sem_pedido).
// Funções puras; testes em testes/texto-livre.test.mjs.

import { mesmaOrdemDoMotor, type Folha } from './folha/modelo.ts';

const ESPACO = '(?:\\\\:|\\\\,|\\\\;|\\\\ |~)'; // os espaços do editor: \:  \,  \;  \  e ~
const PALAVRA_E_ESPACO = new RegExp(String.raw`^(\p{L}{2,})${ESPACO}$`, 'u');
const SO_PALAVRAS = new RegExp(String.raw`^[\p{L}\p{N}]+(?:${ESPACO}+[\p{L}\p{N}]+)+${ESPACO}*$`, 'u');
const SEPARADOR = new RegExp(`${ESPACO}+`, 'gu');

// `raiz quadrada` e `log natural`, sem = nem :=, são texto; `sen x` e `sen beta`, não
// `sen θ`, `tg x`, `raiz 4`: com o espaço, é a função e o argumento (latex.py, _funcao_e_espaco), e não o começo de uma frase
const FUNCOES = new Set(['sen', 'sin', 'cos', 'tg', 'tan', 'cot', 'cotg', 'sec', 'csc', 'cossec', 'senh', 'sinh', 'cosh', 'tgh', 'tanh', 'asin', 'arcsen', 'acos', 'arccos', 'atan', 'arctg', 'ln', 'log', 'exp', 'sqrt', 'raiz']);

/** A palavra, se a fórmula é só uma palavra de duas letras ou mais e o espaço que acabou de ser digitado. */
export function palavraComEspaco(latex: string): string | null {
  const m = PALAVRA_E_ESPACO.exec(latex.trim());
  return m && !FUNCOES.has(m[1]) ? m[1] : null;
}

/** O texto, se a fórmula é só palavras separadas por espaço (com ao menos uma palavra de duas letras). */
export function textoDaFormula(latex: string): string | null {
  const s = latex.trim();
  if (!SO_PALAVRAS.test(s)) return null;
  const palavras = s.split(SEPARADOR).filter(Boolean);
  if (!palavras.some((p) => /\p{L}{2,}/u.test(p)) || (palavras.length === 2 && FUNCOES.has(palavras[0]) && !/^\p{L}{5,}$/u.test(palavras[1])) || /^\d+$/.test(palavras[0]) && FUNCOES.has(palavras[1])) return null; // 2 raiz(9)
  return palavras.join(' ');
}

/** Arquivo antigo (feito antes): a fórmula que é só palavras abre como texto, no mesmo lugar. */
export function converterTextosAntigos<R extends { tipo: string; conteudo: string }>(regioes: R[]): R[] {
  return regioes.map((r) => {
    if (r.tipo !== 'formula') return r;
    const t = textoDaFormula(r.conteudo);
    return t ? { ...r, tipo: 'texto', conteudo: t } : r;
  });
}

/** Uma antiga fórmula de palavras ainda delimitava a faixa de leitura. Se a
 *  conversão para texto alterar as contas comuns, conserve a folha original. */
export function converterNaAbertura(f: Folha): Folha {
  const regioes = converterTextosAntigos(f.regioes);
  if (regioes.every((r, i) => r === f.regioes[i])) return f;
  const nova = { ...f, regioes };
  return mesmaOrdemDoMotor(f, nova) ? nova : f;
}
