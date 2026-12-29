// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O ponto de inserção é o lugar em que o número nasce: o clique vale a linha de texto apontada, as setas não param em cima do que está escrito, e a fórmula nova começa onde o traço pisca,
// sem trocar a ordem de cálculo das que já existem. No programa montado, com a tinta medida na tela: testes/apoio/ponto-no-navegador.mjs.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { folhaNova } from '../src/folha/numeros.ts';
import { ALGARISMO, CAIXA_MINIMA, cobre, criarRegiao, linhaAbaixo, moverPonto, ordemDeLeitura, pontoDepoisDaMedida, pontoDoMouse, tamanhoPagina } from '../src/folha/modelo.ts';

const SIMPLES = ALGARISMO.pe, MATRIZ = 12, MEIO = (ALGARISMO.topo + ALGARISMO.pe) / 2;
/** Uma folha com as regiões nos lugares dados, sem encaixe: [id, x, y, w, h, pé da linha]. */
function folha(...regioes) {
  const f = { ...folhaNova(), proximo: 100, regioes: regioes.map(([id, x, y, w = 18, h = 9.2]) => ({ id, tipo: 'formula', pagina: 1, x, y, w, h, conteudo: 'a' })) };
  return [f, Object.fromEntries(regioes.map(([id, , , , , pe = SIMPLES]) => [id, pe]))];
}
const nascer = (f, p) => { const [g, id] = criarRegiao(f, 'formula', ...p, '5', CAIXA_MINIMA, false); return [g, g.regioes.find((r) => r.id === id)]; };

test('o clique vale a linha de texto apontada: o meio do algarismo, e não o canto da região', () => {
  const [f, pes] = folha(['a', 20, 40], ['b', 20, 50]);
  assert.deepEqual(pontoDoMouse(f, 1, 60, 40 + MEIO, pes), [1, 60, 40]);
  assert.deepEqual(pontoDoMouse(f, 1, 60, 50 + MEIO, pes), [1, 60, 50]);
  assert.deepEqual(pontoDoMouse(f, 1, 1, 1, pes), [1, 15, 15]);
});

test('a fórmula nasce no ponto, também depois do Shift com a seta e na margem direita', () => {
  const [f] = folha();
  for (const p of [[1, 61, 45], [1, 60, 43.6], pontoDoMouse(f, 1, 205, 150), moverPonto(f, [1, 15, 15], 500, 0)]) {
    const [, r] = nascer(f, p);
    assert.deepEqual([r.pagina, r.x, r.y], p);
  }
  for (const papel of ['A4', 'Carta']) {
    const p = pontoDoMouse({ ...f, papel }, 1, 210, 290);
    assert.ok(p[1] % 5 === 0 && p[2] % 5 === 0, String(p)); // na grade também no fim da folha
  }
});

test('ao lado de uma fórmula, a nova fica na mesma linha de texto', () => {
  const [f, pes] = folha(['velha', 22.3, 43.6], ['m', 20, 85, 36, 21.2, MATRIZ]);
  assert.deepEqual(pontoDoMouse(f, 1, 80, 43.6 + 4, pes), [1, 80, 43.6]);
  assert.deepEqual(pontoDoMouse(f, 1, 80, 85 + MATRIZ - 1.7, pes), [1, 80, 90.6]);
  assert.deepEqual(pontoDoMouse(f, 1, 41, 43.6 + 4, pes), [1, 40, 43.6]); // encostado: segue para a direita, e não por cima
});

test('à esquerda de uma matriz, a conta nova continua antes dela', () => {
  const [f, pes] = folha(['m', 100, 85, 36, 21.2, MATRIZ]), p = pontoDoMouse(f, 1, 50, 85 + MATRIZ - 1.7, pes);
  assert.deepEqual(p, [1, 50, 85]);
  const [g, r] = nascer(f, p);
  assert.deepEqual(ordemDeLeitura(g), [r.id, 'm']);
});

test('no vão estreito entre duas linhas, a nova entra entre as duas, no começo da de baixo', () => {
  const [f, pes] = folha(['a', 20, 40], ['b', 20, 50]), p = pontoDoMouse(f, 1, 30, 49.6, pes);
  assert.deepEqual(p, [1, 20, 50]);
  const [g, r] = nascer(f, p);
  assert.deepEqual(ordemDeLeitura(g), ['a', r.id, 'b']);
});

