// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// uma região mais alta que a área útil, abaixo de uma seção, ia para a página 10.000 ao criar, fechar ou abrir a seção. E criar a seção podia separar duas contas da mesma linha e trocar a ordem.
import test from 'node:test';
import assert from 'node:assert/strict';
import { novaFolha, tamanhoPagina, criarRegiao, medir, mover, copiar, colar, criarSecao, alternarSecao, todasAsSecoes, ordemDeLeitura, separarCobertas, manterOrdem, passarDaPagina,
  inserirQuebra, respeitarQuebras, numeroDePaginas, conteudoDaSecao, juntarPaginasVazias, foraDaOrdem, trancarSecao, comConteudo, escondidas, ordemDeCalculo } from '../src/folha/modelo.ts';
import { arquivoParaFolha, folhaParaArquivo } from '../src/folha/arquivo.ts';

const PAPEIS = [['A4', 'retrato'], ['A4', 'paisagem'], ['Carta', 'retrato'], ['Carta', 'paisagem']];
const reg = (f, id) => f.regioes.find((r) => r.id === id);
const lugares = (f) => f.regioes.filter((r) => r.tipo !== 'secao').map((r) => [r.id, r.pagina, r.x, r.y]);
const util = (f) => tamanhoPagina(f)[1] - 2 * f.margem;
function por(f, x, y, w, h, conteudo, pagina = 1) {
  const [g, id] = criarRegiao(f, 'formula', pagina, x, y, conteudo);
  return [medir(g, id, w, h), id];
}
/** a:=2 em cima; x (alto) e media(x) lado a lado; um z depois. */
function exemplo(papel, orientacao, alto) {
  let f = novaFolha(papel, orientacao), a, x, k, z;
  [f, a] = por(f, 20, 30, 30, 8, 'a:=2');
  [f, x] = por(f, 20, 60, 30, alto, 'x:=1');
  [f, k] = por(f, 80, 60, 30, 8, 'media(x)=');
  [f, z] = por(f, 20, 40, 30, 8, 'z:=1', 3);
  return { f, a, x, k, z };
}
const semSecoes = (f) => ordemDeLeitura(f).filter((id) => reg(f, id).tipo !== 'secao');

for (const [papel, orientacao] of PAPEIS) {
  test(`${papel} ${orientacao}: criar, fechar e abrir a seção passa a região no máximo uma página`, () => {
    for (const sobra of [-100, -20, -7, 0, 0.1, 3, 33, 400]) {
      const base = novaFolha(papel, orientacao), { f, a, x } = exemplo(papel, orientacao, util(base) + sobra);
      const antes = reg(f, x), ordem = semSecoes(f);
      const [g, s] = criarSecao(f, [a], [1, 0, 0]);
      assert.ok(reg(g, x).pagina - antes.pagina <= 1, `criar, ${sobra}: página ${reg(g, x).pagina}`);
      if (sobra > 0) assert.deepEqual([reg(g, x).pagina, reg(g, x).y], [2, g.margem]);
      assert.deepEqual(semSecoes(g), ordem, `ordem ao criar, ${sobra}`);
      const fechada = alternarSecao(g, s);
      assert.ok(numeroDePaginas(fechada) <= numeroDePaginas(g));
      assert.deepEqual(semSecoes(fechada), ordem, `ordem ao fechar, ${sobra}`);
      assert.deepEqual(lugares(alternarSecao(fechada, s)), lugares(g), `abrir, ${sobra}`);
      const relida = arquivoParaFolha(folhaParaArquivo(fechada)); // salva fechada e reaberta: não há a lembrança do lugar
      assert.deepEqual(lugares(alternarSecao(relida, s)), lugares(g), `abrir do arquivo, ${sobra}`);
    }
  });

  test(`${papel} ${orientacao}: a seção já existe e a alta está abaixo dela, na mesma página`, () => {
    let f = novaFolha(papel, orientacao), a, x, k;
    [f, a] = por(f, 20, 30, 30, 8, 'a:=2');
    let s; [f, s] = criarSecao(f, [a], [1, 0, 0]);
    [f, x] = por(f, 20, 100, 30, util(f) + 20, 'x:=1');
    [f, k] = por(f, 80, 100, 30, 8, 'media(x)=');
    const ordem = semSecoes(f), fechada = alternarSecao(f, s);
    assert.equal(reg(fechada, x).pagina, 1);
    assert.ok(reg(fechada, x).y < 100);
    assert.deepEqual(semSecoes(fechada), ordem);
    assert.deepEqual(lugares(alternarSecao(fechada, s)), lugares(f));
    assert.deepEqual(lugares(alternarSecao(arquivoParaFolha(folhaParaArquivo(fechada)), s)), lugares(f));
  });
}

