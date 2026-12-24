// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
import { formulaParaSvg } from '../../src/folha/formulaSvg.ts';

/** As fórmulas de uma imagem em SVG, na ordem: onde começa (x), a linha de base (y) e a escala. */
export const formulasDoSvg = (svg) => [...svg.matchAll(/<g transform="translate\(([\d.-]+) ([\d.-]+)\) scale\(([\d.]+)\)" color="/g)]
  .map(([, x, y, k]) => ({ x: Number(x), y: Number(y), k: Number(k) }));

/** A caixa em mm de uma fórmula da imagem, sabendo o LaTeX dela: esquerda, topo, largura e altura. */
export function caixaDaFormula(f, latex) {
  const [vx, vy, vw, vh] = formulaParaSvg(latex).caixa;
  return { x: f.x + vx * f.k, y: f.y + vy * f.k, larg: vw * f.k, alt: vh * f.k };
}
