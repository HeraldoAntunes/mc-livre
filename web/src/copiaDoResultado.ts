// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Copiar um resultado leva o número sem o milhar, em todos os formatos. O editor poria três na área de transferência (texto, LaTeX e o desenho interno dele), e colar
// 1 234 com o espaço do milhar viraria 1 vezes 234. Toda cópia de fórmula ou de resultado leva ainda a forma neutra, num formato próprio: 2,5 copiado com a tela em português e colado com ela em
// inglês, dentro de uma função, continua 2,5, e não dois valores. O texto comum, colado de outro programa, não tem como dizer em que notação foi escrito. Provado no programa por testes/apoio/notacao-no-navegador.mjs.
import { paraCopiar, formulaNeutra, formulaNaTela, semPonto, ASSINATURA } from './naTela.ts';
import { textoParaFormula } from './elevadosDoHtml.ts';
import { copiarAnotados, type Anotado } from './contaPresa.ts';

interface Campo extends HTMLElement { selectionIsCollapsed: boolean; selection: { ranges: [number, number][] }; lastOffset: number; value: string; getValue(de: number, ate: number, formato: string): string; onExport?: (de: any, latex: string, faixa: [number, number]) => string }
const FORMATO = 'application/x-mclivre';
/** A fórmula neutra que vem junto de uma cópia feita com a tela em outra notação ou em outro idioma; null se a cópia é de fora, ou desta mesma escrita, em que o editor já cola certo. */
export function neutraDaCopia(dados: DataTransfer | null | undefined): string | null {
  try { const d = JSON.parse(dados?.getData(FORMATO) || 'null'); return d && typeof d.latex === 'string' && (d.de !== ASSINATURA || d.unidade === true) ? d.latex : null; } catch { return null; }
}
/** O texto a colar, já na escrita desta tela. */
export const textoDaCopia = (dados: DataTransfer | null | undefined): string => { const n = neutraDaCopia(dados); return n === null ? textoParaFormula(dados) : formulaNaTela(n); };
/** 1234{,}5\,\mathrm{m}, o resultado inteiro com a unidade: numa conta, a unidade vai entre colchetes, senão o m seria um nome. Um pedaço só, o complexo e a matriz ficam como estão. */
export function unidadeEntreColchetes(neutra: string): string | null {
  const m = /^\s*(-?\d+(?:\{,\}\d+|,\d+)?(?:\s*\\cdot\s*10\^(?:\{-?\d+\}|\d))?)\s*\\,\s*((?:\\mathrm|\\frac).*\\mathrm.*|\\mathrm\{.*\})\s*$/s.exec(neutra);
  return m && !/[=&;]|\\left|\\,/.test(m[2]) ? `${m[1]}\\left\\lbrack ${m[2]}\\right\\rbrack ` : null;
}
/** O que estava preso na última fórmula copiada por dentro do editor (contaPresa.ts). Fica só na memória: na área de transferência vai a fórmula, e mais nada. */
let ultima: { latex: string; presos: Anotado<any>[] } | null = null;
/** O que veio preso, se o que se cola é mesmo aquela cópia. Texto de fora não traz nada. */
export function presosDaCopia(dados: DataTransfer | null | undefined): Anotado<any>[] {
  try { const d = JSON.parse(dados?.getData(FORMATO) || 'null'); return ultima && d?.latex === ultima.latex ? copiarAnotados(ultima.presos) : []; } catch { return []; }
}
const guardarNeutra = (dados: DataTransfer, latex: string, doResultado = false, presos: Anotado<any>[] = []) => {
  const neutra = formulaNeutra(semPonto(latex)), com = doResultado ? unidadeEntreColchetes(neutra) : null;
  dados.setData(FORMATO, JSON.stringify({ de: ASSINATURA, latex: com ?? neutra, ...(com ? { unidade: true } : {}) })); // o texto comum, para o Word, continua 1234,5 m
  ultima = presos.length ? { latex: com ?? neutra, presos } : null;
};
/** O editor de fórmulas: a cópia de sempre, com a forma neutra junto. `presosEm`: o que está preso no trecho copiado. */
export function copiaComNeutra(mf: Campo & { __neutra?: boolean }, presosEm: (faixa: [number, number]) => Anotado<any>[] = () => []): void {
  if (mf.__neutra) return;
  mf.__neutra = true;
  for (const evento of ['copy', 'cut'] as const) mf.addEventListener(evento, (e) => { if (e.clipboardData) { try { const [latex, faixa] = selecionado(mf); guardarNeutra(e.clipboardData, latex, false, presosEm(faixa)); } catch { /* sem a neutra, cola como antes */ } } }, { capture: true });
}
/** Copiar pelo menu, pelo mesmo caminho do Ctrl+C, que leva todos os formatos. */
export function copiarDoMenu(mf: Campo): void { mf.focus(); if (!document.execCommand('copy')) navigator.clipboard.writeText(selecionado(mf)[0]).catch(() => {}); }

function selecionado(mf: Campo): [string, [number, number]] {
  const faixa: [number, number] = mf.selectionIsCollapsed ? [0, mf.lastOffset] : [Math.min(...mf.selection.ranges[0]), Math.max(...mf.selection.ranges[0])];
  const latex = mf.getValue(faixa[0], faixa[1], 'latex-expanded');
  return [mf.dataset.milhar === 'sim' ? paraCopiar(latex) : latex, faixa];
}
/** Liga a cópia sem milhar no campo que mostra um resultado; uma vez por campo. */
export function copiaSemMilhar(mf: Campo & { __semMilhar?: boolean }, comMilhar: boolean): void {
  mf.dataset.milhar = comMilhar ? 'sim' : 'nao';
  if (mf.__semMilhar) return;
  mf.__semMilhar = true;
  mf.addEventListener('copy', (e) => {
    if (!e.clipboardData) return;
    const [latex, faixa] = selecionado(mf);
    guardarNeutra(e.clipboardData, latex, true);
    e.clipboardData.setData('application/x-latex', latex);
    e.clipboardData.setData('text/plain', mf.onExport ? mf.onExport(mf, latex, faixa) : latex);
    e.preventDefault(); e.stopImmediatePropagation();
  }, { capture: true });
}