test('a alta que já está no topo sai de baixo da linha da seção e não anda mais', () => {
  let f = novaFolha(), x, s;
  [f, x] = por(f, 20, 15, 30, 300, 'x:=1');
  [f, s] = criarSecao(f, [], [1, 15, 15]);
  assert.deepEqual([reg(f, x).pagina, reg(f, x).y], [2, 15]);
  for (let i = 0; i < 3; i++) [f] = criarSecao(f, [], [1, 15, 15]);
  assert.deepEqual([reg(f, x).pagina, reg(f, x).y], [2, 15]);
});

test('mover, colar, abrir, quebra de página e passar da página: a alta não dispara', () => {
  for (const [papel, orientacao] of PAPEIS) for (const sobra of [1, 60, 900]) {
    const { f, x, k } = exemplo(papel, orientacao, util(novaFolha(papel, orientacao)) + sobra);
    for (const dy of [-500, -50, -5, 0, 5, 50, 500]) assert.ok(numeroDePaginas(mover(f, [x], 0, dy)) <= 12, `mover ${dy}`);
    assert.ok(numeroDePaginas(colar(f, copiar(f, [x, k]), 2, 20, 200)[0]) <= 12);
    assert.ok(numeroDePaginas(separarCobertas(f)) <= 12);
    assert.ok(numeroDePaginas(respeitarQuebras(inserirQuebra(f, 1, 50)[0])) <= 12);
    assert.equal(passarDaPagina(f, x), f);
  }
});

test('acertar a ordem não põe a alta fora da página, onde ninguém a vê', () => {
  let f = novaFolha(), p, q;
  [f, p] = por(f, 20, 15, 30, 280, 'p:=1');
  [f, q] = por(f, 20, 15, 30, 300, 'q:=1', 2);
  f = { ...f, regioes: f.regioes.map((r) => (r.id === q ? { ...r, pagina: 1 } : r)) };
  const g = manterOrdem(f, [q, p]);
  for (const r of g.regioes) assert.ok(r.y < tamanhoPagina(g)[1] - g.margem, `${r.id} em ${r.y}`);
  assert.deepEqual(ordemDeLeitura(g), [q, p]);
});

test('seção criada no meio de outra: a de antes acaba ali, e a conta de depois não passa na frente', () => {
  let f = novaFolha(), p, t, q, u, s, n;
  [f, p] = por(f, 20, 20, 30, 8, 'q:=1');
  [f, t] = por(f, 20, 40, 30, 8, 't:=3');
  [f, q] = por(f, 20, 60, 30, 8, 'q:=5');
  [f, u] = por(f, 20, 80, 30, 8, '2*q=');
  [f, s] = criarSecao(f, [t, q, u], [1, 0, 0]);
  [f, n] = criarSecao(f, [q], [1, 0, 0]);
  assert.deepEqual(ordemDeLeitura(f), [p, s, t, n, q, u]);
  assert.deepEqual([reg(f, t).secao, reg(f, q).secao, reg(f, u).secao], [s, n, undefined]);
  for (const sid of [s, n]) assert.deepEqual(ordemDeLeitura(alternarSecao(f, sid)), ordemDeLeitura(f));
});

/** a em cima, e a seção com b e d. */
function comSecao(trancada = false) {
  let f = novaFolha(), a, b, d, s;
  [f, a] = por(f, 20, 20, 30, 8, 'q:=1');
  [f, b] = por(f, 20, 40, 30, 8, 't:=3');
  [f, d] = por(f, 20, 100, 30, 8, '2*q=');
  [f, s] = criarSecao(f, [b, d], [1, 0, 0]);
  return { f: trancada ? trancarSecao(f, s) : f, a, b, d, s };
}

