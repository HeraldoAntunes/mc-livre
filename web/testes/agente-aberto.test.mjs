// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// o agente de IA no memorial aberto (src/folha/agenteAberto.ts), sem janela. O outro lado (servidor MCP e a
// fila de arquivos) tem os testes dele: motor/tests/test_mcp_aberto.py e janela/src/agente.rs.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { recusaDoPedido, atender, umaVolta, avisoDaMudanca, paraBase64, mesmoCaminho, RECUSAS } from '../src/folha/agenteAberto.ts';

const CAMINHO = 'C:\\Memoriais\\viga.mcl';
const livre = (extra = {}) => ({ caminhoAberto: CAMINHO, pausado: false, editando: false, ocupado: false, agora: 1000, ...extra });
const pedido = (acao, extra = {}) => ({ id: 'a'.repeat(32), acao, caminho: 'c:/memoriais/VIGA.mcl', ate: 5000, ...extra });

test('mesmo caminho: maiúsculas e barras não contam; nada não é caminho', () => {
  assert.ok(mesmoCaminho('C:\\a\\B.mcl', 'c:/a/b.mcl'));
  assert.ok(!mesmoCaminho('C:\\a\\b.mcl', 'C:\\a\\c.mcl'));
  assert.ok(!mesmoCaminho(null, 'x') && !mesmoCaminho('x', ''));
});

test('recusas: editando, pausado, outro memorial, vencido, ocupado', () => {
  assert.equal(recusaDoPedido(pedido('aplicar'), livre()), null);
  assert.equal(recusaDoPedido(pedido('aplicar'), livre({ editando: true })), RECUSAS.editando);
  assert.equal(recusaDoPedido(pedido('aplicar'), livre({ pausado: true })), RECUSAS.pausado);
  assert.equal(recusaDoPedido(pedido('aplicar'), livre({ ocupado: true })), RECUSAS.ocupado);
  assert.equal(recusaDoPedido(pedido('aplicar'), livre({ caminhoAberto: null })), RECUSAS.outro);
  assert.equal(recusaDoPedido(pedido('aplicar', { ate: 10 }), livre()), RECUSAS.vencido);
  assert.equal(recusaDoPedido(pedido('apagar_tudo'), livre()), RECUSAS.acao);
  // ler: nem a pausa nem a edição impedem; outro memorial sim
  assert.equal(recusaDoPedido(pedido('ler'), livre({ editando: true, pausado: true })), null);
  assert.equal(recusaDoPedido(pedido('ler', { caminho: 'C:\\outro.mcl' }), livre()), RECUSAS.outro);
  // exportar: qualquer memorial; o PDF não no meio de uma edição; a imagem sim
  assert.equal(recusaDoPedido(pedido('exportar', { caminho: undefined, formato: 'png' }), livre({ editando: true, caminhoAberto: null })), null);
  assert.equal(recusaDoPedido(pedido('exportar', { formato: 'pdf' }), livre({ editando: true })), RECUSAS.editando);
  assert.equal(recusaDoPedido(pedido('exportar', { formato: 'pdf' }), livre({ ocupado: true })), RECUSAS.ocupado);
});

function atendente(estado, texto = 'mc-livre 1\n') {
  const feito = { aplicados: [], exportados: [] };
  return {
    feito,
    estado: () => estado,
    texto: async () => texto,
    aplicar: async (t, p) => { feito.aplicados.push([t, p.resumo]); },
    exportar: async (p) => { feito.exportados.push(p.formato); return { bytes: p.formato === 'svg' ? '<svg/>' : new Uint8Array([37, 80, 68, 70]), paginas: 2 }; },
  };
}

test('aplicar: só com a base igual ao que está na tela, e uma vez', async () => {
  const a = atendente(livre(), 'antes');
  assert.deepEqual(await atender(pedido('aplicar', { texto: 'depois', base: 'antes', resumo: 'editar_blocos' }), a), { ok: true });
  assert.deepEqual(a.feito.aplicados, [['depois', 'editar_blocos']]);
  assert.deepEqual(await atender(pedido('aplicar', { texto: 'x', base: 'outra coisa' }), a), { recusado: RECUSAS.mudou });
  assert.equal(a.feito.aplicados.length, 1);
  const editando = atendente(livre({ editando: true }), 'antes');
  assert.deepEqual(await atender(pedido('aplicar', { texto: 'x', base: 'antes' }), editando), { recusado: RECUSAS.editando });
  assert.equal(editando.feito.aplicados.length, 0);
});

test('o professor começa a editar enquanto a base é conferida: recusa', async () => {
  const estado = livre();
  const a = atendente(estado, 'antes');
  a.texto = async () => { estado.editando = true; return 'antes'; };
  assert.deepEqual(await atender(pedido('aplicar', { texto: 'x', base: 'antes' }), a), { recusado: RECUSAS.editando });
  assert.equal(a.feito.aplicados.length, 0);
});

test('ler e exportar respondem; erro vira recusa, nunca exceção', async () => {
  const a = atendente(livre(), 'mc-livre 1\ntitulo: x\n');
  assert.deepEqual(await atender(pedido('ler'), a), { texto: 'mc-livre 1\ntitulo: x\n' });
  assert.deepEqual(await atender(pedido('exportar', { formato: 'pdf' }), a), { base64: 'JVBERg==', paginas: 2 });
  assert.deepEqual(await atender(pedido('exportar', { formato: 'svg' }), a), { base64: btoa('<svg/>'), paginas: 2 });
  a.texto = async () => { throw new Error('motor fora'); };
  assert.match((await atender(pedido('ler'), a)).recusado, /não conseguiu: motor fora/);
});

test('uma volta: pede, atende e responde pela janela', async () => {
  const chamadas = [];
  let fila = [pedido('ler')];
  const invocar = async (c, args) => { chamadas.push([c, args]); return c === 'agente_pedido' ? fila.shift() ?? null : undefined; };
  assert.equal(await umaVolta(atendente(livre(), 'T'), invocar), true);
  assert.equal(await umaVolta(atendente(livre(), 'T'), invocar), false);
  assert.deepEqual(chamadas, [['agente_pedido', undefined], ['agente_responder', { id: 'a'.repeat(32), resposta: { texto: 'T' } }],
    ['agente_pedido', undefined]]);
});

test('aviso discreto da mudança e base64 de bytes grandes', () => {
  assert.equal(avisoDaMudanca('inserir_blocos', ['b5', 'b6']), 'O agente de IA inseriu as regiões b5, b6. Ctrl+Z desfaz.');
  assert.equal(avisoDaMudanca('editar_blocos', ['b1']), 'O agente de IA editou a região b1. Ctrl+Z desfaz.');
  assert.equal(avisoDaMudanca('outra', []), 'O agente de IA mudou a folha. Ctrl+Z desfaz.');
  const grande = new Uint8Array(200_000).map((_, i) => i % 256);
  assert.deepEqual(Uint8Array.from(atob(paraBase64(grande)), (c) => c.charCodeAt(0)), grande);
});

test('Só a reescrita comprovada da montagem fica fora do Desfazer, inclusive após o lote', async () => {
  const { reescritaSemEntrada } = await import('../src/folha/agenteAberto.ts');
  assert.equal(reescritaSemEntrada('a:=1','a:=1'), true);
  assert.equal(reescritaSemEntrada('a:=1',undefined), false, 'o professor digitando: entrada normal');
  assert.equal(reescritaSemEntrada('a:=12','a:=1'), false, 'a montagem anterior já perdeu validade');
  assert.equal(reescritaSemEntrada('',undefined), false, 'apagar também é edição');
});
