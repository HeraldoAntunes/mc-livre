// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Planilha do Excel (src/folha/planilhaXlsx.ts). As planilhas são feitas aqui, por código (apoio/xlsx-de-teste.mjs). O que
// estes testes seguram: o número entra com os algarismos do arquivo, nada fica de fora sem aviso, e o arquivo com senha,
// antigo, estragado ou feito para travar o programa é recusado com uma mensagem que diz o que fazer.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { abrirPlanilha, encurtar, MAX_ABERTO } from '../src/folha/planilhaXlsx.ts';
import { lerTabela, montarSaida, MAX_BYTES } from '../src/folha/tabelaDados.ts';
import { criarT } from '../src/idioma.ts';
import { zipar, planilha, folha, partesDe, antigo } from './apoio/xlsx-de-teste.mjs';

const ler = async (bytes, indice = 0, decimal) => (await abrirPlanilha(bytes)).lerAba(indice, decimal);
const daAba = (sheetData, mais = {}) => ler(planilha([{ nome: 'Dados', xml: folha(sheetData, mais.depois, mais.antes) }], mais));
const tabela = (t, mais = {}) => lerTabela(t.texto, { ...t.escolhas, ...mais });
const numeros = (l) => l.linhas.map((r) => r.celulas.map((c) => c.numero));
const recusa = (promessa, mensagem) => assert.rejects(promessa, (e) => {
  assert.equal(e.name, 'TabelaRecusada', e.stack);
  assert.match(e.message, mensagem);
  return true;
});
const aviso = (t, mensagem) => assert.ok(t.avisos.some((a) => mensagem.test(a)), `sem o aviso ${mensagem}: ${JSON.stringify(t.avisos)}`);

const DUAS = '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row><row r="2"><c r="A2"><v>0</v></c><c r="B2"><v>1.5</v></c></row><row r="3"><c r="A3"><v>0.5</v></c><c r="B3"><v>-2.25E-3</v></c></row>';
const TITULOS = ['Tempo (s)', 'Tensão [V]'];

test('título, unidade e números chegam à folha pela mesma leitura do que se cola', async () => {
  const t = await daAba(DUAS, { textos: TITULOS });
  assert.equal(t.texto, 'Tempo (s)\tTensão [V]\n0\t1,5\n0,5\t-2,25E-3');
  assert.deepEqual([t.escolhas, t.pergunta, t.primeiraColuna, t.avisos], [{ separador: '\t', decimal: ',' }, null, 'A', []]);
  const l = tabela(t);
  assert.deepEqual([numeros(l), l.perguntas, l.avisos], [[['0', '1,5'], ['0,5', '-2,25e-3']], [], []]);
  assert.deepEqual(l.colunas.map((c) => [c.nome, c.unidade]), [['Tempo', 's'], ['Tensão', 'V']]);
  assert.equal(montarSaida(l, { como: 'vetores', colunas: l.colunas }).recusa, null);
});

test('as abas: a ordem, os nomes, as escondidas, e a de gráfico fora da lista', async () => {
  const p = await abrirPlanilha(planilha([{ nome: 'Ensaio &amp; &quot;cargas&quot;', xml: folha('') }, { nome: 'Oculta', estado: 'hidden', xml: folha(DUAS) },
    { nome: 'Gráfico', tipo: 'chartsheet', xml: '<chartsheet/>' }, { nome: 'Fim', estado: 'veryHidden', xml: folha('<row r="1"><c r="A1"><v>7</v></c></row>') }], { textos: TITULOS }));
  assert.deepEqual(p.abas, [{ nome: 'Ensaio & "cargas"', escondida: false }, { nome: 'Oculta', escondida: true }, { nome: 'Fim', escondida: true }]);
  assert.equal((await p.lerAba(2)).texto, '7');
  assert.deepEqual(numeros(tabela(await p.lerAba(1)))[0], ['0', '1,5']);
  await recusa(p.lerAba(0), /A aba "Ensaio & "cargas"" está vazia/);
  await recusa(p.lerAba(9), /não existe/);
});

