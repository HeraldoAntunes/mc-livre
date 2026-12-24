// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
// o painel do gráfico muda as linhas do texto da região.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { lerChave, porChave, curvasDo, porEstilo } from '../src/folha/graficoLinhas.ts';
import { desenharGrafico } from '../src/folha/grafico.ts';

const BASE = 'variavel: x\nde: 0\nate: 10\ncurva: x^2\ncurva: 2*x\nponto: 1; 2';

test('chaves do gráfico todo: pôr, trocar e tirar', () => {
  let t = porChave(BASE, 'x_max', '5');
  assert.equal(lerChave(t, 'x_max'), '5');
  t = porChave(t, 'x_max', '8');
  assert.equal(t.split('\n').filter((l) => l.startsWith('x_max')).length, 1);
  assert.equal(lerChave(t, 'x_max'), '8');
  t = porChave(t, 'x_max', '');
  assert.equal(lerChave(t, 'x_max'), undefined);
  assert.equal(t, BASE);
  assert.equal(lerChave(porChave(BASE, 'titulo', 'uma\nlinha'), 'titulo'), 'uma linha');
});

test('estilo vai logo abaixo da curva certa', () => {
  let t = porEstilo(BASE, 1, 'cor', '#c00000');
  t = porEstilo(t, 1, 'traco', 'tracejado');
  t = porEstilo(t, 0, 'espessura', '3');
  t = porEstilo(t, 'pontos', 'marcador', 'quadrado');
  assert.deepEqual(t.split('\n'), ['variavel: x', 'de: 0', 'ate: 10', 'curva: x^2', 'espessura: 3', 'curva: 2*x',
    'cor: #c00000', 'traco: tracejado', 'ponto: 1; 2', 'marcador: quadrado']);
  const c = curvasDo(t);
  assert.deepEqual(c.map((k) => k.alvo), [0, 1, 'pontos']);
  assert.deepEqual(c[1].estilo, { cor: '#c00000', traco: 'tracejado' });
  t = porEstilo(t, 1, 'cor', '');
  assert.deepEqual(curvasDo(t)[1].estilo, { traco: 'tracejado' });
  assert.equal(porEstilo(BASE, 7, 'cor', 'azul'), BASE, 'curva que não existe: nada muda');
});

test('o desenho usa limites, rótulos, grade e estilo', () => {
  const svg = desenharGrafico({
    escala_x: 'linear', escala_y: 'linear', x_min: 0, x_max: 5, y_min: 0, y_max: 30, rotulo_x: 'Tempo', rotulo_y: 'Altura',
    grade: false, unidade_x: 's', unidade_y: 'm',
    series: [{ nome: 'a', x: [0, 5, 10], y: [0, 25, 100], modo: 'linha', cor: '#c00000', traco: 'tracejado', espessura: 3 },
      { nome: 'b', x: [1], y: [1], modo: 'pontos', marcador: 'triangulo' }],
  });
  assert.match(svg, /Tempo \[s\]/);
  assert.match(svg, /Altura \[m\]/);
  assert.match(svg, /stroke="#c00000" stroke-width="3" stroke-dasharray="7 4"/);
  assert.match(svg, /<polygon /);
  assert.match(svg, /clip-path="url\(#quadro-grafico-\d+\)"/);
  assert.doesNotMatch(svg, /stroke="#e3e3df"/, 'sem grade');
  assert.match(svg, />30</, 'o eixo y vai até o limite pedido');
  // cor fora do padrão não entra no SVG
  const ruim = desenharGrafico({ escala_x: 'linear', escala_y: 'linear', series: [{ nome: 'a', x: [0, 1], y: [0, 1], modo: 'linha', cor: 'red" onload="x' }] });
  assert.doesNotMatch(ruim, /onload/);
});

// o nome da legenda pelo painel (linha `nome:` logo abaixo da curva ou do ponto)
test('nome na legenda: pôr, trocar e tirar, no bloco da curva certa', () => {
  const t = 'variavel: x\ncurva: x^2\ncor: #c0392b\ncurva: x^3\nponto: 1; 2';
  const a = porEstilo(t, 1, 'nome', 'Cúbica');
  assert.equal(a, 'variavel: x\ncurva: x^2\ncor: #c0392b\ncurva: x^3\nnome: Cúbica\nponto: 1; 2');
  assert.equal(curvasDo(a)[1].estilo.nome, 'Cúbica');
  const b = porEstilo(a, 'pontos', 'nome', 'medidas');
  assert.equal(curvasDo(b).find((c) => c.alvo === 'pontos').estilo.nome, 'medidas');
  assert.equal(porEstilo(porEstilo(a, 1, 'nome', 'Outra'), 1, 'nome', ''), t);
});
