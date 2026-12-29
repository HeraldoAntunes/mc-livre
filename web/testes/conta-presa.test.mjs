// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O aviso da conta presa não pode depender do átomo: (k^2+9)/5 refaz o parêntese inteiro. Digitado de verdade: testes/apoio/preso-no-navegador.mjs.
import test from 'node:test';
import assert from 'node:assert/strict';
import { conferirAnotados, copiarAnotados, anotar, contaSolta, escritaDoGrupo, ondeFica, unidadeNoFim } from '../src/contaPresa.ts';
import { copiaComNeutra, presosDaCopia } from '../src/copiaDoResultado.ts';
import { teclaNaFormula } from '../src/teclasFormula.ts';

const no = (type, ramos = {}, mais = {}) => ({ type, ...mais, branches: Object.keys(ramos), branch: (r) => ramos[r], get children() { return Object.values(ramos).flat().flatMap((a) => [...(a.children ?? []), a]); } });
const letra = (value) => no('mord', {}, { value }), mais = () => no('mbin', {}, { value: '+' }), comeco = () => no('first'), espaco = () => no('space');
const expoente = (...g) => no('subsup', { superscript: [comeco(), ...g] }), entre = (...g) => no('leftright', { body: [comeco(), ...g] }, { leftDelim: '(', rightDelim: ')' }), fracao = (a, b) => no('genfrac', { above: [comeco(), ...a], below: [comeco(), ...b] }), raizDe = (...g) => no('surd', { body: [comeco(), ...g] });
const linha = (...g) => no('root', { body: [comeco(), ...g] }), quadrado = () => [letra('k'), expoente(letra('2'), mais(), letra('9'))];
const aindaPreso = (raiz, a) => conferirAnotados(raiz, a.map((x) => ({ ...x })));
const anotado = [{ preso: { trecho: '+9', onde: 'expoente' }, escrita: escritaDoGrupo([letra('2'), mais(), letra('9')]) }];