test('setas: um passo da grade, sem parar em cima do que está escrito', () => {
  const [f, pes] = folha(['a', 20, 40], ['m', 20, 50, 36, 21.2, MATRIZ]), descida = (x) => { const y = []; for (let p = [1, x, 30]; p[2] < 85; p = moverPonto(f, p, 0, 5, true, pes)) y.push(p[2]); return y; };
  assert.deepEqual(descida(20), [30, 35, 40, 50, 75, 80]); // no começo de uma região, a nova entra antes dela
  assert.deepEqual(descida(30), [30, 35, 75, 80]);
  assert.deepEqual(moverPonto(f, [1, 20, 75], 0, -5, true, pes), [1, 20, 50]);
  assert.deepEqual(moverPonto(f, [1, 20, 40], 5, 0, true, pes), [1, 40, 40]);
  assert.deepEqual(moverPonto(f, [1, 40, 40], -5, 0, true, pes), [1, 20, 40]);
  assert.deepEqual(moverPonto(f, [1, 60, 43.6], 5, 0, true, pes), [1, 65, 43.6]); // para o lado, não sai da linha
  assert.deepEqual(moverPonto(f, [1, 22.3, 80], 0, 5, true, pes), [1, 22.3, 85]); // para baixo, não sai da coluna
});

test('Enter numa folha antiga: a linha de baixo começa no mesmo x', () => {
  const [f] = folha(['velha', 22.3, 43.6]), [, r] = nascer(f, linhaAbaixo(f, 'velha'));
  assert.deepEqual([r.x, r.y], [22.3, 55]);
});

test('ao lado de uma matriz que desce, o ponto desce com ela', () => {
  const [f] = folha(['m', 20, 40, 36, 21.2, MATRIZ]), g = { ...f, regioes: [{ ...f.regioes[0], y: 50 }] };
  assert.deepEqual(pontoDepoisDaMedida(f, g, [1, 80, 45.6]), [1, 80, 55.6]);
});

test('folhas sorteadas: a nova nasce no ponto, não cobre quem vem antes e não troca a ordem das outras', () => {
  let s = 2026; const de = (a, b) => { s = (s * 48271) % 2147483647; return a + (b - a) * s / 2147483647; };
  const [largura] = tamanhoPagina(folhaNova());
  for (let volta = 0; volta < 400; volta++) {
    const lista = [];
    for (let k = 0; k < 12; k++) {
      const torta = volta % 2, alta = de(0, 1) < .3, r = [`f${k}`, torta ? Math.round(de(15, 150) * 10) / 10 : 5 * Math.round(de(3, 30)), torta ? Math.round(de(15, 200) * 10) / 10 : 5 * Math.round(de(3, 40)), de(12, 40), alta ? 21.2 : 9.2, alta ? MATRIZ : SIMPLES];
      const caixa = (q) => ({ pagina: 1, x: q[1], y: q[2], w: q[3], h: q[4] });
      if (!lista.some((q) => cobre(caixa(q), caixa(r)))) lista.push(r);
    }
    const [f, pes] = folha(...lista), ordem = ordemDeLeitura(f);
    let p;
    do p = [de(0, largura), de(0, 260)]; while (f.regioes.some((r) => p[0] >= r.x && p[0] <= r.x + r.w && p[1] >= r.y && p[1] <= r.y + r.h));
    let ponto = pontoDoMouse(f, 1, ...p, pes);
    for (let k = 0; k < 4; k++) {
      const [g, r] = nascer(f, ponto), nome = `volta ${volta}, ponto ${ponto}, folha ${JSON.stringify(lista)}`;
      assert.deepEqual([r.pagina, r.x, r.y], ponto, nome);
      assert.deepEqual(ordemDeLeitura(g).filter((id) => id !== r.id), ordem, nome);
      for (const q of g.regioes) assert.ok(q === r || !cobre(q, r), `${nome}: por cima de ${q.id}`);
      for (const q of f.regioes) if (q.y + q.h <= ponto[2]) assert.ok(ordemDeLeitura(g).indexOf(q.id) < ordemDeLeitura(g).indexOf(r.id), `${nome}: antes de ${q.id}`);
      ponto = moverPonto(f, ponto, ...[[5, 0], [-5, 0], [0, 5], [0, -5]][Math.floor(de(0, 3.999))], true, pes);
    }
  }
});

test('a região que acaba 1 mm abaixo de um ponto da grade também é pulada: a altura medida muda um pouco com o zoom', () => {
  const [f, pes] = folha(['m', 20, 85, 36, 21, MATRIZ]);
  assert.deepEqual(pontoDoMouse(f, 1, 24, 108, pes), [1, 20, 110]);
  assert.deepEqual(moverPonto(f, [1, 20, 85], 0, 5, true, pes), [1, 20, 110]);
});
