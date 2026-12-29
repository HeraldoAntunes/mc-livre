// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O conselho de uma recusa, em cada língua: o que se cola chega ao motor igual ao português, e o conselho, como a tela o mostra, colado de volta é a mesma conta. O valor e a frase
// do motor estão em motor/tests/test_recusa_ensina_a_saida.py, com a mesma lista (apoio/conselhos.json).
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs';
import { emLingua } from './apoio/em-lingua.mjs';
import { colagemNaFormula } from '../src/colagem.ts';

const sin = (x) => x.replaceAll('sen', 'sin'); // o mesmo nome para o motor
const CASOS = JSON.parse(fs.readFileSync(new URL('apoio/conselhos.json', import.meta.url), 'utf8'));
for (const l of ['pt-BR', 'en', 'es', 'zh', 'ru']) test(`o conselho colado de volta: ${l}`, async () => {
  const N = await emLingua('naTela.ts', l), { dizer } = await emLingua('mensagens.ts', l), colar = (t) => colagemNaFormula(N.escritaDoIdioma()?.neutro(t) ?? (l === 'pt-BR' ? t : N.linearNeutro(t)), true);
  for (const [pt, ponto, , certo] of CASOS) {
    assert.equal(sin(colar(N.comPonto() ? ponto : pt)), sin(colagemNaFormula(pt, true)), `${pt}, colado`);
    const frase = dizer([{ codigo: 'dicas.escrita_certa', texto: '', campos: { escrita: pt, certo } }]), mostrado = N.linearNaTela(certo);
    assert.ok(frase.includes(mostrado), `${certo}: ${frase}`);
    const volta = colar(mostrado); assert.equal(sin(volta), sin(colagemNaFormula(certo, true)), `${certo}, de volta`); assert.doesNotMatch(volta, /texttt/, certo);
  }
});
