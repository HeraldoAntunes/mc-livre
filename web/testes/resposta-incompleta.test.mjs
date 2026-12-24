// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Terceira auditoria externa, achado 8: uma resposta do motor sem `resultado.blocos` (lista) valia como cálculo em
// dia, com resultados vazios, e liberava PDF, imagem, cópia e impressão. A janela é simulada (sem motor, sem rede).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { calcular, ErroDoMotor } from '../src/folha.ts';

async function comResposta(resposta, fn) {
  globalThis.__TAURI_INTERNALS__ = { invoke: async () => resposta };
  try { return await fn(); } finally { delete globalThis.__TAURI_INTERNALS__; }
}

for (const [nome, resposta] of [['sem resultado', { id: 8 }], ['resultado vazio', { id: 9, resultado: {} }],
  ['blocos que não são lista', { id: 10, resultado: { blocos: {} } }], ['resultado nulo', { id: 11, resultado: null }]]) {
  test(`resposta incompleta do motor é recusada (${nome})`, async () => {
    await comResposta(resposta, () => assert.rejects(calcular([]), (e) => e instanceof ErroDoMotor));
  });
}

test('folha vazia com a lista de blocos vazia continua valendo', async () => {
  const r = await comResposta({ id: 1, resultado: { blocos: [] } }, () => calcular([]));
  assert.deepEqual(r.resultado.blocos, []);
});

test('o erro de uma fórmula dentro dos blocos continua valendo (a tela mostra no bloco)', async () => {
  const r = await comResposta({ id: 2, resultado: { blocos: [{ id: 'r1', erro: 'x não definido' }] } }, () => calcular([]));
  assert.equal(r.resultado.blocos[0].erro, 'x não definido');
});