test('nenhum algarismo se perde, e os de sobra são avisados', async () => {
  const t = await daAba('<row r="1"><c r="A1"><v>1234567890.12345678901234567890</v></c><c r="B1"><v>0.28999999999999998</v></c><c r="C1"><v>12345678901234567890123</v></c><c r="D1"><v>1.7976931348623157E+308</v></c></row>');
  assert.deepEqual(numeros(tabela(t)), [['1234567890,12345678901234567890', '0,29', '12345678901234567890123', '1,7976931348623157e308']]);
  aviso(t, /^3 números vieram com todos os algarismos.*A1 é 1234567890,1234567890/);
  aviso(t, /^1 número foi encurtado sem mudar o valor: B1 veio como 0,29, e a planilha guarda 0,28999999999999998\.$/);
});

test('o número curto só entra quando é o mesmo número de 64 bits', async () => {
  for (const [guardado, curto] of [['0.28999999999999998', '0.29'], ['1.1599999999999999', '1.16'], ['-0.57999999999999996', '-0.58'], ['2.8999999999999998E-7', '2.9e-7'], ['1234.5599999999999', '1234.56']]) {
    assert.equal(encurtar(guardado), curto);
    assert.equal(Number(curto), Number(guardado));
  }
  for (const fica of ['0.29', '123456789012.345', // menos de 16 algarismos
    '1234567890123456', '12345678901234567', '1.2345678901234567E+20', '100000000000000000000', // inteiros
    '0.30000000000000004', '1.7976931348623157E+308', // já é a escrita mais curta
    '0.28999999999999997', '2.9999999999999999', // não é como se escreve um número de 64 bits: encurtar trocaria o que está no arquivo
    '0.2899999999999999800001', '1234567890.12345678901234567890', '1E+999', 'NaN', '']) assert.equal(encurtar(fica), null, fica);
  for (let k = 1; k < 20_000; k++) { // o que o Excel escreve para 0,01; 0,02; ...
    const guardado = (k / 100).toPrecision(17).replace(/\.?0+$/, ''), curto = encurtar(guardado);
    assert.equal(Number(curto ?? guardado), k / 100);
    if (curto) assert.equal(curto, String(k / 100));
  }
  const t = await daAba('<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1"><v>1.1599999999999999</v></c><c r="C1"><v>0.28999999999999998</v></c></row>', { textos: ['0,28999999999999998'] });
  assert.equal(t.texto, '0,28999999999999998\t1,16\t0,29'); // a célula guardada como texto não muda
  aviso(t, /^2 números foram encurtados/);
});

test('o número de três casas não vira milhar nem pergunta: o arquivo já diz qual é o decimal', async () => {
  const l = tabela(await daAba('<row r="1"><c r="A1"><v>1.234</v></c><c r="B1"><v>2</v></c></row>'));
  assert.deepEqual([numeros(l), l.perguntas], [[['1,234', '2']], []]);
});

test('números escritos como texto: o decimal vem deles, e o que tem duas leituras é perguntado', async () => {
  const com = (a, b) => planilha([{ nome: 'Dados', xml: folha(`<row r="1"><c r="A1"><v>2.345</v></c><c r="B1" t="s"><v>0</v></c></row><row r="2"><c r="A2"><v>3</v></c><c r="B2" t="s"><v>1</v></c></row>`) }], { textos: [a, b] });
  assert.deepEqual(numeros(tabela(await ler(com('1,5', '1.234')))), [['2,345', '1,5'], ['3', '1234']]);
  assert.deepEqual(numeros(tabela(await ler(com('1.5', '1,234')))), [['2,345', '1,5'], ['3', '1234']]);
  const t = await ler(com('1.234', '7'));
  assert.deepEqual([t.texto, t.pergunta.sobre], [null, 'decimal']);
  assert.match(t.pergunta.texto, /1\.234 \(B1\).*duas leituras/);
  assert.deepEqual(numeros(tabela(await ler(com('1.234', '7'), 0, ','))), [['2,345', '1234'], ['3', '7']]);
  assert.deepEqual(numeros(tabela(await ler(com('1.234', '7'), 0, '.'))), [['2,345', '1,234'], ['3', '7']]);
  const dois = await ler(com('1,5', '2.5'));
  assert.match(dois.pergunta.texto, /1,5 \(B1\).*2\.5 \(B2\)/);
  assert.deepEqual(numeros(tabela(await ler(com('1,5', '2.5'), 0, '.'))), [['2,345', null], ['3', '2,5']]);
});

