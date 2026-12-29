// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Que palavra digitada vira símbolo, e quando as letras voltam. A prova com o editor de verdade é testes/apoio/ponte.mjs.
import test from 'node:test';
import assert from 'node:assert/strict';
import { TROCAS, letrasDeVolta, simboloDepoisDoEspaco, teclaNaFormula } from '../src/teclasFormula.ts';

test('nenhum pedaço de palavra vira símbolo no meio dela', () => {
  for (const p of ['or', 'and', 'in', 'th', 'sh', 'mm', 'xx', 'sum', 'int', 'prod', 'log', 'lim', 'det', 'mod', 'max', 'min', 'gcd', 'to', 'of', 'dx', 'not', 'lt', 'gt', 'sub', 'mean'])
    assert.ok(!Object.hasOwn(TROCAS, p), p);
  for (const [p, t] of Object.entries(TROCAS)) if (/^[a-z]+$/i.test(p)) assert.ok(!t.after.split('+').includes('letter'), `${p} só no começo da palavra`);
});

test('a palavra que continua e é nome do programa volta a ser letra', () => {
  for (const [palavra, volta] of [['pis', 'pis'], ['num', 'num'], ['sina', 'sina'], ['mur', 'mur'], ['DeltaT', ''], ['alphax', ''], ['pi2', ''], ['sinx', 'sinx'], ['expo', 'expo'], ['sin2', ''], ['piR', ''], ['x', ''], ['valor', ''], ['cossec', 'cossec'], ['capi', 'capi'], ['sinh', '']])
    assert.equal(letrasDeVolta(palavra), volta, palavra);
});

const campo = (antes) => { const feitos = []; return { feitos, antes: () => antes, depois: () => '', executeCommand: (c) => { feitos.push(c); } }; };

test('o = depois do := não entra de novo', () => {
  const c = campo('x:=');
  assert.equal(teclaNaFormula(c, { key: '=' }, { indice: false }).tipo, 'tratada');
  assert.deepEqual(c.feitos, []);
  assert.equal(teclaNaFormula(campo('x'), { key: '=' }, { indice: false }).tipo, 'seguir');
});

test('o parêntese do sqrt é o da função, e o que ele fecha é a raiz', () => {
  const estado = { indice: false }, com = (volta, antes = '\\sqrt{2') => ({ ...campo(antes), abertoEmVolta: () => volta });
  assert.equal(teclaNaFormula(com(null, '\\sqrt{'), { key: '(' }, estado).tipo, 'tratada');
  const outro = com({ delimitador: '(', grupos: 0 });
  assert.equal(teclaNaFormula(outro, { key: ')' }, estado).tipo, 'seguir', 'o parêntese de dentro da raiz é dele');
  const c = com({ delimitador: null, grupos: 2, raiz: 2 });
  assert.equal(teclaNaFormula(c, { key: ')' }, estado).tipo, 'tratada');
  assert.deepEqual(c.feitos, ['moveAfterParent', 'moveAfterParent'], 'sai do denominador e da raiz');
  const d = com({ delimitador: null, grupos: 1, raiz: 1 });
  assert.equal(teclaNaFormula(d, { key: ')' }, estado).tipo, 'seguir', 'a raiz da tecla \\ não espera parêntese');
});

test('o colchete no começo do parêntese é matriz, e não índice', () => {
  assert.equal(teclaNaFormula(campo('\\mathrm{inversa}\\left('), { key: '[' }, { indice: false }).tipo, 'seguir');
  assert.equal(teclaNaFormula(campo('v'), { key: '[' }, { indice: false }).tipo, 'tratada');
});

test('na unidade, kOmega e muOmega levam o Ω, e psi continua psi no motor', () => {
  assert.equal(letrasDeVolta('kOmega', true), 'k\\Omega');
  assert.equal(letrasDeVolta('kOmega'), 'kOmega');
});

