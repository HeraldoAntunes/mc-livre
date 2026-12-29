// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Regras da 1.0, na parte da janela. O item 1 (a linha desce
// inteira) está em folha-modelo.test.mjs; o cálculo dos itens 3 e 4 está em motor/tests/test_decisoes_professor.py.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { novaFolha } from '../src/folha/modelo.ts';
import { opcoesDaRegiao, comOpcoesDaRegiao, opcoesDoPedido, folhaDoPedido, comOpcoesDaFolha, lerSimbolico, FORMAS_SIMBOLICO }
  from '../src/folha/numeros.ts';
import { lerTexto, escreverTexto, textoParaHtml } from '../src/folha/texto.ts';

const raiz = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const guia = readFileSync(join(raiz, 'docs', 'GUIA-DE-USO.md'), 'utf8');

// ---- item 4: o → em decimal, opção da região ----

test('item 4: a região guarda simbolico: decimal e o pedido ao motor leva a opção', () => {
  let f = novaFolha();
  assert.equal(opcoesDaRegiao(f, 'r1'), null);
  f = comOpcoesDaRegiao(f, 'r1', { casas: 3, notacao: 'automatica', simbolico: 'decimal' });
  assert.equal(f.extras.regioes.r1.simbolico, 'decimal');
  assert.equal(opcoesDaRegiao(f, 'r1').simbolico, 'decimal');
  assert.deepEqual(opcoesDoPedido(f, 'r1'), { casas: 3, notacao: 'automatica', simbolico: 'decimal' });
});

test('item 4: exato é o de fábrica e não grava chave; só a opção decimal liga a região', () => {
  let f = comOpcoesDaRegiao(novaFolha(), 'r1', { casas: null, notacao: 'automatica', simbolico: 'exato' });
  assert.equal(f.extras.regioes.r1.simbolico, undefined);
  assert.equal(opcoesDoPedido(f, 'r1').simbolico, undefined);
  f = comOpcoesDaRegiao(novaFolha(), 'r1', { casas: null, notacao: 'automatica', simbolico: 'decimal' });
  f = comOpcoesDaRegiao(f, 'r1', null); // "Seguir a folha" tira a escolha
  assert.equal(opcoesDaRegiao(f, 'r1'), null);
  assert.equal(lerSimbolico('qualquer'), 'exato');
  assert.deepEqual(FORMAS_SIMBOLICO.map((x) => x.id), ['exato', 'decimal']);
});

test('item 4: a opção é só da região (a folha não a leva)', () => {
  const f = comOpcoesDaFolha(novaFolha(), { casas: null, notacao: 'automatica', simbolico: 'decimal' });
  assert.equal(folhaDoPedido(f).simbolico, undefined);
});

test('item 4: o quadro de Casas e notação mostra a escolha só para a região', () => {
  const quadro = readFileSync(join(raiz, 'web', 'src', 'folha', 'QuadroCasas.svelte'), 'utf8');
  assert.match(quadro, /\{#if alvo === "regiao"\}\s*<fieldset class="simbolico">/);
  assert.match(quadro, /Resultado simbólico \(→\)/);
});

// ---- nota 6: o * sem par vale como caractere ----

test('nota 6: o * sozinho no fim da linha fica escrito (não vira ênfase e não some)', () => {
  const b = lerTexto('sem o *');
  assert.deepEqual(b[0].trechos, [{ texto: 'sem o *' }]);
  assert.match(textoParaHtml(b), /sem o \*/);
  assert.equal(escreverTexto(b), 'sem o \\*', 'ao gravar, o asterisco vai com escape e volta igual');
  assert.deepEqual(lerTexto(escreverTexto(b)), b);
});

test('nota 6: o par continua sendo ênfase, e o que sobra sem par fica escrito', () => {
  assert.deepEqual(lerTexto('*a* e b')[0].trechos, [{ texto: 'a', italico: true }, { texto: ' e b' }]);
  assert.deepEqual(lerTexto('**a** e 2 * 3')[0].trechos, [{ texto: 'a', negrito: true }, { texto: ' e 2 * 3' }]);
  assert.deepEqual(lerTexto('5 ** 2')[0].trechos, [{ texto: '5 ** 2' }]);
  assert.deepEqual(lerTexto('*a* *')[0].trechos, [{ texto: 'a', italico: true }, { texto: ' *' }]);
  assert.deepEqual(lerTexto('\\*a*')[0].trechos, [{ texto: '*a*' }]);
});

// ---- itens 2, 3 e notas 1 e 5: o guia explica ----

test('o guia explica as decisões: a linha desce, ret e polar, complexos com = e ≠, → em decimal, 1/2x, o *', () => {
  assert.match(guia, /a linha desce inteira/);
  assert.match(guia, /`polar\(z\)` e `ret\(z\)` são \*\*forma de mostrar\*\*/);
  assert.match(guia, /Números complexos se comparam só com `=` e `≠`/);
  assert.match(guia, /\*\*Resultado simbólico \(→\)\*\*/);
  assert.match(guia, /`1\/2x` segue a convenção comum: é\s+`\(1\/2\)·x`/);
  assert.match(guia, /Um `\*` sozinho, sem outro que feche, é só o asterisco/);
});
