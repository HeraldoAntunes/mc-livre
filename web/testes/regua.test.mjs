// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Exibir → Régua (falta para a 1.0): src/folha/regua.ts, sem janela.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { lerRegua, gravarRegua, tamanhoDoTraco, caminhoDaRegua, numerosDaRegua, faixaNaRegua, ESPESSURA_REGUA } from '../src/folha/regua.ts';
import { comandoDoAtalho, todosOsItens } from '../src/menus.ts';

const folhaSvelte = readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', 'src', 'folha', 'Folha.svelte'), 'utf8');

test('lembrada; de fábrica, desligada', () => {
  assert.equal(lerRegua(null), false);
  assert.equal(lerRegua(gravarRegua(true)), true);
  assert.equal(lerRegua(gravarRegua(false)), false);
});

test('em mm: um traço por mm, maior a cada 5 e a cada 10, com o número a cada 10', () => {
  assert.deepEqual([0, 1, 5, 7, 10, 15, 20].map(tamanhoDoTraco), [3, 1, 2, 1, 3, 2, 3]);
  const c = caminhoDaRegua(210, false);
  assert.equal((c.match(/M/g) ?? []).length, 211, 'de 0 a 210 mm');
  assert.match(c, /^M0 5v-2\.6M1 5v-1M2 5v-1/);
  assert.match(caminhoDaRegua(297, true), /M5 297h-1$/);
  assert.deepEqual(numerosDaRegua(45), [10, 20, 30, 40]);
  assert.equal(numerosDaRegua(297).length, 29);
  assert.ok(ESPESSURA_REGUA < 8, 'cabe no vão entre as páginas');
});

test('a faixa da região escolhida, na página dela', () => {
  const r = (id, pagina, x, y, w, h) => ({ id, tipo: 'formula', pagina, x, y, w, h, conteudo: 'a' });
  const regioes = [r('a', 1, 20, 30, 40, 10), r('b', 1, 70, 50, 20, 5), r('c', 2, 15, 15, 10, 10)];
  assert.deepEqual(faixaNaRegua(regioes, ['a'], 1), [20, 60, 30, 40]);
  assert.deepEqual(faixaNaRegua(regioes, ['a', 'b'], 1), [20, 90, 30, 55]);
  assert.equal(faixaNaRegua(regioes, ['a'], 2), null);
  assert.equal(faixaNaRegua(regioes, [], 1), null);
});

test('liga e desliga pelo menu Exibir, fora do papel', () => {
  const item = todosOsItens().find((i) => i.id === 'regua');
  assert.ok(item && !item.emBreve);
  assert.match(folhaSvelte, /case "regua": regua = !regua; return true;/);
  assert.match(folhaSvelte, /@media print \{ \.regua \{ display: none; \}/);
  assert.equal(comandoDoAtalho('Ctrl+R', false), 'raiz', 'sem atalho novo que roube outro');
});