test('só textos e inteiros: quem pergunta é lerTabela, como no que se cola', async () => {
  const t = await daAba('<row r="1"><c r="A1"><v>1</v></c><c r="B1" t="s"><v>0</v></c></row>', { textos: ['1.234'] });
  assert.deepEqual([t.pergunta, t.escolhas], [null, { separador: '\t' }]);
  assert.equal(tabela(t).perguntas[0].sobre, 'decimal');
});

test('textos partilhados com pedaços formatados, expoente, pronúncia, entidades e códigos do Excel', async () => {
  const t = await daAba('<row r="1">' + [0, 1, 2, 3].map((n) => `<c r="${'ABCD'[n]}1" t="s"><v>${n}</v></c>`).join('') + '<c r="E1" t="inlineStr"><is><t>em</t><t> linha</t></is></c><c r="F1" t="str"><f>A1</f><v>da_x0020_conta</v></c></row>', {
    textosXml: '<si><r><t>Carga </t></r><r><rPr><b/></rPr><t xml:space="preserve">(kN/m</t></r><r><rPr><vertAlign val="superscript"/></rPr><t>2</t></r><r><t>)</t></r></si>'
      + '<si><t>10</t></si><si><t>a &lt; b &#233; &#xe7;</t><rPh sb="0" eb="1"><t>FORA</t></rPh></si><si><t>duas_x000D_\nlinhas\te tab</t></si>' });
  assert.equal(t.texto, 'Carga (kN/m^2)\t10\ta < b é ç\tduas linhas e tab\tem linha\tda conta');
  assert.equal((await daAba('<row r="1"><c r="A1" t="s"><v>0</v></c></row>', { textosXml: '<si><r><t>10</t></r><r><rPr><vertAlign val="superscript"/></rPr><t>3</t></r></si>' })).texto, '10^3'); // e não 103
});

test('aspa no começo e a marca sep= são só texto', async () => {
  const t = await daAba('<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row><row r="2"><c r="A2"><v>1</v></c><c r="B2"><v>2</v></c></row>', { textos: ['sep=;', '"x" medido'] });
  assert.deepEqual(tabela(t).colunas.map((c) => c.titulo), ['sep=;', '"x" medido']);
});

test('datas e horas ficam de fora, com aviso; número com m, d ou h entre aspas não é data', async () => {
  const estilos = { formatos: { 170: 'dd/mm/yyyy', 171: '[h]:mm', 172: '0.00" medido"', 173: '[Red][$-416]0.0', 174: 'General' }, usados: [0, 14, 170, 171, 172, 173, 174, 22] };
  const linha = (s) => `<c r="${'ABCDEFGH'[s]}1" s="${s}"><v>45000.5</v></c>`;
  const t = await daAba(`<row r="1">${[0, 1, 2, 3, 4, 5, 6, 7].map(linha).join('')}<c r="I1" t="d"><v>2026-12-24</v></c><c r="J1"><v>1</v></c></row>`, { estilos });
  assert.equal(t.texto, '45000,5\t\t\t\t45000,5\t45000,5\t45000,5\t\t\t1');
  aviso(t, /5 datas ou horas ficaram de fora.*B1, C1, D1, H1, I1/);
  aviso(t, /"medido" \(E1\) é do formato da célula/);
  await recusa(daAba('<row r="1"><c r="A1" s="1"><v>45000</v></c></row>', { estilos }), /só tem datas ou horas/);
});

