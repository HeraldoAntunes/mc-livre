// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O decimal e o milhar na tela (src/notacao.ts): o que aparece, o que se copia, e a volta para a forma neutra em cada idioma e em cada escolha. Nunca volta outro número.
import test from 'node:test'; import assert from 'node:assert/strict';
import { sinais, comMilhar, resultadoComMilhar, semMilhar, lerNotacao, contagemEmGrupos } from '../src/notacao.ts';

const LINGUAS = ['pt-BR', 'en', 'es', 'zh', 'ru'], A = { decimal: 'auto', milhar: true }, V = { decimal: ',', milhar: true }, P = { decimal: '.', milhar: true }, N = '\u00a0';

test('os sinais de cada idioma e de cada escolha', () => {
  assert.deepEqual(LINGUAS.map((l) => comMilhar(`1234567${sinais(l, A).decimal}5`, l, A)), ['1.234.567,5', '1,234,567.5', `1${N}234${N}567,5`, '1,234,567.5', `1${N}234${N}567,5`]);
  for (const l of LINGUAS) { assert.deepEqual(sinais(l, V), { decimal: ',', argumento: ';', milhar: '.' }); assert.deepEqual(sinais(l, P), { decimal: '.', argumento: ',', milhar: ',' });
    for (const n of [A, V, P]) { const s = sinais(l, n); assert.equal(new Set([s.decimal, s.milhar]).size, 2); assert.notEqual(s.decimal, s.argumento); } }
});
test('entra a partir de 1000, só na parte inteira, e sai com a opção desligada', () => {
  const p = (x, n = A) => comMilhar(x, 'pt-BR', n);
  assert.deepEqual(['999', '1000', '-1000', '−25000,1234', '0,12345', '1,23456789e10', '1e300', '12a4567', ''].map((x) => p(x)), ['999', '1.000', '-1.000', '−25.000,1234', '0,12345', '1,23456789e10', '1e300', '12a4567', '']);
  assert.equal(p('1234567', { ...A, milhar: false }), '1234567'); assert.equal(contagemEmGrupos(12000, 'es', A), `12${N}000`);
});
test('no resultado em LaTeX: expoente, índice, nome, texto e unidade não mudam', () => {
  const r = (x, l = 'pt-BR', n = A) => resultadoComMilhar(x, l, n);
  for (const [de, para] of [['1234{,}5\\,\\mathrm{W}', '1{.}234{,}5\\,\\mathrm{W}'], ['1{,}23456\\cdot10^{3000}', '1{,}23456\\cdot10^{3000}'], ['x_{1000}+x^{2000}+2000\\cdot x', 'x_{1000}+x^{2000}+2{.}000\\cdot x'], ['\\text{"lote 2024"}', '\\text{"lote 2024"}'],
    ['\\begin{bmatrix}1000&999\\\\-25000{,}5&0{,}1234\\end{bmatrix}', '\\begin{bmatrix}1{.}000&999\\\\-25{.}000{,}5&0{,}1234\\end{bmatrix}'], ['\\frac{5863}{10}', '\\frac{5{.}863}{10}'], ['1200-3400\\mathrm{i}', '1{.}200-3{.}400\\mathrm{i}'],
    ['\\begin{array}{c|c}\\underline{f(1000)}&2000\\end{array}', '\\begin{array}{c|c}\\underline{f(1000)}&2{.}000\\end{array}'], ['2^1000', '2^1000'.replace('1000', '1000')]]) assert.equal(r(de), para, de);
  assert.equal(r('1234.5\\,\\mathrm{W}', 'en'), '1{,}234.5\\,\\mathrm{W}'); assert.equal(r('1234567{,}5', 'ru'), '1\\,234\\,567{,}5');
  assert.equal(r('\\max\\left(a,1000\\right)', 'en'), '\\max\\left(a,1000\\right)', 'com separador à vista, a vírgula do milhar se confundiria'); assert.equal(r('\\max\\left(a;1000\\right)', 'pt-BR'), '\\max\\left(a;1{.}000\\right)');
});
test('o que se copia é o número sem milhar, inteiro ou um pedaço, em toda língua e escolha', () => {
  for (const l of LINGUAS) for (const n of [A, V, P, { ...A, milhar: false }]) for (const inteiro of ['0', '7', '999', '1000', '25000', '999999', '1000000', '1234567890']) for (const casas of ['', '5', '123', '1234', '000']) for (const s of ['', '-']) {
    const d = sinais(l, n).decimal === ',' ? '{,}' : '.', x = `${s}${inteiro}${casas && d + casas}`;
    if (n.milhar && inteiro.length > 4) { const v = comMilhar(inteiro, l, n), pedaco = v.slice(0, 5); assert.equal(semMilhar(pedaco, l, n), pedaco.replace(/\D/g, '')); } // um pedaço de 1.234.567
    for (const y of [x, `${x}\\,\\mathrm{m}`, `\\begin{bmatrix}${x}&${x}\\\\1&2\\end{bmatrix}`, `${x}+${inteiro}\\mathrm{i}`]) { const visto = resultadoComMilhar(y, l, n); assert.equal(semMilhar(visto, l, n), y); assert.equal(semMilhar(visto.replace(/\{([.,])\}/g, '$1'), l, n), y.replace(/\{,\}/g, ',')); }
  }
});
test('a escolha guardada, e a estragada vira a automática', () => {
  assert.deepEqual(lerNotacao('{"decimal":".","milhar":false}'), { decimal: '.', milhar: false }); for (const x of [null, '', 'x', '[]', '{"decimal":";"}', '3']) assert.deepEqual(lerNotacao(x), A);
});
