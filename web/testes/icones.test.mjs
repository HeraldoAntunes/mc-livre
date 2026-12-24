// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Ícones próprios (web/icones/, gerados por scripts/icones.py): traço único na grade de 24, XML válido e a folha de
// conferência. A página das três opções do ícone do programa é registro interno: o teste dela só roda onde ela
// existe. Sem janela.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { conferirXml } from './apoio/xml.ts';

const raiz = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const pasta = join(raiz, 'web', 'icones');
const arquivos = readdirSync(pasta).filter((n) => n.endsWith('.svg'));
const DESENHO = ['path', 'circle', 'rect', 'line', 'polyline', 'ellipse'];

test('cerca de 35 ícones e 3 cursores', () => {
  assert.ok(arquivos.filter((n) => !n.startsWith('cursor-')).length >= 35);
  assert.deepEqual(arquivos.filter((n) => n.startsWith('cursor-')).sort(), ['cursor-arrastar.svg', 'cursor-criar.svg', 'cursor-encaixe.svg']);
});

for (const nome of arquivos) {
  test(`${nome}: SVG próprio, 24 × 24, traço único de 2 px, cor do tema`, () => {
    const texto = readFileSync(join(pasta, nome), 'utf8');
    assert.match(texto, /^<!-- MC Livre — © 2026 Heraldo Antunes — Licença MIT/);
    const x = conferirXml(texto.replace(/<!--[\s\S]*?-->\s*/g, ''));
    assert.deepEqual(x.erros, []);
    const a = x.atributosRaiz;
    assert.deepEqual([a.viewBox, a.fill, a.stroke, a['stroke-width'], a['stroke-linecap'], a['stroke-linejoin']],
      ['0 0 24 24', 'none', 'currentColor', '2', 'round', 'round']);
    assert.ok(x.marcas.includes('title'), 'tem o nome escrito (title)');
    const elementos = x.marcas.filter((m) => DESENHO.includes(m));
    assert.ok(elementos.length >= 1 && elementos.length <= 5, `${elementos.length} elementos: simples para o projetor`);
    assert.doesNotMatch(texto, /fill="#|stroke="#|<script|<image|href=|style=/);
  });
}

test('a folha de conferência mostra todos, nos três temas e quatro tamanhos', () => {
  const folha = readFileSync(join(raiz, 'docs', 'icones.html'), 'utf8');
  assert.match(folha, /<meta name="painel" content="[^"]+ · MC Livre">/);
  for (const nome of arquivos) assert.ok(folha.includes(`<code>${nome}</code>`), `${nome} fora da folha`);
  for (const t of [16, 24, 32, 48]) assert.ok(folha.includes(`width="${t}" height="${t}"`));
  assert.match(folha, /Claro<\/th><th>Escuro<\/th><th>Projetor/);
});

const PAGINA_OPCOES = join(raiz, 'docs', 'icone-programa.html');
test('três opções do ícone do programa, lado a lado, com a C escolhida', { skip: !existsSync(PAGINA_OPCOES) && 'página interna' }, () => {
  const pagina = readFileSync(PAGINA_OPCOES, 'utf8');
  assert.match(pagina, /<meta name="painel" content="[^"]+ · MC Livre">/);
  for (const letra of ['a', 'b', 'c']) {
    const svg = readFileSync(join(raiz, 'docs', 'icone-programa', `opcao-${letra}.svg`), 'utf8');
    assert.deepEqual(conferirXml(svg.replace(/<!--[\s\S]*?-->\s*/g, '')).erros, []);
    assert.ok(pagina.includes(`opcao-${letra}.svg`));
    for (const cor of ['#2e5e48', '#8a5a2b']) assert.ok(svg.includes(cor), `opção ${letra} sem a cor ${cor}`);
  }
  assert.equal((pagina.match(/<section[ >]/g) || []).length, 3);
  assert.match(pagina, /<section class="eleita">\s*<h2>Opção C/);
  assert.equal((pagina.match(/escolhida pelo professor</g) || []).length, 1);
});
