// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// 2*10³ copiado do Word entrava como 2*103. No programa, com o motor: testes/apoio/word-no-navegador.mjs.
import test from 'node:test';
import assert from 'node:assert/strict';
import { comElevados } from '../src/elevadosDoHtml.ts';
import { colagemNaFormula } from '../src/colagem.ts';
import { avisoDaVirgulaNaRegiao } from '../src/naTela.ts';
import { textoCru } from '../src/folha/textoCru.ts';

const word = (x) => `<html xmlns:o="urn:schemas-microsoft-com:office:office"><head><style><!-- p{vertical-align:super} --></style></head><body lang=PT-BR><!--StartFragment--><p class=MsoNormal><span style='font-size:12.0pt'>${x}<o:p></o:p></span></p><!--EndFragment--></body></html>`;
const colado = (x, puro = x.replace(/<[^>]*>/g, '').replace(/&nbsp;/g, ' ').replace(/&#8722;/g, '−')) => comElevados(word(x), puro);

test('o que está no alto vira expoente, e o que está embaixo, índice', () => {
  for (const [x, t] of [['2*10<sup>3</sup>', '2*10^3'], ['5<sup>2</sup> + 1', '5^2 + 1'], ['x<sup>2</sup>', 'x^2'], ['x<sub>1</sub> + 2', 'x_1 + 2'], ['V<sub>max</sub><sup>2</sup>', 'V_max^2'], ['x<sup>2</sup><sub>1</sub>', 'x_1^2'], ['3 [m/s<sup>2</sup>]', '3 [m/s^2]'], ['e<sup>x + 1</sup>*2', 'e^(x + 1)*2'],
    ['10<sup>&#8722;3</sup>', '10^(−3)'], ['(1+2)<sup>2</sup>', '(1+2)^2'], ['2*10<sup><span lang=EN>3</span></sup>', '2*10^3'], ['10<span style="vertical-align: super">3</span> + 1', '10^3 + 1'], ['a<sup>2</sup>&nbsp;+ b<sup>2</sup>', 'a^2 + b^2']]) assert.equal(colado(x), t, x);
  assert.equal(colagemNaFormula(colado('2*10<sup>3</sup>')), '2\\cdot 10^{3}'); assert.equal(colagemNaFormula(colado('10<sup>&#8722;3</sup>')), '10^{-3}');
});
test('sem sobrescrito nem subscrito, vale o texto puro', () => {
  for (const h of ['', '2*103', word('2*103'), '<style>sup{color:red}</style><p>1</p>', '<!--StartFragment-->1+1<!--EndFragment--><sup>2</sup>', '<sup></sup>1']) assert.equal(comElevados(h, '1'), null, h);
});
test('o que não se traduz com certeza é recusado como texto', () => {
  for (const x of ['30<sup>o</sup>', '10<sup>3</sup>500', '10<sup>3</sup> 500', '1010<sub>2</sub>', '<sup>3</sup>5', 'x<sub>1</sub>y', 'x<sub>a+b</sub>']) { const t = colado(x); assert.match(t, /<\/su[pb]>/, x); assert.notEqual(textoCru(colagemNaFormula(t, true)), null, x); assert.match(avisoDaVirgulaNaRegiao('formula', colagemNaFormula(t, true))?.texto ?? '', /10\^3/, x); }
  assert.match(comElevados(word('2*10<sup>3</sup>'), '2*103 e mais'), /<\/sup>/, 'o texto puro não é o do HTML');
});
test('o HTML é só lido: nada roda nem se carrega', () => {
  assert.equal(comElevados('<script>x<sup>9</sup></script><img src="http://exemplo.invalid/a" onerror="alert(1)">5<sup>2</sup>', '52'), '5^2');
  assert.equal(comElevados('5<sup title="</sup>">2</sup>', '52'), '5^2');
  const t = Date.now(); comElevados('<sup>' + '<'.repeat(200000), 'x'); comElevados('<a "'.repeat(50000) + '<sup>1</sup>', '1'); assert.ok(Date.now() - t < 2000);
});
