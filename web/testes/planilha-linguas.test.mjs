// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// As mensagens do leitor de planilha (src/folha/planilhaXlsx.ts) nas cinco línguas. São textos da tela: o código de cada uma é a chave
// do catálogo, chamada por t(). Aqui o leitor de verdade roda em cada língua, cada mensagem é provocada por um arquivo, e se confere que
// ela sai pela chave certa, sem campo por preencher, com os mesmos números, células e nomes, e que a tabela não muda.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { emLingua } from './apoio/em-lingua.mjs';
import { zipar, planilha, folha, partesDe, antigo } from './apoio/xlsx-de-teste.mjs';

const LINGUAS = ['pt-BR', 'en', 'es', 'zh', 'ru'];
const cat = Object.fromEntries(LINGUAS.map((l) => [l, JSON.parse(readFileSync(new URL(`../../idiomas/${l}/tela.json`, import.meta.url), 'utf8'))]));
const decimal = Object.fromEntries(Object.entries(JSON.parse(readFileSync(new URL('../../idiomas/idiomas.json', import.meta.url), 'utf8')).idiomas).map(([l, d]) => [l, d.decimal]));

const una = '<row r="1"><c r="A1"><v>1</v></c></row>';
const dados = (linhas, mais = {}) => planilha([{ nome: 'Carga 7', xml: folha(linhas, mais.depois, mais.antes) }], mais);
const com = (troca) => { const p = partesDe([{ nome: 'Carga 7', xml: folha(una) }]); troca(p); return zipar(p); };
const doisZips = () => { // duas partes com o mesmo nome: a barra do começo não conta
  const p = partesDe([{ nome: 'Carga 7', xml: folha(una) }]);
  return zipar({ ...p, '/xl/workbook.xml': p['xl/workbook.xml'] });
};
const mudar = (bytes, onde, valor) => { const b = bytes.slice(); new DataView(b.buffer).setUint16(b.length - 22 + onde, valor, true); return b; };
const metodo = (bytes) => { // a lista do zip diz que a primeira parte usa outra compressão
  const b = bytes.slice(), v = new DataView(b.buffer);
  for (let i = v.getUint32(b.length - 6, true); v.getUint32(i, true) === 0x02014b50; i += 46 + v.getUint16(i + 28, true)) v.setUint16(i + 10, 12, true);
  return b;
};
const varias = (n, celula) => Array.from({ length: n }, (_, k) => `<row r="${k + 1}">${celula(k + 1)}</row>`).join('');
const DATA = { estilos: { formatos: {}, usados: [0, 14] } };

