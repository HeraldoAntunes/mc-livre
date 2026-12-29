// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O catálogo do motor que demora ou falha (src/folha/catalogoDoMotor.ts), e quem depende dele. A tela inteira se prova em apoio/tabela-no-navegador.mjs.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { pedidoDoCatalogo, ESPERAS } from '../src/folha/catalogoDoMotor.ts';

const LISTA = [{ tipo: 'unidade', nome: 'm' }, { tipo: 'funcao', nome: 'sen' }];
const montar = (listar) => {
  const passos = [], esperas = [];
  return { passos, esperas, pedir: pedidoDoCatalogo(listar, (e, l) => passos.push(l ? [e, l.length] : e), async (ms) => { esperas.push(ms); }) };
};

test('enquanto o motor não responde, o estado é carregando, e um pedido só está no ar', async () => {
  let soltar, vezes = 0;
  const m = montar(() => { vezes++; return new Promise((ok) => { soltar = ok; }); });
  const p = m.pedir(); m.pedir();
  await new Promise((ok) => setTimeout(ok, 5));
  assert.deepEqual([m.passos, vezes], [['carregando'], 1]);
  soltar(LISTA); await p;
  assert.deepEqual(m.passos, ['carregando', ['pronto', 2]]);
  await m.pedir(); // já está pronto
  assert.equal(vezes, 1);
});

test('a falha que passa se resolve sozinha; a que fica é dita, e dá para tentar de novo', async () => {
  let vezes = 0;
  const passa = montar(async () => { if (++vezes < 3) throw new Error('motor'); return LISTA; });
  await passa.pedir();
  assert.deepEqual([passa.passos, passa.esperas], [['carregando', ['pronto', 2]], ESPERAS]);
  let ruim = true;
  const fica = montar(async () => { if (ruim) throw new Error('motor'); return LISTA; });
  await fica.pedir();
  assert.deepEqual(fica.passos, ['carregando', 'falhou']);
  ruim = false;
  await fica.pedir();
  assert.deepEqual(fica.passos.slice(2), ['carregando', ['pronto', 2]]);
});

test('catálogo vazio ou sem unidade é falha, e não "toda unidade vale"', async () => {
  for (const l of [[], [{ tipo: 'funcao', nome: 'sen' }]]) {
    const m = montar(async () => l);
    await m.pedir();
    assert.deepEqual(m.passos, ['carregando', 'falhou']);
  }
});

test('o catálogo da tela é reativo, e o quadro da tabela só lê com ele pronto', () => {
  const folha = fs.readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8'), quadro = fs.readFileSync(new URL('../src/folha/QuadroDados.svelte', import.meta.url), 'utf8');
  assert.match(folha, /let catalogo: ItemCatalogo\[\] = \$state/); // sem isto, o quadro aberto não via o catálogo chegar
  assert.match(quadro, /if \(estadoDasUnidades !== "pronto" \|\| !recorte\.texto\.trim\(\)\) return \{ l: null/);
});
