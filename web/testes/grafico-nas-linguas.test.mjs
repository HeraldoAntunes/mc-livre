// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O que o desenho do gráfico escreve por conta própria, nas cinco línguas: a curva cortada pelos limites, a expressão na legenda e na leitura
// com o mouse, e o nome dos pontos soltos. E o ponto entre a mensagem de erro e a dica.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { emLingua } from './apoio/em-lingua.mjs';

const LINGUAS = ['pt-BR', 'en', 'es', 'zh', 'ru'];
const textos = (svg) => [...svg.matchAll(/<text[^>]*>([^<]*)<\/text>/g)].map((m) => m[1]);
const xs = [0, 1, 2, 3, 4], serie = (nome, f, mais = {}) => ({ nome, tipo: 'funcao', modo: 'linha', x: xs, y: xs.map(f), ...mais });
const graf = (series, mais = {}) => ({ escala_x: 'linear', escala_y: 'linear', nome_x: 'x', series, ...mais });

test('a curva cortada pelos limites avisa na língua da tela', async () => {
  const ESPERA = {
    'pt-BR': 'a curva continua fora do quadro (x mín. 0,5, y máx. 9)', en: 'the curve continues outside the frame (x min. 0.5, y max. 9)',
    es: 'la curva continúa fuera del cuadro (x mín. 0,5, y máx. 9)', zh: '曲线延伸到图框之外（x 最小值 0.5, y 最大值 9）', ru: 'кривая выходит за рамку (x мин. 0,5, y макс. 9)',
  };
  for (const l of LINGUAS) {
    const { desenharGrafico } = await emLingua('folha/desenhoGrafico.ts', l);
    assert.ok(textos(desenharGrafico(graf([serie('x^2', (x) => x * x)], { x_min: 0.5, y_max: 9 }))).includes(ESPERA[l]), l);
  }
});

test('a legenda e a leitura mostram a expressão como a língua a escreve; o nome que a pessoa deu fica', async () => {
  const PONTO = ['1.5*x', 'max(x, 2.5)', 'mean(x, 1)'], VIRGULA = ['1,5*x', 'max(x; 2,5)'];
  const ESPERA = { 'pt-BR': [...VIRGULA, 'media(x; 1)', 'pontos'], en: [...PONTO, 'points'], zh: [...PONTO, '点'], es: [...VIRGULA, null, 'puntos'], ru: [...VIRGULA, null, 'точки'] };
  const d = graf([serie('1,5*x', (x) => 1.5 * x), serie('max(x; 2,5)', (x) => Math.max(x, 2.5)), serie('media(x; 1)', (x) => (x + 1) / 2 + 9), { nome: 'pontos', tipo: 'pontos', modo: 'pontos', x: [2], y: [20] }]);
  for (const l of LINGUAS) {
    const { desenharGrafico, quadroDoGrafico } = await emLingua('folha/desenhoGrafico.ts', l), { lerNoGrafico } = await emLingua('folha/leituraGrafico.ts', l);
    const ditos = textos(desenharGrafico(d)), q = quadroDoGrafico(d);
    for (const x of ESPERA[l]) if (x) assert.ok(ditos.includes(x), `${l}: ${x} em ${ditos}`);
    assert.equal(lerNoGrafico(d, q.fx(4), q.fy(6)).linhas[0], ESPERA[l][0], l); // 1,5 · 4 = 6
    assert.equal(lerNoGrafico(d, q.fx(2), q.fy(20)).linhas[0], ESPERA[l][3], l);
    const comNome = graf([serie('1,5*x', (x) => x, { legenda: 'a, 1,5' }), serie('x', (x) => 2 * x)]);
    assert.ok(textos(desenharGrafico(comNome)).includes('a, 1,5'), l);
  }
});

test('a dica vem depois do ponto da língua', async () => {
  const zero = { codigo: 'calculo.divisao_zero_2', texto: 'divisão por zero' };
  for (const [l, dito] of [['pt-BR', 'divisão por zero. Revise o denominador e os valores usados nele.'], ['en', 'division by zero. Check the denominator and the values used in it.'], ['zh', '除以零。请检查分母及其中使用的值。']])
    assert.equal((await emLingua('mensagens.ts', l)).aviso({ erro: 'divisão por zero', erro_partes: [zero] }), dito);
});

test('a recusa do limite do gráfico só oferece a vírgula onde ela é o decimal', async () => {
  const partes = [{ codigo: 'grafico.esperava_numero_use_virgula_ponto', texto: 'esperava um número (use vírgula ou ponto)' }];
  for (const [l, dito] of [['pt-BR', 'esperava um número (use vírgula ou ponto)'], ['en', 'expected a number (use a decimal point)'], ['zh', '应为一个数（请使用小数点）']])
    assert.equal((await emLingua('mensagens.ts', l)).dizer(partes), dito);
});
