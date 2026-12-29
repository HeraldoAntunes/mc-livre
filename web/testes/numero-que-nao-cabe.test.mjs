// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O ponto do gráfico que não cabe num float chega vazio do motor (motor/mc_motor/em_json.py): o desenho não o põe no zero, nem quebra quando todos faltam.
import test from 'node:test'; import assert from 'node:assert/strict';
import { desenharGrafico } from '../src/folha/desenhoGrafico.ts';
import { desenharGrafico3D } from '../src/folha/grafico3d.ts';

const grafico = (y, mais = {}) => ({ tipo: 'grafico', escala_x: 'linear', escala_y: 'linear', nome_x: 'x', avisos: [], grade: true, series: [{ nome: 'exp(1000*x)', tipo: 'funcao', modo: 'linha', x: [0, 0.25, 0.5, 0.75, 1], y }], ...mais });

test('a curva sem os pontos enormes, ou sem ponto nenhum, desenha sem número inválido', () => {
  for (const y of [[1, 3.7e108, 1.4e217, null, null], [null, null, null, null, null], [0, null, null, null, null]])
    for (const escala_y of ['linear', 'log']) assert.doesNotMatch(desenharGrafico(grafico(y, { escala_y })), /NaN|Infinity|undefined/, JSON.stringify([y, escala_y]));
});

test('a superfície e a curva 3D sem ponto nenhum, também', () => {
  const eixos = { tipo: 'grafico', tres_d: true, escala_x: 'linear', escala_y: 'linear', escala_z: 'linear', nome_x: 'x', nome_y: 'y', nome_z: 'z', vista: [35, 25], grade: true, avisos: [], series: [], curvas3d: [] };
  for (const z of [[[0, 0], [0, null]], [[null, null], [null, null]]]) assert.doesNotMatch(desenharGrafico3D({ ...eixos, superficie: { nome: 's', x: [0, 1], y: [0, 1], z } }), /NaN|Infinity|undefined/, JSON.stringify(z));
  assert.doesNotMatch(desenharGrafico3D({ ...eixos, superficie: null, curvas3d: [{ nome: 'c', x: [null, null], y: [null, null], z: [null, null] }] }), /NaN|Infinity|undefined/);
});

test('o desenho diz que o valor existe e não cabe, e não que falta valor real', () => {
  const g = grafico([null, null, null, null, null]), P = 'o valor passa de 1,8·10^308'; g.series[0].motivos = { 0: P, 1: P, 2: P, 3: P, 4: P };
  const d = desenharGrafico(g); assert.match(d, /existem/); assert.doesNotMatch(d, /valor real/);
  const h = grafico([1, 3.7e108, 1.4e217, null, null]); h.series[0].motivos = { 3: P, 4: P }; assert.match(desenharGrafico(h), /1,8·10\^308/);
});
