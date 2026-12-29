// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Falta para a 1.0: a tabela da faixa longa quebra de página no PDF e na impressão (src/folha/tabelaPaginas.ts e
// resultado.ts), e o "mostrar tudo" fica gravado (numeros.ts, `tabela: toda`). Sem janela.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { novaFolha, criarRegiao, medir, passarDaPagina, ordemDeLeitura, inserirQuebra, tamanhoPagina } from '../src/folha/modelo.ts';
import { partirTabelas, idDoPedaco } from '../src/folha/tabelaPaginas.ts';
import { latexDaTabela, linhasDaTabela, desenhoDoResultado } from '../src/folha/resultado.ts';
import { tabelaToda, alternarTabelaToda, opcoesDoPedido } from '../src/folha/numeros.ts';
import { folhaParaArquivo, arquivoParaFolha } from '../src/folha/arquivo.ts';

const folhaSvelte = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8');

function tabela(n) {
  return { linhas: n, colunas: [{ titulo: 'x', titulo_latex: 'x', valores_latex: Array.from({ length: n }, (_, i) => String(i)) }] };
}

test('o pedaço da tabela: as linhas pedidas, o título repetido, as reticências só no último', () => {
  const t = tabela(120);
  const todo = latexDaTabela(t, true);
  assert.equal((todo.latex.match(/\\\\/g) ?? []).length, 120, 'título e 120 linhas');
  const p1 = latexDaTabela(t, true, [0, 40]);
  assert.match(p1.latex, /\\underline\{x\}\\\\0\\\\1/);
  assert.equal((p1.latex.match(/\\\\/g) ?? []).length, 40);
  const p2 = latexDaTabela(t, true, [40, 120]);
  assert.match(p2.latex, /\\underline\{x\}\\\\40\\\\41/, 'o título repete');
  // sem "mostrar tudo": 50 linhas e as reticências só no último pedaço
  const a = latexDaTabela(t, false, [0, 30]);
  assert.ok(!a.latex.includes('vdots') && a.escondidas === 0);
  const b = latexDaTabela(t, false, [30, 50]);
  assert.ok(b.latex.includes('vdots') && b.escondidas === 70);
  assert.equal(linhasDaTabela({ tipo: 'pergunta', tabela: t }, false), 50);
  assert.equal(linhasDaTabela({ tipo: 'pergunta', tabela: t }, true), 120);
  assert.equal(linhasDaTabela({ tipo: 'pergunta', valor_latex: '2' }, true), 0);
  assert.equal(desenhoDoResultado({ tipo: 'pergunta', tabela: t }, 'x=', true, [0, 10]).latex, latexDaTabela(t, true, [0, 10]).latex);
});

test('no papel, a tabela que passa do fim da página continua no topo da seguinte', () => {
  let f = novaFolha(); // A4: 297 mm, margem 15, fundo útil em 282
  let t, b, c;
  [f, t] = criarRegiao(f, 'formula', 1, 20, 100, 'x=');
  f = medir(f, t, 40, 121 * 5); // título e 120 linhas de 5 mm: passa muito do fim
  [f, c] = criarRegiao(f, 'formula', 2, 20, 15, 'a:=1'); // já estava no topo da página 2
  [f, b] = criarRegiao(f, 'formula', 1, 120, 30, 'b:=2'); // fora da coluna da tabela: não muda
  const { folha: p, pedacos } = partirTabelas(f, { [t]: 120 });
  const r1 = p.regioes.find((r) => r.id === t);
  assert.equal(pedacos[t].fatia[0], 0);
  const cabem = pedacos[t].fatia[1];
  assert.equal(cabem, Math.floor((282 - 100) / 5) - 1, 'as linhas que cabem até a margem de baixo');
  assert.ok(r1.y + r1.h <= 282 + 0.01, 'o primeiro pedaço não passa da área útil');
  const p2 = p.regioes.find((r) => r.id === idDoPedaco(t, 2));
  assert.ok(p2 && p2.pagina === 2 && p2.y === 15, 'o resto no topo da página 2');
  assert.ok(pedacos[p2.id].continuacao && pedacos[p2.id].origem === t);
  assert.deepEqual(pedacos[p2.id].fatia, [cabem, cabem + Math.floor((282 - 15) / 5) - 1], 'a página 2 inteira');
  assert.equal(pedacos[idDoPedaco(t, 3)].fatia[1], 120, 'e o resto na 3');
  const a = p.regioes.find((r) => r.id === c);
  assert.ok(a.pagina > 2 || a.y >= p2.y + p2.h, 'o que estava no topo da página 2 desce para depois do pedaço');
  assert.deepEqual(p.regioes.find((r) => r.id === b), f.regioes.find((r) => r.id === b));
  // a folha da tela não muda (é uma cópia)
  assert.equal(f.regioes.find((r) => r.id === t).h, 605);
});

