// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
import test from 'node:test';
import assert from 'node:assert/strict';
import { usouVariavel } from '../src/folha/unidadeSemColchete.ts';
const U = new Set(['m', 's', 'N', 'kg', 'Ω', 'e']), V = { m: '2', N: '100', 'Ω': '3', x: '7', e: '1' };
const ve = (l) => usouVariavel(l, U, (n) => V[n] ?? null);
test('número, espaço e nome que é variável e unidade', () => {
  assert.deepEqual(ve('d:=5\\:m'), { numero: '5', nome: 'm', valor: '2' });
  assert.deepEqual(ve('F:=2{,}5\\:\\:N+1'), { numero: '2,5', nome: 'N', valor: '100' });
  assert.equal(ve('5\\:\\Omega')?.nome, 'Ω');
});
test('o resto não ganha aviso', () => {
  for (const l of ['5m', '5\\:\\left\\lbrack m\\right\\rbrack', '5\\:s', '5\\:x', '5\\cdot m', '5\\:m_{1}', '5\\:mm', '5\\:m\\left(2\\right)', 'x_5\\:m', '5\\:e', '3\\left\\lbrack N\\:m\\right\\rbrack', '5\\:+m', '5\\:m2', '5\\:m2+1', '5\\:mês', '5\\:m_2', '5\\:N1x']) assert.equal(ve(l), null, l);
});
