// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O ponto da unidade (C8) e a regra do espaço que sai do expoente e da fração (C11, desligada na 1.1), sem o editor. Digitados de verdade: testes/apoio/uso-no-navegador.mjs e espaco-no-navegador.mjs.
import test from 'node:test';
import assert from 'node:assert/strict';
import { dentroDaUnidade, teclaNaFormula, ESPACO_SAI } from '../src/teclasFormula.ts';

test('4 [N.m]: entre colchetes de unidade o ponto é o vezes; no vetor, continua o do nome', () => {
  for (const [fora, dentro] of [['4\\:', 'N'], ['4', '\\mathrm{kN}'], ['x', 'kgf'], ['4\\:', 'm^2'], ['\\left(2\\right)', 'kg']]) assert.equal(dentroDaUnidade({ fora, dentro }), true, dentro);
  for (const [fora, dentro] of [['a:=', 'v'], ['', 'v'], ['4\\:', '2'], ['4\\:', ''], ['4\\:', 'N+m']]) assert.equal(dentroDaUnidade({ fora, dentro }), false, `${fora} ${dentro}`);
});

test('o espaço sai, e a tecla seguinte confirma ou desfaz', () => {
  const novo = (tipo = 'fracao', antes = '2') => { const feitos = [], campo = { executeCommand: (c) => { feitos.push(Array.isArray(c) ? c.slice(0, 2).join(' ') : c); }, antes: () => antes, depois: () => '', espacoSai: () => tipo }, estado = { indice: false };
    assert.equal(teclaNaFormula(campo, { key: ' ' }, estado).tipo, 'seguir'); assert.deepEqual(feitos, ['moveAfterParent']); feitos.length = 0; campo.espacoSai = () => null; return { feitos, campo, estado }; };
  const VOLTA = ['deleteBackward', 'moveToPreviousChar'];
  for (const key of ['+', '-', '*', '/', '×', '÷', '·', '=', ':', ';', ')', ']', '}', '<', '>', '≤', '≥', '≠', 'x', 'e', 'π', '(', '|']) { const { feitos, campo, estado } = novo(); teclaNaFormula(campo, { key }, estado); assert.notDeepEqual(feitos.slice(0, 2), VOLTA, key); assert.equal(estado.saida, null, key); }
  for (const key of ['^', '_', '!', '%', '°', "'", ',', '.', '5', 'Delete', '#', '@', '~', '\\', '²']) { const { feitos, campo, estado } = novo(); teclaNaFormula(campo, { key }, estado); assert.deepEqual(feitos.slice(0, 2), VOLTA, key); assert.equal(estado.saida, null, key); }
  { const { feitos, campo, estado } = novo(); teclaNaFormula(campo, { key: '[' }, estado); assert.deepEqual(feitos.slice(0, 3), [...VOLTA, 'insert \\:'], '100 [km]/2 [h]: o colchete fica junto do 2'); }
  { const { feitos, campo, estado } = novo('outro'); teclaNaFormula(campo, { key: '[' }, estado); assert.ok(!feitos.includes('deleteBackward'), '10^3 [Pa]: a unidade é da potência'); }
  for (const e of [{ key: 'Backspace' }, { key: 'z', ctrlKey: true }]) { const { feitos, campo, estado } = novo(); assert.equal(teclaNaFormula(campo, e, estado).tipo, 'tratada'); assert.deepEqual(feitos, VOLTA); assert.equal(teclaNaFormula(campo, { key: 'z', ctrlKey: true }, estado).tipo, 'seguir', 'depois disso, o Desfazer é o de sempre'); }
  for (const key of ['ArrowRight', 'Enter', 'Tab', 'Escape', 'Home']) { const { feitos, campo, estado } = novo(); teclaNaFormula(campo, { key }, estado); assert.ok(!feitos.includes('deleteBackward'), key); assert.equal(estado.saida, null, key); }
  { const { feitos, campo, estado } = novo(); teclaNaFormula(campo, { key: ' ' }, estado); teclaNaFormula(campo, { key: 'Shift' }, estado); teclaNaFormula(campo, { key: '!' }, estado); assert.deepEqual(feitos.slice(0, 3), ['deleteBackward', ...VOLTA], 'dois espaços: os dois se desfazem'); }
});

test('na 1.1 a tecla espaço não sai de nada', () => {
  assert.equal(ESPACO_SAI, false);
  const feitos = [], campo = { executeCommand: (c) => { feitos.push(c); }, antes: () => '2', depois: () => '' }, estado = { indice: false };
  assert.equal(teclaNaFormula(campo, { key: ' ' }, estado).tipo, 'seguir'); assert.deepEqual(feitos, []); assert.equal(estado.saida ?? null, null);
});
