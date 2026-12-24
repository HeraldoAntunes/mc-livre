// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// modo projetor (src/exibir.ts e global.css), sem janela.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { lerProjetor, gravarProjetor, zoomDoProjetor, aplicarProjetor, ZOOM_PROJETOR, CLASSE_PROJETOR } from '../src/exibir.ts';

const css = readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', 'src', 'global.css'), 'utf8');

test('lembrado entre uma sessão e outra', () => {
  assert.equal(lerProjetor(null), false);
  assert.equal(lerProjetor(gravarProjetor(true)), true);
  assert.equal(lerProjetor(gravarProjetor(false)), false);
  assert.equal(lerProjetor('lixo'), false);
});

test('a folha cresce pelo zoom e volta ao desligar', () => {
  assert.equal(zoomDoProjetor(true, 1, null), ZOOM_PROJETOR);
  assert.equal(zoomDoProjetor(true, 2, null), 2, 'não diminui o que o professor ampliou');
  assert.equal(zoomDoProjetor(false, ZOOM_PROJETOR, 1), 1);
});

test('a classe no documento e o estilo em global.css', () => {
  const classes = new Set();
  const raiz = { classList: { toggle: (c, f) => (f ? classes.add(c) : classes.delete(c)) } };
  aplicarProjetor(true, raiz);
  assert.ok(classes.has(CLASSE_PROJETOR));
  aplicarProjetor(false, raiz);
  assert.ok(!classes.has(CLASSE_PROJETOR));
  assert.match(css, /html\.projetor .*background: #ffffff/);
  assert.match(css, /html\.projetor \.menus \{ font-size: 1\.1rem/, 'letra maior');
  assert.match(css, /box-shadow: none/, 'menos enfeite');
  assert.doesNotMatch(css.split('html.projetor').slice(1).join(''), /math-field \{[^}]*font-size/, 'a fórmula não muda de medida');
});
