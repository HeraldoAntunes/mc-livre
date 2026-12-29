// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Prova no PC: a caixa de salvar do WebView2 mostrava o título dele e ficava presa numa pasta dentro de
// AppData. Na janela, abrir e salvar passam pela caixa do Windows (janela/src/dialogo.rs, com testes no cargo test);
// aqui, a página (src/folha/caixaArquivo.ts) com uma janela de mentira.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { escolherParaSalvar, escolherParaAbrir, lerDa, gravarNa, pedidoDeGravacao, daJanela } from '../src/folha/caixaArquivo.ts';

function janelaDeMentira(respostas) {
  const pedidos = [];
  const invocar = async (comando, args) => { pedidos.push([comando, args]); return respostas[comando]; };
  return { pedidos, invocar };
}

test('na janela, salvar e abrir pedem a caixa do Windows (com o tipo e o nome sugerido) e leem e gravam pelo caminho', async () => {
  const alca = { caminho: 'E:\\Memoriais\\pasta\\divisor de tensão.mcl', nome: 'divisor de tensão.mcl' };
  const j = janelaDeMentira({ escolher_arquivo: alca, ler_arquivo: new TextEncoder().encode('titulo: x\n').buffer, gravar_arquivo: null });
  assert.deepEqual(await escolherParaSalvar('mcl', 'divisor de tensão.mcl', j.invocar), alca);
  assert.deepEqual(j.pedidos[0], ['escolher_arquivo', { salvar: true, tipo: 'mcl', sugerido: 'divisor de tensão.mcl' }]);
  assert.deepEqual(await escolherParaAbrir('imagem', j.invocar), alca);
  assert.deepEqual(j.pedidos[1], ['escolher_arquivo', { salvar: false, tipo: 'imagem', sugerido: '' }]);
  assert.ok(daJanela(alca));
  const lido = await lerDa(alca, j.invocar);
  assert.equal(lido.nome, 'divisor de tensão.mcl');
  assert.equal(new TextDecoder().decode(lido.bytes), 'titulo: x\n');
  assert.deepEqual(j.pedidos[2], ['ler_arquivo', { caminho: alca.caminho }]);
  assert.equal(await gravarNa(alca, 'conteúdo', j.invocar), 'divisor de tensão.mcl');
  const [comando, corpo] = j.pedidos[3];
  assert.equal(comando, 'gravar_arquivo');
  assert.ok(corpo instanceof Uint8Array, 'corpo cru (sem JSON)');
});

test('cancelar a caixa devolve null, na janela e no navegador', async () => {
  const j = janelaDeMentira({ escolher_arquivo: null });
  assert.equal(await escolherParaSalvar('pdf', 'a.pdf', j.invocar), null);
  globalThis.showSaveFilePicker = async () => { throw new DOMException('cancelou', 'AbortError'); };
  globalThis.showOpenFilePicker = async () => { throw new DOMException('cancelou', 'AbortError'); };
  try {
    assert.equal(await escolherParaSalvar('pdf', 'a.pdf', null), null);
    assert.equal(await escolherParaAbrir('mcl', null), null);
    globalThis.showSaveFilePicker = async () => { throw new Error('outro'); };
    await assert.rejects(escolherParaSalvar('pdf', 'a.pdf', null), /outro/);
  } finally {
    delete globalThis.showSaveFilePicker;
    delete globalThis.showOpenFilePicker;
  }
});

test('pedido de gravação: 4 bytes com o tamanho do caminho em UTF-8, o caminho e os dados', () => {
  const corpo = pedidoDeGravacao('C:\\ação\\a.mcl', 'xy');
  const n = new DataView(corpo.buffer).getUint32(0, true);
  assert.equal(n, new TextEncoder().encode('C:\\ação\\a.mcl').length);
  assert.equal(new TextDecoder().decode(corpo.subarray(4, 4 + n)), 'C:\\ação\\a.mcl');
  assert.equal(new TextDecoder().decode(corpo.subarray(4 + n)), 'xy');
  assert.deepEqual([...pedidoDeGravacao('a', new Uint8Array([1, 2])).subarray(5)], [1, 2]);
});

test('a folha não usa mais as caixas do WebView2 direto, e a janela tem os comandos', () => {
  const folha = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8');
  assert.doesNotMatch(folha, /showSaveFilePicker|showOpenFilePicker|createWritable/);
  for (const f of ['escolherParaSalvar("mcl"', 'escolherParaAbrir("mcl")', 'escolherParaSalvar("pdf"', 'escolherParaAbrir("imagem")'])
    assert.ok(folha.includes(f), f);
  const main = readFileSync(new URL('../../janela/src/main.rs', import.meta.url), 'utf8');
  assert.match(main, /generate_handler!\[[^\]]*escolher_arquivo, ler_arquivo, gravar_arquivo/);
  const dialogo = readFileSync(new URL('../../janela/src/dialogo.rs', import.meta.url), 'utf8');
  assert.match(dialogo, /salvar: crate::idioma::t\("dialogo\.salvar_memoria_calculo"\)/);
});