test('mais de duas páginas, e quem cabe fica como está', () => {
  let f = novaFolha();
  let t;
  [f, t] = criarRegiao(f, 'formula', 1, 20, 20, 'x=');
  f = medir(f, t, 40, 301 * 4); // 300 linhas de 4 mm
  const { pedacos } = partirTabelas(f, { [t]: 300 });
  const ids = Object.keys(pedacos);
  assert.ok(ids.length >= 5, `${ids.length} pedaços`);
  const cobertas = Object.values(pedacos).map((p) => p.fatia).sort((x, y) => x[0] - y[0]);
  assert.equal(cobertas[0][0], 0);
  assert.equal(cobertas.at(-1)[1], 300);
  for (let i = 1; i < cobertas.length; i++) assert.equal(cobertas[i][0], cobertas[i - 1][1], 'sem linha perdida nem repetida');
  let g = novaFolha();
  let u;
  [g, u] = criarRegiao(g, 'formula', 1, 20, 20, 'x=');
  g = medir(g, u, 40, 51 * 5);
  assert.equal(partirTabelas(g, { [u]: 50 }).folha, g, 'cabe: nada muda');
});

test('"mostrar tudo" fica gravado no .mcl (tabela: toda) e volta ao abrir', () => {
  let f = novaFolha();
  let t;
  [f, t] = criarRegiao(f, 'formula', 1, 20, 20, 'x=');
  assert.equal(tabelaToda(f, t), false);
  const ligada = alternarTabelaToda(f, t);
  assert.equal(tabelaToda(ligada, t), true);
  const dados = folhaParaArquivo(ligada);
  assert.deepEqual(dados.regioes.find((r) => r.id === t).opcoes_extra, { tabela: 'toda' }, 'vai para o motor gravar');
  assert.equal(tabelaToda(arquivoParaFolha(dados), t), true, 'e volta');
  assert.equal(tabelaToda(alternarTabelaToda(ligada, t), t), false, 'mostrar menos tira a chave');
  assert.deepEqual(opcoesDoPedido(ligada, t), {}, 'o cálculo não recebe a chave');
  assert.match(folhaSvelte, /alternarTabela=\{\(id\) => aplicar\(alternarTabelaToda\(folha, id\), null, true\)\}/);
  assert.match(folhaSvelte, /const partida = partirTabelas\(papel, linhas, /, 'PDF e impressão passam pela quebra');
});

test('a tabela embaixo da conta, ou maior que a página: a altura da linha vem da medida, e não da região', () => {
  let f = novaFolha(), t;
  [f, t] = criarRegiao(f, 'formula', 1, 20, 15, 'x=');
  f = medir(f, t, 40, 267); // na tela ela rola: a região para no fim da página
  const { folha: p, pedacos } = partirTabelas(f, { [t]: 100 }, { [t]: { linha: 6, titulo: 10, acima: 9, embaixo: true } });
  assert.deepEqual(Object.values(pedacos).map((q) => q.fatia), [[0, 41], [41, 83], [83, 100]]);
  assert.ok(Object.values(pedacos).every((q) => q.embaixo));
  assert.ok(p.regioes.every((r) => r.y + r.h <= 282.01));
});

test('a tabela que chega no pé da página passa inteira para a seguinte, sem trocar a ordem nem cobrir', () => {
  let semente = 7; const sorte = (a, b) => { semente = (semente * 1103515245 + 12345) % 2147483648; return a + semente % (b - a); };
  let passaram = 0;
  for (let vez = 0; vez < 300; vez++) {
    let f = novaFolha(), id; const ids = [];
    for (let k = 0; k < 14; k++) { [f, id] = criarRegiao(f, 'formula', 1 + sorte(0, 2), 15 + 5 * sorte(0, 30), 15 + 5 * sorte(0, 52), `a_{${k}}:=1`); f = medir(f, id, sorte(15, 60), sorte(6, 14)); ids.push(id); }
    if (vez % 3 === 0) f = inserirQuebra(f, 1, 15 + 5 * sorte(5, 50))[0];
    const alvo = ids[sorte(0, ids.length)], medida = medir(f, alvo, sorte(20, 80), sorte(30, 260)), ordem = ordemDeLeitura(medida), g = passarDaPagina(medida, alvo);
    const r = g.regioes.find((q) => q.id === alvo), fundo = tamanhoPagina(g)[1] - g.margem, v = medida.regioes.find((q) => q.id === alvo);
    assert.deepEqual(ordemDeLeitura(g), ordem, `ordem, vez ${vez}`);
    assert.ok(r.y + r.h <= fundo + 0.5, `à vista, vez ${vez}`);
    if (g === medida) continue;
    passaram++;
    assert.equal(r.pagina, v.pagina + 1);
    for (const q of g.regioes) if (q.id !== alvo && q.pagina === r.pagina) assert.ok(Math.min(q.x + q.w, r.x + r.w) - Math.max(q.x, r.x) <= 1 || Math.min(q.y + q.h, r.y + r.h) - Math.max(q.y, r.y) <= 1, `coberta, vez ${vez}`);
  }
  assert.ok(passaram > 60, String(passaram));
});
