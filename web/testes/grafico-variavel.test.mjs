// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
// Falta 1.0: a variável de cada traço (a linha `variavel:` logo abaixo dele), a mesma regra do motor (grafico.py).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { linhasDosTracos, lerChave, porChave, curvasDo, porEstilo, porVariavelDoTraco } from '../src/folha/graficoLinhas.ts';

test('uma linha variavel só, onde estiver, é do gráfico todo (arquivo de antes)', () => {
  const t = 'curva: t^2\npolar: 1\nvariavel: t\nde: 0\nate: 2';
  assert.equal(linhasDosTracos(t).size, 0);
  assert.equal(lerChave(t, 'variavel'), 't');
  assert.equal(lerChave(t, 'de'), '0');
  assert.ok(curvasDo(t).every((c) => c.variavel === undefined));
});

test('com duas, a de logo abaixo do traço é só dele, com o de e o ate', () => {
  const t = 'variavel: x\nde: 0\nate: 5\ncurva: x^2\npolar: 1\ncor: #c00000\nvariavel: θ\ncurva: (cos(t); sin(t))\nvariavel: t\nde: 0\nate: π';
  assert.deepEqual([...linhasDosTracos(t)], [[6, 1], [8, 2], [9, 2], [10, 2]]);
  assert.equal(lerChave(t, 'variavel'), 'x');
  assert.equal(lerChave(t, 'ate'), '5');
  assert.deepEqual(curvasDo(t).map((c) => c.variavel), [undefined, 'θ', 't']);
  assert.equal(curvasDo(t)[1].estilo.cor, '#c00000');
  // trocar o de do gráfico não mexe no do traço
  assert.match(porChave(t, 'de', '1'), /^variavel: x\nde: 1\n/);
  assert.match(porChave(t, 'de', '1'), /variavel: t\nde: 0\n/);
  // o estilo novo entra no fim do bloco do traço, depois da variável dele
  assert.match(porEstilo(t, 2, 'cor', 'azul'), /variavel: t\nde: 0\nate: π\ncor: azul$/);
});

test('o painel põe, troca e tira a variável do traço', () => {
  const base = 'variavel: x\nde: 0\nate: 10\ncurva: x^2\npolar: 1 + cos(x)';
  let t = porVariavelDoTraco(base, 1, 'θ');
  assert.equal(t, 'variavel: x\nde: 0\nate: 10\ncurva: x^2\npolar: 1 + cos(x)\nvariavel: θ');
  assert.equal(curvasDo(t)[1].variavel, 'θ');
  t = porVariavelDoTraco(t, 1, 'φ');
  assert.equal(curvasDo(t)[1].variavel, 'φ');
  t = porVariavelDoTraco(t, 1, '');
  assert.equal(t, base);
});

test('a única variavel abaixo de um traço sobe antes, para continuar do gráfico todo', () => {
  const base = 'curva: x^2\nvariavel: x\nde: 0\nate: 3\npolar: 1';
  const t = porVariavelDoTraco(base, 1, 'θ');
  assert.equal(t, 'variavel: x\nde: 0\nate: 3\ncurva: x^2\npolar: 1\nvariavel: θ');
  assert.equal(lerChave(t, 'variavel'), 'x');
  assert.deepEqual(curvasDo(t).map((c) => c.variavel), [undefined, 'θ']);
});

test('o painel tem o campo da variável de cada curva, polar e curva 3D', async () => {
  const { readFileSync } = await import('node:fs');
  const fonte = readFileSync(new URL('../src/folha/EditorGrafico.svelte', import.meta.url), 'utf8');
  assert.match(fonte, /class="variavel"/);
  assert.match(fonte, /porVariavelDoTraco\(texto, a, valor\)/);
});