test('fechar o parêntese sai do denominador e do expoente; a barra entre colchetes separa linhas', () => {
  const com = (delimitador, grupos, antes = 'x') => ({ ...campo(antes), abertoEmVolta: () => ({ delimitador, grupos }) });
  const a = com('(', 2);
  assert.equal(teclaNaFormula(a, { key: ')' }, { indice: false }).tipo, 'seguir');
  assert.deepEqual(a.feitos, ['moveAfterParent', 'moveAfterParent']);
  const b = com('[', 0);
  assert.equal(teclaNaFormula(b, { key: '|' }, { indice: false }).tipo, 'tratada');
  assert.deepEqual(b.feitos, [['insert', '\\mid ']]);
  const c = com('(', 1);
  teclaNaFormula(c, { key: ']' }, { indice: false });
  assert.deepEqual(c.feitos, []);
});

test('o conectivo só depois de uma comparação completa', () => {
  const c = campo('\\mathrm{se}\\left(a>0\\:e');
  assert.equal(teclaNaFormula(c, { key: ' ' }, { indice: false }).tipo, 'tratada');
  assert.deepEqual(c.feitos, ['deleteBackward', ['insert', '\\operatorname{e}\\:']]);
  for (const antes of ['x>\\:e', '2\\:e', 'a+b\\:e', 'se(x>2;3\\:e']) assert.equal(teclaNaFormula(campo(antes), { key: ' ' }, { indice: false }).tipo, 'seguir', antes);
});

test('depois do espaço, a palavra também vira símbolo: cos theta', () => {
  assert.equal(simboloDepoisDoEspaco('theta', 'F\\cdot\\cos\\:thet'), '\\theta');
  assert.equal(simboloDepoisDoEspaco('eta', 'F\\cdot\\cos\\:thet'), ''); // o pedaço da palavra, não
  assert.equal(simboloDepoisDoEspaco('theta', 'betthet'), '');
  assert.equal(simboloDepoisDoEspaco('tempo', '\\:temp'), '');
});

test('o = sai do expoente, do denominador e da raiz, e não toca no subscrito nem no segundo sinal', () => {
  const com = (grupos, antes, mais = {}) => ({ ...campo(antes), gruposAntesDoIgual: () => grupos, ...mais }), igual = (c, estado = { indice: false }) => teclaNaFormula(c, { key: '=' }, estado).tipo;
  const a = com(1, '2^{3');
  assert.equal(igual(a), 'seguir');
  assert.deepEqual(a.feitos, ['moveAfterParent']);
  const b = com(2, '\\frac{1}{x^{2'), raiz = { indice: false, raizes: 1 };
  igual(b, raiz);
  assert.deepEqual([b.feitos.length, raiz.raizes], [2, 0]);
  for (const [antes, key] of [['2^{3\\:', '='], ['\\frac{5!}{3!', '='], ['2^{x!', '='], ['x^{2', '<'], ['x^{2', '>'], ['\\mathrm{lim}\\left(\\frac{a}{x', ';']]) { const c = com(1, antes); teclaNaFormula(c, { key }, { indice: false }); assert.deepEqual(c.feitos, ['moveAfterParent'], antes + key); }
  const seta = com(1, 'x^{2-'); assert.equal(teclaNaFormula(seta, { key: '>' }, { indice: false }).tipo, 'tratada'); assert.deepEqual(seta.feitos, ['deleteBackward', 'moveAfterParent', ['insert', '\\to ']]);
  const fora = com(0, 'x-'); assert.equal(teclaNaFormula(fora, { key: '>' }, { indice: false }).tipo, 'seguir'); assert.deepEqual(fora.feitos, []);
  for (const antes of ['2^{x<', '2^{x>', '2^{x=', '2^{x-', '2^{x\\lt ']) { const c = com(1, antes); igual(c); assert.deepEqual(c.feitos, [], antes); }
  const s = com(0, '\\sum_{i'), t = com(1, '\\text{a', { noTexto: () => true });
  igual(s); igual(t);
  assert.deepEqual([s.feitos, t.feitos], [[], []]);
});
