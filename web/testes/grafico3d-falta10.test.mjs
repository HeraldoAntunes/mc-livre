// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Falta 1.0 (grupo a): no 3D, a altura automática conta só o que fica dentro de x_min a y_max, e a curva atrás da
// superfície some por profundidade (não pela ordem do pintor). Dados sintéticos, sem janela.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { desenharGrafico3D, enquadrar, escondido, gradeDeOcultacao, trechosVisiveis } from '../src/folha/grafico3d.ts';

const malha = (n, a, b, f) => {
  const xs = Array.from({ length: n }, (_, i) => a + ((b - a) * i) / (n - 1));
  return { nome: 'z', x: xs, y: xs.slice(), z: xs.map((y) => xs.map((x) => f(x, y))) };
};
const linhasDaCor = (svg, cor) => [...svg.matchAll(new RegExp(`<line x1="([-\\d.]+)" y1="([-\\d.]+)" x2="([-\\d.]+)" y2="([-\\d.]+)" stroke="${cor}"`, 'g'))]
  .map((m) => m.slice(1, 5).map(Number));
// os números da barra de cores (à direita da barra)
const numerosDaBarra = (svg, largura = 480) => {
  const x = largura - 78 + 22 + 12 + 5;
  return [...svg.matchAll(new RegExp(`<text x="${x}" y="[-\\d.]+" dominant-baseline="middle">([^<]+)</text>`, 'g'))]
    .map((m) => Number(m[1].replace(/−/g, '-').replace(',', '.')));
};

test('a altura automática conta só o que sobra dentro de x e y', () => {
  const base = { tres_d: true, superficie: malha(21, -2, 2, (x, y) => x * x + y * y), curvas3d: [], vista: [35, 25] };
  const cheio = numerosDaBarra(desenharGrafico3D(base));
  assert.equal(Math.max(...cheio), 8, 'sem limites, a barra vai até 8');
  const cortado = numerosDaBarra(desenharGrafico3D({ ...base, x_min: 0, x_max: 1, y_min: 0, y_max: 1 }));
  assert.ok(Math.max(...cortado) <= 2 && Math.max(...cortado) >= 1.5, `a barra vai até 2: ${cortado}`);
  assert.ok(Math.min(...cortado) >= 0);
  // o z_max escrito continua valendo sobre a automática
  const pedido = numerosDaBarra(desenharGrafico3D({ ...base, x_min: 0, x_max: 1, y_min: 0, y_max: 1, z_max: 5 }));
  assert.equal(Math.max(...pedido), 5);
});

test('a curva 3D conta na altura automática só dentro de x e y', () => {
  const ts = Array.from({ length: 41 }, (_, i) => -2 + i / 10);
  const curva = { tres_d: true, superficie: null, curvas3d: [{ nome: 'c', x: ts, y: ts.map(() => 0), z: ts.map((t) => t * t * t) }], vista: [35, 25], x_min: -1, x_max: 1 };
  // sem barra de cores: o eixo z mostra as marcas; a maior delas não passa de 1 (x³ com x até 1)
  const svg = desenharGrafico3D(curva);
  const numeros = [...svg.matchAll(/<text [^>]*>(-?[\d,]+)<\/text>/g)].map((m) => Number(m[1].replace(',', '.')));
  assert.ok(!numeros.includes(8) && !numeros.includes(6), `o z não vai até 8: ${numeros}`);
});

// a reta vertical x = y = 0, de z = −1 a z = 1, atravessa o plano z = 0 (com a caixa de −2 a 2 no z, a reta inteira
// cai dentro do desenho do plano, nas duas vistas)
const PLANO_XY = (vista) => ({ tres_d: true, superficie: malha(9, -1, 1, () => 0), vista, z_min: -2, z_max: 2,
  curvas3d: [{ nome: 'r', x: [0, 0], y: [0, 0], z: [-1, 1], cor: '#c0392b' }] });

test('a curva atrás da superfície some: de cima, só a metade de cima aparece', () => {
  const { cy } = enquadrar(480, 320, false);
  const ls = linhasDaCor(desenharGrafico3D(PLANO_XY([35, 30])), '#c0392b');
  assert.ok(ls.length >= 1, 'a metade de cima aparece');
  for (const [, y1, , y2] of ls) assert.ok(y1 <= cy + 1.5 && y2 <= cy + 1.5, `nada abaixo do plano: ${y1}, ${y2}`);
  assert.ok(Math.min(...ls.flatMap(([, a, , b]) => [a, b])) < cy - 20, 'a metade de cima vai até o alto');
});

test('de baixo, só a metade de baixo aparece', () => {
  const { cy } = enquadrar(480, 320, false);
  const ls = linhasDaCor(desenharGrafico3D(PLANO_XY([35, -30])), '#c0392b');
  assert.ok(ls.length >= 1);
  for (const [, y1, , y2] of ls) assert.ok(y1 >= cy - 1.5 && y2 >= cy - 1.5, `nada acima do plano: ${y1}, ${y2}`);
});

test('a curva vem depois de todas as faces (não se mistura na ordem do pintor) e sem tracejado', () => {
  const svg = desenharGrafico3D(PLANO_XY([35, 30]));
  assert.ok(svg.lastIndexOf('<polygon') < svg.indexOf('stroke="#c0392b"'));
  assert.ok(!/stroke-dasharray[^>]*#c0392b|#c0392b[^>]*stroke-dasharray/.test(svg));
});

test('a curva sobre a superfície (no mesmo lugar) não some', () => {
  const ts = Array.from({ length: 21 }, (_, i) => -1 + i / 10);
  const g = { tres_d: true, superficie: malha(11, -1, 1, (x, y) => x + y), vista: [35, 30],
    curvas3d: [{ nome: 'c', x: ts, y: ts.map(() => 0.1), z: ts.map((t) => t + 0.1), cor: '#2e7d32' }] };
  const ls = linhasDaCor(desenharGrafico3D(g), '#2e7d32');
  const comprimento = ls.reduce((s, [a, b, c, d]) => s + Math.hypot(c - a, d - b), 0);
  assert.ok(comprimento > 150, `a curva aparece inteira: ${comprimento}`);
});

test('escondido e trechosVisiveis: o pedaço atrás de um triângulo sai', () => {
  const oc = gradeDeOcultacao([[[0, 0, 0], [100, 0, 0], [0, 100, 0]]]);
  assert.ok(escondido([10, 10, 1], oc));
  assert.ok(!escondido([10, 10, -1], oc), 'na frente');
  assert.ok(!escondido([90, 90, 1], oc), 'fora do triângulo');
  const t = trechosVisiveis([-50, 10, 1], [150, 10, 1], oc);
  assert.equal(t.length, 2, 'antes e depois do triângulo');
  assert.ok(t[0][1][0] <= 3 && t[1][0][0] >= 87);
});
