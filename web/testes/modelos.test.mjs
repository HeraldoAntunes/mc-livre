// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Modelos prontos (src/modelos.ts e web/modelos). As contas deles são conferidas em motor/tests/test_modelos.py.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { MODELOS_PRONTOS } from '../src/modelos.ts';

const pasta = new URL('../modelos/', import.meta.url);

test('cada modelo da lista tem o seu arquivo, e nenhum arquivo ficou de fora', () => {
  assert.deepEqual(fs.readdirSync(pasta).sort(), MODELOS_PRONTOS.map((m) => m.id + '.mcl').sort());
  for (const m of MODELOS_PRONTOS) {
    assert.ok(m.titulo && m.descricao.endsWith('.') && fs.existsSync(new URL(`../icones/${m.icone}.svg`, import.meta.url)), m.id);
    assert.match(fs.readFileSync(new URL(m.id + '.mcl', pasta), 'utf8'), /[Ii]nventad[ao]s/, 'diz que os dados são inventados');
  }
});

test('abrir um modelo pergunta antes de trocar e começa sem arquivo, para o Salvar não mexer em nada', () => {
  const folha = fs.readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8');
  const f = folha.slice(folha.indexOf('async function abrirModelo('), folha.indexOf('function lembrar('));
  assert.ok(f.indexOf('deTexto(') < f.indexOf('podeTrocar()') && f.indexOf('podeTrocar()') < f.indexOf('trocarDocumento('));
  assert.match(f, /alca: null, nome: "sem nome"/);
});
