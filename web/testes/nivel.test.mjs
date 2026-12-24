// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// nível básico ou completo e barras compactas (src/nivel.ts e global.css), sem janela.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { lerNivel, lerCompactas, gravarCompactas, alternarNivel, menusDoNivel, paletaDoNivel, aplicarInterface,
  ESCONDIDOS_NO_BASICO, CLASSE_COMPACTAS, CLASSE_BASICO } from '../src/nivel.ts';
import { MENUS, todosOsItens, comandoDoAtalho } from '../src/menus.ts';

const aqui = dirname(fileURLToPath(import.meta.url));
const css = readFileSync(join(aqui, '..', 'src', 'global.css'), 'utf8');
const paleta = JSON.parse(readFileSync(join(aqui, '..', 'src', 'paleta.json'), 'utf8'));
const guia = readFileSync(join(aqui, '..', '..', 'docs', 'GUIA-DE-USO.md'), 'utf8');

test('lembrado entre uma sessão e outra; de fábrica, completo e sem compactas', () => {
  assert.equal(lerNivel(null), 'completo');
  assert.equal(lerNivel('basico'), 'basico');
  assert.equal(lerNivel('lixo'), 'completo');
  assert.equal(alternarNivel('completo'), 'basico');
  assert.equal(alternarNivel('basico'), 'completo');
  assert.equal(lerCompactas(null), false);
  assert.equal(lerCompactas(gravarCompactas(true)), true);
  assert.equal(lerCompactas(gravarCompactas(false)), false);
});

test('os itens saíram do "em breve" e rodam', () => {
  const por = Object.fromEntries(todosOsItens().map((i) => [i.id, i]));
  assert.ok(!por.nivel_interface.emBreve);
  assert.ok(!por.compactas.emBreve);
});

test('completo mostra tudo', () => {
  assert.equal(menusDoNivel(MENUS, 'completo'), MENUS);
  assert.equal(paletaDoNivel(paleta.grupos, 'completo'), paleta.grupos);
});

test('básico esconde o avançado nos menus, sem separador sobrando', () => {
  const m = menusDoNivel(MENUS, 'basico');
  assert.ok(!m.some((x) => x.nome === 'IA'), 'o menu IA some');
  const ids = m.flatMap((x) => x.itens.map((i) => i.id));
  for (const id of ESCONDIDOS_NO_BASICO.itens) assert.ok(!ids.includes(id), id);
  for (const id of ['novo', 'salvar', 'fracao', 'raiz', 'unidade', 'recalcular', 'inserir_grafico', 'nivel_interface', 'compactas'])
    assert.ok(ids.includes(id), id);
  for (const x of m) assert.ok(!x.itens[0]?.separarAntes, `${x.nome} não começa com separador`);
  // a lista só cita itens que existem
  const todos = new Set(todosOsItens().map((i) => i.id));
  for (const id of ESCONDIDOS_NO_BASICO.itens) assert.ok(todos.has(id), id);
  // os atalhos continuam valendo (Ctrl+M é a matriz)
  assert.equal(comandoDoAtalho('Ctrl+M', false), 'matriz');
});

test('básico esconde o avançado na paleta', () => {
  const g = paletaDoNivel(paleta.grupos, 'basico');
  const ids = g.map((x) => x.id);
  for (const id of ESCONDIDOS_NO_BASICO.grupos) assert.ok(!ids.includes(id), id);
  for (const id of ['teclado', 'operadores', 'funcoes', 'unidades', 'constantes', 'graficos']) assert.ok(ids.includes(id), id);
  const botoes = g.flatMap((x) => x.botoes.map((b) => `${x.id}:${b.id}`));
  for (const b of ESCONDIDOS_NO_BASICO.botoes) assert.ok(!botoes.includes(b), b);
  assert.ok(botoes.includes('graficos:grafico2d'));
  const existem = new Set(paleta.grupos.flatMap((x) => [x.id, ...x.botoes.map((b) => `${x.id}:${b.id}`)]));
  for (const x of [...ESCONDIDOS_NO_BASICO.grupos, ...ESCONDIDOS_NO_BASICO.botoes]) assert.ok(existem.has(x), x);
});

test('as classes no documento e o estilo compacto em global.css', () => {
  const classes = new Set();
  const raiz = { classList: { toggle: (c, f) => (f ? classes.add(c) : classes.delete(c)) } };
  aplicarInterface('basico', true, raiz);
  assert.ok(classes.has(CLASSE_COMPACTAS) && classes.has(CLASSE_BASICO));
  aplicarInterface('completo', false, raiz);
  assert.equal(classes.size, 0);
  assert.match(css, /html\.compactas \.barra button \{ height: 24px/);
  assert.match(css, /html\.compactas \.paleta \.botao/);
  assert.match(css, /html\.compactas \.menus/);
});

test('o guia documenta a lista do básico', () => {
  const secao = guia.split('## Níveis e barras compactas')[1]?.split('\n## ')[0] ?? '';
  assert.ok(secao, 'seção no guia');
  for (const palavra of ['Matrizes', 'Complexos', 'Sistemas', 'Estatística', 'Simbólico', 'Programação', '3D', 'Seção', 'IA'])
    assert.ok(secao.includes(palavra), palavra);
});

test('básico: o 3D some do painel do gráfico, menos no traço que já é 3D', async () => {
  const { tiposDoNivel } = await import('../src/nivel.ts');
  const { TIPOS_TRACO } = await import('../src/folha/graficoLinhas.ts');
  const nomes = (l) => l.map((t) => t.tipo);
  assert.deepEqual(nomes(tiposDoNivel(TIPOS_TRACO, 'completo')), nomes(TIPOS_TRACO));
  assert.deepEqual(nomes(tiposDoNivel(TIPOS_TRACO, 'basico')), ['funcao', 'parametrica', 'polar', 'vetores']);
  assert.deepEqual(nomes(tiposDoNivel(TIPOS_TRACO, 'basico', 'superficie')), ['funcao', 'parametrica', 'polar', 'vetores', 'superficie']);
  // o painel usa a lista do nível nos dois seletores (tipo do traço e traço novo)
  const painel = readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', 'src', 'folha', 'EditorGrafico.svelte'), 'utf8');
  assert.equal((painel.match(/tiposDoNivel\(TIPOS_TRACO, nivel/g) ?? []).length, 2);
  assert.ok(!/#each TIPOS_TRACO /.test(painel));
});
