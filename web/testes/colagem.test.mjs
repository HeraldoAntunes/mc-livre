// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O texto colado numa fórmula (src/colagem.ts). O editor lia `200*10% + 5` como 2000 e `6,02·10^23` como 1806. O motor confere a mesma lista em motor/tests/test_colagem.py;
// no programa montado, testes/apoio/colagem-no-navegador.mjs.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { colagemNaFormula, sinaisDeTexto } from '../src/colagem.ts';
import { cru } from '../src/folha/textoCru.ts';
import { digitarNaFormula, teclaNaFormula } from '../src/teclasFormula.ts';

test('a lista que o motor confere sai igual', () => {
  const casos = JSON.parse(readFileSync(new URL('apoio/colagem.json', import.meta.url), 'utf8'));
  assert.ok(casos.length > 240);
  for (const [texto, latex] of casos) assert.equal(colagemNaFormula(texto), latex, texto);
});

test('porcentagem, potência e os sinais do PDF', () => {
  for (const [t, l] of [['200*10% + 5', '200\\cdot 10\\%+5'], ['6,02·10^23', '6{,}02\\cdot 10^{23}'], ['2^10', '2^{10}'], ['2–1', '2-1'], ['10⁻³', '10^{-3}'], ['√(16)', '\\sqrt{16}'], ['2,5*10^-6', '2{,}5\\cdot 10^{-6}'],
    ['a/b/c', '\\frac{\\frac{a}{b}}{c}'], ['2^3^2', '2^{3^{2}}'], ['2½', '\\left(2+\\frac{1}{2}\\right)'], ['b₂', 'b_{2}'], ['5 [m/s²]', '5\\left\\lbrack m/s^{2}\\right\\rbrack'], ['12 500', '12500'], ['2.5', '2\\mathord{,}5'],
    ['2x^2+3x-1', '2x^{2}+3x-1'], ['  x := 3\n', 'x:=3'], ['x\u00a0+\u20091', 'x+1']]) assert.equal(colagemNaFormula(t), l, t);
});

test('o que tem duas leituras não vira número', () => {
  for (const t of ['2 1/2', '3\n4', '1/2x', 'x^2y', '6 3/2', 'a := 2\nb := 3', '1,234.56', 'max(1, 2)', '(1+2', '√2x', 'x∈y']) assert.equal(colagemNaFormula(t, true), cru(sinaisDeTexto(t.replace(/\s*\n\s*/g, ' '))), t);
  assert.equal(colagemNaFormula('12 50'), '12\\:50'); // o motor recusa: há um espaço entre dois números
});

test('LaTeX segue para o editor, com o % protegido', () => {
  for (const [t, l] of [['\\frac{1}{2}+10%', '\\frac{1}{2}+10\\%'], ['10\\%', '10\\%'], ['x^{10}', 'x^{10}'], ['$$ \\sqrt{2} $$', '\\sqrt{2}'], ['$x^12$', 'x^{12}']]) assert.equal(colagemNaFormula(t), l, t);
});

test('a colagem guardada antes de o campo abrir passa pelo mesmo leitor, e ² fecha o expoente', () => {
  const campo = (antes = '') => { const feitos = []; return { feitos, antes: () => antes, depois: () => '', executeCommand: (c) => { feitos.push(c); } }; };
  const a = campo(); digitarNaFormula(a, [{ colar: '10^12' }], { indice: false });
  assert.equal(a.feitos[0][1], '10^{12}');
  const b = campo('v'); assert.equal(teclaNaFormula(b, { key: '²', ctrlKey: true, altKey: true }, { indice: false }).tipo, 'tratada');
  assert.deepEqual(b.feitos, ['moveToSuperscript', ['insert', '2'], 'moveAfterParent']);
});

test('o que o ataque achou: a lista que o motor calcula sai igual', () => {
  const casos = JSON.parse(readFileSync(new URL('apoio/colagem-valores.json', import.meta.url), 'utf8'));
  assert.ok(casos.length > 90);
  for (const [texto, latex] of casos) assert.equal(colagemNaFormula(texto, true), latex, texto);
});

