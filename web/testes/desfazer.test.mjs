// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
// Retorno de 14/12: Ctrl+Z desfaz e Ctrl+Y ou Ctrl+Shift+Z refaz cada ação da folha, com o mesmo histórico e as
// mesmas chaves que Folha.svelte usa (criar e escrever: `conteudo:<id>`; setas: `teclado:mover`; o resto: um passo).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  novaFolha, criarRegiao, apagar, mover, copiar, colar, mudarConteudo, mudarTipo, alinhar,
} from '../src/folha/modelo.ts';
import { Historico, JUNTAR_MS } from '../src/folha/historico.ts';
import { atalhoDoEvento, comandoDoAtalho } from '../src/menus.ts';

function base() {
  const h = new Historico(novaFolha());
  let f, a, b, c;
  [f, a] = criarRegiao(h.atual, 'formula', 1, 30, 20, 'a:=2'); h.fazer(f, `conteudo:${a}`);
  [f, b] = criarRegiao(h.atual, 'formula', 1, 50, 40, 'b:=4'); h.fazer(f, `conteudo:${b}`);
  [f, c] = criarRegiao(h.atual, 'formula', 1, 20, 75, 'a+b='); h.fazer(f, `conteudo:${c}`);
  h.cortar();
  return { h, a, b, c };
}

/** Faz a ação, confere que mudou, desfaz (volta igual), refaz (volta a mudança). */
function idaEVolta(h, fazer, nome) {
  const antes = h.atual;
  fazer();
  const depois = h.atual;
  assert.notDeepEqual(depois, antes, `${nome}: mudou`);
  h.desfazer();
  assert.deepEqual(h.atual, antes, `${nome}: Ctrl+Z volta`);
  h.refazer();
  assert.deepEqual(h.atual, depois, `${nome}: refazer volta a mudança`);
}

test('atalhos: Ctrl+Z desfaz; Ctrl+Y e Ctrl+Shift+Z refazem, fora da fórmula', () => {
  assert.equal(comandoDoAtalho(atalhoDoEvento({ key: 'z', ctrlKey: true }), false), 'desfazer');
  assert.equal(comandoDoAtalho(atalhoDoEvento({ key: 'y', ctrlKey: true }), false), 'refazer');
  assert.equal(comandoDoAtalho(atalhoDoEvento({ key: 'Z', ctrlKey: true, shiftKey: true }), false), 'refazer');
  // dentro da fórmula, o desfazer é do editor (MathLive)
  assert.equal(comandoDoAtalho('Ctrl+Z', true), null);
  assert.equal(comandoDoAtalho('Ctrl+Shift+Z', true), null);
});

test('criar e escrever é um passo; editar depois é outro', () => {
  const h = new Historico(novaFolha());
  const [f, id] = criarRegiao(h.atual, 'formula', 1, 20, 20);
  h.fazer(f, `conteudo:${id}`);
  for (const s of ['x', 'x:=', 'x:=1']) h.fazer(mudarConteudo(h.atual, id, s), `conteudo:${id}`);
  h.desfazer();
  assert.equal(h.atual.regioes.length, 0, 'um Ctrl+Z tira a fórmula criada e escrita');
  h.refazer();
  assert.equal(h.atual.regioes[0].conteudo, 'x:=1');
  h.cortar(); // entrou de novo
  idaEVolta(h, () => h.fazer(mudarConteudo(h.atual, id, 'x:=5'), `conteudo:${id}`), 'editar fórmula');
});

test('apagar, mover com o mouse, colar, alinhar e distribuir', () => {
  const { h, a, b, c } = base();
  idaEVolta(h, () => h.fazer(apagar(h.atual, [b])), 'apagar');
  idaEVolta(h, () => h.fazer(mover(h.atual, [a, c], 20, 10)), 'mover com o mouse');
  idaEVolta(h, () => h.fazer(colar(h.atual, copiar(h.atual, [a, b]), 1, 100, 150)[0]), 'colar');
  for (const modo of ['esquerda', 'direita', 'topo', 'base', 'centro_h', 'centro_v', 'distribuir_v', 'distribuir_h']) {
    const n = base(); // cada modo parte da folha desalinhada
    idaEVolta(n.h, () => n.h.fazer(alinhar(n.h.atual, [n.a, n.b, n.c], modo)), `alinhar ${modo}`);
  }
});

