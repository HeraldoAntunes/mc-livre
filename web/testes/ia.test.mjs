// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// o menu IA da página (src/ia.ts), sem janela. A conferência e a gravação são do motor (pytest).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { escolherPasta, pedirIa, gravarConfigIa, desfazerMudanca, avisoAoAbrir, vezesDoAgente, oQueFez } from '../src/ia.ts';

function comJanela(resposta, fn) {
  const chamadas = [];
  globalThis.__TAURI_INTERNALS__ = { invoke: async (cmd, args) => { chamadas.push([cmd, args]); return resposta; } };
  return fn(chamadas).finally(() => { delete globalThis.__TAURI_INTERNALS__; });
}

test('fora da janela avisa em vez de falhar calado', async () => {
  await assert.rejects(pedirIa('config'), /fora da janela/);
});

test('pede ao motor pelo comando menu_ia', () => comJanela({ permitido: true, nivel: 2 }, async (chamadas) => {
  const r = await gravarConfigIa(true, 2, 'C:\\Memoriais');
  assert.equal(r.nivel, 2);
  assert.deepEqual(chamadas, [['menu_ia', { acao: 'gravar_config', dados: { permitido: true, nivel: 2, pasta: 'C:\\Memoriais' } }]]);
}));

test('pasta dos memoriais pela caixa do Windows: comando escolher_pasta; cancelar dá null', () => comJanela(null, async (chamadas) => {
  assert.equal(await escolherPasta('C:\\Memoriais'), null);
  assert.deepEqual(chamadas, [['escolher_pasta', { inicial: 'C:\\Memoriais' }]]);
  globalThis.__TAURI_INTERNALS__.invoke = async () => 'E:\\Calculos';
  assert.equal(await escolherPasta(), 'E:\\Calculos');
}));

test('recusa do motor vira erro com o motivo', () => comJanela({ recusado: 'a pasta dos memoriais tem de existir' }, async () => {
  await assert.rejects(desfazerMudanca('a.mcl', 'x'), /tem de existir/);
}));

const M = { pasta: 'P', memoriais: [], registro: [
  { hora: '1', ferramenta: 'desfazer (professor, pela janela)', arquivo: 'a.mcl', ids: [] },
  { hora: '2', ferramenta: 'editar_blocos', arquivo: 'a.mcl', ids: ['b1'] },
  { hora: '3', ferramenta: 'inserir_blocos', arquivo: 'a.mcl', ids: ['b2'] },
  { hora: '4', ferramenta: 'criar_memorial', arquivo: 'b.mcl', ids: [] },
] };

test('aviso ao abrir conta só as mudanças do agente', () => {
  assert.equal(vezesDoAgente(M, 'a.mcl'), 2);
  assert.equal(avisoAoAbrir(M, 'a.mcl'), 'O agente de IA mudou este memorial 2 vezes.');
  assert.equal(avisoAoAbrir(M, 'b.mcl'), 'O agente de IA mudou este memorial 1 vez.');
  assert.equal(avisoAoAbrir(M, 'c.mcl'), '');
});

test('o que o agente fez, em palavras', () => {
  assert.equal(oQueFez('editar_blocos'), 'editou blocos');
  assert.equal(oQueFez('exportar_pdf'), 'exportou o PDF'); // F12c
  assert.equal(oQueFez('desfazer (professor, pela janela)'), 'você desfez uma mudança');
});
