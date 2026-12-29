// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O texto que chega por composição ou de uma vez (src/entradaComposta.ts). No programa: apoio/composto-no-navegador.mjs.
import test from 'node:test'; import assert from 'node:assert/strict';
import { comoNoTeclado, deTeclaComum, porTextoComposto } from '../src/entradaComposta.ts';

test('os sinais largos e os que têm par no teclado', () => {
  for (const [de, para] of [['3．5*2', '3.5*2'], ['3。5', '3.5'], ['10－3', '10-3'], ['（1+2）*3', '(1+2)*3'], ['2×3', '2*3'], ['6÷2', '6/2'], ['１２＋３＝', '12+3='], ['max（1，2）', 'max(1,2)'], ['10−3', '10-3'], ['质量', '质量'], ['m²', 'm²']]) assert.equal(comoNoTeclado(de), para, de);
});

test('nenhum sinal some: o que o editor não aceita entra como texto recusado', () => {
  let v = ''; const campo = { valor: () => v, digitar: (c) => { if (/[\x20-\x7e\p{L}]/u.test(c)) v += c; }, inserir: (l) => { v += l; } };
  porTextoComposto(campo, '2☃3≤4'); assert.equal(v, '2\\texttt{☃}3\\le 4');
});

test('a tecla comum e a letra com acento seguem pelo caminho de sempre', () => {
  for (const c of ['a', '3', '+', '', 'ã', 'é', '^', '~', '²', 'π']) assert.ok(deTeclaComum(c), c);
  for (const c of ['．', '×', '÷', '（', '12', '≤', '☃']) assert.ok(!deTeclaComum(c), c);
});
