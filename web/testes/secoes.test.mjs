// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// seções recolhíveis no modelo da folha (src/folha/modelo.ts), sem janela. Criar a partir
// da seleção, mover junto, subir e descer ao fechar e abrir, quem entra e sai, trancar, colar, arquivo e Desfazer.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  novaFolha, criarRegiao, mover, apagar, copiar, colar, medir, mesmaFolha, criarSecao, alternarSecao, todasAsSecoes,
  renomearSecao, trancarSecao, escondidas, conteudoDaSecao, faixaDaSecao, regioesNoRetangulo, presa, ALTURA_SECAO,
} from '../src/folha/modelo.ts';
import { Historico } from '../src/folha/historico.ts';
import { folhaParaArquivo, arquivoParaFolha } from '../src/folha/arquivo.ts';

const reg = (f, id) => f.regioes.find((r) => r.id === id);
const y = (f, id) => reg(f, id).y;

/** a := 2 em y=20; V e I em y=40 e 50; o que vem abaixo em y=80. */
function exemplo() {
  let f = novaFolha();
  const ids = [];
  for (const [yy, c] of [[20, 'a:=2'], [40, 'V:=12'], [50, 'I:=a'], [80, 'V\\cdot I=']]) {
    let id;
    [f, id] = criarRegiao(f, 'formula', 1, 20, yy, c);
    f = medir(f, id, 30, 8);
    ids.push(id);
  }
  return [f, ids];
}

test('criar a partir da seleção: a linha entra no topo da faixa e tudo desce a altura dela', () => {
  const [f0, [a, v, i, p]] = exemplo();
  const [f, s] = criarSecao(f0, [v, i], [1, 0, 0]);
  const sec = reg(f, s);
  assert.equal(sec.tipo, 'secao');
  assert.equal(sec.y, 40);
  assert.equal(sec.h, ALTURA_SECAO);
  assert.equal(sec.conteudo, 'Seção');
  assert.deepEqual(conteudoDaSecao(f, s).map((r) => r.id), [v, i]);
  assert.deepEqual([y(f, a), y(f, v), y(f, i), y(f, p)], [20, 50, 60, 90]);
  assert.equal(reg(f, a).secao, undefined);
  assert.equal(reg(f, p).secao, undefined);
});

test('a faixa pega também o que está na mesma altura das escolhidas', () => {
  let [f, [, v, i]] = exemplo();
  let lado;
  [f, lado] = criarRegiao(f, 'formula', 1, 120, 50, 'b:=1');
  const [g, s] = criarSecao(f, [v, i], [1, 0, 0]);
  assert.equal(reg(g, lado).secao, s);
});

test('fechar: o conteúdo some e o de baixo sobe; abrir: desce de novo', () => {
  const [f0, [a, v, i, p]] = exemplo();
  const [f, s] = criarSecao(f0, [v, i], [1, 0, 0]);
  const [topo, fim] = faixaDaSecao(f, reg(f, s));
  assert.deepEqual([topo, fim], [50, 70]);
  const fechada = alternarSecao(f, s);
  assert.equal(reg(fechada, s).fechada, true);
  assert.deepEqual([...escondidas(fechada)].sort(), [v, i].sort());
  assert.equal(y(fechada, p), 90 - (fim - topo));
  assert.equal(y(fechada, v), 50); // o conteúdo guarda a posição de aberta
  assert.equal(y(fechada, a), 20); // acima não mexe
  const aberta = alternarSecao(fechada, s);
  assert.equal(reg(aberta, s).fechada, false);
  assert.equal(escondidas(aberta).size, 0);
  assert.equal(y(aberta, p), 90);
});

test('o conteúdo escondido não aparece no retângulo de seleção nem empurra quem está embaixo', () => {
  const [f0, [, v, i, p]] = exemplo();
  let [f, s] = criarSecao(f0, [v, i], [1, 0, 0]);
  f = alternarSecao(f, s);
  assert.deepEqual(regioesNoRetangulo(f, 1, 0, 45, 200, 80).sort(), [p, s].sort());
  const cresceu = medir(f, p, 30, 30); // P cresce por cima do lugar do conteúdo: V e I não descem
  assert.equal(y(cresceu, v), 50);
  assert.equal(y(cresceu, i), 60);
});