test('setas seguidas são um passo só (juntam por tempo); depois de uma pausa, outro', () => {
  const { h, a } = base();
  const x0 = h.atual.regioes.find((r) => r.id === a).x;
  let t = 10_000;
  for (let i = 0; i < 6; i++) h.fazer(mover(h.atual, [a], 5, 0), 'teclado:mover', (t += 100));
  h.fazer(mover(h.atual, [a], 5, 0), 'teclado:mover', t + JUNTAR_MS + 1);
  h.desfazer();
  assert.equal(h.atual.regioes.find((r) => r.id === a).x, x0 + 30, 'a última, depois da pausa, sai sozinha');
  h.desfazer();
  assert.equal(h.atual.regioes.find((r) => r.id === a).x, x0, 'as seis seguidas saem de uma vez');
});

test('paleta, constantes, texto, gráfico, troca para texto e configurar página', () => {
  const { h, a } = base();
  idaEVolta(h, () => h.fazer(mudarConteudo(h.atual, a, 'a:=\\sin\\left(\\pi\\right)'), `conteudo:${a}`), 'inserir pela paleta');
  h.cortar();
  idaEVolta(h, () => h.fazer(mudarConteudo(h.atual, a, 'a:=k_B'), `conteudo:${a}`), 'inserir constante');
  const [f1, t] = criarRegiao(h.atual, 'texto', 1, 20, 100, 'nota'); h.fazer(f1, `conteudo:${t}`); h.cortar();
  idaEVolta(h, () => h.fazer(mudarConteudo(h.atual, t, 'nota **nova**'), `conteudo:${t}`), 'editar texto');
  const [f2, g] = criarRegiao(h.atual, 'grafico', 1, 20, 140, 'variavel: x\nde: 0\nate: 1\ncurva: x'); h.fazer(f2, `conteudo:${g}`); h.cortar();
  idaEVolta(h, () => h.fazer(mudarConteudo(h.atual, g, 'variavel: x\nde: 0\nate: 1\ncurva: x\ncor: vermelho'), `conteudo:${g}`), 'mudar gráfico');
  idaEVolta(h, () => h.fazer(mudarTipo(h.atual, a, 'texto', 'teste de texto')), 'fórmula que vira texto');
  idaEVolta(h, () => h.fazer({ ...h.atual, papel: 'Carta', orientacao: 'paisagem' }), 'configurar página: papel');
  idaEVolta(h, () => h.fazer({ ...h.atual, empurrar: !h.atual.empurrar }), 'configurar página: empurrar');
});

import { mesmaFolha } from '../src/folha/modelo.ts';

test('edição que volta ao começo não deixa Ctrl+Z vazio', () => {
  const h0 = base();
  const h = new Historico(h0.h.atual, mesmaFolha);
  const a = h0.a;
  h.fazer(mover(h.atual, [a], 10, 0)); // uma ação antes
  const depoisDeMover = h.atual;
  h.cortar();
  h.fazer(mudarConteudo(h.atual, a, 'a:=2b'), `conteudo:${a}`);
  h.fazer(mudarConteudo(h.atual, a, 'a:=2'), `conteudo:${a}`); // apagou o que digitou
  assert.deepEqual(h.atual, depoisDeMover);
  h.desfazer();
  assert.equal(h.atual.regioes.find((r) => r.id === a).x, depoisDeMover.regioes.find((r) => r.id === a).x - 10,
    'o Ctrl+Z vai direto para a ação de antes (mover)');
});
