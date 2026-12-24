// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// π como radiano no gráfico polar. A conta é do motor
// (motor/tests/test_falta_10_grafico.py); aqui, o guia da Ajuda e o FORMATO dizem a regra.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

test('π como radiano no polar: no guia da Ajuda e no FORMATO', () => {
  const guia = readFileSync(new URL('../../docs/GUIA-DE-USO.md', import.meta.url), 'utf8');
  assert.match(guia, /com π conta em radiano\*\*:\s*`de: 0` e `ate: 2 \* π` dão a volta inteira/);
  const formato = readFileSync(new URL('../../docs/FORMATO.md', import.meta.url), 'utf8');
  assert.match(formato, /\*\*π como radiano\*\*: se o `de` ou o `ate` usa o π/);
});