test('porcentagem entra pelo valor guardado, com aviso', async () => {
  const t = await daAba('<row r="1"><c r="A1" s="1"><v>0.05</v></c><c r="B1" s="2"><v>0.125</v></c></row>', { estilos: { formatos: { 170: '0.0%' }, usados: [0, 9, 170] } });
  assert.equal(t.texto, '0,05\t0,125');
  aviso(t, /5% é 0,05: A1, B1/);
});

test('fórmulas: vale o resultado guardado, com aviso; sem ele, a célula vem vazia e o aviso diz', async () => {
  const t = await daAba('<row r="1"><c r="A1"><v>2</v></c><c r="B1"><f>A1*2</f><v>4</v></c></row><row r="2"><c r="A2"><v>3</v></c><c r="B2"><f>A2*2</f></c></row><row r="3"><c r="A3"><v>0</v></c><c r="B3" t="e"><f>1/A3</f><v>#DIV/0!</v></c></row>');
  assert.equal(t.texto, '2\t4\n3\t\n0\t#DIV/0!');
  aviso(t, /2 células têm fórmula.*B1, B3/);
  aviso(t, /1 fórmula está sem o resultado guardado.*B2/);
  const l = tabela(t);
  assert.match(montarSaida(l, { como: 'vetores', colunas: l.colunas }).recusa, /Linha 2, coluna 2: célula vazia/);
  assert.match(l.linhas[2].celulas[1].motivo, /é um erro/);
  await recusa(daAba('<row r="1"><c r="A1"><f>1+1</f></c></row>'), /sem o resultado guardado/);
});

test('células mescladas: o valor fica na primeira, e o que estava por baixo sai com aviso', async () => {
  const t = await daAba('<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1"><v>9</v></c></row><row r="2"><c r="A2"><v>1</v></c><c r="B2"><v>2</v></c></row><row r="3"><c r="A3"><v>8</v></c><c r="B3"><v>3</v></c></row>',
    { textos: ['Ensaio'], depois: '<mergeCells count="2"><mergeCell ref="A1:B1"/><mergeCell ref="A2:A3"/></mergeCells>' });
  assert.equal(t.texto, 'Ensaio\t\n1\t2\n\t3');
  aviso(t, /mescladas \(A1:B1, A2:A3\)/);
  aviso(t, /por baixo.*B1, A3/);
});

test('linhas e colunas escondidas entram, com aviso; a escondida sem dados não incomoda', async () => {
  const t = await daAba('<row r="1"><c r="A1"><v>1</v></c><c r="B1"><v>2</v></c></row><row r="2" hidden="1"><c r="A2"><v>3</v></c><c r="B2"><v>4</v></c></row><row r="3" hidden="1"/>',
    { antes: '<cols><col min="2" max="2" hidden="1"/><col min="5" max="16384" hidden="true"/></cols>' });
  assert.equal(t.texto, '1\t2\n3\t4');
  aviso(t, /1 linha escondida na planilha entrou na tabela: 2\./);
  aviso(t, /1 coluna escondida na planilha entrou na tabela: B\./);
  assert.deepEqual(t.escondidas, { linhas: 1, colunas: 1 });
  assert.deepEqual((await daAba('<row r="1"><c r="A1"><v>1</v></c></row>')).escondidas, { linhas: 0, colunas: 0 });
});

test('com a escolha, as escondidas ficam de fora, com os avisos delas, e as outras não mudam de lugar', async () => {
  const bytes = planilha([{ nome: 'Dados', xml: folha('<row r="1"><c r="A1"><v>1</v></c><c r="B1"><v>2</v></c><c r="C1"><v>3</v></c></row><row r="2" hidden="1"><c r="A2"><f>1</f><v>4</v></c><c r="C2" t="s"><v>0</v></c></row><row r="3"><c r="A3"><v>7</v></c><c r="B3"><f>1</f><v>8</v></c><c r="C3"><v>9.5</v></c></row>',
    '', '<cols><col min="2" max="2" hidden="1"/></cols>') }], { textos: ['1.234'] });
  const p = await abrirPlanilha(bytes), t = await p.lerAba(0, undefined, true);
  assert.deepEqual([t.texto, t.pergunta, t.escondidas], ['1\t\t3\n\t\t\n7\t\t9,5', null, { linhas: 1, colunas: 1 }]); // o 1.234 da linha escondida não pergunta nada
  assert.deepEqual(t.avisos, ['1 linha escondida na planilha ficou de fora: 2.', '1 coluna escondida na planilha ficou de fora: B.']);
  assert.deepEqual(tabela(t).linhas.map((l) => l.linha), [1, 3]);
  const com = await p.lerAba(0, '.');
  assert.deepEqual([com.texto, com.escondidas], ['1\t2\t3\n4\t\t1.234\n7\t8\t9.5', { linhas: 1, colunas: 1 }]);
  const so = await abrirPlanilha(planilha([{ nome: 'Dados', xml: folha('<row r="1" hidden="1"><c r="A1"><v>1</v></c></row>') }]));
  assert.equal((await so.lerAba(0)).texto, '1');
  await recusa(so.lerAba(0, undefined, true), /só tem dados em linhas ou colunas escondidas/);
});