test('o grupo é achado em átomos novos, em qualquer profundidade', () => {
  for (const [nome, l] of [['(k^2+9)', linha(entre(...quadrado()))], ['(k^2+9)/5', linha(fracao([entre(...quadrado())], [letra('5')]))], ['sqrt(k^2+9)/2', linha(fracao([raizDe(...quadrado())], [letra('2')]))], ['1/(k^2+9)', linha(fracao([letra('1')], [entre(...quadrado())]))],
    ['((k^2+9)/5)^2', linha(entre(fracao([entre(...quadrado())], [letra('5')])), expoente(letra('2')))], ['com espaços', linha(letra('k'), expoente(espaco(), letra('2'), espaco(), mais(), letra('9')))]]) assert.equal(aindaPreso(l, anotado)?.trecho, '+9', nome);
});
test('consertado, apagado ou escrito com parênteses, não há mais o que avisar', () => {
  for (const [nome, l] of [['k^2, seta, +9', linha(entre(letra('k'), expoente(letra('2')), mais(), letra('9')))], ['k^(2+9)', linha(letra('k'), expoente(entre(letra('2'), mais(), letra('9'))))], ['k^2+8', linha(letra('k'), expoente(letra('2'), mais(), letra('8')))], ['1/2+9', linha(fracao([letra('1')], [letra('2'), mais(), letra('9')]))], ['vazia', linha()]]) assert.equal(aindaPreso(l, anotado), null, nome);
  assert.equal(aindaPreso(linha(entre(...quadrado())), []), null, 'folha antiga e colagem: nada foi anotado');
});
test('o que fecha um grupo pede a anotação antes de sair; o lugar de cada um', () => {
  for (const key of [')', ']', '|']) { let vezes = 0; teclaNaFormula({ executeCommand() {}, antes: () => '9', depois: () => '', vaiFechar: () => { vezes++; } }, { key }, { indice: false }); assert.equal(vezes, 1, key); }
  assert.deepEqual([ondeFica('genfrac', 'below'), ondeFica('genfrac', 'above'), ondeFica('subsup', 'superscript'), ondeFica('subsup', 'subscript'), ondeFica('surd', 'body')], ['fracao', null, 'expoente', null, 'raiz']);
});
test('o programa reescreve a linha: a anotação vai para o grupo que mudou; a pessoa reescreve: não vai', () => {
  const abs = (...g) => [letra('a'), letra('b'), letra('s'), entre(...g)], barras = (...g) => no('leftright', { body: [comeco(), ...g] }, { leftDelim: '|', rightDelim: '|' });
  const antes = linha(letra('2'), expoente(...abs(letra('k')), mais(), letra('1'))), depois = linha(letra('2'), expoente(barras(letra('k')), mais(), letra('1')));
  const novo = () => { const a = []; anotar(a, { trecho: '+1', onde: 'expoente' }, escritaDoGrupo([...abs(letra('k')), mais(), letra('1')])); conferirAnotados(antes, a, 'antes'); return a; };
  const a = novo(); assert.equal(conferirAnotados(depois, a, 'depois', true)?.trecho, '+1'); assert.equal(conferirAnotados(linha(entre(...depois.branch('body').slice(1))), a, 'mais')?.trecho, '+1', 'e continua depois');
  const b = novo(); assert.equal(conferirAnotados(depois, b, 'depois', false), null); assert.equal(conferirAnotados(antes, b, 'antes')?.trecho, '+1', 'o Desfazer traz a linha e o aviso');
  const c = novo(); assert.equal(conferirAnotados(linha(letra('2'), expoente(barras(letra('k'))), mais(), letra('1')), c, 'x', true), null, 'sem conta solta em lugar nenhum');
});
test('conta solta: sinal, fator separado por espaço e segunda barra; unidade, função e grupo fechado, não', () => {
  const s = (...g) => !!contaSolta([comeco(), ...g]);
  assert.ok(s(letra('2'), mais(), letra('9'))); assert.ok(s(letra('2'), espaco(), letra('F'))); assert.ok(s(fracao([letra('3')], [letra('2')]))); assert.ok(s(letra('2'), espaco(), entre(letra('3'))));
  assert.ok(!s(letra('2'))); assert.ok(!s(letra('2'), letra('F'))); assert.ok(!s(entre(letra('2'), mais(), letra('9')))); assert.ok(!s(letra('e'), letra('n'), espaco(), letra('x'))); assert.ok(!s(letra('2'), espaco(), no('leftright', { body: [comeco(), letra('m')] }, { leftDelim: '\\lbrack' }))); assert.ok(!s());
});
test('a linha copiada leva o que está preso nela agora, e cada uma segue o seu caminho', () => {
  const presa = linha(entre(...quadrado())), certa = linha(entre(letra('k'), expoente(letra('2')), mais(), letra('9')));
  const a = anotado.map((x) => ({ ...x })); conferirAnotados(presa, a, 'presa'); const b = copiarAnotados(a);
  assert.equal(conferirAnotados(presa, b, 'presa')?.trecho, '+9', 'a cópia avisa');
  assert.equal(conferirAnotados(certa, b, 'certa'), null); assert.equal(a[0].ativo, true, 'consertar a cópia não mexe na original'); assert.equal(conferirAnotados(presa, a, 'presa')?.trecho, '+9');
  assert.deepEqual(copiarAnotados(b), [], 'da linha consertada, nada se leva'); assert.deepEqual(copiarAnotados([]), []);
});
test('cópia por dentro do editor: o aviso vai pela memória, só com aquela cópia, e nada dele na área de transferência', () => {
  const ouvintes = {}, mf = { dataset: {}, selectionIsCollapsed: true, lastOffset: 9, getValue: () => '\\left(k^{2+9}\\right)', addEventListener: (nome, f) => { ouvintes[nome] = f; } };
  const area = () => { const d = {}; return { d, setData: (t, v) => { d[t] = v; }, getData: (t) => d[t] ?? '' }; };
  let presos = [{ ...anotado[0], ativo: true }]; copiaComNeutra(mf, () => presos);
  const um = area(); ouvintes.copy({ clipboardData: um });
  assert.equal(presosDaCopia(um)[0].preso.trecho, '+9'); assert.notEqual(presosDaCopia(um)[0], presos[0]); assert.doesNotMatch(JSON.stringify(um.d), /pres|escrita|trecho/);
  const fora = area(); fora.setData('text/plain', 'k^(2+9)'); assert.deepEqual(presosDaCopia(fora), [], 'texto de fora'); assert.deepEqual(presosDaCopia(null), []);
  presos = []; const dois = area(); ouvintes.copy({ clipboardData: dois }); assert.deepEqual(presosDaCopia(dois), [], 'a linha certa');
});

