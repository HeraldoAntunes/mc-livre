// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Em que idioma a tela abre (src/idiomaDaTela.ts) e a tela inteira montada em inglês: o que se lê muda, e o que vai para o
// arquivo, para o agente ou decide alguma coisa continua igual. A janela é de mentira.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { idiomaAoAbrir, guardarIdioma, CHAVE_IDIOMA } from '../src/idiomaDaTela.ts';
import { temPreferenciasAntigas } from '../src/nivel.ts';

const janela = (invoke) => ({ __TAURI_INTERNALS__: { invoke } });
const navegador = (languages, guardado = null) => ({ document: {}, navigator: { languages }, localStorage: { getItem: () => guardado } });

test('no programa, a janela diz o idioma; sem resposta que sirva, português', async () => {
  const pedidos = [];
  assert.equal(await idiomaAoAbrir(janela(async (c) => { pedidos.push(c); return 'en'; })), 'en');
  assert.deepEqual(pedidos, ['idioma_da_tela']);
  assert.equal(await idiomaAoAbrir(janela(async () => 'ru')), 'ru', 'o que ainda não está no menu também abre');
  for (const ruim of [null, undefined, 'fr', 7, {}]) assert.equal(await idiomaAoAbrir(janela(async () => ruim)), 'pt-BR');
  assert.equal(await idiomaAoAbrir(janela(async () => { throw new Error('sem comando'); })), 'pt-BR');
});

test('no navegador, a escolha guardada ou o idioma dele; nos testes, português', async () => {
  assert.equal(await idiomaAoAbrir(navegador(['pt-PT', 'en'])), 'pt-BR');
  assert.equal(await idiomaAoAbrir(navegador(['de-DE'])), 'en');
  assert.equal(await idiomaAoAbrir(navegador(['pt-BR'], 'en')), 'en');
  assert.equal(await idiomaAoAbrir(navegador(['pt-BR'], 'lixo')), 'pt-BR');
  assert.equal(await idiomaAoAbrir({ navigator: { languages: ['en-US'] } }), 'pt-BR', 'sem tela');
  assert.ok(!temPreferenciasAntigas([CHAVE_IDIOMA]), 'a escolha do idioma não conta como uso antigo');
});

test('a escolha vai para a janela, e a falha dela sobe', async () => {
  const pedidos = [];
  await guardarIdioma('en', janela(async (...a) => { pedidos.push(a); }));
  assert.deepEqual(pedidos, [['escolher_idioma', { id: 'en' }]]);
  await assert.rejects(guardarIdioma('en', janela(async () => { throw 'a pasta não permite gravar'; })));
});

test('a tela em inglês: o texto muda, o arquivo e o agente não', async () => {
  // outra cópia dos módulos: a de cima já abriu em português
  globalThis.__TAURI_INTERNALS__ = { invoke: async (c) => (c === 'idioma_da_tela' ? 'en' : null) };
  const v = '?en', { t, tPaleta, tMotor, tAgente, CATALOGOS } = await import(`../src/textos.ts${v}`);
  delete globalThis.__TAURI_INTERNALS__;
  assert.equal(t.idioma, 'en');
  assert.equal(t('menu.salvar'), 'Save');
  assert.equal(tMotor.idioma, 'en');
  assert.equal(tPaleta.idioma, 'en');
  assert.match(tAgente('ia.recusa.pedido_desconhecido'), /pedido/);
  // cada língua da lista tem os três catálogos, lidos da pasta dela
  const pastas = readdirSync(new URL('../../idiomas/', import.meta.url), { withFileTypes: true }).filter((d) => d.isDirectory()).map((d) => d.name);
  assert.deepEqual(['pt-BR', ...Object.keys(CATALOGOS)].sort(), pastas.sort());
  for (const [id, ler] of Object.entries(CATALOGOS)) {
    const camadas = (await ler()).map((m) => m.default);
    ['tela', 'paleta', 'motor'].forEach((c, k) => assert.deepEqual(camadas[k], JSON.parse(readFileSync(new URL(`../../idiomas/${id}/${c}.json`, import.meta.url), 'utf8')), `${id}/${c}`));
  }
});
