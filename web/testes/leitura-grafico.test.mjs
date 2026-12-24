// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// As coordenadas do gráfico com o mouse (src/folha/leituraGrafico.ts).
import test from 'node:test';
import assert from 'node:assert/strict';
import { lerNoGrafico, PERTO } from '../src/folha/leituraGrafico.ts';
import { quadroDoGrafico } from '../src/folha/desenhoGrafico.ts';

const serie = (nome, x, f, mais = {}) => ({ nome, tipo: 'funcao', modo: 'linha', x, y: x.map(f), ...mais });
const xs = Array.from({ length: 11 }, (_, k) => k);
const graf = (series, mais = {}) => ({ escala_x: 'linear', escala_y: 'linear', nome_x: 't', series, ...mais });

test('perto de um ponto calculado, o valor dele, com a unidade', () => {
  const d = graf([serie('t^2', xs, (v) => v * v)], { unidade_x: 's', unidade_y: 'V' }), q = quadroDoGrafico(d);
  for (const [dx, dy] of [[0, 0], [5, -6], [-3, 4]]) {
    const l = lerNoGrafico(d, q.fx(7) + dx, q.fy(49) + dy);
    assert.deepEqual([l.linhas, l.calculado, l.px, l.py], [['t = 7 s', 'y = 49 V'], true, q.fx(7), q.fy(49)]);
  }
});

test('longe dos pontos, a posição do cursor com ≈, sem algarismo inventado', () => {
  const d = graf([serie('t', [0, 10], (v) => v)]), q = quadroDoGrafico(d), l = lerNoGrafico(d, q.fx(5), q.fy(5));
  assert.equal(l.calculado, false); // a reta passa ali, mas o ponto não foi calculado
  assert.deepEqual(l.linhas, ['t ≈ 5', 'y ≈ 5']);
  assert.deepEqual(lerNoGrafico(d, q.fx(5) + 3, q.fy(5) + 60).linhas.map((t) => t.replace(/.*≈ /, '')).map((t) => t.length <= 4), [true, true]);
});

test('a escala log volta ao valor certo', () => {
  const d = graf([serie('t', [1, 1e4], (v) => v)], { escala_x: 'log', escala_y: 'log' }), q = quadroDoGrafico(d);
  const [x, y] = lerNoGrafico(d, q.fx(100), q.fy(10)).linhas.map((t) => Number(t.replace(/.*≈ /, '').replace(',', '.')));
  assert.ok(Math.abs(x - 100) < 3 && Math.abs(y - 10) < 0.6, `${x} ${y}`);
});

test('com mais de uma curva, a mais perto e o nome dela', () => {
  const d = graf([serie('t', xs, (v) => v, { legenda: 'reta' }), serie('10-t', xs, (v) => 10 - v)]), q = quadroDoGrafico(d);
  assert.deepEqual(lerNoGrafico(d, q.fx(2), q.fy(2)).linhas[0], 'reta');
  assert.deepEqual(lerNoGrafico(d, q.fx(2), q.fy(8)).linhas, ['10-t', 't = 2', 'y = 8']);
});

test('fora do quadro, no vazio e no 3D não há leitura; ponto fora dos limites não se lê', () => {
  const d = graf([serie('t^2', xs, (v) => v * v)], { y_max: 20 }), q = quadroDoGrafico(d);
  assert.equal(lerNoGrafico(d, 5, 5), null);
  assert.equal(lerNoGrafico(d, q.fx(5), q.m.cima + 2).calculado, false); // o y = 25 está cortado
  assert.equal(lerNoGrafico(graf([serie('ln(t)', xs, () => null)]), 200, 150), null);
  assert.equal(lerNoGrafico({ ...d, tres_d: true }, 200, 150), null);
  assert.equal(lerNoGrafico(graf([]), 200, 150), null);
});

test('a caixa do texto fica dentro do desenho em todo o quadro', () => {
  const d = graf([serie('uma curva de nome comprido', xs, (v) => v * 1234.5), serie('t', xs, (v) => v)], { unidade_x: 'kN*m', unidade_y: 'kg*m^2/s' }), q = quadroDoGrafico(d);
  for (let x = q.m.esq; x <= q.m.esq + q.larg; x += 7) for (let y = q.m.cima; y <= q.m.cima + q.alt; y += 7) {
    const { caixa: c } = lerNoGrafico(d, x, y);
    assert.ok(c.x >= 0 && c.y >= 0 && c.x + c.w <= 480 && c.y + c.h <= 320, JSON.stringify([x, y, c]));
  }
  assert.ok(PERTO < 20);
});
