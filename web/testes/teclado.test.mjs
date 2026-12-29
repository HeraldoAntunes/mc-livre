// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Vale o caractere que o Windows entrega, em qualquer teclado. A prova com o editor de verdade é testes/apoio/teclado-no-navegador.mjs.
import test, { beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { acertarTecla, caractereDepoisDaMorta, codigoDoCaractere, comAltGr, esquecerAcento, papelDaTecla, semAltGr } from '../src/teclado.ts';

const T = (key, code = '', mais = {}) => ({ key, code, ctrlKey: false, altKey: false, metaKey: false, shiftKey: false, ...mais });
const SHIFT = { shiftKey: true }, ALTGR = { ctrlKey: true, altKey: true };
beforeEach(esquecerAcento);

test('a tecla diz o código do caractere que produziu, e não o do lugar dela', () => {
  // [teclado, caractere, código físico, modificadores] -> código e Shift do americano
  for (const [onde, key, code, mais, certo, shift] of [
    ['brasileiro', ']', 'Backslash', {}, 'BracketRight', false], ['brasileiro', '}', 'Backslash', SHIFT, 'BracketRight', true],
    ['brasileiro', '[', 'BracketRight', {}, 'BracketLeft', false], ['brasileiro', ';', 'Slash', {}, 'Semicolon', false],
    ['brasileiro', ':', 'Slash', SHIFT, 'Semicolon', true], ['brasileiro', '/', 'IntlRo', {}, 'Slash', false],
    ['brasileiro', '?', 'IntlRo', SHIFT, 'Slash', true], ['brasileiro', '\\', 'IntlBackslash', {}, 'Backslash', false],
    ['brasileiro', '|', 'IntlBackslash', SHIFT, 'Backslash', true], ['brasileiro', "'", 'Backquote', {}, 'Quote', false],
    ['brasileiro', '"', 'Backquote', SHIFT, 'Quote', true], ['brasileiro', '/', 'KeyQ', ALTGR, 'Slash', false],
    ['Portugal', '/', 'Digit7', SHIFT, 'Slash', false], ['Portugal', '(', 'Digit8', SHIFT, 'Digit9', true],
    ['Portugal', '=', 'Digit0', SHIFT, 'Equal', false], ['Portugal', '+', 'BracketLeft', {}, 'Equal', true],
    ['Portugal', '*', 'BracketLeft', SHIFT, 'Digit8', true], ['Portugal', ';', 'Comma', SHIFT, 'Semicolon', false],
    ['Portugal', '[', 'Digit8', ALTGR, 'BracketLeft', false], ['Portugal', ']', 'Digit9', ALTGR, 'BracketRight', false],
    ['Portugal', '<', 'IntlBackslash', {}, 'Comma', true], ['Portugal', '-', 'Slash', {}, 'Minus', false],
    ['francês', 'a', 'KeyQ', {}, 'KeyA', false], ['numérico', '.', 'NumpadComma', {}, 'Period', false],
    ['numérico', ',', 'NumpadDecimal', {}, 'Comma', false],
  ]) assert.deepEqual(codigoDoCaractere(T(key, code, mais)), { code: certo, shiftKey: shift, ctrlKey: false, altKey: false }, `${onde}: ${key}`);
});

test('caractere sem lugar no teclado de base não vira atalho de ninguém', () => {
  for (const [key, code] of [['ç', 'Semicolon'], ['º', 'Quote'], ['ª', 'Quote'], ['§', 'Equal'], ['°', 'IntlRo'], ['²', 'Digit2'], ['€', 'KeyE']])
    assert.equal(codigoDoCaractere(T(key, code)).code, '', key);
});

test('o americano, as teclas sem caractere e o teclado numérico ficam como estão', () => {
  for (const e of [T('a', 'KeyA'), T('A', 'KeyA', SHIFT), T('/', 'Slash'), T('?', 'Slash', SHIFT), T('^', 'Digit6', SHIFT), T(']', 'BracketRight'), T(' ', 'Space'),
    T('Enter', 'Enter'), T('ArrowLeft', 'ArrowLeft', SHIFT), T('Dead', 'Quote'), T('Process', 'KeyA'), T('/', 'NumpadDivide'), T('7', 'Numpad7')])
    assert.equal(codigoDoCaractere(e), null, e.key);
});

test('os atalhos com Ctrl e Alt guardam os modificadores; o AltGr não é atalho', () => {
  assert.equal(codigoDoCaractere(T('z', 'KeyZ', { ctrlKey: true })), null);
  assert.deepEqual(codigoDoCaractere(T(']', 'Backslash', { ctrlKey: true })), { code: 'BracketRight', shiftKey: false, ctrlKey: true, altKey: false });
  assert.ok(!comAltGr(T('g', 'KeyG', ALTGR)), 'Ctrl+Alt+G continua atalho');
  assert.ok(comAltGr(T('[', 'Digit8', ALTGR)));
  assert.ok(comAltGr({ ...T('q', 'KeyQ'), getModifierState: (n) => n === 'AltGraph' }));
  assert.equal(semAltGr(T('[', 'Digit8', ALTGR)).altKey, false);
  const e = T('[', 'Digit8', ALTGR);
  acertarTecla(e);
  assert.deepEqual([e.code, e.ctrlKey, e.altKey, e.shiftKey], ['BracketLeft', false, false, false]);
});

const morta = (code = 'Quote') => papelDaTecla(T('Dead', code, SHIFT));
const texto = (s) => [...s].map((c) => caractereDepoisDaMorta({ charCode: c.charCodeAt(0) })).join('');

test('depois da tecla morta, vale o texto que chega, uma vez só', () => {
  // o navegador pode dar à tecla seguinte o nome dela ou o do caractere composto: o papel é o mesmo
  for (const [seguinte, chega] of [[T(' ', 'Space'), '^'], [T('^', 'Space'), '^'], [T('3', 'Digit3'), '^3'], [T('b', 'KeyB'), '^b'], [T('e', 'KeyE'), 'ê'],
    [T('ê', 'KeyE'), 'ê'], [T('Dead', 'Quote', SHIFT), '^^']]) {
    assert.equal(morta(), 'morta');
    assert.equal(caractereDepoisDaMorta({ charCode: 94 }), null, 'o acento sozinho não escreve');
    assert.equal(papelDaTecla(T('Shift', 'ShiftLeft', SHIFT)), 'normal', 'soltar e apertar o Shift não gasta o acento');
    assert.equal(papelDaTecla(seguinte), 'depois-da-morta', seguinte.key);
    assert.equal(texto(chega), chega);
    assert.equal(papelDaTecla(T('4', 'Digit4')), 'normal');
    assert.equal(caractereDepoisDaMorta({ charCode: 52 }), null, 'a tecla seguinte volta a valer pelo keydown');
  }
});

test('a mesma tecla, vista pela folha e pelo editor, tem um papel só', () => {
  morta();
  const e = T(' ', 'Space');
  assert.equal(papelDaTecla(e), 'depois-da-morta');
  assert.equal(papelDaTecla(e), 'depois-da-morta');
});

test('sem caractere, com Ctrl ou em composição, o acento não prende a tecla', () => {
  for (const e of [T('Backspace', 'Backspace'), T('ArrowLeft', 'ArrowLeft'), T('Enter', 'Enter'), T('z', 'KeyZ', { ctrlKey: true })]) {
    morta();
    assert.equal(papelDaTecla(e), 'normal', e.key);
    assert.equal(papelDaTecla(T('3', 'Digit3')), 'normal', 'e o acento foi gasto');
  }
  morta();
  assert.equal(papelDaTecla(T('a', 'KeyA', { isComposing: true })), 'normal');
});

test('qual tecla morta é o circunflexo: o navegador diz o teclado, e o que já saiu dela vale mais', async () => {
  const { conhecerTeclado, morreEmCircunflexo, papelDaTecla: papel, caractereDepoisDaMorta: veio, esquecerAcento: esquecer, sobraDaMorta } = await import('../src/teclado.ts');
  const d = (code, shiftKey = false) => ({ key: 'Dead', code, shiftKey, ctrlKey: false, altKey: false, getModifierState: () => false });
  const abnt2 = new Map([['Quote', '~'], ['BracketLeft', '´']]);
  conhecerTeclado(abnt2);
  assert.deepEqual([d('Quote', true), d('Quote'), d('BracketLeft'), d('BracketLeft', true)].map(morreEmCircunflexo), [true, false, false, false]);
  conhecerTeclado(new Map([['Backquote', '^'], ['Equal', '´']])); // Alemanha
  assert.deepEqual([d('Backquote'), d('Equal'), d('Equal', true)].map(morreEmCircunflexo), [true, false, false]);
  conhecerTeclado(new Map([['Digit6', '6'], ['Backquote', '`'], ['Quote', "'"]])); // americano internacional
  assert.deepEqual([d('Digit6', true), d('Backquote', true), d('Quote', true)].map(morreEmCircunflexo), [true, false, false]);
  conhecerTeclado(null); // o navegador não disse: aprende na primeira vez
  assert.equal(morreEmCircunflexo(d('Quote', true)), false);
  papel(d('Quote', true)); papel({ key: 'a', code: 'KeyA', shiftKey: false }); assert.equal(veio({ charCode: 226 }), 'â');
  assert.equal(morreEmCircunflexo(d('Quote', true)), true);
  // ^ e Backspace: o acento que o Windows solta não é o que a pessoa escreveu
  papel(d('Quote', true)); papel({ key: 'Backspace', code: 'Backspace' }); assert.equal(sobraDaMorta({ charCode: 94 }), true);
  papel({ key: 'b', code: 'KeyB' }); assert.equal(sobraDaMorta({ charCode: 98 }), false);
  esquecer();
});
