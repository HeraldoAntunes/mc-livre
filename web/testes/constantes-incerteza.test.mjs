// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Auditoria, achado 20: o quadro de constantes mostra a incerteza das constantes medidas, sem janela.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { numeroBr, textoDaIncerteza } from '../src/folha.ts';

test('20: número do motor em pt-BR, com potência de 10', () => {
  assert.equal(numeroBr('2.2e-05'), '2,2 × 10⁻⁵');
  assert.equal(numeroBr('1.5e-15'), '1,5 × 10⁻¹⁵');
  assert.equal(numeroBr('4.5e+25'), '4,5 × 10²⁵');
  assert.equal(numeroBr('55'), '55');
});

test('20: só a constante medida ganha a linha da incerteza', () => {
  assert.equal(textoDaIncerteza({ nome: 'G_N', natureza: 'medida', incerteza: '1.5e-15', incerteza_relativa: '2.2e-05' }),
    'incerteza relativa 2,2 × 10⁻⁵');
  assert.equal(textoDaIncerteza({ nome: 'c_0', natureza: 'exata' }), '');
  assert.equal(textoDaIncerteza({ nome: 'ρ_agua', natureza: 'convenção' }), '');
  const quadro = readFileSync(new URL('../src/folha/QuadroConstantes.svelte', import.meta.url), 'utf8');
  assert.match(quadro, /\{#if textoDaIncerteza\(c\)\}<span class="incerteza">/);
  assert.match(quadro, /incerteza padrão \$\{numeroBr\(c\.incerteza\)\} \(SI\)/);
});