test('D27: só a unidade digitada no fim, com numerador adimensional confirmado pelo motor', () => {
  const unidade = (...g) => no('leftright', { body: [comeco(), ...g] }, { leftDelim: '[', rightDelim: ']' });
  const abaixo = [letra('2'), espaco(), unidade(letra('s'))], notas = [];
  abaixo[2].leftSibling = abaixo[0];
  anotar(notas, { onde: 'fracao', trecho: '[s]' }, escritaDoGrupo([abaixo[2]]));
  const primeira = fracao([letra('1'), unidade(fracao([letra('m')], [letra('s')]))], [letra('3')]);
  primeira.branch('above')[2].leftSibling = primeira.branch('above')[1];
  const conta = linha(primeira, mais(), fracao([letra('a')], abaixo));
  const ler = (formula, indices) => conferirAnotados(formula, notas, '', false, indices)?.trecho;
  assert.equal(ler(conta, []), undefined);
  assert.equal(ler(conta, [0]), undefined);
  assert.equal(ler(conta, [1]), '[s]');
  assert.equal(ler(linha(fracao([letra('a')], [...abaixo, mais(), letra('1')])), [0]), undefined);
  assert.equal(ler(linha(fracao([letra('a')], [entre(...abaixo)])), [0]), undefined);
  assert.equal(ler(linha(fracao([fracao([letra('1')], [letra('3')])], abaixo)), [0]), '[s]');
  assert.equal(ler(linha(fracao([letra('1')], [fracao([letra('3')], abaixo)])), [0]), '[s]');
  assert.equal(ler(conta, [1]), '[s]', 'desfazer');
  const nome = letra('2'), hz = unidade(letra('H'), letra('z'));
  nome.leftSibling = letra('x');
  hz.leftSibling = nome;
  assert.equal(ler(linha(nome.leftSibling, nome, hz, mais(), fracao([letra('4')], abaixo)), [1]), '[s]', 'a medida de x2 ocupa posição mas não recebe dica');
  assert.deepEqual(copiarAnotados(notas), [], 'colar não é digitar a unidade');
  assert.equal(conferirAnotados(conta, [], '', false, [1]), null, 'folha aberta');
});

test('unidade após um número científico ou um nome com algarismos', () => {
  for (const texto of ['2e3', '2E3', '2e+3', '2E-3', '1,5e12', '-3', 'x2', 'xe3', 'e3']) {
    const termos = [...texto].map(letra);
    const u = no('leftright', { body: [letra('s')] }, { leftDelim: '[' });
    termos.push(espaco(), u);
    termos.forEach((a, i) => { a.leftSibling = termos[i - 1]; });
    assert.equal(unidadeNoFim(termos) === u, !['x2', 'xe3', 'e3'].includes(texto), texto);
  }
});

test('o sinal do expoente decimal não é uma soma presa', () => {
  const digitos = (s) => [...s].map(v => /[+-]/.test(v) ? no('mbin', {}, { value: v }) : v === ' ' ? espaco() : letra(v));
  for (const d of ['2e-3', '2E+3', '3,12e-13']) assert.equal(contaSolta(digitos(d)), null, d);
  for (const d of ['2e-3+1', '2 e+3', '2e +3', '2e-x', 'a-3']) assert.ok(contaSolta(digitos(d)), d);
});
