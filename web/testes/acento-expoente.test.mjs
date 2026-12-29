// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// No ABNT2 o ^ é acento e espera a letra seguinte: 2^a gravava 2â, x^e gravava xê, sem aviso. Depois de um termo ele é sempre o expoente. O teclado de verdade: testes/apoio/teclado-no-navegador.mjs.
import test from 'node:test';
import assert from 'node:assert/strict';
import { letraDoExpoente, classeDoNome, digitarNaFormula } from '../src/teclasFormula.ts';
import { deTeclaComum } from '../src/entradaComposta.ts';

test('depois de número, nome, parêntese, colchete ou unidade, o circunflexo é o expoente', () => {
  for (const antes of ['2', '2{,}5', 'x', 'x_{1}', '\\pi ', '\\alpha', '\\left(1+2\\right)', '\\left|x\\right|', 'v_{\\left\\lbrack 1\\right\\rbrack }', '3\\left\\lbrack \\mathrm{m}\\right\\rbrack ',
    '3\\left\\lbrack \\mathrm{m', '\\frac{1}{2}', '\\exponentialE', '5!', '8\\%', 'x\\:', 'a+b', '2\\cdot k', '(1+2)'])
    for (const [c, l] of [['â', 'a'], ['ê', 'e'], ['î', 'i'], ['ô', 'o'], ['û', 'u'], ['Â', 'A'], ['a\u0302', 'a']]) assert.equal(letraDoExpoente(c, antes), l, `${antes} ${c}`);
});

test('sem nada antes, ou depois de um sinal, é a letra acentuada', () => {
  for (const antes of ['', ' ', '2+', '2\\cdot ', '3\\times', 'x:=', 'x=', '\\left(', '\\sqrt{', '\\frac{', '\\max\\left(1{;}', '1{;}', '2\\mathord{,}', '\\left\\lbrack ', 'x\\le ', '-', '\\frac{1}{\\placeholder{}'])
    assert.equal(letraDoExpoente('ê', antes), null, antes);
});

test('os outros acentos e as outras letras não mudam', () => {
  for (const c of ['á', 'à', 'ã', 'ä', 'é', 'õ', 'ç', 'a', '^', '~', '2', 'ấ', '^a']) assert.equal(letraDoExpoente(c, '2'), null, c);
});

test('na fila de teclas: 2 e â viram 2, ^ e a; no texto, a letra fica', () => {
  const campo = (texto) => { let v = '', teclas = []; return { teclas, executeCommand: (c) => { if (Array.isArray(c) && c[0] === 'typedText') { v += c[1]; teclas.push(c[1]); } }, antes: () => v, depois: () => '', noTexto: () => texto }; };
  const a = campo(false); digitarNaFormula(a, '2â', { indice: false }); assert.deepEqual(a.teclas, ['2', '^', 'a']);
  const b = campo(false); digitarNaFormula(b, 'âb', { indice: false }); assert.deepEqual(b.teclas, ['â', 'b']);
  const c = campo(true); digitarNaFormula(c, '2â', { indice: false }); assert.deepEqual(c.teclas, ['2', 'â']);
});

test('o â que chega pronto (Win + ponto, ditado) passa pela mesma regra; o á, não', () => {
  assert.equal(deTeclaComum('â'), false);
  assert.equal(deTeclaComum('a\u0302'), false);
  for (const c of ['á', 'ã', 'a', '^', 'ç']) assert.equal(deTeclaComum(c), true, c);
});

test('duas letras ou mais antes: é o acento da palavra; uma letra só, número, x_1 e R2: é o expoente', () => {
  for (const p of ['dist', 'resist', 'pot', 'tr', 'fen', 'DIST', '2\\cdot dist', '2dist', 'x+pot', 'área', 'x2y']) { assert.equal(classeDoNome(p), 'palavra', p); assert.equal(letraDoExpoente('â', p), null, p); }
  for (const p of ['c', '2c', 'b\\cdot a', 'x+e', 'C']) { assert.equal(classeDoNome(p), 'letra', p); assert.equal(letraDoExpoente('â', p), 'a', p); }
  for (const p of ['2', 'x_1', 'x_{max}', 'R2', 'v.max', '\\alpha', ')']) assert.equal(classeDoNome(p), 'termo', p);
});
test('câmara: a letra depois da vogal traz o acento de volta; sinal, espaço, algarismo e seta, não', () => {
  const campo = () => { let v = ''; return { valor: () => v, executeCommand: (c) => { if (c === 'deleteBackward') v = v.slice(0, -1); else if (Array.isArray(c)) v += c[1]; }, apagarLugar() { v = v.replace(/\^$/, ''); }, antes: () => v, depois: () => '' }; };
  const digitado = (t) => { const c = campo(); digitarNaFormula(c, t, { indice: false }); return c.valor(); };
  assert.equal(digitado('câmara'), 'câmara'); assert.equal(digitado('pêndulo'), 'pêndulo'); assert.equal(digitado('CÂMARA'), 'CÂMARA'); assert.equal(digitado('distância'), 'distância');
  assert.equal(digitado('b*âb').endsWith('âb'), true);
  for (const [t, fica] of [['xê', 'x^e'], ['xê+1', 'x^e+1'], ['xê2', 'x^e2'], ['xê y', 'x^e y'], ['x^ab', 'x^ab'], ['2âb', '2^ab']]) assert.equal(digitado(t), fica, t);
});
