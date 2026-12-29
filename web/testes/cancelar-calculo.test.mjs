// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Auditoria, achado 14: "Calculando… Cancelar" durante um cálculo longo, sem janela. A ligação com o motor está em
// src/folha.ts; a barra e o recalcular moram em Folha.svelte, que não monta no node: lemos o código-fonte.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { calcular, cancelarCalculo, CalculoCancelado } from '../src/folha.ts';

const fonte = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8').replace(/\r\n/g, '\n');

test('14: a resposta "cancelado" do motor vira CalculoCancelado e o botão chama cancelar_calculo', async () => {
  const chamadas = [];
  globalThis.__TAURI_INTERNALS__ = {
    invoke: async (cmd) => { chamadas.push(cmd); return cmd === 'cancelar_calculo' ? true : { id: 7, cancelado: true }; },
  };
  try {
    await assert.rejects(calcular([]), (e) => e instanceof CalculoCancelado && /cancelado/.test(e.message));
    assert.equal(await cancelarCalculo(), true);
    assert.deepEqual(chamadas, ['calcular_latex', 'cancelar_calculo']);
  } finally {
    delete globalThis.__TAURI_INTERNALS__;
  }
  assert.equal(await cancelarCalculo(), false); // fora da janela não há o que cancelar
});

test('14: a barra mostra "Calculando… Cancelar" no cálculo longo, e o cancelado deixa a folha como estava', () => {
  const i = fonte.indexOf('async function recalcular(');
  const corpo = fonte.slice(i, fonte.indexOf('\n  }\n', i));
  assert.match(corpo, /setTimeout\(\(\) => \{ if \(meu === pedido\) calculandoLongo = true; \}, MOSTRAR_CANCELAR_MS\)/);
  assert.match(corpo, /finally \{\s*clearTimeout\(mostrar\);\s*if \(meu === pedido\) \{ calculandoLongo = false;/);
  // cancelado: nada de resultados novos nem de chave nova, só o aviso
  const ramo = corpo.slice(corpo.indexOf('} catch (e) {'));
  assert.match(ramo, /e instanceof CalculoCancelado\s*\? "Cálculo cancelado\. A folha ficou como estava/);
  assert.doesNotMatch(ramo.slice(0, ramo.indexOf('finally')), /resultados =|chaveCalculada =/);
  assert.match(fonte, /\{#if calculandoLongo\}\s*<div class="nota calculando" role="status">Calculando… <button onclick=\{cancelarCalculoLongo\}/);
  assert.match(fonte, /async function cancelarCalculoLongo\(\) \{\s*clearTimeout\(espera\);\s*try \{ await cancelarCalculo\(\);/);
});
