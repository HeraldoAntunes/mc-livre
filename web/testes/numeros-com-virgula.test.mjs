// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Todo número que a pessoa lê num gráfico sai com vírgula decimal: eixos, escala de cor, legenda, avisos e a leitura do ponto, em 2D e em 3D.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { desenharGrafico, quadroDoGrafico, formatarNumero } from '../src/folha/desenhoGrafico.ts';
import { desenharGrafico3D, textoDaVista } from '../src/folha/grafico3d.ts';
import { lerNoGrafico } from '../src/folha/leituraGrafico.ts';
import { numeroCurto } from '../src/folha/explicaGrafico.ts';

const lidos = (svg) => [...svg.matchAll(/<(?:text|title|tspan|desc)[^>]*>([^<]*)/g)].map((m) => m[1]);
const semPonto = (t) => assert.doesNotMatch(t.replace(/(?<![\d.,])[1-9]\d{0,2}(?:\.\d{3})+(?![\d.])/g, (n) => n.replaceAll('.', '')), /\d\.\d/, t); // 1.235 é o milhar
const ESCALAS = [1e-9, 0.00037, 0.013, 0.25, 1, 7.3, 1234.5, 98765.4, 3.3e7, 2.5e12];

test('gráfico 2D em dez escalas', () => {
  let vistos = 0;
  for (const kx of ESCALAS) for (const ky of ESCALAS) for (const escala of ['linear', 'log']) {
    const x = Array.from({ length: 21 }, (_, i) => kx * (0.13 + i * 0.37)), y = x.map((v, i) => i === 7 ? null : ky * (0.21 + Math.abs(Math.sin(v / kx))));
    const d = { escala_x: escala, escala_y: escala, grade: true, series: [{ nome: 'q', x, y }, { nome: 'p', x: [x[3]], y: [ky * 0.7], modo: 'pontos' }], unidade_x: 'm', unidade_y: 'kN', nome_x: 'x', nome_y: 'y', avisos: [] };
    for (const t of [...lidos(desenharGrafico(d)), quadroDoGrafico(d).embaixo ?? '']) { semPonto(String(t)); vistos++; }
    for (const [px, py] of [[200, 150], [300, 90]]) semPonto(JSON.stringify(Object.values(lerNoGrafico(d, px, py) ?? {}).filter((v) => typeof v === 'string')));
  }
  assert.ok(vistos > 1000, String(vistos));
});

test('gráfico 3D, com a escala de cor, em dez escalas', () => {
  let vistos = 0;
  for (const k of ESCALAS) for (const kz of ESCALAS) {
    const xs = Array.from({ length: 9 }, (_, i) => k * (0.17 + i * 0.31));
    const d = { tres_d: true, escala_x: 'linear', escala_y: 'linear', series: [], superficie: { nome: 'z', x: xs, y: xs, z: xs.map((b) => xs.map((a) => kz * (0.3 + (a * a + b * b) / (k * k)))) }, curvas3d: [],
      unidade_x: 'm', unidade_y: 'm', unidade_z: 'mm', nome_x: 'x', nome_y: 'y', nome_z: 'z', vista: [35, 25] };
    for (const t of lidos(desenharGrafico3D(d))) { semPonto(t); vistos++; }
  }
  assert.ok(vistos > 500, String(vistos));
  semPonto(textoDaVista([35.5, 24.25]));
});

test('número solto na legenda e na explicação', () => {
  for (const k of ESCALAS) for (const v of [k, -k, k / 3, k * 1.5]) { semPonto(formatarNumero(v)); semPonto(numeroCurto(v)); }
});
