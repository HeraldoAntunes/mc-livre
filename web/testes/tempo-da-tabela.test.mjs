// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Arquivo pequeno feito para travar a tela: célula comprida e mescla repetida. O tempo tem de crescer com o tamanho, e não com o quadrado dele. Compara-se a proporção
// entre dois tamanhos, e não os segundos, para o computador ocupado não derrubar o teste.
import test from 'node:test';
import assert from 'node:assert/strict';
import { lerTabela, pareceTabela, MAX_CELULA } from '../src/folha/tabelaDados.ts';
import { abrirPlanilha, MAX_MESCLAS } from '../src/folha/planilhaXlsx.ts';
import { colagemNaFormula } from '../src/colagem.ts';
import { planilha, folha } from './apoio/xlsx-de-teste.mjs';

/** O menor de três tempos, em ms, com piso para o ruído do relógio. */
const tempo = async (f) => { let m = Infinity; for (let k = 0; k < 3; k++) { const a = performance.now(); await f(); m = Math.min(m, performance.now() - a); } return Math.max(m, 4); };
const sem = (f) => () => { try { f(); } catch { /* recusar também serve */ } };

test('célula comprida: quatro vezes o tamanho não custa dezesseis vezes o tempo', async () => {
  const formas = [(n) => `1${' '.repeat(n)}x`, (n) => `${'1'.repeat(n)}x`, (n) => `1${'\u00a0'.repeat(n)}x`, (n) => `${'1.'.repeat(n / 2)}x`, (n) => `a${' '.repeat(n)}em`, (n) => '('.repeat(n)];
  for (const [k, forma] of formas.entries()) for (const [onde, por] of [['célula', (s) => `x;y\n${s};1\n2;3`], ['título', (s) => `${s}\n1\n2`], ['uma coluna', (s) => `1\n${s}`]]) {
    const conta = (n) => tempo(sem(() => { pareceTabela(por(forma(n))); lerTabela(por(forma(n))); }));
    const [a, b] = [await conta(8000), await conta(32000)];
    assert.ok(b / a < 10, `${onde}, forma ${k}: ${a.toFixed(1)} ms e ${b.toFixed(1)} ms`);
  }
});

test('a célula acima do limite do Excel é recusada com a linha, colada ou no .xlsx', async () => {
  const comprida = `1${' '.repeat(MAX_CELULA)}x`, recusa = { name: 'TabelaRecusada', message: /Linha 2: há uma célula com mais de 32767 letras/ };
  assert.throws(() => lerTabela(`x\n${comprida}`), recusa);
  assert.doesNotThrow(() => lerTabela(`x;y\n${'a'.repeat(MAX_CELULA)};1\n2;3`));
  const xml = folha(`<row r="1"><c r="A1" t="inlineStr"><is><t>x</t></is></c></row><row r="2"><c r="A2" t="inlineStr"><is><t xml:space="preserve">${comprida}</t></is></c></row>`);
  const a = await (await abrirPlanilha(planilha([{ nome: 'D', xml }]))).lerAba(0);
  assert.throws(() => lerTabela(a.texto, a.escolhas), recusa);
});

test('mescla repetida conta uma vez, a larga não custa a largura, e há um limite', async () => {
  const celulas = '<row r="1"><c r="A1"><v>1</v></c><c r="B1"><v>2</v></c></row><row r="2"><c r="A2"><v>3</v></c></row>';
  const aba = async (refs) => (await abrirPlanilha(planilha([{ nome: 'D', xml: folha(celulas, `<mergeCells>${refs}</mergeCells>`) }]))).lerAba(0);
  const vezes = (n) => tempo(() => aba('<mergeCell ref="A1:XFD1"/>'.repeat(n)));
  const [a, b] = [await vezes(20000), await vezes(100000)];
  assert.ok(b / a < 12, `${a.toFixed(0)} ms e ${b.toFixed(0)} ms`);
  const r = await aba('<mergeCell ref="A1:XFD1"/>'.repeat(3));
  assert.equal(r.avisos.filter((x) => /mescladas \(A1:XFD1\)/.test(x)).length, 1);
  const diferentes = (n) => Array.from({ length: n }, (_, k) => `<mergeCell ref="A${k + 5}:XFD${k + 5}"/>`).join('');
  await assert.doesNotReject(aba(diferentes(MAX_MESCLAS)));
  await assert.rejects(aba(diferentes(MAX_MESCLAS + 1)), { name: 'TabelaRecusada', message: /mais de 20000 células mescladas/ });
});

test('colar 100 mil letras numa fórmula não trava', async () => {
  for (const forma of ['1', '1 000', '10²', '3,0·', '(', '[W/m·K]', 'a ', '"']) { const conta = (n) => tempo(() => colagemNaFormula(forma.repeat(n / forma.length), true)), [a, b] = [await conta(25000), await conta(100000)]; assert.ok(b / a < 10, forma); }
});
