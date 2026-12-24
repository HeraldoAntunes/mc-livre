// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Editar → Procurar (src/folha/procurar.ts), sem janela. Dados sintéticos.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { novaFolha, criarRegiao } from '../src/folha/modelo.ts';
import { procurar, proximaAchada, latexParaTexto, normalizar } from '../src/folha/procurar.ts';

function folha() {
  let f = novaFolha();
  let ids = [];
  const pôr = (tipo, pg, x, y, c) => { const [g, id] = criarRegiao(f, tipo, pg, x, y, c); f = g; ids.push(id); };
  pôr('formula', 1, 20, 80, 'R_{1}:=4{,}7\\left\\lbrack \\mathrm{k\\Omega}\\right\\rbrack ');
  pôr('formula', 1, 20, 20, 'V_{s}:=12\\left\\lbrack \\mathrm{V}\\right\\rbrack ');
  pôr('texto', 1, 20, 40, 'Divisor de tensão com R_1 e R_2');
  pôr('formula', 2, 20, 20, 'P:=\\frac{V_{s}^2}{R_{1}}');
  pôr('grafico', 3, 20, 20, 'variavel: x\ncurva: sin(x)\nnome: Tensão');
  return [f, ids];
}

test('o LaTeX vira o que se lê', () => {
  assert.equal(latexParaTexto('R_{1}:=4{,}7\\left\\lbrack \\mathrm{k\\Omega}\\right\\rbrack '), 'R_1:=4,7[kΩ]');
  assert.equal(latexParaTexto('\\operatorname{mdc}\\left(12;18\\right)'), 'mdc(12;18)');
  assert.equal(latexParaTexto('\\sin\\left(\\alpha\\right)\\cdot2'), 'sin(α)·2');
  assert.equal(normalizar('Tensão R₁'), 'tensaor1');
});

test('acha em fórmulas, textos e gráficos, na ordem da folha', () => {
  const [f, ids] = folha();
  assert.deepEqual(procurar(f, 'R_1'), [ids[2], ids[0], ids[3]], 'texto em y=40 antes da fórmula em y=80; página 2 por último');
  assert.deepEqual(procurar(f, 'r1'), procurar(f, 'R_1'), 'sem maiúscula e sem o _');
  assert.deepEqual(procurar(f, 'kΩ'), [ids[0]]);
  assert.deepEqual(procurar(f, 'tensao'), [ids[2], ids[4]], 'sem acento; o gráfico da página 3 por último');
  assert.deepEqual(procurar(f, ''), []);
  assert.deepEqual(procurar(f, 'xyz'), []);
});

test('próxima e anterior dão a volta', () => {
  const a = ['a', 'b', 'c'];
  assert.equal(proximaAchada(a, null, 1), 'a');
  assert.equal(proximaAchada(a, null, -1), 'c');
  assert.equal(proximaAchada(a, 'c', 1), 'a');
  assert.equal(proximaAchada(a, 'a', -1), 'c');
  assert.equal(proximaAchada([], 'a', 1), null);
});

// falta para a 1.0: acha o que está dentro de uma seção fechada, e a folha abre a seção ao achar
test('acha dentro de seção fechada e diz qual seção abrir', async () => {
  const { criarSecao, alternarSecao, escondidas } = await import('../src/folha/modelo.ts');
  const { secaoParaAbrir } = await import('../src/folha/procurar.ts');
  let f = novaFolha();
  let id;
  [f, id] = criarRegiao(f, 'formula', 1, 20, 40, 'R_{1}:=4{,}7');
  let sid;
  [f, sid] = criarSecao(f, [id], [1, 20, 30]);
  f = alternarSecao(f, sid); // fechada
  assert.ok(escondidas(f).has(id), 'escondida na tela');
  assert.deepEqual(procurar(f, 'R1'), [id], 'mas a busca acha');
  assert.equal(secaoParaAbrir(f, id), sid);
  const aberta = alternarSecao(f, sid);
  assert.ok(!escondidas(aberta).has(id), 'ao abrir, aparece');
  assert.equal(secaoParaAbrir(aberta, id), null, 'seção já aberta: nada a abrir');
  assert.equal(secaoParaAbrir(f, sid), null, 'a linha da seção não se abre sozinha');
});
