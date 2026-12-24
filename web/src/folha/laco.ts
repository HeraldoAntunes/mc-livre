// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Retorno de 14/12 (exe 9670fbbb): o laço (retângulo de seleção) nasce em qualquer ponto da área de trabalho, na
// folha ou no cinza em volta. Regra: apertar e soltar sem passar do limiar é clique (na folha, põe o ponto verde);
// passar do limiar vira laço, sem ponto verde, e pega as regiões que o retângulo cobrir em cada página que ele cruzar.
// Coordenadas da tela em px (clientX/Y); a página diz onde está e quantos px vale um mm. Testes: testes/laco.test.mjs.

import { regioesNoRetangulo, type Folha } from './modelo.ts';

export const LIMIAR_PX = 4;

export interface Caixa { left: number; top: number; width: number; height: number }
export interface PaginaNaTela { pagina: number; caixa: Caixa; pxPorMm: number }

/** O arrasto já passou do limiar (e virou laço)? */
export function passouLimiar(x0: number, y0: number, x1: number, y1: number, limiar = LIMIAR_PX): boolean {
  return Math.hypot(x1 - x0, y1 - y0) >= limiar;
}

/** O retângulo da tela, em mm da página, cortado pela página; null se não a toca. */
export function retanguloNaPagina(x0: number, y0: number, x1: number, y1: number, p: PaginaNaTela): [number, number, number, number] | null {
  const a = Math.max(Math.min(x0, x1), p.caixa.left), b = Math.min(Math.max(x0, x1), p.caixa.left + p.caixa.width);
  const c = Math.max(Math.min(y0, y1), p.caixa.top), d = Math.min(Math.max(y0, y1), p.caixa.top + p.caixa.height);
  if (a >= b || c >= d) return null;
  const mm = (v: number, ini: number) => (v - ini) / p.pxPorMm;
  return [mm(a, p.caixa.left), mm(c, p.caixa.top), mm(b, p.caixa.left), mm(d, p.caixa.top)];
}

/** As regiões que o laço cobre, em todas as páginas que ele cruza. */
export function selecaoDoLaco(f: Folha, x0: number, y0: number, x1: number, y1: number, paginas: PaginaNaTela[]): string[] {
  const ids: string[] = [];
  for (const p of paginas) {
    const r = retanguloNaPagina(x0, y0, x1, y1, p);
    if (r) ids.push(...regioesNoRetangulo(f, p.pagina, ...r));
  }
  return ids;
}

/** Clique (sem laço): em que página e em que ponto (mm) caiu; null se foi no cinza, fora das páginas. */
export function pontoDoClique(x: number, y: number, paginas: PaginaNaTela[]): [number, number, number] | null {
  for (const p of paginas) {
    const { left, top, width, height } = p.caixa;
    if (x >= left && x <= left + width && y >= top && y <= top + height) return [p.pagina, (x - left) / p.pxPorMm, (y - top) / p.pxPorMm];
  }
  return null;
}
