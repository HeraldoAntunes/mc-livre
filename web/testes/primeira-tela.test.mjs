// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A folha é a primeira tela; a prova do editor da F1 só com "?prova-do-editor" (prova com janela).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { telaInicial } from '../src/primeiraTela.ts';

test('abre na folha, sem parâmetro ou com outro', () => {
  assert.equal(telaInicial(''), 'folha');
  assert.equal(telaInicial(undefined), 'folha');
  assert.equal(telaInicial('?x=1'), 'folha');
});

test('a prova do editor só com o parâmetro de quem desenvolve', () => {
  assert.equal(telaInicial('?prova-do-editor'), 'prova');
  assert.equal(telaInicial('?a=1&prova-do-editor=1'), 'prova');
});

test('App.svelte começa na folha e só mostra as abas com a prova ligada', () => {
  const app = readFileSync(new URL('../src/App.svelte', import.meta.url), 'utf8');
  assert.match(app, /\$state<"prova" \| "folha">\(comProva \? "prova" : "folha"\)/);
  const nav = app.indexOf('<nav>');
  const se = app.lastIndexOf('{#if comProva}', nav);
  assert.ok(nav > 0 && se >= 0 && nav - se < 30, 'as abas ficam dentro do {#if comProva}');
  assert.doesNotMatch(app, /\$state<"prova" \| "folha">\("prova"\)/);
});
