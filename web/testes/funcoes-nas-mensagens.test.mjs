// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Todo nome de função que uma mensagem cita, em cada língua, é um nome que se digita naquela língua: o da frase do catálogo e o que o motor manda num campo.
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs';
import { emLingua } from './apoio/em-lingua.mjs';
import { linearParaTela } from '../src/sintaxe.ts';

const ler = (p) => JSON.parse(fs.readFileSync(new URL(`../../idiomas/${p}`, import.meta.url), 'utf8')), LINGUAS = ['pt-BR', 'en', 'es', 'zh', 'ru'];
const F = ler('funcoes.json'), FUNCOES = F.funcoes ?? F, MOTOR = Object.fromEntries(LINGUAS.map((l) => [l, ler(`${l}/motor.json`)]));
const nomes = (l) => new Set(Object.entries(FUNCOES).flatMap(([oficial, f]) => [f[l], ...(f.apelidos ?? []), l === 'pt-BR' ? oficial : f[l]]).filter(Boolean));

for (const l of LINGUAS) test(`os nomes de função nas frases: ${l}`, () => {
  const valem = nomes(l), fora = [];
  for (const [k, v] of Object.entries(MOTOR[l])) for (const [, n] of v.matchAll(/(?<![\p{L}\p{N}_{}\\/])([a-z][a-z0-9_]{2,})\((?!s\))/g)) if (!valem.has(n)) fora.push(`${k}: ${n}(`);
  assert.deepEqual(fora, []);
});

for (const l of ['en', 'es', 'zh', 'ru']) test(`o nome que o motor manda num campo: ${l}`, async () => {
  const { dizer, COM_FUNCAO } = await emLingua('mensagens.ts', l), codigos = Object.keys(MOTOR[l]).filter((k) => COM_FUNCAO.test(k) && /\{(nome|oficial|escrito)\}/.test(MOTOR[l][k]));
  assert.ok(codigos.length > 30);
  for (const codigo of codigos) for (const oficial of ['media', 'variancia', 'percentil', 'juntar', 'numero', 'regressao', 'moda', 'quartil', 'desvio', 'comprimento', 'derivada', 'resolver', 'raizes', 'traço']) {
    const campos = Object.fromEntries([...MOTOR['pt-BR'][codigo].matchAll(/\{(\w+)\}/g)].map(([, c]) => [c, ['nome', 'oficial', 'escrito'].includes(c) ? oficial : '1']));
    const certo = linearParaTela(`${oficial}(`, l).slice(0, -1), frase = dizer([{ codigo, texto: '', campos }]);
    assert.ok(frase.includes(certo), `${codigo}: ${frase}`); if (certo !== oficial) assert.doesNotMatch(frase, new RegExp(`(?<![\\p{L}])${oficial}(?![\\p{L}])`, 'u'), `${codigo}: ${frase}`);
  }
  // o nome que a pessoa deu não se traduz
  assert.match(dizer([{ codigo: 'calculo.nao_ainda_definido_acima', texto: '', campos: { nome: 'moda' } }]), /moda/);
  const amostra = dizer([{ codigo: 'estatistica.amostra_pede_menos_2_valores', texto: '', campos: { nome: 'variancia', populacao: 'variancap' } }]); assert.match(amostra, /varp/); assert.doesNotMatch(amostra, /varianc/);
  const cor = dizer([{ codigo: 'grafico.cor_rrggbb', texto: '', campos: { CORES_NOMEADAS: 'azul, vermelho' } }]); assert.doesNotMatch(cor, l === 'es' ? /vermelho/ : /azul|vermelho/);
  assert.doesNotMatch(dizer([{ codigo: 'grafico.traco', texto: '', campos: { TRACOS: 'continuo, tracejado' } }]), /tracejado/);
});
