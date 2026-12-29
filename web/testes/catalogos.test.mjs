// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Paridade dos catálogos (idiomas/<idioma>/*.json): as mesmas chaves e os mesmos campos do português em todos os
// idiomas, o plural com as categorias de cada um, nada vazio, e o mapa com o lugar de cada texto.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync, readdirSync } from 'node:fs';

const raiz = new URL('../../', import.meta.url);
const ler = (p) => JSON.parse(readFileSync(new URL(p, raiz), 'utf8'));
const CAMADAS = ['tela', 'motor', 'janela', 'paleta'];
const { idiomas: IDIOMAS } = ler('idiomas/idiomas.json'), FUNCOES = ler('idiomas/funcoes.json').funcoes;
const catalogo = Object.fromEntries(Object.keys(IDIOMAS).map((id) => [id, Object.fromEntries(CAMADAS.map((c) => [c, ler(`idiomas/${id}/${c}.json`)]))]));
const PT = catalogo['pt-BR'], OUTROS = Object.keys(IDIOMAS).filter((id) => id !== 'pt-BR');
const PLURAL = /\.(zero|one|two|few|many|other)$/;
const campos = (t) => [...new Set(t.match(/\{\w+\}/g) ?? [])].sort();
const bases = (cat) => new Set(Object.keys(cat).map((k) => (PLURAL.test(k) ? k.replace(PLURAL, '.*') : k)));

test('toda pasta de idioma está na lista, e a lista na pasta', () => {
  const pastas = readdirSync(new URL('idiomas/', raiz), { withFileTypes: true }).filter((d) => d.isDirectory()).map((d) => d.name).sort();
  assert.deepEqual(pastas, Object.keys(IDIOMAS).sort());
});

for (const id of OUTROS) for (const c of CAMADAS) {
  test(`${id}/${c}: as mesmas chaves e os mesmos campos do português`, () => {
    const cat = catalogo[id][c], a = bases(PT[c]), b = bases(cat);
    assert.deepEqual([...a].filter((k) => !b.has(k)), [], 'faltam');
    assert.deepEqual([...b].filter((k) => !a.has(k)), [], 'sobram');
    // o "many" do espanhol é só para milhões redondos: vale o other
    const categorias = new Intl.PluralRules(id).resolvedOptions().pluralCategories.filter((x) => !(id === 'es' && x === 'many'));
    const ruins = [];
    for (const [k, t] of Object.entries(cat)) {
      if (!t.trim()) ruins.push(`${k}: vazio`);
      const base = PT[c][k] ?? PT[c][k.replace(PLURAL, '.other')];
      if (campos(t).join() !== campos(base).join()) ruins.push(`${k}: ${campos(t)} e não ${campos(base)}`);
      if (/^\s|\s$/.test(t) && !/^\s|\s$/.test(base)) ruins.push(`${k}: espaço sobrando na ponta`);
    }
    for (const k of a) if (k.endsWith('.*')) for (const x of categorias) if (!((k.slice(0, -1) + x) in cat)) ruins.push(`${k}: falta ${x}`);
    assert.deepEqual(ruins, []);
  });
}

test('as chaves estão em ordem e o português tem one e other', () => {
  for (const id of Object.keys(IDIOMAS)) for (const c of CAMADAS) assert.deepEqual(Object.keys(catalogo[id][c]), Object.keys(catalogo[id][c]).toSorted(), `${id}/${c}`);
  for (const c of CAMADAS) for (const k of Object.keys(PT[c])) if (PLURAL.test(k)) for (const x of ['one', 'other']) assert.ok(k.replace(PLURAL, `.${x}`) in PT[c], k);
});

test('fora do português, nenhuma função com o nome em português', () => {
  const ingles = new Set(Object.values(FUNCOES).map((f) => f.en));
  const nomes = Object.entries(FUNCOES).flatMap(([o, f]) => [o, ...f.apelidos_em_portugues]).filter((n) => !ingles.has(n));
  const chamada = new RegExp(`(?<![\\p{L}\\p{N}_.\\\\{])(${nomes.join('|')})\\(`, 'u'), ruins = [];
  for (const id of OUTROS) for (const c of CAMADAS) for (const [k, t] of Object.entries(catalogo[id][c])) if (chamada.test(t)) ruins.push(`${id}/${c} ${k}: ${t}`);
  assert.deepEqual(ruins, []);
});

test('a paleta: o português é o de paleta.json, e todo botão com dica tem chave', () => {
  const vistos = new Set();
  for (const g of ler('web/src/paleta.json').grupos) {
    assert.equal(PT.paleta[`grupo.${g.id}`], g.nome); vistos.add(`grupo.${g.id}`);
    for (const b of g.botoes) {
      if (b.dica) { assert.equal(PT.paleta[`${g.id}.${b.id}.dica`], b.dica); vistos.add(`${g.id}.${b.id}.dica`); }
      const rotulo = `${g.id}.${b.id}.rotulo`;
      if (rotulo in PT.paleta) { assert.equal(PT.paleta[rotulo], b.rotulo); vistos.add(rotulo); }
    }
  }
  assert.deepEqual(Object.keys(PT.paleta).filter((k) => !vistos.has(k) && !k.startsWith('grandeza.')), []);
});

test('o mapa diz de onde saiu cada chave', () => {
  const mapa = ler('idiomas/mapa.json');
  assert.match(mapa.partida, /^[0-9a-f]{40}$/);
  for (const c of CAMADAS) {
    assert.deepEqual(Object.keys(mapa[c]), Object.keys(PT[c]), c);
    for (const [k, lugares] of Object.entries(mapa[c])) for (const l of lugares) assert.ok(existsSync(new URL(l.arquivo, raiz)), `${k}: ${l.arquivo}`);
  }
});