test('a linha do texto é a da planilha, as colunas vazias da esquerda saem, e célula sem endereço segue a anterior', async () => {
  const t = await daAba('<row r="4"><c r="C4"><v>1</v></c><c><v>2</v></c></row><row><c r="C5" s="0"/><c r="D5"><v>4</v></c></row>');
  assert.deepEqual([t.texto, t.primeiraColuna], ['\t\n\t\n\t\n1\t2\n\t4', 'C']);
  assert.deepEqual(tabela(t).linhas.map((l) => l.linha), [4, 5]);
  assert.deepEqual((await daAba('<row r="1"><c r="AA1"><v>1</v></c></row>')).primeiraColuna, 'AA');
});

test('uma coluna só: a vírgula é do número, e a unidade de dentro da célula é tratada como no que se cola', async () => {
  const t = await daAba('<row r="1"><c r="A1" t="s"><v>0</v></c></row><row r="2"><c r="A2" t="s"><v>1</v></c></row>', { textos: ['1,5 kN', '2,5 kN'] });
  const l = tabela(t);
  assert.deepEqual([numeros(l), l.colunas[0].unidade], [[['1,5'], ['2,5']], 'kN']);
});

test('verdadeiro, falso e NaN não viram número', async () => {
  const t = await daAba('<row r="1"><c r="A1" t="b"><v>1</v></c><c r="B1" t="b"><v>0</v></c><c r="C1"><v>NaN</v></c><c r="D1"><v>1</v></c></row>');
  assert.equal(t.texto, 'VERDADEIRO\tFALSO\tNaN\t1');
  assert.deepEqual(numeros(tabela(t, { titulos: false })), [[null, null, null, '1']]);
});

test('nomes com prefixo, caminho desde a raiz, UTF-16 e parte sem compressão', async () => {
  const partes = partesDe([{ nome: 'Dados', xml: '<?xml version="1.0"?><x:worksheet xmlns:x="u"><!-- nota --><x:sheetData><x:row r="1"><x:c r="A1"><x:v><![CDATA[1.5]]></x:v></x:c></x:row></x:sheetData><x:extLst><x:ext><x:c r="B1"><x:v>9</x:v></x:c></x:ext></x:extLst></x:worksheet>' }]);
  partes['xl/_rels/workbook.xml.rels'] = partes['xl/_rels/workbook.xml.rels'].replace('Target="worksheets/', 'Target="/xl/worksheets/');
  assert.equal((await ler(zipar(partes, { semCompressao: true }))).texto, '1,5');
  partes['xl/worksheets/sheet1.xml'] = Buffer.from('\ufeff' + partes['xl/worksheets/sheet1.xml'], 'utf16le');
  assert.equal((await ler(zipar(partes))).texto, '1,5');
});

test('o arquivo com macro abre, com aviso, e a macro nem é aberta', async () => {
  const partes = partesDe([{ nome: 'Dados', xml: folha('<row r="1"><c r="A1"><v>1</v></c></row>') }]);
  partes['xl/vbaProject.bin'] = 'x';
  const p = await abrirPlanilha(zipar(partes, { trocarSoma: 'xl/vbaProject.bin' })); // com a soma errada, abrir a parte daria erro
  assert.match(p.avisos[0], /macros/);
  assert.equal((await p.lerAba(0)).texto, '1');
});

