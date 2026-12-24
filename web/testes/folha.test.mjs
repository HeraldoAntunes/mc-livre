// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// a ligação da página com o cálculo (src/folha.ts), sem janela.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { lerResposta, aviso, calcular, simplificar, listarConstantes, marcaDeConstantes } from '../src/folha.ts';

test('resposta do motor vira resultado por linha', () => {
  const r = lerResposta({ id: 1, resultado: { blocos: [{ id: 'c', valor_latex: '2', erro: null, aviso: 'x?' }] } });
  assert.equal(r.c.valor_latex, '2');
  assert.equal(aviso(r.c), 'x?');
  assert.equal(aviso(undefined), '');
  assert.deepEqual(lerResposta({ erro_arquivo: 'ruim' }), {});
});

test('fora da janela o cálculo avisa em vez de falhar calado', async () => {
  await assert.rejects(calcular([]), /fora da janela/);
});

test('dentro da janela chama o comando calcular_latex', async () => {
  const chamadas = [];
  globalThis.__TAURI_INTERNALS__ = { invoke: async (cmd, args) => { chamadas.push([cmd, args]); return { id: 1, resultado: { blocos: [] } }; } };
  try {
    await calcular([{ id: 'a', x: 20, y: 20, latex: 'x=' }]);
    assert.deepEqual(chamadas, [['calcular_latex', { regioes: [{ id: 'a', x: 20, y: 20, latex: 'x=' }], folha: {} }]]);
    // as escolhas da folha vão junto
    await calcular([{ id: 'b', x: 20, y: 30, latex: 'y=', casas: 2, substituir: true }], { notacao: 'fixa', substituir: false });
    assert.deepEqual(chamadas[1], ['calcular_latex', { regioes: [{ id: 'b', x: 20, y: 30, latex: 'y=', casas: 2, substituir: true }],
      folha: { notacao: 'fixa', substituir: false } }]);
  } finally {
    delete globalThis.__TAURI_INTERNALS__;
  }
});

test('simplificar chama o motor e devolve o LaTeX novo, ou o erro dele', async () => {
  globalThis.__TAURI_INTERNALS__ = { invoke: async (cmd, args) => (args.latex === 'ruim'
    ? { id: 1, erro: 'não entendi' } : { id: 1, resultado: { latex: '1', linear: '1' } }) };
  try {
    assert.equal(await simplificar('\\sin\\left(x\\right)^2+\\cos\\left(x\\right)^2'), '1');
    await assert.rejects(simplificar('ruim'), /não entendi/);
  } finally {
    delete globalThis.__TAURI_INTERNALS__;
  }
});

test('constantes: lista para o menu e marca discreta na região', async () => {
  assert.equal(marcaDeConstantes({ id: 'a', constantes: ['c_0'] }), 'constante embutida: c_0');
  assert.equal(marcaDeConstantes({ id: 'a', constantes: null }), '');
  assert.equal(marcaDeConstantes(undefined), '');
  globalThis.__TAURI_INTERNALS__ = { invoke: async (cmd) => ({ id: 1, constantes: [{ nome: 'c_0', latex: 'c_0', descricao: 'luz', unidade: 'm/s' }] }) };
  try {
    assert.equal((await listarConstantes())[0].nome, 'c_0');
  } finally {
    delete globalThis.__TAURI_INTERNALS__;
  }
});