/** [chaves que saem, em ordem; os bytes; o que cada mensagem tem de trazer, com o número em português; true: sem as escondidas] */
const RECUSAS = [
  ['planilha.estragado', com((p) => { p['xl/worksheets/sheet1.xml'] = '<worksheet>'; }), []],
  ['planilha.estragado.aba', com((p) => { p['xl/_rels/workbook.xml.rels'] = p['xl/_rels/workbook.xml.rels'].replace('Target="worksheets/sheet1.xml"', 'Target="http://x.invalid/a.xml" TargetMode="External"'); }), ['Carga 7']],
  ['planilha.estragado.celula', dados('<row r="1"><c r="B1" t="s"><v>5</v></c></row>'), ['B1']],
  ['planilha.estragado.celula_repetida', dados(una + una), ['A1']],
  ['planilha.estragado.falta', com((p) => { delete p['xl/worksheets/sheet1.xml']; }), ['xl/worksheets/sheet1.xml']],
  ['planilha.estragado.parte_repetida', doisZips(), []],
  ['planilha.recusa.aba_vazia', dados(''), ['Carga 7']],
  ['planilha.recusa.colunas_demais', dados('<row r="1"><c r="B1"><v>1</v></c><c r="AZ1"><v>1</v></c></row>'), ['Carga 7', '51', 'B', 'AZ', '50']],
  ['planilha.recusa.compressao', metodo(dados(una)), []],
  ['planilha.recusa.cresce_demais', com((p) => { p['xl/worksheets/sheet1.xml'] = Buffer.alloc(41 * 1024 * 1024, 32); }), ['40,0 MB']],
  ['planilha.recusa.doctype', com((p) => { p['xl/workbook.xml'] = '<!DOCTYPE x>' + p['xl/workbook.xml']; }), ['DOCTYPE']],
  ['planilha.recusa.formulas_sem_resultado', dados('<row r="1"><c r="A1"><f>1+1</f></c></row>'), ['Carga 7']],
  ['planilha.recusa.linha_longe', dados('<row r="1048576"><c r="A1048576"><v>1</v></c></row>'), ['A1048576', /100[.,\s\u00a0\u202f]?000/]],
  ['planilha.recusa.ods', zipar({ mimetype: 'x', 'content.xml': '<a/>' }), ['.ods', '.xlsx']],
  ['planilha.recusa.outro_do_office', com((p) => { p['xl/workbook.xml'] = '<document/>'; }), ['.xlsx']],
  ['planilha.recusa.outro_formato', new TextEncoder().encode('a;b'), ['.xlsx']],
  ['planilha.recusa.mesclas_demais', dados(una, { depois: `<mergeCells>${Array.from({ length: 20_001 }, (_, k) => `<mergeCell ref="A${k + 5}:B${k + 5}"/>`).join('')}</mergeCells>` }), ['20000']],
  ['planilha.recusa.sem_abas', planilha([{ nome: 'G', tipo: 'chartsheet', xml: '<chartsheet/>' }]), []],
  ['planilha.recusa.sem_livro', zipar({ 'a.txt': 'x' }), ['.xlsx']],
  ['planilha.recusa.senha', antigo('EncryptedPackage'), []],
  ['planilha.recusa.so_datas', dados('<row r="1"><c r="A1" s="1"><v>45000</v></c></row>', DATA), ['Carga 7']],
  ['planilha.recusa.so_escondidas', dados('<row r="1" hidden="1"><c r="A1"><v>1</v></c></row>'), ['Carga 7'], true],
  ['planilha.recusa.texto_demais', dados(varias(3000, (l) => `<c r="A${l}" t="s"><v>0</v></c>`), { textos: ['x'.repeat(30_000)] }), ['Carga 7']],
  ['planilha.recusa.xls', antigo('Workbook'), ['.xls', '.xlsx']],
  ['planilha.recusa.xlsb', zipar({ 'xl/workbook.bin': 'x' }), ['.xlsb', '.xlsx']],
  ['planilha.recusa.zip64', mudar(dados(una), 10, 0xffff), ['zip64']],
];
const escondidas = dados('<row r="1"><c r="A1"><v>1</v></c><c r="B1"><v>2</v></c></row><row r="2" hidden="1"><c r="A2"><v>3</v></c></row>', { antes: '<cols><col min="2" max="2" hidden="1"/></cols>' });
const AVISOS = [
  [['planilha.aviso.datas', 'planilha.lista_e_mais'], dados(varias(12, (l) => `<c r="A${l}" s="1"><v>45000</v></c><c r="B${l}"><v>1</v></c>`), DATA), ['12', 'A1']],
  [['planilha.aviso.formulas'], dados('<row r="1"><c r="C1"><f>1+1</f><v>2</v></c></row>'), ['1', 'C1']],
  [['planilha.aviso.formulas_sem_resultado'], dados('<row r="1"><c r="A1"><v>2</v></c><c r="D1"><f>1+1</f></c></row>'), ['1', 'D1']],
  [['planilha.aviso.mescladas', 'planilha.aviso.cobertas'], dados('<row r="1"><c r="A1"><v>1</v></c><c r="B1"><v>9</v></c></row>', { depois: '<mergeCells><mergeCell ref="A1:B1"/></mergeCells>' }), ['A1:B1'], ['B1']],
  [['planilha.aviso.linhas_escondidas', 'planilha.aviso.colunas_escondidas'], escondidas, ['1', '2'], ['1', 'B']],
  [['planilha.aviso.linhas_escondidas_fora', 'planilha.aviso.colunas_escondidas_fora'], escondidas, ['1', '2'], ['1', 'B'], true],
  [['planilha.aviso.porcentos'], dados('<row r="1"><c r="A1" s="0"><v>0.05</v></c></row>', { estilos: { formatos: {}, usados: [9] } }), ['1', '5%', '0,05', 'A1']],
  [['planilha.aviso.letras_do_formato'], dados('<row r="1"><c r="A1" s="0"><v>2.5</v></c></row>', { estilos: { formatos: { 170: '0.00" kN"' }, usados: [170] } }), ['kN', 'A1']],
  [['planilha.aviso.encurtados'], dados('<row r="1"><c r="A1"><v>0.28999999999999998</v></c></row>'), ['1', 'A1', '0,29', '0,28999999999999998']],
  [['planilha.aviso.compridos'], dados('<row r="1"><c r="A1"><v>1234567890.12345678901</v></c></row>'), ['1', 'A1', '1234567890,12345678901']],
];
const texto = (a) => `<row r="1"><c r="A1"><v>2.5</v></c>${a.map((_, k) => `<c r="${'BC'[k]}1" t="s"><v>${k}</v></c>`).join('')}</row>`;
const PERGUNTAS = [
  ['planilha.pergunta.duas_leituras', dados(texto(['1.234']), { textos: ['1.234'] }), ['1.234 (B1)']],
  ['planilha.pergunta.virgula_e_ponto', dados(texto(['1,5', '2.5']), { textos: ['1,5', '2.5'] }), ['1,5 (B1)', '2.5 (C1)']],
];

