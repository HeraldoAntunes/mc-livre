// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A faixa da aba (src/folha/faixaPlanilha.ts), sozinha e com o leitor de verdade. No programa montado: testes/apoio/excel-no-navegador.mjs.
import test from 'node:test';
import assert from 'node:assert/strict';
import { lerFaixa, recortar, faixaInteira, letraDaColuna, numeroDaColuna } from '../src/folha/faixaPlanilha.ts';
import { abrirPlanilha } from '../src/folha/planilhaXlsx.ts';
import { lerTabela } from '../src/folha/tabelaDados.ts';
import { planilha, folha } from './apoio/xlsx-de-teste.mjs';

test('letras e números das colunas', () => {
  for (const [l, n] of [['A', 1], ['Z', 26], ['AA', 27], ['AZ', 52], ['BA', 53], ['XFD', 16384]]) assert.deepEqual([numeroDaColuna(l), letraDaColuna(n)], [n, l]);
});

test('a faixa se escreve como na planilha', () => {
  const f = (t) => { const r = lerFaixa(t); return r && [r.deLinha, r.ateLinha, r.deColuna, r.ateColuna]; };
  assert.equal(f('  '), null);
  for (const [t, r] of [['B3:D20', [3, 20, 2, 4]], ['b3 : d20', [3, 20, 2, 4]], ['$B$3:$D$20', [3, 20, 2, 4]], ['D20:B3', [3, 20, 2, 4]], ['B:D', [1, Infinity, 2, 4]], ['3:20', [3, 20, 1, Infinity]], ['C7', [7, 7, 3, 3]]]) assert.deepEqual(f(t), r, t);
  for (const t of ['B', '3', 'B3:D', 'B:20', 'B3:', ':D20', 'B0:D2', 'B3:D20:E4', 'B3;D20', 'B3-D20', 'ABCD1:B2', 'tudo']) assert.throws(() => f(t), { name: 'TabelaRecusada', message: /Não entendi a faixa/ }, t);
});

test('o recorte guarda o número das linhas e a letra da primeira coluna', () => {
  const texto = 'Título\t\t\n\t\t\nx\ty\tz\n1\t2\t3\n4\t5\t6';
  assert.equal(faixaInteira(texto, 'B'), 'B1:D5');
  assert.deepEqual(recortar(texto, 'B', null), { texto, primeiraColuna: 'B', colunas: 3 });
  const r = recortar(texto, 'B', lerFaixa('C3:D4'));
  assert.deepEqual([r.primeiraColuna, r.colunas], ['C', 2]);
  const l = lerTabela(r.texto, { separador: '\t' });
  assert.deepEqual([l.colunas.map((c) => c.titulo), l.linhas.map((x) => [x.linha, ...x.celulas.map((c) => c.numero)])], [['y', 'z'], [[4, '2', '3']]]);
  assert.deepEqual(recortar(texto, 'B', lerFaixa('A3:Z99')).texto, '\n\nx\ty\tz\n1\t2\t3\n4\t5\t6'); // a faixa maior que os dados vale até onde há dados
  for (const f of ['A1:A9', 'F1:G9', 'B2:D2', '50:60']) assert.throws(() => recortar(texto, 'B', lerFaixa(f)), { name: 'TabelaRecusada', message: 'Não há dados nessa faixa.' }, f);
});

test('do arquivo à tabela: o cabeçalho do relatório em cima sai pela faixa', async () => {
  const c = (r, v) => typeof v === 'number' ? `<c r="${r}"><v>${v}</v></c>` : `<c r="${r}" t="inlineStr"><is><t xml:space="preserve">${v}</t></is></c>`;
  const linha = (n, cs) => `<row r="${n}">${cs.map(([l, v]) => c(l + n, v)).join('')}</row>`;
  const xml = folha(linha(1, [['A', 'Ensaio de tração\nlote 7'], ['E', 'obs\tsem']]) + linha(3, [['B', 'd (mm)'], ['C', 'F (kN)']]) + linha(4, [['B', 0.5], ['C', 1.25]]) + linha(5, [['B', 1], ['C', 2.5]]));
  const a = await (await abrirPlanilha(planilha([{ nome: 'Dados', xml }]))).lerAba(0);
  const r = recortar(a.texto, a.primeiraColuna, lerFaixa('B3:C5')), l = lerTabela(r.texto, { ...a.escolhas });
  assert.deepEqual([l.colunas.map((x) => [x.nome, x.unidade]), l.linhas.map((x) => [x.linha, ...x.celulas.map((q) => q.numero)])], [[['d', 'mm'], ['F', 'kN']], [[4, '0,5', '1,25'], [5, '1', '2,5']]]);
});
