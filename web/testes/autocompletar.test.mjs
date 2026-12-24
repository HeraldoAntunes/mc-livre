// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// autocompletar (src/autocompletar.ts), sem janela. O catálogo de verdade vem do motor (test_catalogo.py).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { palavraAntesDoCursor, sugestoes, fechaSemInserir, nomeSimples, variaveisDaFolha } from '../src/autocompletar.ts';

const CAT = [
  { nome: 'T', tipo: 'unidade', inserir: '[T]', titulo: 'tesla', descricao: 'densidade de fluxo', busca: ['T', 'tesla'] },
  { nome: 'TeV', tipo: 'unidade', inserir: '[TeV]', titulo: 'teraelétron-volt', descricao: 'energia', busca: ['TeV'] },
  { nome: 'tan', tipo: 'funcao', inserir: '\\tan', titulo: 'tan', descricao: 'tangente', busca: ['tan', 'tg'] },
  { nome: 'tanh', tipo: 'funcao', inserir: '\\tanh', titulo: 'tanh', descricao: 'tangente hiperbólica', busca: ['tanh', 'tgh'] },
  { nome: 'm', tipo: 'unidade', inserir: '[m]', titulo: 'metro', descricao: 'comprimento', busca: ['m', 'metro'] },
  { nome: 'M', tipo: 'unidade', inserir: '[M]', titulo: 'M', descricao: 'x', busca: ['M'] },
  { nome: 'm_e', tipo: 'constante', inserir: 'm_e', titulo: 'm_e', descricao: 'massa do elétron', busca: ['m_e'] },
  { nome: 'sin', tipo: 'funcao', inserir: '\\sin', titulo: 'sin', descricao: 'seno', busca: ['sin', 'sen'] },
];

test('a palavra antes do cursor', () => {
  assert.equal(palavraAntesDoCursor('x:=2\\cdot te'), 'te');
  assert.equal(palavraAntesDoCursor('t'), 't');
  assert.equal(palavraAntesDoCursor('2\\cdot'), '', 'comando do editor não conta');
  assert.equal(palavraAntesDoCursor('R_{ou'), '', 'índice não se completa');
  assert.equal(palavraAntesDoCursor('x+'), '');
  assert.equal(palavraAntesDoCursor(''), '');
});

test('já na primeira letra, e o que começa igual vem primeiro', () => {
  assert.deepEqual(sugestoes(CAT, 't').map((i) => i.nome), ['tan', 'tanh', 'T', 'TeV']);
  assert.deepEqual(sugestoes(CAT, 'te').map((i) => i.nome), ['T', 'TeV']);
  assert.deepEqual(sugestoes(CAT, 'tes').map((i) => i.nome), ['T']);
  assert.deepEqual(sugestoes(CAT, 'm').map((i) => i.nome).slice(0, 3), ['m', 'm_e', 'M']);
  assert.deepEqual(sugestoes(CAT, 'sen').map((i) => i.nome), ['sin'], 'apelido em português encontra');
  assert.deepEqual(sugestoes(CAT, 'zz'), []);
  assert.equal(sugestoes(CAT, 't', 2).length, 2);
});

test('espaço e operador fecham sem inserir; letra e Tab não', () => {
  for (const t of [' ', '+', '-', '*', '/', '^', '=', '(', ')', ';']) assert.ok(fechaSemInserir(t), t);
  for (const t of ['a', 'Tab', 'Enter', 'ArrowDown', '2']) assert.ok(!fechaSemInserir(t), t);
});

test('variáveis da folha, sem a região em edição e sem função do usuário', () => {
  const regioes = [
    { id: 'a', tipo: 'formula', conteudo: 'R_{2}:=4{,}7' }, { id: 'b', tipo: 'formula', conteudo: '\\alpha:=3' },
    { id: 'c', tipo: 'formula', conteudo: 'f\\left(x\\right):=x^2' }, { id: 'd', tipo: 'formula', conteudo: 'V_{s}:=1' },
    { id: 'e', tipo: 'texto', conteudo: 'x:=1' },
  ];
  const v = variaveisDaFolha(regioes, { a: '4{,}7' }, 'd');
  assert.deepEqual(v.map((i) => i.nome), ['R_2', 'α']);
  assert.equal(v[0].definicao, 'R_{2}=4{,}7');
  assert.equal(v[0].inserir, 'R_{2}');
  assert.deepEqual(sugestoes([...v, ...CAT], 'R').map((i) => i.nome), ['R_2']);
});

