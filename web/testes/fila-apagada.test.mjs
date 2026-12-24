// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Clique duplo numa fórmula, digitar logo e apertar Esc: a edição não fechava, e o MathLive ia para o modo LaTeX. A causa: no proxy do Svelte, a chave
// apagada depois de uma cópia continua respondendo a Object.hasOwn, com o valor undefined.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { proxy } from '../node_modules/svelte/src/internal/client/proxy.js';

test('no proxy do Svelte, só o valor diz se a fila ainda existe', () => {
  const filas = proxy({ ...proxy({ a: { passos: [] } }) });
  delete filas.a;
  assert.equal(filas.a, undefined);
});

test('a folha nunca pergunta por uma fila com Object.hasOwn', () => {
  const folha = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8');
  assert.doesNotMatch(folha, /hasOwn\(filas/);
  assert.ok(folha.match(/filas\[\w+\] instanceof FilaFormula/g).length >= 6);
});
