// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A largura de um texto em mm, pela fonte de verdade (canvas do navegador, measureText). Saiu de copiaImagem.ts
// (falta para a 1.0) para o cabeçalho e o rodapé (cabecalho.ts) medirem o texto ao lado do logo do mesmo jeito.
// Testes: testes/copia-imagem.test.mjs e testes/cabecalho.test.mjs.

// Prova no PC: o texto quebrava antes na cópia do que na tela, porque a largura de cada palavra era uma
// média (0,52 em), maior que a da Segoe UI de verdade. Na janela, a largura vem da própria fonte (canvas, measureText,
// a mesma que a tela usa); a média fica só para fora do navegador (testes).
export type Medidor = (texto: string, fonteCss: string) => number;
let medidor: Medidor | null | undefined;
/** Troca o medidor (testes); `undefined` volta a procurar o do navegador. */
export function usarMedidor(m: Medidor | null | undefined): void { medidor = m; }
function medidorAtual(): Medidor | null {
  if (medidor !== undefined) return medidor;
  try {
    const ctx = (globalThis as any).document?.createElement('canvas')?.getContext('2d');
    medidor = ctx ? (t: string, f: string) => { ctx.font = f; return ctx.measureText(t).width; } : null;
  } catch { medidor = null; }
  return medidor;
}
const ESCALA_MEDIDA = 10; // mede numa letra 10 vezes maior (em px) e divide: a fonte miúda não arredonda

/** Largura de um texto em mm (para quebrar linhas e medir): pela fonte, quando há navegador; senão, pela média. */
export function larguraTexto(t: string, tamanhoMm: number, negrito = false, italico = false, fonte?: string): number {
  const m = medidorAtual();
  if (m) {
    const familia = `${fonte ? `"${fonte.replace(/["\\]/g, '')}", ` : ''}"Segoe UI", sans-serif`;
    return m(t, `${italico ? 'italic ' : ''}${negrito ? '700 ' : ''}${tamanhoMm * ESCALA_MEDIDA}px ${familia}`) / ESCALA_MEDIDA;
  }
  return [...t].length * tamanhoMm * (negrito ? 0.56 : 0.52);
}
