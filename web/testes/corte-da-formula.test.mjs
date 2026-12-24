// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O editor recorta o que passa da caixa da fórmula (.ML__content, overflow: hidden). A curva de baixo do 0, do 3 e do 8, o
// til de uma raiz e a haste de um colchete passam um pouco da altura medida e saíam cortados, na tela e no papel. A folga
// vertical fica dentro do recorte, e a margem negativa desconta o mesmo tanto, para nenhuma fórmula mudar de lugar.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const estilo = readFileSync(new URL('../src/MathField.svelte', import.meta.url), 'utf8').split('<style')[1];
const regra = (parte) => {
  const blocos = [...estilo.matchAll(new RegExp(`math-field\\.formula::part\\(${parte}\\)\\s*\\{([^}]*)\\}`, 'g'))].map((m) => m[1]);
  assert.equal(blocos.length, 1, `uma regra só para ${parte}`);
  return Object.fromEntries(blocos[0].replace(/\/\*[\s\S]*?\*\//g, '').split(';').map((l) => l.split(':').map((x) => x.trim())).filter((p) => p.length === 2));
};
const em = (v) => { const m = /^(-?[\d.]+)em$/.exec(v ?? ''); return m ? Number(m[1]) : 0; };

test('a fórmula tem folga vertical dentro do recorte', () => {
  const [vertical] = (regra('content').padding ?? '').split(/\s+/);
  assert.ok(em(vertical) >= 0.15, `folga vertical de ${vertical}: a base dos algarismos sai cortada`);
});

test('a folga não muda a altura nem o lugar da fórmula', () => {
  const c = regra('content');
  const [vertical] = (c.padding ?? '').split(/\s+/), [margem, lados = margem] = (c.margin ?? '0').split(/\s+/);
  assert.equal(em(margem), -em(vertical), 'a margem desconta a folga');
  assert.equal(Number.parseFloat(lados), 0, 'os lados ficam como estavam');
  assert.equal(c['min-height'], '0');
  assert.equal(regra('container').padding, '0');
});

test('o recorte continua sendo o do editor: a conta comprida não invade a vizinha', () => {
  assert.equal(regra('content').overflow, undefined);
  const fonte = readFileSync(new URL('../node_modules/mathlive/mathlive.mjs', import.meta.url), 'utf8');
  assert.match(fonte, /\n\.ML__content \{[^}]*overflow: hidden;/, 'se o MathLive mudar o recorte, esta folga precisa ser revista');
});
