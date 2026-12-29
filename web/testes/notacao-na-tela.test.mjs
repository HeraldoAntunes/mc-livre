// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A escolha à mão nas duas direções: português com ponto decimal e inglês com vírgula. A fórmula vai e volta sem perda, e o agente de IA continua lendo como o arquivo.
import test from 'node:test'; import assert from 'node:assert/strict'; import { readFileSync } from 'node:fs';
import { emLingua } from './apoio/em-lingua.mjs';

const CORPO = JSON.parse(readFileSync(new URL('./apoio/formulas-neutras.json', import.meta.url), 'utf8')), APELIDO = Object.values(JSON.parse(readFileSync(new URL('../../idiomas/funcoes.json', import.meta.url), 'utf8')).funcoes).flatMap((f) => f.apelidos_em_portugues);
const temApelido = new RegExp(`(?<![\\p{L}\\p{N}_])(${APELIDO.join('|')})(?![\\p{L}\\p{N}_])`, 'u');
const guardar = (n) => { globalThis.localStorage = { getItem: (k) => (k === 'mclivre-notacao' ? JSON.stringify(n) : null), setItem() {}, removeItem() {} }; };
for (const [lingua, decimal] of [['pt-BR', '.'], ['es', '.'], ['en', ','], ['ru', '.']]) test(`${lingua} com ${decimal}: ida e volta`, async () => {
  guardar({ decimal, milhar: true });
  const { formulaNaTela, formulaNeutra, linearNaTela, linearNeutro, resultadoNaTela, paraCopiar, comPonto, calculadoEscrito } = await emLingua('naTela.ts', lingua), { dizer } = await emLingua('mensagens.ts', lingua), { tAgente } = await emLingua('textos.ts', lingua);
  assert.equal(comPonto(), decimal === '.'); let exatas = 0;
  for (const { latex, linear } of CORPO) for (const [f, tela, neutra] of [[latex, formulaNaTela, formulaNeutra], [linear, linearNaTela, linearNeutro]]) {
    if (!f || lingua !== 'pt-BR' && temApelido.test(f)) continue; assert.equal(neutra(tela(f)), f, tela(f)); exatas++;
    if (decimal === '.') assert.doesNotMatch(tela(f).replace(/"[^"]*"|\\text\{[^}]*\}/g, ''), /\d\{,\}\d|;/, tela(f));
  }
  assert.ok(exatas > 900, String(exatas));
  const n = '1234{,}5', visto = resultadoNaTela(n); assert.equal(visto, decimal === '.' ? '1{,}234.5' : '1{.}234{,}5'); assert.equal(formulaNeutra(paraCopiar(visto)), n); assert.equal(calculadoEscrito('-1234,5'), decimal === '.' ? '-1,234.5' : '-1.234,5');
  const agente = dizer([{ codigo: 'dicas.use_5', texto: 'x. Use max(1,5; 2)', campos: { mensagem: 'x', certo: 'max(1,5; 2)' } }], tAgente); assert.match(agente, /1,5; 2/);
  delete globalThis.localStorage;
});
