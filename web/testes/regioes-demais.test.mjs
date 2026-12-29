// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Prova da rc.1 na VM, achado 4: com 10.001 regiões o aviso dizia "regiões inválidas". Agora diz que são regiões
// demais e o limite (src/folha.ts, motor/mc_motor/cli.py).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { calcular, ErroDoMotor, RegioesDemais, avisoDeSaida, AVISO_REGIOES_DEMAIS, AVISO_REGIOES_DEMAIS_CALCULO,
  LIMITE_REGIOES } from '../src/folha.ts';

async function comJanela(resposta, fn) {
  const antes = globalThis.__TAURI_INTERNALS__;
  globalThis.__TAURI_INTERNALS__ = { invoke: async () => resposta };
  try { return await fn(); } finally { globalThis.__TAURI_INTERNALS__ = antes; }
}

test('o texto do aviso diz regiões demais e o limite', () => {
  assert.equal(AVISO_REGIOES_DEMAIS, 'Este memorial tem regiões demais para exportar (o limite é 10.000)');
  assert.equal(LIMITE_REGIOES, 10_000);
  const py = readFileSync(new URL('../../motor/mc_motor/cli.py', import.meta.url), 'utf8');
  assert.match(py, /MAX_REGIOES = 10_000/);
  assert.match(py, /REGIOES_DEMAIS = diz\("cli\.regioes_demais", "regiões demais \(o limite é 10\.000\)"/);
});

test('a recusa do motor por regiões demais vira RegioesDemais, com o limite', async () => {
  await comJanela({ id: 1, erro_arquivo: 'regiões demais (o limite é 10.000)' }, async () => {
    await assert.rejects(calcular([]), (e) => e instanceof RegioesDemais && e instanceof ErroDoMotor
      && e.message === AVISO_REGIOES_DEMAIS_CALCULO && !e.message.includes('inválidas'));
  });
  await comJanela({ id: 1, erro_arquivo: 'região repetida: a' }, async () => {
    await assert.rejects(calcular([]), (e) => e instanceof ErroDoMotor && !(e instanceof RegioesDemais));
  });
});

test('PDF, imagem, cópia e impressão dizem regiões demais para exportar', () => {
  assert.equal(avisoDeSaida('Não consegui gerar o PDF', new RegioesDemais()),
    'Este memorial tem regiões demais para exportar (o limite é 10.000).');
  assert.equal(avisoDeSaida('Não consegui imprimir', new Error('outra coisa')), 'Não consegui imprimir: outra coisa');
  const folha = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8');
  for (const p of ['Não consegui gerar o PDF', 'Não consegui copiar a imagem', 'Não consegui salvar a imagem', 'Não consegui imprimir']) {
    assert.ok(folha.includes(`avisoDeSaida("${p}", e)`), p);
  }
  const emDia = folha.slice(folha.indexOf('async function calculoEmDia'), folha.indexOf('function regioesDoCalculo'));
  assert.match(emDia, /if \(regioesDemais\) throw new RegioesDemais\(\)/);
  assert.match(folha, /regioesDemais = e instanceof RegioesDemais;/);
});
