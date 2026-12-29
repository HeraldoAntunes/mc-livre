// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { cru, textoCru, conteudoVazio, aplicarNoTexto } from '../src/folha/textoCru.ts';
import { partes } from '../src/folha/campos.ts';
import { textoDaFormula } from '../src/textoLivre.ts';

test('o texto que o motor não lê vai e volta letra por letra', () => {
  const sinais = [...'2x^{}[]\\$&#_% ~"=*+-().,;|!?eE√π°…€ção\u00a0'];
  let semente = 7; const sorteia = () => (semente = (semente * 1103515245 + 12345) % 2147483648) / 2147483648;
  for (let k = 0; k < 4000; k++) {
    const t = Array.from({ length: 1 + Math.floor(sorteia() * 16) }, () => sinais[Math.floor(sorteia() * sinais.length)]).join('');
    assert.equal(textoCru(cru(t)), t);
  }
  for (const t of ['', '{}', '\\{}', '\\textbackslash{}', '^{}', '}{', '\\texttt{a}']) assert.equal(textoCru(cru(t)), t);
});

test('a escrita é a mesma do motor (mc_motor/latex.py, cru)', () => {
  assert.equal(cru('2x^10 ='), '\\texttt{2x\\textasciicircum{}10 =}');
  assert.equal(cru('a_b {c} \\ % $ # & ~ "'), '\\texttt{a\\_b \\{c\\} \\textbackslash{} \\% \\$ \\# \\& \\textasciitilde{} \\textquotedbl{}}');
});

test('a fórmula comum não é texto, e o texto não é campo do aluno nem frase', () => {
  for (const f of ['x:=2', '2\\cdot x=', '\\text{abc}', '']) assert.equal(textoCru(f), null);
  assert.equal(partes(cru('m := 2x')), null);
  assert.equal(textoDaFormula(cru('duas palavras')), null);
});

test('o campo de letras apagado inteiro é região vazia, e as teclas guardadas entram no texto', () => {
  assert.ok(conteudoVazio('') && conteudoVazio('  ') && conteudoVazio(cru('')) && conteudoVazio(cru('  ')));
  assert.ok(!conteudoVazio(cru('2x =')) && !conteudoVazio('x'));
  const t = (passos, de = '2x =') => aplicarNoTexto(de, passos);
  const antes = t([{ comando: 'selectAll' }]);
  assert.deepEqual(aplicarNoTexto(antes.texto, ['8','7'], antes.cursor, antes.inicio), t([{ comando: 'selectAll' },'8','7']));
  assert.deepEqual(aplicarNoTexto(antes.texto, [{ comando: 'deleteForward' }], antes.cursor, antes.inicio), { texto: '', cursor: 0 });
  assert.deepEqual(t([{ comando: 'selectAll' }, { comando: 'deleteBackward' }]), { texto: '', cursor: 0 });
  assert.deepEqual(t(['1', { comando: 'deleteBackward' }, { comando: 'deleteBackward' }]), { texto: '2x ', cursor: 3 });
  assert.deepEqual(t([{ comando: 'moveToMathfieldStart' }, { comando: 'moveToNextChar' }, '*']), { texto: '2*x =', cursor: 2 });
  assert.deepEqual(t([{ comando: 'selectAll' }, { colar: 'a\nb' }]), { texto: 'a b', cursor: 3 });
  assert.deepEqual(t([{ comando: 'undo' }]), { texto: '2x =', cursor: 4 });
});