test('recusas do arquivo: senha, .xls, .xlsb, .ods, Word, outro formato, vazio e grande', async () => {
  const boa = [{ nome: 'Dados', xml: folha(DUAS) }];
  await recusa(abrirPlanilha(antigo('EncryptedPackage')), /tem senha\. Tire a senha/);
  await recusa(abrirPlanilha(zipar(partesDe(boa), { comSenha: true })), /tem senha/);
  await recusa(abrirPlanilha(antigo('Workbook')), /formato antigo do Excel \(\.xls\).*salve como \.xlsx/);
  await recusa(abrirPlanilha(zipar({ 'xl/workbook.bin': 'x' })), /\.xlsb/);
  await recusa(abrirPlanilha(zipar({ mimetype: 'x', 'content.xml': '<a/>' })), /\.ods/);
  await recusa(abrirPlanilha(zipar({ '_rels/.rels': partesDe(boa)['_rels/.rels'].replace('xl/workbook.xml', 'word/document.xml'), 'word/document.xml': '<w:document/>' })), /não é uma planilha/);
  await recusa(abrirPlanilha(zipar({ 'foto.txt': 'oi' })), /não é uma planilha/);
  await recusa(abrirPlanilha(new TextEncoder().encode('a;b\n1;2')), /não é uma planilha/);
  await recusa(abrirPlanilha(new Uint8Array(0)), /vazio/);
  await recusa(abrirPlanilha(new Uint8Array(MAX_BYTES + 1)), /o limite é 5,0 MB/);
  await recusa(abrirPlanilha(planilha([{ nome: 'G', tipo: 'chartsheet', xml: '<chartsheet/>' }])), /nenhuma aba com células/);
});

test('arquivo cortado em qualquer ponto é recusado, sem travar e sem erro solto', async () => {
  const inteiro = planilha([{ nome: 'Dados', xml: folha(DUAS) }], { textos: TITULOS });
  for (let n = 2; n < inteiro.length; n += 7) await recusa(ler(inteiro.subarray(0, n)), /cortado ou estragado/);
});

test('byte trocado em qualquer ponto: ou a leitura sai igual, ou o arquivo é recusado', async () => {
  const inteiro = planilha([{ nome: 'Dados', xml: folha(DUAS) }], { textos: TITULOS }), certo = (await ler(inteiro)).texto;
  let recusados = 0;
  for (let n = 0; n < inteiro.length; n++) {
    const ruim = Uint8Array.from(inteiro);
    ruim[n] ^= 0x15;
    try { assert.equal((await ler(ruim)).texto, certo, `byte ${n}`); } catch (e) { assert.equal(e.name, 'TabelaRecusada', `byte ${n}: ${e.stack}`); recusados++; }
  }
  assert.ok(recusados > inteiro.length / 3);
});

test('o zip64 é recusado com a saída, pela contagem ou pelo lugar da lista', async () => {
  const boa = planilha([{ nome: 'Dados', xml: folha(DUAS) }], { textos: TITULOS });
  for (const [onde, bytes] of [[12, 2], [6, 4]]) await recusa(abrirPlanilha(boa.map((x, k) => (k >= boa.length - onde && k < boa.length - onde + bytes ? 0xff : x))), /zip64.*salve de novo/);
});

test('os avisos em outra língua usam o decimal, o milhar e o plural dela', () => {
  const cat = (id) => JSON.parse(readFileSync(new URL(`../../idiomas/${id}/tela.json`, import.meta.url), 'utf8'));
  const campos = { n: 2, celula: 'B2', curto: { numero: '0,29' }, guardado: { numero: '0,28999999999999998' } };
  assert.equal(criarT({ en: cat('en') }, 'en')('planilha.aviso.encurtados', campos), '2 numbers were shortened without changing their value: B2 came as 0.29, and the spreadsheet stores 0.28999999999999998.');
  assert.match(criarT({ ru: cat('ru') }, 'ru')('planilha.aviso.encurtados', campos), /^2 числа сокращены/);
});

