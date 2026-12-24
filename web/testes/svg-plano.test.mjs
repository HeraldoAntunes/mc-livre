// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A imagem em SVG tem um <svg> só. Alguns leitores não aplicam a posição e a escala de um <svg> dentro de outro e
// empilhavam as fórmulas no canto. A posição e o recorte ficam em <g>, com a mesma geometria.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { montarSvg, svgPlano } from '../src/folha/copiaImagem.ts';
import { formulaParaSvg, hastesNoTamanho } from '../src/folha/formulaSvg.ts';

const M = (n) => '\\left[\\begin{matrix}' + Array.from({ length: n }, (_, i) => i + 1).join('\\\\') + '\\end{matrix}\\right]';
const regioes = [
  { id: 'a', tipo: 'formula', pagina: 1, x: 20, y: 20, w: 40, h: 10, conteudo: `x=${M(6)}` },
  { id: 'b', tipo: 'formula', pagina: 1, x: 20, y: 90, w: 40, h: 10, conteudo: '\\sqrt{\\frac{1}{2}}=' },
  { id: 't', tipo: 'texto', pagina: 1, x: 20, y: 120, w: 150, h: 10, conteudo: 'Vale [b=]{formula} aqui.' },
];
const { svg } = montarSvg(regioes, { b: { tipo: 'pergunta', valor_latex: '0{,}7' } }, { fundo: 'branco' });

test('um <svg> só, etiquetas fechadas e recortes com nome único', () => {
  assert.equal((svg.match(/<svg\b/g) || []).length, 1);
  assert.equal((svg.match(/<\/svg>/g) || []).length, 1);
  assert.equal((svg.match(/<g\b(?![^>]*\/>)/g) || []).length, (svg.match(/<\/g>/g) || []).length);
  const ids = [...svg.matchAll(/ id="([^"]+)"/g)].map((m) => m[1]);
  assert.equal(ids.length, 0, 'as hastes já saem no tamanho e não precisam de recorte');
  assert.equal(new Set(ids).size, ids.length);
  for (const [, id] of svg.matchAll(/url\(#([^)]+)\)/g)) assert.ok(ids.includes(id));
});

test('a geometria é a do <svg> interno', () => {
  const g = svgPlano('<svg viewBox="0 0 9 9"><svg x="10" y="5" width="20" height="30" viewBox="100 -50 1000 1500" overflow="visible" color="#123456"><path d="M0 0"/></svg></svg>');
  assert.equal(g, '<svg viewBox="0 0 9 9"><g transform="translate(8 6) scale(0.02)" color="#123456"><path d="M0 0"/></g></svg>');
  // proporção diferente: a menor escala e o conteúdo no meio, como o padrão manda
  const h = svgPlano('<svg><svg x="0" y="0" width="100" height="10" viewBox="0 0 10 10"><rect/></svg></svg>');
  assert.match(h, /<g transform="translate\(45 0\) scale\(1\)"/);
  assert.match(h, /<rect x="-45" y="0" width="100" height="10"\/><\/clipPath>/, 'o recorte é o da janela inteira');
});

test('a haste esticada sai cortada na janela, sem <svg> interno', () => {
  const novo = hastesNoTamanho('<svg width="667" height="4602" y="-2051" x="0" viewBox="0 1150.5 667 4602"><path d="M319 0V602H403V0H319Z" transform="scale(1,11.467)"></path></svg>');
  assert.equal(novo, '<path d="M319 1150.5L319 5752.5L403 5752.5L403 1150.5L319 1150.5Z" transform="translate(0,-3201.5)"></path>');
  for (const l of [M(6), '\\overline{abc}', `\\sqrt{${M(4)}}`, '\\left\\{\\begin{matrix}1\\\\2\\\\3\\\\4\\end{matrix}\\right.', '\\underbrace{abcdef}']) {
    assert.doesNotMatch(formulaParaSvg(l).corpo, /<svg/, l);
  }
});