test('mover a seção move o que está dentro, aberta e fechada', () => {
  const [f0, [, v, i]] = exemplo();
  const [f, s] = criarSecao(f0, [v, i], [1, 0, 0]);
  const g = mover(f, [s], 0, 100);
  assert.deepEqual([y(g, s), y(g, v), y(g, i)], [140, 150, 160]);
  const fechada = alternarSecao(f, s);
  const h = mover(fechada, [s], 0, 100);
  assert.deepEqual([y(h, s), y(h, v), y(h, i)], [140, 150, 160]);
});

test('a linha da seção empurrada por uma região que cresce leva o conteúdo escondido', () => {
  const [f0, [a, v, i]] = exemplo();
  let [f, s] = criarSecao(f0, [v, i], [1, 0, 0]);
  f = alternarSecao(f, s);
  const g = medir(f, a, 30, 40); // a := 2 cresce até y=60 e empurra a linha da seção
  const d = y(g, s) - 40;
  assert.ok(d > 0);
  assert.deepEqual([y(g, v), y(g, i)], [50 + d, 60 + d]);
});

test('quem entra e quem sai: região criada ou solta dentro da faixa entra; arrastada para longe, sai', () => {
  const [f0, [, v, i, p]] = exemplo();
  let [f, s] = criarSecao(f0, [v, i], [1, 0, 0]);
  let nova;
  [f, nova] = criarRegiao(f, 'formula', 1, 100, 55, 'c:=3');
  assert.equal(reg(f, nova).secao, s);
  const dentro = mover(f, [p], 60, -35); // P (y=90) vai para y=55, na faixa
  assert.equal(reg(dentro, p).secao, s);
  const fora = mover(f, [i], 0, 100); // I vai para longe
  assert.equal(reg(fora, i).secao, undefined);
  const pouco = mover(f, [i], 0, 5); // a mais baixa desce um passo e continua dentro
  assert.equal(reg(pouco, i).secao, s);
});

test('apagar a seção leva o conteúdo; colar a seção leva o conteúdo com ids novos', () => {
  const [f0, [a, v, i, p]] = exemplo();
  const [f, s] = criarSecao(f0, [v, i], [1, 0, 0]);
  const g = apagar(f, [s]);
  assert.deepEqual(g.regioes.map((r) => r.id).sort(), [a, p].sort());
  const [h, novos] = colar(f, copiar(f, [s]), 1, 20, 150);
  assert.equal(novos.length, 3);
  const sec = novos.find((id) => reg(h, id).tipo === 'secao');
  assert.deepEqual(conteudoDaSecao(h, sec).map((r) => r.conteudo).sort(), ['I:=a', 'V:=12']);
  const [k, so] = colar(f, copiar(f, [v]), 1, 20, 200); // sem a seção, fica solta
  assert.equal(reg(k, so[0]).secao, undefined);
});

test('trancada: o de dentro não se move, não se apaga e não entra novo; a seção ainda se move e fecha', () => {
  const [f0, [, v, i]] = exemplo();
  let [f, s] = criarSecao(f0, [v, i], [1, 0, 0]);
  f = trancarSecao(f, s);
  assert.equal(presa(f, reg(f, v)), true);
  assert.equal(y(mover(f, [v], 0, 20), v), 50);
  assert.ok(reg(apagar(f, [v]), v));
  assert.ok(reg(apagar(f, [s]), s)); // apagar a seção trancada levaria o conteúdo: fica
  let nova;
  [f, nova] = criarRegiao(f, 'formula', 1, 100, 55, 'c:=3');
  assert.equal(reg(f, nova).secao, undefined);
  assert.equal(y(mover(f, [s], 0, 50), v), 100);
  assert.equal(reg(alternarSecao(f, s), s).fechada, true);
  assert.equal(reg(trancarSecao(f, s), s).trancada, false);
});

