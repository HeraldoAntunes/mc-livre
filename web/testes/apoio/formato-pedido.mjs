// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Uma instância por idioma. Simula só a preferência lida antes de importar textos.ts.
import assert from 'node:assert/strict';
import { resolve } from 'node:path';
import { createInterface } from 'node:readline';
import { pathToFileURL } from 'node:url';

const [raiz, idioma] = process.argv.slice(2);
Object.defineProperty(globalThis, 'localStorage', { value: undefined, configurable: true });
globalThis.__TAURI_INTERNALS__ = { invoke: async comando => {
  assert.equal(comando, 'idioma_da_tela');
  return idioma;
} };
const fonte = nome => import(pathToFileURL(resolve(raiz, 'web/src', nome + '.ts')));
const { t } = await fonte('textos');
assert.equal(t.idioma, idioma);
delete globalThis.__TAURI_INTERNALS__;

const { arquivoParaFolha, folhaParaArquivo } = await fonte('folha/arquivo');
const { converterNaAbertura } = await fonte('textoLivre');
const { itensDoMotor, ordemDoMotor } = await fonte('folha/modelo');
const { folhaDoPedido, opcoesDoPedido } = await fonte('folha/numeros');

for await (const linha of createInterface({ input: process.stdin })) {
  const arquivo = JSON.parse(linha);
  const f = converterNaAbertura(arquivoParaFolha(arquivo));
  // Mesma chamada de regioesDoCalculo em Folha.svelte.
  const regioes = itensDoMotor(f, r => opcoesDoPedido(f, r.id));
  const pedido = { regioes, folha: folhaDoPedido(f) };
  const gravar = arquivo.somente_leitura ? null : folhaParaArquivo(f);
  console.log(JSON.stringify({ pedido, ordem: ordemDoMotor(f), gravar }));
}