test('XML malfeito e referências que não existem são recusados', async () => {
  const una = '<row r="1"><c r="A1"><v>1</v></c></row>';
  for (const xml of ['', 'x', '<worksheet>', '<worksheet></sheet>', '<worksheet/><worksheet/>', '<worksheet a=1/>', '<worksheet><sheetData', folha('<row r="1"><c r="A1"><v>1&nada;</v></c></row>'),
    folha('<row r="1"><c r="A1"><v>1&#0;</v></c></row>'), folha('<row r="1"><c r="A9"><v>1</v></c></row>'), folha('<row r="0"><c><v>1</v></c></row>'), folha('<row r="1"><c r="ZZZ1"><v>1</v></c></row>'),
    folha('<row r="1"><c r="A1" t="s"><v>5</v></c></row>'), folha('<row r="1"><c r="A1" t="zz"><v>5</v></c></row>'), folha(una + una), '<outra/>']) {
    await recusa(ler(planilha([{ nome: 'Dados', xml }])), /cortado ou estragado/);
  }
  const partes = partesDe([{ nome: 'Dados', xml: folha(una) }]);
  delete partes['xl/worksheets/sheet1.xml'];
  await recusa(ler(zipar(partes)), /falta xl\/worksheets\/sheet1\.xml/);
});

test('segurança: DOCTYPE e entidades são recusados em qualquer parte', async () => {
  const doc = '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a SYSTEM "file:///c:/segredo.txt"><!ENTITY b "&a;&a;">]>';
  const partes = partesDe([{ nome: 'Dados', xml: folha(DUAS) }], { textos: TITULOS });
  for (const nome of ['_rels/.rels', 'xl/workbook.xml', 'xl/worksheets/sheet1.xml', 'xl/sharedStrings.xml', 'xl/styles.xml']) {
    await recusa(ler(zipar({ ...partes, [nome]: doc + partes[nome] })), /DOCTYPE/);
  }
});

test('segurança: o zip que incha para no limite, mesmo declarando um tamanho pequeno', async () => {
  const partes = partesDe([{ nome: 'Dados', xml: Buffer.alloc(300 * 1024 * 1024, 32) }]);
  const bomba = zipar(partes, { declarar: 10 });
  assert.ok(bomba.length < MAX_BYTES && 300 * 1024 * 1024 > MAX_ABERTO);
  delete partes['xl/worksheets/sheet1.xml'];
  const antes = process.memoryUsage().arrayBuffers;
  await recusa(ler(bomba), /cresce demais ao abrir: passa de 40,0 MB/);
  assert.ok(process.memoryUsage().arrayBuffers - antes < 150 * 1024 * 1024);
});

test('segurança: um texto grande citado em muitas células para no limite', async () => {
  const linhas = Array.from({ length: 3000 }, (_, k) => `<row r="${k + 1}"><c r="A${k + 1}" t="s"><v>0</v></c></row>`).join('');
  await recusa(daAba(linhas, { textos: ['x'.repeat(30_000)] }), /texto demais/);
});