test('criar a seção com regiões que não são seguidas: recusa e não mexe na folha', () => {
  let f = novaFolha(), x, u, y, s;
  [f, u] = por(f, 100, 60, 30, 8, 'q:=9');
  [f, s] = criarSecao(f, [u], [1, 0, 0]);
  f = alternarSecao(f, s); // fechada, entre as duas de fora
  f = { ...f, empurrar: false };
  [f, x] = por(f, 20, 30, 30, 80, 'q:=7');
  [f, y] = por(f, 60, 90, 30, 8, '2*q=');
  assert.deepEqual(ordemDeLeitura(f), [x, s, u, y]);
  const [g, id] = criarSecao(f, [x, y], [1, 0, 0]);
  assert.equal(id, '');
  assert.equal(g, f);
  assert.notEqual(criarSecao(f, [y], [1, 0, 0])[1], ''); // só ela, a ordem é a mesma: cria
});

test('arrastar, colar ou criar no meio de uma seção trancada: fora da ordem em que aparece', () => {
  const { f, a, d } = comSecao(true);
  assert.equal(foraDaOrdem(f, mover(f, [a], 0, 50), [a]), true);
  assert.equal(foraDaOrdem(f, mover(f, [a], 100, 5), [a]), false); // acima dela, pode
  const [g, ids] = colar(f, copiar(f, [a]), 1, 20, 75);
  assert.equal(foraDaOrdem(f, g, ids), true);
  const [h, n] = criarRegiao(f, 'formula', 1, 100, 75, 'q:=5');
  assert.equal(foraDaOrdem(f, h, [n]), true);
  const [k, m] = criarRegiao(f, 'formula', 1, 20, reg(f, d).y + 30, 'q:=5');
  assert.equal(foraDaOrdem(f, k, [m]), false); // abaixo dela, também
  const [i, img] = criarRegiao(f, 'imagem', 1, 100, 75, 'data:');
  assert.equal(foraDaOrdem(f, i, [img]), false); // a imagem não calcula
});

test('encostada no título, ou onde a seção continua na outra página: entra na seção, e se calcula onde aparece', () => {
  const { f, a, s, b } = comSecao(), linha = reg(f, s).y;
  const g = mover(f, [a], 100, linha + 5 - reg(f, a).y);
  assert.equal(reg(g, a).secao, s);
  assert.deepEqual(ordemDeLeitura(g).slice(0, 3), [s, a, b]);
  const longe = { ...f, regioes: f.regioes.map((r) => (r.conteudo === '2*q=' ? { ...r, pagina: 2, y: 100 } : r)) };
  const [h, n] = criarRegiao(longe, 'formula', 2, 20, 40, 'q:=5');
  assert.equal(reg(h, n).secao, s);
  assert.equal(foraDaOrdem(longe, h, [n]), false);
});

test('800 sorteios: o que a tela aceita se calcula na ordem em que aparece', () => {
  let recusas = 0, feitas = 0;
  for (let n = 1; n <= 800; n++) {
    const s = sorteio(n * 104729); let f = novaFolha();
    for (let i = 0; i < 3 + s(6); i++) [f] = por(f, 15 + 5 * s(24), 15 + 5 * s(50), 12 + s(70), 8 + s(s(4) ? 20 : 120), `v${i}`);
    [f] = criarSecao(f, [f.regioes[s(f.regioes.length)].id], [1, 15, 15]);
    if (s(3) === 0) f = trancarSecao(f, f.regioes.at(-1).id);
    const vistas = (g) => ordemDeCalculo(g.regioes.filter((r) => r.tipo !== 'secao')).map((r) => r.id);
    if (vistas(f).join() !== semSecoes(f).join()) continue; // a seção passou de página com uma conta ao lado: é outro caso
    const i = f.regioes.find((r) => r.tipo !== 'secao' && comConteudo(f, [r.id]).length)?.id, x = 15 + 5 * s(24), y = 15 + 5 * s(50);
    if (!i) continue;
    const [g, ids] = [() => [mover(f, [i], x - 60, y - 100), [i]], () => colar(f, copiar(f, [i]), 1, x, y), () => { const [q, id] = criarRegiao(f, 'formula', 1, x, y, 'n'); return [q, [id]]; }][n % 3]();
    if (foraDaOrdem(f, g, ids)) { recusas++; continue; }
    feitas++;
    const v = vistas(g), l = semSecoes(g);
    for (const id of ids) for (const j of l) assert.equal(v.indexOf(id) < v.indexOf(j), l.indexOf(id) < l.indexOf(j), `folha ${n}: ${id} e ${j}`);
  }
  assert.ok(feitas > 400 && recusas > 0 && recusas < 60, `${feitas} feitas, ${recusas} recusas`);
});