const escapar = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
/** A mensagem é a do catálogo da língua, nessa chave, com qualquer coisa no lugar dos campos. */
function conferir(lingua, chave, dita, traz, doArquivo = false) {
  const formas = Object.keys(cat[lingua]).filter((k) => k === chave || new RegExp(`^${escapar(chave)}\\.(one|few|many|other)$`).test(k));
  assert.ok(formas.length, `${lingua}: falta ${chave}`);
  assert.ok(formas.some((k) => new RegExp(`^${cat[lingua][k].split(/\{\w+\}/).map(escapar).join('.+')}$`, 'su').test(dita)), `${lingua} ${chave}: ${dita}`);
  assert.doesNotMatch(dita, /\{\w+\}|undefined|\[object|NaN/, `${lingua} ${chave}`);
  for (const x of traz) {
    // o número que o programa escreve segue a língua; o que está escrito no arquivo sai como está
    const y = typeof x === 'string' && !doArquivo && /^\d+,\d/.test(x) ? x.replace(',', decimal[lingua]) : x;
    assert.ok(typeof y === 'string' ? dita.includes(y) : y.test(dita), `${lingua} ${chave}: sem ${y} em "${dita}"`);
  }
}
const vistas = new Set();

for (const lingua of LINGUAS) {
  test(`${lingua}: cada recusa do leitor sai pela chave dela, com os campos`, async () => {
    const { abrirPlanilha } = await emLingua('folha/planilhaXlsx.ts', lingua);
    for (const [chave, bytes, traz, sem] of RECUSAS) {
      await assert.rejects(async () => (await abrirPlanilha(bytes)).lerAba(0, undefined, sem), (e) => { assert.equal(e.name, 'TabelaRecusada', e.stack); conferir(lingua, chave, e.message, traz); return true; }, `${lingua} ${chave}`);
      vistas.add(chave);
    }
    const p = await abrirPlanilha(dados(una));
    await assert.rejects(p.lerAba(9), (e) => { conferir(lingua, 'planilha.recusa.aba_nao_existe', e.message, []); return true; });
    vistas.add('planilha.recusa.aba_nao_existe');
  });

  test(`${lingua}: cada aviso e cada pergunta, com os mesmos números, e a tabela igual à do português`, async () => {
    const { abrirPlanilha } = await emLingua('folha/planilhaXlsx.ts', lingua), pt = await emLingua('folha/planilhaXlsx.ts', 'pt-BR');
    for (const [chaves, bytes, ...resto] of AVISOS) {
      const sem = resto.at(-1) === true, lida = await (await abrirPlanilha(bytes)).lerAba(0, undefined, sem);
      const ditas = chaves.filter((c) => !c.startsWith('planilha.lista'));
      assert.equal(lida.avisos.length, ditas.length, `${lingua} ${chaves}: ${lida.avisos}`);
      ditas.forEach((c, k) => conferir(lingua, c, lida.avisos[k], resto[k]));
      if (chaves.includes('planilha.lista_e_mais')) assert.match(lida.avisos[0], new RegExp(cat[lingua]['planilha.lista_e_mais.other'].split(/\{\w+\}/).map(escapar).join('.+'), 'u'));
      const outra = await (await pt.abrirPlanilha(bytes)).lerAba(0, undefined, sem);
      assert.deepEqual({ ...lida, avisos: 0 }, { ...outra, avisos: 0 }, `${lingua} ${chaves}: a tabela mudou`);
      chaves.forEach((c) => vistas.add(c));
    }
    for (const [chave, bytes, traz] of PERGUNTAS) {
      const { pergunta } = await (await abrirPlanilha(bytes)).lerAba(0);
      conferir(lingua, chave, pergunta.texto, traz, true);
      assert.deepEqual(pergunta.opcoes, [{ valor: ',', rotulo: cat[lingua]['dados.virgula_decimal_2'] }, { valor: '.', rotulo: cat[lingua]['dados.ponto_decimal_2'] }]);
      vistas.add(chave);
    }
    const macro = com((p) => { p['xl/vbaProject.bin'] = 'x'; });
    conferir(lingua, 'planilha.aviso.macros', (await abrirPlanilha(macro)).avisos[0], []);
    const logico = await (await abrirPlanilha(dados('<row r="1"><c r="A1" t="b"><v>1</v></c><c r="B1" t="b"><v>0</v></c></row>'))).lerAba(0);
    assert.equal(logico.texto, `${cat[lingua]['planilha.verdadeiro']}\t${cat[lingua]['planilha.falso']}`);
    ['planilha.aviso.macros', 'planilha.verdadeiro', 'planilha.falso'].forEach((c) => vistas.add(c));
  });
}

test('nenhuma mensagem do leitor ficou sem ser provocada', () => {
  const todas = [...new Set(Object.keys(cat['pt-BR']).filter((k) => k.startsWith('planilha.')).map((k) => k.replace(/\.(one|other)$/, '')))];
  assert.deepEqual(todas.filter((k) => !vistas.has(k)), []);
});
