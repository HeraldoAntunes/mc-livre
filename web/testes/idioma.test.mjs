// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A função t(), o plural e a escolha do idioma (src/idioma.ts).
import test from 'node:test';
import assert from 'node:assert/strict';
import { criarT, categoria, idiomaDoSistema, idiomasDoMenu, dataNoIdioma, ehIdioma } from '../src/idioma.ts';

const CATALOGOS = {
  'pt-BR': { ola: 'Olá, {nome}', 'reg.one': '{n} região', 'reg.other': '{n} regiões', autor: 'Usado no campo {autor}.', so_pt: 'só aqui', num: 'vale {v}', f: 'use {uso}' },
  en: { ola: 'Hello, {nome}', 'reg.one': '{n} region', 'reg.other': '{n} regions', num: 'is {v}', f: 'use {uso}' },
  ru: { 'reg.one': '{n} область', 'reg.few': '{n} области', 'reg.many': '{n} областей', 'reg.other': '{n} области' },
  zh: { 'reg.other': '{n} 个区域' },
};

test('campos, falta no idioma e falta em todos', () => {
  const t = criarT(CATALOGOS, 'en');
  assert.equal(t('ola', { nome: 'Ana' }), 'Hello, Ana');
  assert.equal(t('so_pt'), 'só aqui', 'sem tradução, vale o português');
  assert.equal(t('nao.existe'), 'nao.existe', 'a chave aparece, para o erro ser visto');
  assert.equal(t('autor'), 'Usado no campo {autor}.', 'o campo que ninguém passou fica escrito');
  assert.equal(t('ola', { nome: '{n} $& {nome}' }), 'Hello, {n} $& {nome}', 'o valor não é lido de novo');
  assert.ok(t.tem('reg') && t.tem('so_pt') && !t.tem('nao.existe') && !t.tem('toString'));
  assert.equal(t('toString'), 'toString');
});

test('plural por idioma', () => {
  const diz = (id, n) => criarT(CATALOGOS, id)('reg', { n });
  assert.deepEqual([0, 1, 2, 5].map((n) => diz('pt-BR', n)), ['0 regiões', '1 região', '2 regiões', '5 regiões'], 'o zero fica no plural, como sempre foi');
  assert.deepEqual([0, 1, 2].map((n) => diz('en', n)), ['0 regions', '1 region', '2 regions']);
  assert.deepEqual([1, 2, 5, 11, 21, 22, 25].map((n) => diz('ru', n)), ['1 область', '2 области', '5 областей', '11 областей', '21 область', '22 области', '25 областей']);
  assert.deepEqual([1, 7].map((n) => diz('zh', n)), ['1 个区域', '7 个区域']);
  assert.equal(diz('es', 2), '2 regiões', 'idioma sem catálogo: o plural é o do português');
  assert.equal(diz('pt-BR', 1_000_000), '1000000 regiões', 'categoria sem texto próprio: vale other');
  assert.equal(criarT(CATALOGOS, 'ru')('reg', { n: '12 000' }, 12000), '12 000 областей', 'o número já escrito, com a conta à parte');
  assert.equal(categoria(3, 'ru'), 'few');
});

test('número e fórmula saem na escrita do idioma', () => {
  assert.equal(criarT(CATALOGOS, 'en')('num', { v: { numero: '2,5' } }), 'is 2.5');
  assert.equal(criarT(CATALOGOS, 'pt-BR')('num', { v: { numero: '2,5' } }), 'vale 2,5');
  assert.equal(criarT(CATALOGOS, 'en')('f', { uso: { formula: 'texto(2,5; 1)' } }), 'use text(2.5, 1)');
  assert.equal(criarT(CATALOGOS, 'pt-BR')('num', { v: 2.5 }), 'vale 2,5');
});

test('o idioma da primeira vez', () => {
  assert.equal(idiomaDoSistema(['pt-PT']), 'pt-BR');
  assert.equal(idiomaDoSistema(['en-US', 'pt-BR']), 'en');
  assert.equal(idiomaDoSistema(['es-MX']), 'es');
  assert.equal(idiomaDoSistema(['ru-RU']), 'ru');
  assert.equal(idiomaDoSistema(['de-DE', 'es']), 'en');
  for (const x of ['zh-CN', 'zh-Hans-CN', 'zh', 'zh-SG']) assert.equal(idiomaDoSistema([x]), 'zh', x);
  for (const x of ['zh-TW', 'zh-Hant-TW', 'zh-HK', 'zh-MO', 'zh_TW']) assert.equal(idiomaDoSistema([x]), 'en', `${x}: o chinês daqui é o simplificado`);
  assert.equal(idiomaDoSistema(['es-MX'], true), 'es');
  assert.equal(idiomaDoSistema(['zh-Hans-CN'], true), 'zh');
  assert.equal(idiomaDoSistema([]), 'en');
  assert.deepEqual(idiomasDoMenu().map((i) => i.nome), ['Português (Brasil)', 'English', 'Español (experimental)', '中文 (实验性)', 'Русский (экспериментально)']);
  assert.ok(ehIdioma('ru') && !ehIdioma('fr') && !ehIdioma('toString'));
});

test('a data do rodapé', () => {
  const d = new Date(2031, 11, 15);
  assert.equal(dataNoIdioma(d, 'pt-BR'), '15/12/2031');
  assert.equal(dataNoIdioma(d, 'en'), '15 Dec 2031');
  assert.equal(dataNoIdioma(new Date(2031, 8, 5), 'en'), '5 Sep 2031');
  for (const id of ['es', 'zh', 'ru']) assert.match(dataNoIdioma(d, id), /2031/);
});
