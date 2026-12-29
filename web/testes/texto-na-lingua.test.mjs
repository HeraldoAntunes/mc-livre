// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O texto que texto(x; casas) faz sai com o decimal da língua, no resultado e no exemplo da mensagem. Em português, fica como veio do motor.
import test from 'node:test'; import assert from 'node:assert/strict';
import { emLingua } from './apoio/em-lingua.mjs';

const bloco = () => ({ id: 'a', tipo_valor: 'texto', valor: '2,50 m', valor_latex: '\\text{"2,50 m"}', texto_com_ponto: ['2.50 m', '\\text{"2.50 m"}'] });
for (const [l, escrito] of [['pt-BR', '2,50 m'], ['en', '2.50 m'], ['es', '2,50 m'], ['zh', '2.50 m'], ['ru', '2,50 m']]) test(`texto na língua: ${l}`, async () => {
  const { lerResposta } = await emLingua('folha.ts', l), { dizer } = await emLingua('mensagens.ts', l);
  const b = lerResposta({ resultado: { blocos: [bloco()] } }).a; assert.deepEqual([b.valor, b.valor_latex], [escrito, `\\text{"${escrito}"}`]);
  const m = dizer([{ codigo: 'dicas.ponto_virgula_entre_eles', texto: '', campos: { mensagem: 'x', group: 'texto(2,5 [m]; 2) = "2,50 m"' } }]); assert.ok(m.includes(`"${escrito}"`), m);
  assert.ok(dizer([{ codigo: 'dicas.use_5', texto: '', campos: { mensagem: 'x', certo: 'numero("4,7 [kΩ]")' } }]).includes('4,7'), 'o texto da pessoa não muda');
});