test('título editável, e todas as seções de uma vez (PDF e impressão)', () => {
  const [f0, [a, v, i]] = exemplo();
  let [f, s] = criarSecao(f0, [v, i], [1, 0, 0]);
  f = renomearSecao(f, s, '  Dados   do circuito ');
  assert.equal(reg(f, s).conteudo, 'Dados do circuito');
  assert.equal(reg(renomearSecao(f, s, '   '), s).conteudo, 'Seção');
  let s2;
  [f, s2] = criarSecao(f, [a], [1, 0, 0]);
  const fechadas = todasAsSecoes(f, true);
  assert.ok(reg(fechadas, s).fechada && reg(fechadas, s2).fechada);
  const abertas = todasAsSecoes(fechadas, false);
  assert.deepEqual(abertas.regioes.map((r) => [r.id, r.y]).sort(), f.regioes.map((r) => [r.id, r.y]).sort());
});

test('seção vazia pelo menu, no ponto', () => {
  const [f0, [a, , , p]] = exemplo();
  const [f, s] = criarSecao(f0, [], [1, 20, 70]);
  assert.equal(y(f, s), 70);
  assert.equal(y(f, a), 20);
  assert.equal(y(f, p), 90);
  assert.equal(conteudoDaSecao(f, s).length, 0);
});

test('Desfazer: criar, fechar, abrir, renomear e trancar são um passo cada', () => {
  const [f0, [, v, i, p]] = exemplo();
  const hist = new Historico(f0, mesmaFolha);
  const [f1, s] = criarSecao(f0, [v, i], [1, 0, 0]);
  hist.fazer(f1);
  hist.fazer(alternarSecao(hist.atual, s));
  hist.fazer(renomearSecao(hist.atual, s, 'Cargas'));
  hist.fazer(trancarSecao(hist.atual, s));
  assert.equal(reg(hist.desfazer(), s).trancada, undefined);
  assert.equal(reg(hist.desfazer(), s).conteudo, 'Seção');
  const aberta = hist.desfazer();
  assert.equal(reg(aberta, s).fechada, undefined);
  assert.equal(y(aberta, p), 90);
  assert.equal(reg(hist.desfazer(), s), undefined);
  assert.equal(y(hist.atual, p), 80);
  assert.equal(mesmaFolha(f1, alternarSecao(f1, s)), false); // fechar sem nada abaixo também conta como mudança
});

test('arquivo: a seção e quem está dentro vão e voltam pela folha do arquivo', () => {
  const [f0, [, v, i]] = exemplo();
  let [f, s] = criarSecao(f0, [v, i], [1, 0, 0]);
  f = trancarSecao(alternarSecao(f, s), s);
  const d = folhaParaArquivo(f);
  const sec = d.regioes.find((r) => r.id === s);
  assert.equal(sec.tipo, 'secao');
  assert.equal(sec.fechada, true);
  assert.equal(sec.trancada, true);
  assert.equal(d.regioes.find((r) => r.id === v).secao, s);
  const g = arquivoParaFolha(d);
  const { recuo: _, ...comoFoi } = reg(f, s); // o lugar de cada uma antes de fechar só vale com a folha aberta
  assert.deepEqual(reg(g, s), comoFoi);
  assert.equal(reg(g, v).secao, s);
  assert.deepEqual([...escondidas(g)].sort(), [v, i].sort());
});

// prova no PC: o traço da seção aberta passava por cima da primeira letra da fórmula que começa no mesmo
// x da seção (a fórmula tem 1 mm de recuo; o traço estava em 2,5 mm)
test('o traço da seção aberta fica fora da área das regiões de dentro', async () => {
  const { readFileSync } = await import('node:fs');
  const css = readFileSync(new URL('../src/folha/RegiaoFolha.svelte', import.meta.url), 'utf8');
  const c = /\.colchete \{[^}]*left: (-?[\d.]+)mm;[^}]*width: ([\d.]+)mm;/.exec(css);
  assert.ok(c, 'regra do .colchete');
  assert.ok(Number(c[1]) + Number(c[2]) <= 0, `o traço e o pé dele terminam antes do x da seção (${c[1]} + ${c[2]})`);
});