test('segurança: aba ligada a um endereço de fora não é buscada, e o programa não tem como ir à rede', async () => {
  const partes = partesDe([{ nome: 'Dados', xml: folha(DUAS) }]);
  partes['xl/_rels/workbook.xml.rels'] = partes['xl/_rels/workbook.xml.rels'].replace('Target="worksheets/sheet1.xml"', 'Target="http://exemplo.invalid/a.xml" TargetMode="External"');
  await recusa(ler(zipar(partes)), /estragado/);
  const codigo = readFileSync(new URL('../src/folha/planilhaXlsx.ts', import.meta.url), 'utf8').replace(/\/\/.*$/gm, '');
  assert.doesNotMatch(codigo, /\bfetch\b|XMLHttpRequest|WebSocket|DOMParser|innerHTML|\beval\b|new Function|\bimport\(/);
});

test('limites: colunas demais, linha longe demais, e mescla do tamanho da planilha', async () => {
  await recusa(daAba('<row r="1"><c r="B1"><v>1</v></c><c r="AZ1"><v>1</v></c></row>'), /tem 51 colunas, de B a AZ; o limite é 50/);
  await recusa(daAba('<row r="1048576"><c r="A1048576"><v>1</v></c></row>'), /depois da linha 100\.000 \(célula A1048576\)/);
  const muitas = '<mergeCells>' + '<mergeCell ref="A1:XFD1048576"/>'.repeat(50_000) + '</mergeCells>', inicio = performance.now();
  assert.equal((await daAba('<row r="1"><c r="A1"><v>1</v></c><c r="B1"><v>2</v></c></row>', { depois: muitas })).texto, '1');
  assert.ok(performance.now() - inicio < 5000);
});

test('tabela grande: 100.000 linhas em tempo razoável', async () => {
  const linhas = Array.from({ length: 100_000 }, (_, k) => `<row r="${k + 1}"><c r="A${k + 1}"><v>${k}</v></c><c r="B${k + 1}"><v>${k}.25</v></c></row>`).join('');
  const bytes = planilha([{ nome: 'Dados', xml: folha(linhas) }]), inicio = performance.now();
  const t = await ler(bytes);
  assert.ok(t.texto.endsWith('\n99999\t99999,25'));
  assert.ok(performance.now() - inicio < 15_000);
});

test('a unidade que é só formato: o aviso traz todas as células, ou as seis primeiras e quantas faltam', async () => {
  const estilos = { formatos: { 170: '0.0" kN"', 171: '0.0" m"', 172: '0.0" a"', 173: '0.0" b"', 174: '0.0" c"' }, usados: [170, 171, 172, 173, 174] };
  const linhas = (n, cols) => Array.from({ length: n }, (_, i) => `<row r="${i + 1}">${[...cols].map((c, s) => `<c r="${c}${i + 1}" s="${s}"><v>${i + 1}</v></c>`).join('')}</row>`).join('');
  const de = async (n, cols) => (await daAba(linhas(n, cols), { estilos })).avisos.filter((a) => /formato da célula/.test(a)).map((a) => a.split(' é do')[0]);
  assert.deepEqual(await de(3, 'AB'), ['"kN" (A1, A2, A3)', '"m" (B1, B2, B3)']);
  assert.deepEqual(await de(9, 'A'), ['"kN" (A1, A2, A3, A4, A5, A6 e mais 3)']); // 9 células: 6 + 3
  assert.deepEqual(await de(1, 'ABCDE'), ['"kN" (A1)', '"m" (B1)', '"a" (C1)', '"b, c" (D1, E1)']); // cinco textos: três avisos e um com o resto
});

test('formato de número feito para travar: o tempo cresce com o tamanho, e o mesmo formato em muitas células se lê uma vez', async () => {
  const lida = async (codigo, vezes = 1) => {
    const inicio = performance.now();
    const t = await daAba('<row r="1"><c r="A1" s="1"><v>1.5</v></c><c r="B1" s="1"><v>2</v></c></row>', { estilos: { formatos: { 170: codigo }, usados: [0, ...Array(vezes).fill(170)] } });
    return [t.texto, performance.now() - inicio];
  };
  // antes: 160 mil sinais, 15 s; 600 mil, 54 s
  for (const codigo of ['['.repeat(600_000), '[a'.repeat(300_000), '"'.repeat(599_999), '[h'.repeat(300_000), '\\'.repeat(600_000), '_['.repeat(300_000)]) {
    const inicio = performance.now(); await lida(codigo).catch((e) => assert.match(e.message, /datas ou horas/)); const ms = performance.now() - inicio; assert.ok(ms < 4000, `${codigo.slice(0, 4)}…: ${Math.round(ms)} ms`);
  }
  const [texto, ms] = await lida(`${'[Red]'.repeat(30_000)}0.0`, 20_000);
  assert.ok(ms < 4000, `20 mil estilos: ${Math.round(ms)} ms`); assert.equal(texto, '1,5\t2');
});
