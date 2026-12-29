// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Depois do Enter, o ponto de inserção já está na linha de baixo quando o resultado chega. Se ele é alto (matriz, fração,
// tabela), a região cresce, e o ponto tem de descer com ela: a linha seguinte nascia por cima do resultado.
// No programa montado, com o motor de verdade: testes/apoio/altura-no-navegador.mjs.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { folhaNova } from '../src/folha/numeros.ts';
import { criarRegiao, linhaAbaixo, medir, ordemDeCalculo, pontoDepoisDaMedida, tamanhoPagina } from '../src/folha/modelo.ts';

const por = (f, x, y, h = 9, w = 60) => { const [g, id] = criarRegiao(f, 'formula', 1, x, y); return [medir(g, id, w, h), id]; };
const regiao = (f, id) => f.regioes.find((r) => r.id === id);
const cresce = (f, id, h, ponto) => { const g = medir(f, id, regiao(f, id).w, h); return [g, pontoDepoisDaMedida(f, g, ponto)]; };

test('a matriz que chega depois do Enter leva o ponto para baixo dela, e a linha nova não a cobre', () => {
  let [f, a] = por(folhaNova(), 25, 45);
  const ponto = linhaAbaixo(f, a);
  assert.deepEqual(ponto, [1, 25, 55]);
  const [g, depois] = cresce(f, a, 14.3, ponto);
  assert.deepEqual(depois, [1, 25, 60]);
  const [h, b] = criarRegiao(g, 'formula', ...depois);
  assert.ok(regiao(h, b).y >= regiao(h, a).y + regiao(h, a).h);
});

test('duas linhas seguidas crescem: o ponto fica abaixo das duas', () => {
  let [f, a] = por(folhaNova(), 25, 35), b; [f, b] = por(f, 25, 45);
  let ponto = linhaAbaixo(f, b);
  [f, ponto] = cresce(f, a, 24, ponto);
  assert.ok(ponto[2] >= regiao(f, b).y + regiao(f, b).h);
  [f, ponto] = cresce(f, b, 24, ponto);
  assert.ok(ponto[2] >= regiao(f, b).y + regiao(f, b).h);
});

test('o ponto entre duas linhas continua entre elas, e a ordem de cálculo não muda', () => {
  for (const yb of [45, 50]) {
    let [f, a] = por(folhaNova(), 25, 35), b, c; [f, b] = por(f, 25, yb);
    const [g, ponto] = cresce(f, a, 24, [1, 25, 45]);
    const [h, id] = criarRegiao(g, 'formula', ...ponto); c = id;
    assert.deepEqual(ordemDeCalculo(h.regioes).map((r) => r.id), [a, c, b]);
    assert.ok(regiao(h, c).y >= regiao(h, a).y + regiao(h, a).h && regiao(h, b).y >= regiao(h, c).y + regiao(h, c).h);
  }
});

test('quem está ao lado do ponto desce, e o ponto desce na mesma linha', () => {
  let [f, a] = por(folhaNova(), 100, 35, 9, 40), b; [f, b] = por(f, 100, 45, 9, 40);
  const [g, ponto] = cresce(f, a, 24, [1, 25, 45]);
  assert.equal(ponto[2], regiao(g, b).y);
});

test('o que está em outra coluna, abaixo, encolheu ou não mudou não mexe no ponto', () => {
  let [f, a] = por(folhaNova(), 100, 35, 9, 40), b; [f, b] = por(f, 25, 80);
  assert.deepEqual(cresce(f, a, 24, [1, 25, 45])[1], [1, 25, 45]);
  assert.deepEqual(cresce(f, b, 24, [1, 25, 45])[1], [1, 25, 45]);
  assert.deepEqual(cresce(f, b, 7, [1, 25, 90])[1], [1, 25, 90]);
  assert.deepEqual(pontoDepoisDaMedida(f, f, [1, 25, 82]), [1, 25, 82]);
});

test('no fim da página, o ponto vai para a página seguinte, com a região ou depois dela', () => {
  const fundo = tamanhoPagina(folhaNova())[1] - folhaNova().margem;
  let [f, a] = por(folhaNova(), 25, fundo - 25);
  let [, ponto] = cresce(f, a, 24, linhaAbaixo(f, a));
  assert.deepEqual(ponto, [2, 25, f.margem]);
  let b; [f, b] = por(f, 25, fundo - 15);
  const [g, depois] = cresce(f, a, 24, [1, 25, fundo - 5]);
  assert.equal(regiao(g, b).pagina, 2);
  assert.ok(depois[0] === 2 && depois[2] >= regiao(g, b).y + regiao(g, b).h);
});

test('com o empurrar desligado, as regiões ficam e o ponto desce', () => {
  let [f, a] = por({ ...folhaNova(), empurrar: false }, 25, 35), b; [f, b] = por(f, 25, 80);
  const [g, ponto] = cresce(f, a, 24, [1, 25, 45]);
  assert.deepEqual(ponto, [1, 25, 60]);
  assert.equal(regiao(g, b).y, 80);
});