test('no meio da fórmula, o que não é conta vai como veio, e o ½ sozinho vai sem parênteses', () => {
  for (const t of ['25/12/2031', '10\t200', '6,02 x 10^23', '2.10^3', '12 50½']) assert.match(colagemNaFormula(t), /^\\texttt\{/, t);
  assert.equal(colagemNaFormula('10\t200'), '\\texttt{10 ⇥ 200}');
  assert.equal(colagemNaFormula('½'), '\\frac{1}{2}'); // depois de um 3, o motor lê 3 1/2 e recusa com as duas leituras
  assert.equal(colagemNaFormula('½ [in]'), '\\frac{1}{2}\\left\\lbrack in\\right\\rbrack');
});

test('o expoente que o PDF perdeu: quais números colados no 10 entram na regra', () => {
  const recusa = (t) => colagemNaFormula(t, true).startsWith('\\texttt');
  const pegos = Array.from({ length: 2000 }, (_, k) => k).filter((k) => recusa(`3,0·${k}`));
  assert.deepEqual(pegos, [...Array.from({ length: 9 }, (_, k) => 101 + k), ...Array.from({ length: 90 }, (_, k) => 1010 + k)]); // 101 a 109 e 1010 a 1099
  assert.deepEqual([3, 12, 101, 105, 108, 110, 1023].filter((k) => recusa(`3*${k}`)), []); // inteiro com asterisco é conta comum
  assert.equal(colagemNaFormula('3,0·108', true), '\\texttt{3,0·108}'); // o sinal fica como veio
});

test('o negativo da planilha só no começo da conta', () => {
  assert.match(colagemNaFormula('(120,00)', false, true), /texttt/); // depois de x:=
  assert.equal(colagemNaFormula('(3,50)'), '\\left(3{,}50\\right)'); // no meio da fórmula, depois de 2· ou de f
  const campo = (antes) => { const feitos = []; return { feitos, antes: () => antes, depois: () => '', executeCommand: (c) => { feitos.push(c); } }; };
  for (const [antes, recusa] of [['x:=', true], ['', true], ['2\\cdot', false], ['f', false]]) { const c = campo(antes); digitarNaFormula(c, [{ colar: '(3,50)' }], { indice: false }); assert.equal(/texttt/.test(c.feitos[0][1]), recusa, antes); }
});

test('função sem parênteses segue para a mensagem que ensina cos(2x), e nome comum com número ao lado não', () => {
  assert.equal(colagemNaFormula('cos 2x', true), 'cos\\:2x');
  assert.match(colagemNaFormula('x 5', true), /texttt/);
});

test('o expoente perdido com qualquer coeficiente: 12·10⁻⁶, 200·10⁹, 4π·10⁻⁷ e o − do PDF', () => {
  const recusa = (t) => colagemNaFormula(t, true).startsWith('\\texttt');
  for (const t of ['12·10-6*2*50', '0,5·10-3', '96,5·103', '200·109 [Pa]', '1.200·10-3', '4π·10-7', '4·π·10-7', '(4π·10-7)*2', 'π·10-3', '9,8·10−2*2', '12×10–6', '2·4·10-7', '7 · 10 -3']) assert.ok(recusa(t), t);
  assert.equal(colagemNaFormula('4·π·10-7', true), '\\texttt{4·π·10-7}'); // os sinais ficam como vieram
  // contas comuns: com asterisco, com o 100 e o 1000, com espaço dos dois lados, com nome no lugar do número
  for (const t of ['12*10-6', '200*109', '2*10-5', '3*105', '200·100', '12·1000', '12·110', '5·12', '9,8·10 - 5', '12·10', 'x·10-6', 'a_10·105', '12·10^-6', '4π·10^-7', '12·10⁻⁶', '25·104,5']) assert.ok(!recusa(t), t);
});