test('nome simples a partir do LaTeX', () => {
  assert.equal(nomeSimples('V_{\\mathrm{out}}'), 'V_out');
  assert.equal(nomeSimples('\\Delta'), 'Δ');
});

// Ctrl+E (lista de funções, com busca) e Ctrl+Espaço (autocompletar à força)
import { itensDaLista } from '../src/autocompletar.ts';

test('Ctrl+E: todas as funções, em ordem; a palavra digitada filtra', () => {
  assert.deepEqual(itensDaLista(CAT, '', 'funcoes').map((i) => i.nome), ['sin', 'tan', 'tanh']);
  assert.deepEqual(itensDaLista(CAT, 'ta', 'funcoes').map((i) => i.nome), ['tan', 'tanh']);
  assert.deepEqual(itensDaLista(CAT, 'sen', 'funcoes').map((i) => i.nome), ['sin']);
  assert.deepEqual(itensDaLista(CAT, 'zz', 'funcoes'), []);
});

test('Ctrl+Espaço abre mesmo sem palavra; o modo normal não', () => {
  assert.equal(itensDaLista(CAT, '', 'normal').length, 0);
  const tudo = itensDaLista(CAT, '', 'tudo');
  assert.ok(tudo.length > 0 && tudo.length <= 8);
  assert.equal(tudo[0].tipo, 'funcao');
  assert.deepEqual(itensDaLista(CAT, 'te', 'tudo').map((i) => i.nome), ['T', 'TeV']);
});

// falta para a 1.0: as funções do usuário definidas acima entram na lista
test('funções do usuário f(x) definidas acima da região em edição', async () => {
  const { funcoesDaFolha } = await import('../src/autocompletar.ts');
  const regioes = [
    { id: 'a', tipo: 'formula', conteudo: 'f\\left(x\\right):=x^2', pagina: 1, x: 20, y: 20 },
    { id: 'b', tipo: 'formula', conteudo: 'P_{dis}\\left(V;R\\right):=\\frac{V^2}{R}', pagina: 1, x: 20, y: 30 },
    { id: 'c', tipo: 'formula', conteudo: 'R_{2}:=4{,}7', pagina: 1, x: 20, y: 40 },
    { id: 'e', tipo: 'formula', conteudo: '', pagina: 1, x: 20, y: 50 }, // a região em edição
    { id: 'd', tipo: 'formula', conteudo: 'g\\left(t\\right):=2\\cdot t', pagina: 1, x: 20, y: 60 }, // abaixo: fora
    { id: 'h', tipo: 'texto', conteudo: 'h(x):=1', pagina: 1, x: 20, y: 10 },
  ];
  const f = funcoesDaFolha(regioes, 'e');
  assert.deepEqual(f.map((i) => i.nome), ['f', 'P_dis']);
  assert.equal(f[0].tipo, 'funcao');
  assert.equal(f[0].inserir, 'f\\left(#?\\right)');
  assert.equal(f[1].inserir, 'P_{dis}\\left(#?;#?\\right)');
  assert.equal(f[1].titulo, 'P_dis(V; R)');
  assert.equal(f[0].definicao, 'f\\left(x\\right):=x^2');
  assert.deepEqual(funcoesDaFolha(regioes, null).map((i) => i.nome), ['f', 'P_dis', 'g'], 'sem região em edição: todas');
  // entra na lista ao digitar, antes das funções prontas de nome mais longo
  assert.deepEqual(sugestoes([...f, ...CAT], 'f').map((i) => i.nome), ['f']);
  assert.equal(sugestoes([...f, ...CAT], 'P').map((i) => i.nome)[0], 'P_dis');
  // a variável não vira função, e a função não vira variável
  assert.deepEqual(variaveisDaFolha(regioes, {}, 'e').map((i) => i.nome), ['R_2']);
});
