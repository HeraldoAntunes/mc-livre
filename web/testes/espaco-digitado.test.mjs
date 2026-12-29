// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Algarismo, espaço, algarismo, digitado, é recusado; colado ou do arquivo, não muda. Digitado de verdade, com o motor: testes/apoio/espaco-e-valor-no-navegador.mjs.
import test from 'node:test';
import assert from 'node:assert/strict';
import { MARCA, COLADO_NO_GRUPO, marcarEspaco, semMarca, doArquivo, doisNumeros } from '../src/espacoDigitado.ts';
import { avisoDaVirgula } from '../src/naTela.ts';
import { teclaNaFormula, digitarNaFormula, esquecerPendencias } from '../src/teclasFormula.ts';

const S = '\\:';
test('entre dois algarismos, dentro e fora de fração, expoente, raiz e índice, o espaço leva a marca', () => {
  for (const [l, a, b] of [[`\\frac51${S}000=`, '\\frac51', '000='], [`\\frac{250}{1}${S}000=`, '\\frac{250}{1}', '000='], [`\\left(1+0{,}01\\right)^1${S}200=`, '\\left(1+0{,}01\\right)^1', '200='], [`x^{12}${S}5`, 'x^{12}', '5'],
    [`\\sqrt{10${S}000}`, '\\sqrt{10', '000}'], [`v_{\\left\\lbrack 1${S}000\\right\\rbrack}`, 'v_{\\left\\lbrack 1', '000\\right\\rbrack}'], [`1${S}\\frac{000}{5}`, '1', '\\frac{000}{5}'], [`6${S}\\frac32`, '6', '\\frac32'], [`2${S}${S}3`, '2', '3'],
    [`x${S}5`, 'x', '5'], [`\\frac{F}{d${S}3}`, '\\frac{F}{d', '3}'], [`x^{a}${S}3`, 'x^{a}', '3'], [`\\frac{a}{b}${S}3`, '\\frac{a}{b}', '3'], [`\\sqrt{x}${S}3`, '\\sqrt{x}', '3'], [`v_1${S}5`, 'v_1', '5'], [`2{,}5${S}3`, '2{,}5', '3']]) assert.equal(marcarEspaco(l), a + MARCA + b, l);
  assert.equal(marcarEspaco(`1${S}234${S}567`), `1${MARCA}234${MARCA}567`);
});
test('o resto dos espaços fica como está', () => {
  for (const l of [`1${S}+${S}2`, `2${S}x`, `e${S}5`, `\\sin${S}30`, `sen${S}30`, `sen^2${S}30`, `log_{2}${S}8`, `v_{max}${S}5`, `\\sum_{k=1}^{10}${S}3`, `\\int_0^1${S}2x`, `max(1;${S}2)`, `1${S}\\frac12`, `\\text{"1${S}000"}`, `\\mathrm{kg}${S}2`, '1000', '\\frac12x', `5${S}\\left\\lbrack m\\right\\rbrack`, `x^2${S}`])
    assert.equal(marcarEspaco(l), l, l);
});
test('o que veio colado ou já estava na linha não muda; o que se digita ao lado, sim', () => {
  const velha = `1${S}000+2`, antigos = doArquivo(velha);
  assert.equal(marcarEspaco(`1${S}000+2=`, antigos), `1${S}000+2=`);
  assert.equal(marcarEspaco(`1${S}000+2+5${S}000`, antigos), `1${S}000+2+5${MARCA}000`);
  assert.equal(marcarEspaco(`1${S}000+1${S}000`, antigos), `1${S}000+1${MARCA}000`, 'um só veio do arquivo');
  assert.deepEqual(doArquivo(`1${MARCA}000`), []);
  let colou = null; const campo = { executeCommand() {}, antes: () => '', depois: () => '', colou: (l) => { colou = l; } };
  digitarNaFormula(campo, [{ colar: '1 000' }], { indice: false }); assert.ok(colou, 'a colagem conta à tela o que entrou');
});
test('a marca sai quando os números deixam de ser vizinhos', () => {
  assert.equal(marcarEspaco(`1\\cdot${MARCA}000`), `1\\cdot${S}000`);
  assert.equal(marcarEspaco(`1${MARCA}`), `1${S}`);
  assert.equal(semMarca(`1${MARCA}000`), `1${S}000`);
});
test('a mensagem ensina o número inteiro, e lembra o * quando podia ser multiplicação', () => {
  const diz = (l) => avisoDaVirgula(marcarEspaco(l))?.texto ?? null;
  assert.equal(diz(`\\frac51${S}000=`), 'o espaço não separa milhar: escreva 1000');
  assert.equal(diz(`12${S}500=`), 'o espaço não separa milhar: escreva 12500. Se é uma multiplicação, ponha o sinal: 12*500');
  assert.equal(diz(`\\frac12${S}500=`), 'o espaço não separa milhar: escreva 2500. Se é uma multiplicação, ponha o sinal: *500');
  assert.equal(diz(`1${S}234${S}567{,}89=`), 'o espaço não separa milhar: escreva 1234567,89');
  assert.match(diz(`2${S}3^2=`), /Para multiplicar, escreva 2\*3$/);
  assert.equal(diz(`2${S}3`), null, 'sem o =, a linha é só escrita');
  assert.equal(doisNumeros('1+1='), null);
});
test('1 / 2 e 3 !: a barra, o ^ e o ! pegam o termo antes do espaço', () => {
  for (const key of ['/', '^', '!', '%', '°']) { const feitos = [], campo = { executeCommand: (c) => { feitos.push(c); }, antes: () => '1\\:', depois: () => '', espacosAntes: () => 2 }; teclaNaFormula(campo, { key }, { indice: false }); assert.deepEqual(feitos.slice(0, 2), ['deleteBackward', 'deleteBackward'], key); }
});
test('algarismo digitado colado numa fração, num expoente ou numa raiz já fechados: falta o sinal', () => {
  for (const [l, f] of [['\\frac12500=', '\\frac12' + COLADO_NO_GRUPO + '500='], ['\\frac{1}{x}4', '\\frac{1}{x}' + COLADO_NO_GRUPO + '4'], ['2^34=', '2^3' + COLADO_NO_GRUPO + '4='], ['2^{10}4', '2^{10}' + COLADO_NO_GRUPO + '4'], ['\\sqrt425', '\\sqrt4' + COLADO_NO_GRUPO + '25'], ['\\sqrt[3]{8}5', '\\sqrt[3]{8}' + COLADO_NO_GRUPO + '5']]) { assert.equal(marcarEspaco(l), f, l); assert.equal(marcarEspaco(l, doArquivo(l)), l, 'do arquivo ou colado não muda'); assert.equal(semMarca(f), l); }
  for (const l of ['1234567', '2^{1234}', '\\frac{12}{345}', 'x_{12}', 'x_12', '\\frac{\\mathrm{d}}{\\mathrm{d}x}3x', '\\sum_{k=1}^{3}2k', '\\int_0^12x', '\\sin^2{30}', '\\left(1+2\\right)3', '2{,}5', '0\\ldots10', '\\frac12x', '\\begin{bmatrix}1&2\\\\3&4\\end{bmatrix}', '1\\mathord{,}000', 'R2', '\\log_{2}8']) assert.equal(marcarEspaco(l), l, l);
  assert.equal(avisoDaVirgula(marcarEspaco('\\frac12500='))?.texto, 'falta o sinal antes de 500. Para multiplicar, escreva *500');
  const longa = '9'.repeat(9000), t = Date.now(); marcarEspaco(`${longa}+\\frac{${longa}}{2}`); assert.ok(Date.now() - t < 500);
});
test('sqrt((1+3)*4): a raiz engole um ( só; o segundo é da conta', () => {
  const feitos = [], estado = { indice: false }, campo = { executeCommand: (c) => { feitos.push(c); }, antes: () => '\\sqrt{', depois: () => '' };
  assert.equal(teclaNaFormula(campo, { key: '(' }, estado).tipo, 'tratada'); assert.equal(estado.raizes, 1);
  assert.equal(teclaNaFormula(campo, { key: '(' }, estado).tipo, 'seguir'); assert.equal(estado.raizes, 1);
});
test('depois de um clique, a tecla seguinte não desfaz o que a anterior fez em outro lugar', () => {
  for (const [estado, key] of [[{ indice: false, saida: [{ tipo: 'fracao', lugar: null, indice: false, numero: true }] }, '['], [{ indice: false, eComercial: true }, '&'], [{ indice: false, volta: { letra: 'â', espacos: 0 } }, 'm']]) {
    const feitos = [], campo = { executeCommand: (c) => { feitos.push(c); }, antes: () => '12', depois: () => '3' };
    esquecerPendencias(estado); teclaNaFormula(campo, { key }, estado); assert.ok(!feitos.includes('deleteBackward') && !feitos.includes('undo'), key);
  }
});