/** Sorteio com semente, para a mesma folha voltar igual. */
function sorteio(semente) { let v = semente; return (n) => { v = (v * 1103515245 + 12345) & 0x7fffffff; return Math.floor((v / 0x80000000) * n); }; }

test('600 folhas sorteadas: a ordem de leitura fica, as páginas não disparam e abrir devolve o lugar', () => {
  for (let n = 1; n <= 600; n++) {
    const s = sorteio(n * 7919), [papel, orientacao] = PAPEIS[s(4)];
    let f = novaFolha(papel, orientacao);
    const ids = [];
    for (let i = 0; i < 3 + s(7); i++) {
      const alto = s(4) === 0 ? util(f) + s(120) : 8 + s(70);
      let id; [f, id] = por(f, 15 + 5 * s(24), 15 + 5 * s(45), 12 + s(60), alto, `v${i}`, 1 + s(2));
      ids.push(id);
    }
    const total = numeroDePaginas(f), escolhida = s(5) === 0 ? [] : [ids[s(ids.length)]], antes = ordemDeLeitura(f);
    const [g, sid] = criarSecao(f, escolhida, [1, 15, 15 + 5 * s(40)]);
    assert.ok(numeroDePaginas(g) <= total + 2 + ids.length, `folha ${n}: ${numeroDePaginas(g)} páginas`);
    // o que foi para dentro fica junto; fora isso, ninguém troca de vez
    const dentro = new Set(conteudoDaSecao(g, sid).map((r) => r.id)), depois = semSecoes(g), k = antes.findIndex((id) => dentro.has(id));
    const esperada = dentro.size ? [...antes.slice(0, k), ...antes.filter((id) => dentro.has(id)), ...antes.slice(k).filter((id) => !dentro.has(id))] : antes;
    assert.deepEqual(depois, esperada, `folha ${n}: ordem ao criar`);
    const fechada = alternarSecao(g, sid);
    assert.deepEqual(semSecoes(fechada), depois, `folha ${n}: ordem ao fechar`);
    assert.deepEqual(lugares(alternarSecao(fechada, sid)), lugares(g), `folha ${n}: abrir`);
    const relida = alternarSecao(arquivoParaFolha(folhaParaArquivo(fechada)), sid);
    assert.deepEqual(semSecoes(relida), depois, `folha ${n}: ordem ao abrir do arquivo`);
    assert.ok(numeroDePaginas(relida) <= numeroDePaginas(g) + 2 + ids.length, `folha ${n}: páginas ao abrir do arquivo`);
    const todas = todasAsSecoes(todasAsSecoes(g, true), false);
    assert.deepEqual(lugares(todas), lugares(g), `folha ${n}: todas as seções`);
  }
});

test('folha já salva com a página 10.000 abre sem as páginas vazias, na mesma ordem', () => {
  const r = (id, pagina, y, mais = {}) => ({ id, tipo: 'formula', pagina, x: 20, y, w: 30, h: 8, conteudo: id, ...mais });
  const d = { papel: 'A4', orientacao: 'retrato', regioes: [r('r1', 1, 40, { secao: 'r9' }), r('r9', 1, 30, { tipo: 'secao', fechada: true }), r('r2', 3, 20), r('r3', 10_000, 15, { h: 300 }), r('r4', 10_001, 15), r('r5', 10_003, 15)] };
  const f = arquivoParaFolha(d);
  assert.deepEqual(f.regioes.map((q) => q.pagina), [1, 1, 3, 4, 5, 7]);
  assert.deepEqual(ordemDeLeitura(f), ['r9', 'r1', 'r2', 'r3', 'r4', 'r5']);
  const comum = { ...novaFolha(), regioes: [r('r1', 1, 20), r('r2', 40, 20)] };
  assert.equal(juntarPaginasVazias(comum), comum); // páginas em branco de propósito ficam
});
