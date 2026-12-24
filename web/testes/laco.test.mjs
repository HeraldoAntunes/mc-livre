// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
// Retorno de 14/12: laço de qualquer ponto da área de trabalho; clique curto é ponto verde.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { passouLimiar, selecaoDoLaco, pontoDoClique, LIMIAR_PX } from '../src/folha/laco.ts';
import { novaFolha } from '../src/folha/modelo.ts';

// página 1 na tela: começa em (100, 50) px, 2 px por mm (A4: 420 x 594 px); página 2 logo abaixo
const PAGINAS = [
  { pagina: 1, caixa: { left: 100, top: 50, width: 420, height: 594 }, pxPorMm: 2 },
  { pagina: 2, caixa: { left: 100, top: 660, width: 420, height: 594 }, pxPorMm: 2 },
];
function folha() {
  const f = novaFolha();
  const r = (id, pagina, x, y) => ({ id, tipo: 'formula', pagina, x, y, w: 20, h: 8, conteudo: 'x' });
  return { ...f, regioes: [r('a', 1, 20, 20), r('b', 1, 20, 40), r('c', 1, 120, 200), r('d', 2, 20, 20)] };
}
const px = (p, mmX, mmY) => [p.caixa.left + mmX * p.pxPorMm, p.caixa.top + mmY * p.pxPorMm];

test('laço começando fora da folha (no cinza à esquerda e acima) pega o que cobre', () => {
  const [xf, yf] = px(PAGINAS[0], 50, 55); // termina dentro da folha, depois de a e b
  assert.deepEqual(selecaoDoLaco(folha(), 10, 5, xf, yf, PAGINAS).sort(), ['a', 'b']);
  // começando no cinza à direita, de baixo para cima
  const [xi, yi] = px(PAGINAS[0], 110, 190);
  assert.deepEqual(selecaoDoLaco(folha(), 700, 640, xi, yi, PAGINAS), ['c']);
});

test('laço começando no vazio da folha, e cruzando para a página de baixo', () => {
  const [x0, y0] = px(PAGINAS[0], 10, 35);
  const [x1, y1] = px(PAGINAS[0], 60, 60);
  assert.deepEqual(selecaoDoLaco(folha(), x0, y0, x1, y1, PAGINAS), ['b']);
  const [x2, y2] = px(PAGINAS[1], 60, 30);
  assert.deepEqual(selecaoDoLaco(folha(), x0, y0, x2, y2, PAGINAS).sort(), ['b', 'd']);
});

test('clique curto: na folha dá o ponto (página e mm); no cinza, nenhum ponto', () => {
  const [x, y] = px(PAGINAS[0], 30, 70);
  assert.deepEqual(pontoDoClique(x, y, PAGINAS), [1, 30, 70]);
  assert.equal(pontoDoClique(20, 300, PAGINAS), null);
  assert.deepEqual(pontoDoClique(...px(PAGINAS[1], 5, 5), PAGINAS), [2, 5, 5]);
});

test('arrasto abaixo do limiar conta como clique; no limiar vira laço', () => {
  assert.equal(LIMIAR_PX, 4);
  assert.equal(passouLimiar(100, 100, 102, 102), false); // 2,8 px
  assert.equal(passouLimiar(100, 100, 103, 101), false);
  assert.equal(passouLimiar(100, 100, 104, 100), true);
  assert.equal(passouLimiar(100, 100, 100, 96), true);
});
