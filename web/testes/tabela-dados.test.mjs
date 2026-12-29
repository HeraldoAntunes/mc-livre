// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Tabela de dados (src/folha/tabelaDados.ts): CSV e o que se cola da planilha. O que estes testes seguram: nenhum
// número muda de valor calado, o que tem duas leituras vira pergunta, e o que não serve é recusado com a linha.
import test from 'node:test';
import assert from 'node:assert/strict';
import { decodificar, partir, examinar, converter, lerTabela, montarSaida, problemaDoNome, pareceTabela, nomeLatex, unidadeConhecida,
  unidadeParaMatriz, MAX_FORMULA } from '../src/folha/tabelaDados.ts';

const numeros = (l) => l.linhas.map((r) => r.celulas.map((c) => c.numero));
const saida = (l, mais = {}) => montarSaida(l, { como: 'vetores', colunas: l.colunas, ...mais });
const tab = (...linhas) => linhas.join('\r\n');

test('planilha em português: tabulação e vírgula decimal, com título e unidade', () => {
  const l = lerTabela(tab('Tempo (s)\tTensão [V]', '0\t1,5', '0,5\t2,25', '1\t-3', ''));
  assert.deepEqual([l.separador, l.decimal, l.titulos, l.perguntas.length], ['\t', ',', true, 0]);
  assert.deepEqual(numeros(l), [['0', '1,5'], ['0,5', '2,25'], ['1', '-3']]);
  assert.deepEqual(l.colunas.map((c) => [c.nome, c.unidade]), [['Tempo', 's'], ['Tensão', 'V']]);
  const s = saida(l);
  assert.equal(s.recusa, null);
  assert.equal(s.formulas[0].latex, 'Tempo:=\\begin{bmatrix}0\\\\0{,}5\\\\1\\end{bmatrix}\\left\\lbrack \\mathrm{s}\\right\\rbrack ');
  assert.equal(s.formulas[0].legenda, ''); // o título já está dito no nome e na unidade
  assert.equal(saida(lerTabela('Tensão de saída (V)\n1\n2')).formulas[0].legenda, 'Tensão de saída (V)');
});

test('CSV com ponto e vírgula e com vírgula, ponto decimal, notação científica', () => {
  assert.deepEqual(numeros(lerTabela('t;V\n1,5;2\n2,5;3\n')), [['1,5', '2'], ['2,5', '3']]);
  assert.deepEqual(numeros(lerTabela('t,V\n1.5,2e-3\n2.5,-3.25E+04\n')), [['1,5', '2e-3'], ['2,5', '-3,25e04']]);
  assert.deepEqual(numeros(lerTabela('sep=;\n1,5;2\n')), [['1,5', '2']]);
  assert.equal(lerTabela('sep=;\n1,5;2\n').linhas[0].linha, 2); // a linha é a do arquivo
});

test('1.234 sem mais nada na tabela é pergunta, com as duas leituras escritas', () => {
  const l = lerTabela('1\t1.234\n2\t5.678');
  assert.equal(l.perguntas[0].sobre, 'decimal');
  assert.deepEqual(l.perguntas[0].opcoes.map((o) => o.rotulo), ['Vírgula decimal: 1.234 é 1234', 'Ponto decimal: 1.234 é 1,234']);
  const s = saida(l);
  assert.match(s.recusa, /Responda/);
  assert.equal(s.formulas.length, 0);
  assert.deepEqual(numeros(lerTabela('1\t1.234\n2\t5.678', { decimal: ',' })), [['1', '1234'], ['2', '5678']]);
  assert.deepEqual(numeros(lerTabela('1\t1.234\n2\t5.678', { decimal: '.' })), [['1', '1,234'], ['2', '5,678']]);
  assert.equal(lerTabela('1;1,234\n2;5,678').perguntas[0].sobre, 'decimal'); // o mesmo com a vírgula
});

test('outra célula resolve o 1.234, e o programa diz qual', () => {
  const l = lerTabela('a;b\n1.234;2,5\n2.000;3,5');
  assert.deepEqual(numeros(l), [['1234', '2,5'], ['2000', '3,5']]);
  assert.ok(l.avisos.some((a) => a.includes('1.234 (linha 2) foi lido como 1234, porque 2,5 (linha 2) usa vírgula decimal')), l.avisos.join());
  assert.ok(l.avisos.some((a) => a.startsWith('2 números com separador de milhar')));
  assert.deepEqual(numeros(lerTabela('1.234;0.5')), [['1,234', '0,5']]);
});

test('vírgula e ponto decimais na mesma tabela: pergunta, e a escolha recusa a outra com a linha', () => {
  const l = lerTabela('1,5\t2\n2.5\t3');
  assert.match(l.perguntas[0].texto, /linha 1 usa vírgula decimal \(1,5\) e a linha 2 usa ponto \(2\.5\)/);
  const s = saida(lerTabela('1,5\t2\n2.5\t3', { decimal: ',' }));
  assert.match(s.recusa, /^Linha 2, coluna 1: "2\.5" não é número com vírgula decimal/);
});

test('milhar e decimal juntos, nas duas convenções', () => {
  assert.equal(converter('1.234.567,89', ',').numero, '1234567,89');
  assert.equal(converter('1,234,567.89', '.').numero, '1234567,89');
  assert.equal(converter('1.234.567', ',').numero, '1234567');
  for (const [t, prova] of [['1.234.567', ','], ['1,234,567', '.'], ['0.123', '.'], ['1234,567', ','], ['1.23', '.'], ['.5', '.'], ['5,', ','], ['1.234e5', '.'], ['12', null]]) {
    assert.equal(examinar(t).prova, prova, t);
  }
  for (const t of ['1.23,4,5', '1.2345,6', '12.34.56,7']) assert.equal(converter(t, ',').numero, null, t);
});

test('os algarismos não passam por ponto flutuante', () => {
  assert.equal(converter('0,1000000000000000055511151231257827', ',').numero, '0,1000000000000000055511151231257827');
  assert.equal(converter('123456789012345678901', null).numero, '123456789012345678901');
  assert.equal(converter('\u22125,0', ',').numero, '-5,0');
  assert.equal(converter('007', null).numero, '7');
  assert.equal(converter('0,50', ',').numero, '0,50');
  assert.equal(converter('1e99999', null).numero, null); // não vai para o motor um número de cem mil algarismos
});

test('célula vazia, texto, data, porcentagem e erro da planilha: recusa com a linha; pular tira a linha inteira', () => {
  const texto = 'x;y\n1;2\n2;\n3;abc\n4;01/02/2025\n5;12%\n6;#N/D\n7;10:30\n8;12 V\n9;12 34\n10;20';
  const l = lerTabela(texto);
  const s = saida(l);
  assert.match(s.recusa, /^Linha 3, coluna 2: célula vazia\. E mais 7 células\./);
  assert.deepEqual(s.problemas.map((p) => p.linha), [3, 4, 5, 6, 7, 8, 9, 10]);
  assert.match(s.problemas[1].texto, /é texto/);
  assert.match(s.problemas[2].texto, /data/);
  assert.match(s.problemas[3].texto, /porcentagem/);
  assert.match(s.problemas[4].texto, /planilha/);
  assert.match(s.problemas[5].texto, /hora/);
  assert.match(s.problemas[6].texto, /mistura número e texto/);
  assert.match(s.problemas[7].texto, /espaço no meio/);
  const p = saida(l, { pularRuins: true });
  assert.equal(p.recusa, null);
  assert.deepEqual(p.puladas, [3, 4, 5, 6, 7, 8, 9, 10]);
  assert.ok(p.formulas[0].latex.includes('1\\\\10') && p.formulas[1].latex.includes('2\\\\20')); // o par não se desfaz
});

test('datas de vários jeitos não viram número', () => {
  for (const t of ['1/5', '2026-12-22', '12.05.2026', '22/12/26 10:30', 'jan/26', '1-mar', '5 de maio de 2026', '10:30:05', '3:15 pm']) {
    assert.equal(examinar(t).numero, false, t);
    assert.match(examinar(t).motivo, /data ou hora/, t);
  }
});

test('coluna só de texto fica de fora com aviso, e não derruba as outras', () => {
  const l = lerTabela('amostra;massa (g)\nA;1,5\nB;2,5');
  assert.deepEqual(l.colunas.map((c) => c.usar), [false, true]);
  assert.ok(l.avisos.some((a) => a.includes('coluna 1 (amostra)')));
  assert.equal(saida(l).formulas.length, 1);
});

test('título com número no meio é pergunta (2024 pode ser título ou dado)', () => {
  const l = lerTabela('Nome;2024\nA;1,2\nB;1,3');
  assert.equal(l.perguntas[0].sobre, 'titulos');
  assert.equal(lerTabela('Nome;2024\nA;1,2', { titulos: false }).linhas.length, 2);
  assert.equal(lerTabela('Nome;2024\nA;1,2', { titulos: true }).linhas.length, 1);
});

test('uma vírgula só por linha: separa colunas ou é decimal? pergunta', () => {
  const l = lerTabela('1,5\n2,5\n3');
  assert.equal(l.perguntas[0].sobre, 'separador');
  assert.deepEqual(numeros(lerTabela('1,5\n2,5\n3', { separador: 'nenhum' })), [['1,5'], ['2,5'], ['3']]);
  assert.deepEqual(numeros(lerTabela('1,5\n2,5', { separador: ',' })), [['1', '5'], ['2', '5']]);
  assert.equal(lerTabela('t,V\n1,5\n2,5').perguntas.length, 0); // o título já separa
});

test('vírgula de separador e de decimal ao mesmo tempo: recusa e ensina', () => {
  assert.throws(() => lerTabela('t,V\n1,5,2,5\n2,5,3,5'), /Linha 2: tem 4 células, e o título tem 2\. Se os números usam vírgula decimal/);
  assert.throws(() => lerTabela('t,V\n1,2\n2,3\n3,4,5'), /Linha 4: tem 3 células, e as outras têm 2/);
});

test('aspas: separador, aspa e quebra de linha dentro da célula; aspa que não fecha', () => {
  assert.deepEqual(partir('"a;b";"c""d"\n"x\ny";2\n3;4', ';'), [
    { linha: 1, celulas: ['a;b', 'c"d'] }, { linha: 2, celulas: ['x\ny', '2'] }, { linha: 4, celulas: ['3', '4'] }]);
  assert.deepEqual(numeros(lerTabela('"1,5","2,5"\n"3,5","4,5"')), [['1,5', '2,5'], ['3,5', '4,5']]);
  assert.throws(() => partir('1;"abc\n2;3', ';'), /Linha 1: abre aspas e não fecha/);
  assert.throws(() => partir('1;2\n"a"b;3', ';'), /Linha 2: há texto depois das aspas/);
  assert.deepEqual(partir('1;"2";', ';'), [{ linha: 1, celulas: ['1', '2', ''] }]);
});

test('codificações: UTF-8 com e sem marca, Windows-1252, UTF-16; pasta do Excel e arquivo binário recusados', () => {
  const t = 'Tensão;θ\n1;2';
  assert.equal(decodificar(new TextEncoder().encode(t)).texto, t);
  assert.equal(lerTabela(decodificar(new Uint8Array([0xef, 0xbb, 0xbf, ...new TextEncoder().encode(t)])).texto).colunas[0].titulo, 'Tensão');
  const latin = Uint8Array.from([...'Tens\u00e3o (\u00b0C);V\n1;2'].map((c) => c.charCodeAt(0)));
  assert.deepEqual([decodificar(latin).codificacao, lerTabela(decodificar(latin).texto).colunas[0].titulo], ['Windows-1252', 'Tensão (°C)']);
  const u16 = new Uint8Array([0xff, 0xfe, ...Buffer.from('a\tb\n1\t2', 'utf16le')]);
  assert.deepEqual(numeros(lerTabela(decodificar(u16).texto)), [['1', '2']]);
  assert.throws(() => decodificar(new Uint8Array([0x50, 0x4b, 3, 4])), /pasta do Excel/);
  assert.throws(() => decodificar(new Uint8Array([0xd0, 0xcf, 0x11, 0xe0])), /pasta do Excel/);
  assert.throws(() => decodificar(new Uint8Array([1, 0, 2])), /não é um CSV/);
  assert.throws(() => decodificar(new Uint8Array(0)), /vazio/);
  assert.throws(() => decodificar(new Uint8Array(6 * 1024 * 1024)), /6,0 MB; o limite é 5,0 MB/);
});

test('planilha grande: a coluna que não cabe é recusada com o trecho que cabe, e o trecho funciona', () => {
  const texto = Array.from({ length: 5000 }, (_, k) => `${k},5\t${k * 2}`).join('\n');
  const s = saida(lerTabela(texto));
  assert.match(s.recusa, /5\.000 linhas não cabem numa fórmula\. Escolha um trecho de até ([\d.]+) linhas/);
  const cabem = Number(/até ([\d.]+) linhas/.exec(s.recusa)[1].replace('.', ''));
  assert.equal(saida(lerTabela(texto, { de: 1, ate: cabem })).recusa, null);
  assert.equal(lerTabela(texto, { de: 11, ate: 20 }).linhas[0].linha, 11);
  assert.ok(MAX_FORMULA <= 10_000);
  assert.throws(() => lerTabela(Array(100_002).fill('1;2').join('\n')), /mais de 100\.000 linhas/);
});

test('linhas em branco e colunas vazias do fim não contam; a do meio é avisada', () => {
  const l = lerTabela('1;2;;\n\n3;4;;\n;;;\n');
  assert.deepEqual(numeros(l), [['1', '2'], ['3', '4']]);
  assert.ok(l.avisos.some((a) => a.includes('1 linha em branco fora da conta: 2')));
  assert.throws(() => lerTabela(' \n '), /Não há dados/);
  assert.throws(() => lerTabela('Tempo;Tensão'), /só tem a linha do título/);
});

test('matriz, nomes e unidades', () => {
  const l = lerTabela('1;2\n3;4');
  const s = saida(l, { como: 'matriz', nomeDaMatriz: 'M', unidadeDaMatriz: 'kN/m^2' });
  assert.equal(s.formulas[0].latex, 'M:=\\begin{bmatrix}1&2\\\\3&4\\end{bmatrix}\\left\\lbrack \\mathrm{kN/m^2}\\right\\rbrack ');
  assert.deepEqual(l.colunas.map((c) => c.nome), ['x', 'y']);
  assert.deepEqual(lerTabela('T / K;V_out (mV);V_out;e;tensão de saída\n1;2;3;4;5').colunas.map((c) => [c.nome, c.unidade]),
    [['T', 'K'], ['V_out', 'mV'], ['V_2', ''], ['y_3', ''], ['tensão', '']]);
  for (const n of ['', '2x', 'a b', 'e', 'π', 'a_b_c', 'a-b']) assert.ok(problemaDoNome(n), n);
  for (const n of ['x', 'V_out', 'tensão', 'θ_1', 'R2']) assert.equal(problemaDoNome(n), null, n);
  assert.ok(problemaDoNome('media', new Set(['media'])));
  assert.equal(nomeLatex('θ_max'), '\\theta_{max}');
  const dois = saida(l, { colunas: l.colunas.map((c) => ({ ...c, nome: 'x' })) });
  assert.match(dois.recusa, /Coluna 2: "x" está em duas colunas/);
  const u = new Set(['m', 's', 'V', 'Pa']);
  assert.ok(unidadeConhecida('m/s^2', u) && unidadeConhecida('kPa', u) && !unidadeConhecida('médio', u));
});

test('o que se cola parece tabela?', () => {
  assert.ok(pareceTabela('1\t2\n3\t4') && pareceTabela('1,5\n2,5') && pareceTabela('t\tV\n1\t2'));
  assert.ok(!pareceTabela('texto comum com 2 linhas\ne mais outra') && !pareceTabela('12,5') && !pareceTabela('a\tb'));
});

test('uma coluna em que a vírgula é do número vira pergunta, com as duas leituras escritas', () => {
  const texto = '1,234.50\n2,345.75\n3,456.10';
  const l = lerTabela(texto);
  assert.equal(l.perguntas[0].sobre, 'separador');
  assert.deepEqual(l.perguntas[0].opcoes, [{ valor: 'nenhum', rotulo: 'Uma coluna: 1234,50' }, { valor: ',', rotulo: '2 colunas: 1 e 234,50' }]);
  assert.match(saida(l).recusa, /Responda/);
  assert.deepEqual(numeros(lerTabela(texto, { separador: 'nenhum' })), [['1234,50'], ['2345,75'], ['3456,10']]);
  assert.deepEqual(numeros(lerTabela(texto, { separador: ',' })), [['1', '234,50'], ['2', '345,75'], ['3', '456,10']]);
  const casos = [['1,234,567.89\n2,345,678.90', '1234567,89', '3 colunas: 1, 234 e 567,89'], ['-1,234.50\n2,000.00', '-1234,50', '2 colunas: -1 e 234,50'], ['1,234.50\n2,345.75\n999.90', '1234,50', '2 colunas: 1 e 234,50'],
    ['1.234,50\n2.345,75', '1234,50', null], ['1,5\n2,25', '1,5', '2 colunas: 1 e 5'], ['1,234\n5,678', '1,234', '2 colunas: 1 e 234'], ['1.234,5\n12,75\n3', '1234,5', null], ['1,234.50\r\n2,345.75\r\n', '1234,50', null]];
  for (const [t, uma, colunas] of casos) {
    const p = lerTabela(t).perguntas.find((x) => x.sobre === 'separador');
    assert.ok(p, t);
    assert.equal(p.opcoes[0].rotulo, `Uma coluna: ${uma}`, t);
    if (colunas) assert.equal(p.opcoes[1].rotulo, colunas, t);
  }
});

test('com moeda, com título ou com duas colunas de verdade', () => {
  assert.deepEqual(numeros(lerTabela('1,234.50\n999.90\n12')), [['1234,50'], ['999,90'], ['12']]); // a maioria sem vírgula: uma coluna
  for (const t of ['R$ 1.234,50\nR$ 2.345,75', '$1,234.50\n$2,345.75', 'US$ 1,234.50\nUS$ 2,345.75', '-R$ 5,00\nR$ 6,00', '1.234,50 €\n2.345,75 €', "1'234,50\n2'000,75"]) { // antes, a parte depois da vírgula entrava sozinha
    assert.equal(lerTabela(t).perguntas[0]?.sobre, 'separador', t);
    const s = saida(lerTabela(t, { separador: 'nenhum' }));
    assert.ok(s.recusa, t);
    assert.equal(s.formulas.length, 0, t);
  }
  const l = lerTabela('Preço (R$)\n1,234.50\n2,345.75'); // o título de uma coluna decide
  assert.deepEqual([l.perguntas.length, numeros(l)], [0, [['1234,50'], ['2345,75']]]);
  assert.deepEqual(numeros(lerTabela('Tensão (V)\n1,5\n2,25')), [['1,5'], ['2,25']]);
  for (const t of ['1.5,2e-3\n2.5,3', 't,V\n1.5,2\n2.5,3', '1,2,3\n4,5,6', '1;1,234.50\n2;2,345.75', '1\t1,234.50\n2\t2,345.75']) assert.deepEqual(lerTabela(t).perguntas.filter((p) => p.sobre === 'separador'), [], t);
  assert.deepEqual(numeros(lerTabela('"1,234.50","2"\n"3,456.10","4"')), [['1234,50', '2'], ['3456,10', '4']]); // CSV americano de verdade: aspas no número
});

test('coluna única com % ou unidade: a vírgula é do número', () => {
  const uma = (t) => { const l = lerTabela(t); return [l.separador, l.colunas.map((c) => c.unidade), l.linhas.map((x) => x.celulas.map((c) => c.numero)), l.perguntas.length]; };
  assert.deepEqual(uma('1,5%\n2,5%\n3,1%'), [null, ['%'], [['1,5'], ['2,5'], ['3,1']], 0]);
  assert.deepEqual(uma('1,5 V\n2,5 V'), [null, ['V'], [['1,5'], ['2,5']], 0]);
  assert.deepEqual(uma('Tensão\n1,5 V\n-2,5 V'), [null, ['V'], [['1,5'], ['-2,5']], 0]);
  assert.deepEqual(uma('Carga (kN/m)\n1,5 kN/m\n7 kN/m'), [null, ['kN/m'], [['1,5'], ['7']], 0]);
  assert.deepEqual(uma('1,5 [V]\n2,5 [V]')[1], ['V']);
  assert.deepEqual(uma('1.234,5 kg\n2,5 kg')[2], [['1234,5'], ['2,5']]);
  assert.equal(lerTabela('1,234 V\n2,345 V').perguntas[0].sobre, 'decimal'); // duas leituras: pergunta
  assert.throws(() => lerTabela('1,5 V\n2,5 A'), /unidade é A.*é V/);
  assert.throws(() => lerTabela('Corrente (A)\n1,5 V\n2,5 V'), /título diz A/);
  assert.deepEqual(lerTabela('1,2,3\n4,5,6').linhas[0].celulas.map((c) => c.numero), ['1', '2', '3']); // colunas de verdade continuam
  assert.equal(lerTabela('10%,20%\n30%,40%').separador, ',');
});

test('milhar com espaço, a escrita do Inmetro', () => {
  const l = (t) => lerTabela(t).linhas.map((x) => x.celulas.map((c) => c.numero));
  assert.deepEqual(l('12 500\n1 234 567,89\n-2 000'), [['12500'], ['1234567,89'], ['-2000']]);
  assert.deepEqual(l('12 500\t3,5\n1 000\t4,5'), [['12500', '3,5'], ['1000', '4,5']]);
  assert.deepEqual(l('12\u202f500 N\n1 500,5 N'), [['12500'], ['1500,5']]);
  assert.equal(lerTabela('1 234,50\n2 000,75').perguntas[0].sobre, 'separador');
  assert.deepEqual(lerTabela('1 234,50\n2 000,75', { separador: 'nenhum' }).linhas.map((x) => x.celulas[0].numero), ['1234,50', '2000,75']);
  assert.match(lerTabela('1\n2 3\n4').linhas[1].celulas[0].motivo, /espaço no meio/);
  assert.match(lerTabela('1\n12 50\n4').linhas[1].celulas[0].motivo, /espaço no meio/);
});

// ---------- o que vem depois do número ----------

const CATALOGO = new Set(['%', 'V', 'A', 'N', 'm', 's', 'g', 'kg', 'L', 'h', 'K', 'J', 'F', '°', 'Ω', '°C', 'mi', 'Pa']);
const lida = (t, escolhas = {}) => lerTabela(t, escolhas, [], CATALOGO);

test('notação científica é número, nunca unidade: uma coluna, como o Excel em português copia', () => {
  for (const u of [new Set(), CATALOGO]) {
    const l = lerTabela('Carga\r\n1,50E+03\r\n2,50E+03\r\n3,10E+03\r\n', {}, [], u);
    assert.deepEqual([l.separador, l.perguntas.length, l.colunas[0].unidade, l.avisos], [null, 0, '', []]);
    assert.equal(saida(l).formulas[0].latex, 'Carga:=\\begin{bmatrix}1{,}50e03\\\\2{,}50e03\\\\3{,}10e03\\end{bmatrix}');
  }
  // sem título, a vírgula continua com duas leituras, como em 1,5 e 2,5: pergunta, e o expoente aparece nela
  const l = lida('1,50E+03\n2,50E+03\n3,10E+03');
  assert.deepEqual([l.perguntas[0].sobre, l.perguntas[0].opcoes[0].rotulo], ['separador', 'Uma coluna: 1,50e03']);
  assert.match(saida(l).recusa, /Responda/);
  assert.deepEqual(numeros(lida('1,50E+03\n2,50E+04', { separador: 'nenhum' })), [['1,50e03'], ['2,50e04']]); // era recusado: "a unidade é E+04"
});

test('notação científica: toda escrita, com título e sem ele, misturada com número comum', () => {
  for (const [t, certo] of [['1,50E+03', '1,50e03'], ['1.50E+03', '1,50e03'], ['1,5e3', '1,5e3'], ['2E-3', '2e-3'], ['-1,2E+05', '-1,2e05'], ['1,00E+00', '1,00e00'],
    ['1,5E-6', '1,5e-6'], ['\u22121,5E\u22126'.replace('E\u2212', 'E-'), '-1,5e-6'], ['1,234E+03', '1,234e03']]) {
    for (const [antes, dep] of [['Carga\n', ''], ['Carga 1 (N)\n', ''], ['Carga\n12\n', '\n7']]) {
      const l = lida(antes + t + dep);
      assert.deepEqual([l.perguntas, saida(l).recusa], [[], null], antes + t);
      assert.ok(numeros(l).flat().includes(certo), antes + t);
    }
    assert.ok(numeros(lida(`${t}\n${t}`, { separador: 'nenhum' })).every(([n]) => n === certo), t);
    assert.deepEqual(numeros(lida(`a\tb\n${t}\t7\n12\t${t}`)), [[certo, '7'], ['12', certo]], t); // do Excel, duas colunas
    assert.deepEqual(numeros(lida(`a;b\n${t};7\n12;${t}`)), [[certo, '7'], ['12', certo]], t); // CSV com ponto e vírgula
  }
});

test('notação científica com unidade depois: a potência fica no número, e a unidade vai para a coluna', () => {
  for (const [t, n, u] of [['1,5E+03 V', '1,5e03', 'V'], ['1.5E+03 V', '1,5e03', 'V'], ['2E-3 m', '2e-3', 'm'], ['-1,2E+05N', '-1,2e05', 'N'], ['1,5e3 [kg/m^3]', '1,5e3', 'kg/m^3'], ['1,5E+01%', '1,5e01', '%'],
    ['1,5 m²', '1,5', 'm^2'], ['5 V', '5', 'V'], ['1.5 V', '1,5', 'V']]) {
    for (const titulo of ['', 'Medida\n']) {
      const l = lida(`${titulo}${t}\n${t}`, { unidade: true });
      assert.deepEqual([numeros(l), l.colunas[0].unidade, l.perguntas.length], [[[n], [n]], u, 0], titulo + t);
      assert.ok(l.avisos.some((a) => a.includes(`A unidade ${u} saiu das células e foi para a coluna`)), t);
    }
  }
});

test('o que vem depois do número e não é unidade conhecida é recusado, com o motivo e a saída', () => {
  for (const [t, motivo, sai] of [['3,5 mil', /"mil" muda o valor/, /3,5E\+03/], ['2,5 milhões', /"milhões" muda o valor/, /E\+06/], ['3 mil', /"mil" muda o valor/, /E\+03/], ['R$ 1,5 mil', /"mil" muda o valor/, /E\+03/], ['1,5 mil kN', /"mil" muda o valor/, /E\+03/],
    ['1,5 bilhão', /"bilhão" muda o valor/, /E\+09/], ['1,5k', /não conhece "k"/, /só o número/], ['1,5 rpm', /não conhece "rpm"/, /só o número/], ['2,5 dúzias', /não conhece "dúzias"/, /só o número/],
    ['1,5x10^3', /não conhece "x10\^3"/, /só o número/], ['1,5 R$', /não conhece "R\$"/, /só o número/]]) {
    for (const titulo of ['', 'Carga\n']) assert.throws(() => lida(`${titulo}${t}\n${t}`), (e) => motivo.test(e.message) && sai.test(e.message) && /^Linha \d/.test(e.message), titulo + t);
  }
  // sem o catálogo do motor, o que muda o valor e o dinheiro são recusados do mesmo jeito; o resto fica escrito na coluna, e o motor é quem recusa
  for (const t of ['3,5 mil', '2,5 milhões', '1,5 R$']) assert.throws(() => lerTabela(`${t}\n${t}`), /só o número|E\+0/, t);
  assert.equal(lerTabela('1,5 rpm\n2,5 rpm').colunas[0].unidade, 'rpm');
});

test('a vírgula não corta a célula que tem número e texto: nenhum pedaço entra sozinho', () => {
  for (const t of ['1,5 mil\n2,5 mil\n3', '1,5 V\n2,5\n3,1 V', '1,50E+03\n2,50E+03\nn/d', '1,5 E+03\n2,5 E+03', '1,5E+99999\n2,5E+99999', '1,5 x 10^3\n2,5 x 10^3', '1,5×10³\n2,5×10³', '1,5 ± 0,1\n2,5 ± 0,1',
    '<0,5\n<0,7', '(1,50)\n(2,50)', '1,5 kN máx\n2,5 kN máx', '5\n1,5 V\n2,5 V']) {
    const l = lida(t);
    assert.equal(l.perguntas[0]?.sobre, 'separador', t);
    assert.equal(saida(l).formulas.length, 0, t);
    const uma = saida(lida(t, { separador: 'nenhum' }));
    assert.ok(uma.recusa && !uma.formulas.length, t);
    const comTitulo = saida(lida('Carga\n' + t)); // o título de uma coluna decide a vírgula
    assert.ok(comTitulo.recusa && !comTitulo.formulas.length, t);
  }
  assert.equal(lida('Carga, em N\n1,5 N\n2,5 N').perguntas[0].sobre, 'separador');
  const l = lida('Carga, em N\n1,5 N\n2,5 N', { separador: 'nenhum' });
  assert.deepEqual([numeros(l), l.colunas[0].unidade], [[['1,5'], ['2,5']], 'N']);
  assert.deepEqual(lida('1,2026-12-22\n2,2026-12-23').separador, ','); // número e data: colunas de verdade
  assert.ok(!lida('1,2026-12-22\n2,2026-12-23').perguntas.some((p) => p.sobre === 'separador'));
});

test('com tabulação, o texto ao lado do número é outra coluna, e a célula vazia não some', () => {
  const l = lida('1,5\tsim\n2,5\tnão');
  assert.deepEqual([l.separador, l.colunas.map((c) => c.usar), l.colunas[0].unidade], ['\t', [true, false], '']);
  assert.equal(lida('1,5\tV\n2,5\tV').colunas[0].unidade, 'V');
  const v = lida('5 V\t\n\t5 V', { titulos: false }); // antes, as duas colunas viravam uma
  assert.equal(v.colunas.length, 2);
  assert.ok(saida(v).recusa);
});

test('a coluna que fica de fora por ter número com texto diz o motivo e a saída', () => {
  const l = lida('t\tCusto\n1\t3,5 mil\n2\t2,5 mil');
  assert.deepEqual(l.colunas.map((c) => c.usar), [true, false]);
  assert.ok(l.avisos.some((a) => /coluna 2 \(Custo\).*ficou de fora.*"3,5 mil".*"mil" muda o valor.*3,5E\+03/.test(a)), l.avisos.join());
  assert.match(saida(lida('t\tCusto\n1\t3,5 mil\n2\t2,5')).recusa, /Linha 2, coluna 2: "3,5 mil".*"mil" muda o valor/);
  assert.match(saida(lida('t\tU\n1\t3,5 V\n2\t2,5')).recusa, /"3,5 V" mistura número e texto; deixe só o número/);
});

test('a primeira linha com cara de dado não vira título calada', () => {
  for (const t of ['1,5 V\t2,5 A\n1\t2', 'R$ 1,50\tR$ 2,50\n1\t2', '5 V\n7\n8', '3 mil\t4 mil\n1\t2']) {
    assert.equal(lida(t).perguntas[0]?.sobre, 'titulos', t);
    assert.ok(saida(lida(t)).recusa, t);
  }
  const l = lida('7 dias\t28 dias\n20,5\t30,1'); // título de verdade que começa por número: entra, e o quadro diz
  assert.equal(l.perguntas.length, 0);
  assert.ok(l.avisos.some((a) => /linha 1 \(7 dias; 28 dias\).*título/.test(a)), l.avisos.join());
  assert.deepEqual(lida('1ª medida\t2ª medida\n1,5\t2,5').avisos, []);
});

test('a unidade do título que o programa não conhece: a coluna entra sem ela, e o quadro diz', () => {
  const l = lida('Rotação (rpm)\n1,5\n2,5');
  assert.equal(l.colunas[0].unidade, '');
  assert.ok(l.avisos.some((a) => /"rpm".*sem unidade/.test(a)), l.avisos.join());
  assert.equal(saida(l).formulas[0].legenda, 'Rotação (rpm)');
  assert.ok(lida('Custo (mil R$)\t1\n1,5\t2', { titulos: true }).avisos.some((a) => a.includes('"mil R$"')));
  assert.deepEqual(lida('Tensão (V)\n1,5\n2,5').avisos, []);
});

test('na matriz, a unidade comum das colunas vai junto; as diferentes são ditas', () => {
  const col = (...us) => us.map((unidade, k) => ({ usar: true, nome: `c${k}`, unidade }));
  assert.deepEqual(unidadeParaMatriz(col('%')), { unidade: '%', aviso: null });
  assert.deepEqual(unidadeParaMatriz(col('V', 'V')), { unidade: 'V', aviso: null });
  assert.deepEqual(unidadeParaMatriz(col('', '')), { unidade: '', aviso: null });
  const d = unidadeParaMatriz(col('s', 'V', ''));
  assert.equal(d.unidade, '');
  assert.match(d.aviso, /s, V, sem unidade/);
  assert.equal(unidadeParaMatriz([...col('V'), { usar: false, nome: 'x', unidade: 's' }]).unidade, 'V');
});

// ---------- o ataque de 24/12 ----------

test('o expoente de livro no título, W·m⁻²·K⁻¹, é unidade', () => {
  for (const [titulo, unidade] of [['h (W·m⁻²·K⁻¹)', 'W*m^-2*K^-1'], ['h (W⋅m⁻²⋅K⁻¹)', 'W*m^-2*K^-1'], ['v (m·s⁻¹)', 'm*s^-1'], ['v (m·s−¹)', 'm*s^-1'], ['rho (kg·m⁻³)', 'kg*m^-3'], ['a (m·s⁻²)', 'm*s^-2'], ['A (m²)', 'm^2'], ['A (m⁴)', 'm^4'], ['q (W/m²)', 'W/m^2']]) {
    const l = lerTabela(`${titulo}\n10\n12\n15`, {}, [], new Set([...CATALOGO, 'W']));
    assert.equal(l.colunas[0].unidade, unidade, titulo);
    assert.doesNotMatch(saida(l).formulas[0].latex, /\^-/, titulo); // ^-2 sem chaves deixa o 2 fora do expoente
  }
});

const linhasDe = (l) => numeros(l).map((r) => r.join(' ')).join(' | ');
const sobre = (t, e) => lida(t, e).perguntas.map((p) => p.sobre).join();

test('CSV de vírgula com unidade nos títulos: as colunas não se juntam', () => {
  const l = lida('Tempo (s),Distância (m)\n1,5\n2,9\n3,12');
  assert.deepEqual([l.separador, linhasDe(l), l.colunas.map((c) => [c.nome, c.unidade]), l.perguntas], [',', '1 5 | 2 9 | 3 12', [['Tempo', 's'], ['Distância', 'm']], []]);
  for (const [t, certo] of [['Tempo (s),Massa (kg),Volume (L)\n1,500,700\n2,900,800', '1 500 700 | 2 900 800'], ['Tempo (s),Tensão (V)\n0.5,3.39E-04\n1.0,4.10E-04', '0,5 3,39e-04 | 1,0 4,10e-04'],
    ['Tempo [s],Tensão [V]\n0,2E-3\n1,4E-3', '0 2e-3 | 1 4e-3'], ['"Tempo (s)","Distância (m)"\n1,5\n2,9', '1 5 | 2 9'], ['Tempo (s), Distância (m)\n1,5\n2,9', '1 5 | 2 9'], ['t,V\n1,5\n2,5', '1 5 | 2 5'],
    ['Carga (kN, máx),Tempo\n1,5\n2,9', '1 5 | 2 9'], ['Carga (kN, máx)\n1,5\n2,9', '1,5 | 2,9'], ['"Carga, em kN"\n1,5\n2,9', '1,5 | 2,9']]) {
    const x = lida(t);
    assert.deepEqual([linhasDe(x), x.perguntas], [certo, []], t);
  }
  assert.deepEqual(lida('Carga (kN, máx),Tempo\n1,5\n2,9').colunas.map((c) => c.titulo), ['Carga (kN, máx)', 'Tempo']);
  const p = lida('Volume (L),Umidade (%)\n2000,32.9 %\n1991,36.0 %'); // a coluna com % fica de fora com o motivo certo, e a outra entra
  assert.deepEqual([p.separador, p.perguntas, p.colunas.map((c) => c.usar)], [',', [], [true, false]]);
  assert.ok(p.avisos.some((a) => /coluna 2.*porcentagem/.test(a)));
});

test('vírgula no título de uma coluna: pergunta, e as duas respostas servem', () => {
  for (const t of ['Carga, em kN\n1,5\n2,5', 'Carga,em kN\n1,50E+03\n2,50E+03', 'Tensão, corrente\n1,5\n2,5']) assert.equal(sobre(t), 'separador', t);
  assert.equal(linhasDe(lida('Carga, em kN\n1,5\n2,5', { separador: 'nenhum' })), '1,5 | 2,5');
  assert.equal(linhasDe(lida('Carga, em kN\n1,5\n2,5', { separador: ',' })), '1 5 | 2 5');
});

test('colunas separadas por espaço: pergunta, e o milhar com espaço que se prova segue direto', () => {
  const l = lida('x y\n1 100\n2 200');
  assert.deepEqual([l.perguntas[0].sobre, l.perguntas[0].opcoes.map((o) => o.rotulo)], ['separador', ['Uma coluna: 1100', '2 colunas: 1 e 100']]);
  const e = lida('x y\n1 100\n2 200', { separador: ' ' });
  assert.deepEqual([linhasDe(e), e.colunas.map((c) => c.nome), e.perguntas], ['1 100 | 2 200', ['x', 'y'], []]);
  assert.equal(linhasDe(lida('Tempo (s) Distância (m)\n1 100\n2 200', { separador: ' ' })), '1 100 | 2 200');
  assert.deepEqual(lida('Tempo (s) Distância (m)\n1 100\n2 200', { separador: ' ' }).colunas.map((c) => c.unidade), ['s', 'm']);
  assert.equal(sobre('1 100\n2 200'), 'separador');
  for (const t of ['0,5 1,2\n1,0 2,4', 'x y\n0,5 1,2\n1,0 2,4']) {
    assert.equal(sobre(t), 'separador', t);
    assert.deepEqual(lida(t).avisos, [], t); // nada de "a coluna não tem número" antes da resposta
    assert.equal(linhasDe(lida(t, { separador: ' ' })), '0,5 1,2 | 1,0 2,4', t);
  }
  assert.equal(lida('1 234,50\n2 345,75').perguntas[0].opcoes[2].rotulo, '2 colunas: 1 e 234,50, pelo espaço');
  for (const t of ['Carga (kN)\n12 500\n13 200', '12 500\n13 050', '12\u00a0500\n13\u00a0200', '12 500\n1 234 567', '12 500\t3\n13 200\t4', '12 500 kN\n13 200 kN', 'Carga total (kN)\n12 500\n13 200']) assert.equal(sobre(t), '', t);
});

test('uma letra só depois do número: é unidade ou é a turma?', () => {
  for (const t of ['7\tA\n8\tA', '15\tF\n16\tF', '1A\n1A', 'Idade\n15 F\n16 F', '7 A\n8 A', '7,5\tA\n8,0\tA']) {
    const l = lida(t);
    assert.deepEqual([l.perguntas.map((p) => p.sobre), l.perguntas[0].opcoes[0].rotulo, l.avisos], [['unidade'], 'É unidade', []], t);
    assert.ok(saida(l).recusa, t);
  }
  assert.deepEqual([linhasDe(lida('7\tA\n8\tA', { unidade: true })), lida('7\tA\n8\tA', { unidade: true }).colunas[0].unidade], ['7 | 8', 'A']);
  const n = lida('7\tA\n8\tA', { unidade: false });
  assert.deepEqual([n.colunas.map((c) => [c.usar, c.unidade]), n.perguntas], [[[true, ''], [false, '']], []]);
  assert.ok(saida(lida('1A\n1A', { unidade: false })).recusa);
  // com casas decimais na mesma célula não é turma, e uma célula assim vale para a coluna toda
  for (const t of ['1,5 V\n2,5 V', '0,25 V\n0,50 V', '12.0 V\n13.5 V', 'Tensão\n1,5V\n2V', '7 V\n8 V\n8,5 V', '2E-3 V\n3E-3 V']) {
    const l = lida(t);
    assert.deepEqual([l.perguntas, l.colunas[0].unidade, l.avisos, saida(l).recusa], [[], 'V', ['A unidade V saiu das células e foi para a coluna.'], null], t);
  }
  assert.deepEqual([sobre('7;A\n8;A', { titulos: false }), lida('7;A\n8;A', { titulos: false }).colunas.map((c) => c.unidade)], ['', ['', '']]); // no CSV, a letra é sempre outra coluna
  for (const t of ['Tensão (V)\n7 V\n8 V', '1,5 kN\n2,5 kN', '5%\n7%', '1,5 [V]\n2,5 [V]', '30°\n45°', '2 m²\n3 m²', '2 Ω\n3 Ω']) assert.equal(sobre(t), '', t);
});

test('a unidade que o motor aceita é conhecida no quadro, e o micro e o grau têm uma escrita só', () => {
  const C = new Set([...CATALOGO, 'Ω', 'min', 'μm', 'mL']), ler = (t) => lerTabela(t, {}, [], C);
  for (const [u, sai] of [['ml', 'ml'], ['l/min', 'l/min'], ['ohm', 'ohm'], ['kohm', 'kohm'], ['ºC', '°C'], ['°C', '°C'], ['µm', 'μm'], ['μm', 'μm'], ['\u2126', 'Ω']]) {
    for (const t of [`Medida (${u})\n1,5\n2,5`, `1,5 ${u}\n2,5 ${u}`]) assert.deepEqual([ler(t).colunas[0].unidade, ler(t).perguntas.length], [sai, 0], t);
    assert.deepEqual(ler(`Medida (${u})\n1,5\n2,5`).avisos, [], u);
  }
  assert.equal(ler('Comprimento (μm)\n1,5 µm\n2,5 µm').colunas[0].unidade, 'μm');
  assert.throws(() => ler('1º\n2º'), /não conhece "º"/); // ordinal não é grau
});

test('linha de total e canto vazio: pergunta', () => {
  const t = 'Mês\tValor\nJan\t10\nFev\t20\nTotal\t30';
  assert.equal(sobre(t), 'total');
  assert.equal(numeros(lida(t, { total: false })).map((r) => r[1]).join(), '10,20');
  assert.ok(lida(t, { total: false }).avisos.some((a) => a.includes('linha 4, Total')));
  assert.equal(numeros(lida(t, { total: true })).map((r) => r[1]).join(), '10,20,30');
  assert.equal(sobre('Mês\tValor\nTotal\t10\nFev\t20'), '');
  const c = '\t2025\t2026\nJan\t10\t20\nFev\t30\t40';
  assert.equal(sobre(c), 'titulos');
  assert.deepEqual(lida(c, { titulos: true }).colunas.map((x) => x.titulo), ['', '2025', '2026']);
  assert.equal(sobre('\t5\n1\t10\n2\t20'), '');
});

test('título que começa por número e não tem cara de dado entra direto', () => {
  for (const t of ['1 bim\n7,5\n8', 'Dose\t5%\t10%\nA\t1,2\t2,3', 'Tempo\t1,5 m\t2,5 m\nA\t1\t2']) assert.deepEqual([sobre(t), lida(t).avisos.some((a) => a.includes('lida como título'))], ['', true], t);
});

test('ºC com o º do teclado: o primeiro valor da coluna não vira título', () => {
  const u = new Set(['°C', '°F', 'm', 'kg']), ler = (...l) => lerTabela(l.join('\n'), {}, [], u);
  const valores = (l) => numeros(l).map((r) => r[0]);
  for (const [t, v, un] of [[['25 ºC', '30 ºC', '35 ºC'], ['25', '30', '35'], '°C'], [['25ºC', '30ºC'], ['25', '30'], '°C'],
    [['25.5 ºC', '30.5 ºC'], ['25,5', '30,5'], '°C'], [['-5 ºC', '0 ºC', '5 ºC'], ['-5', '0', '5'], '°C'], [['77 ºF', '86 ºF'], ['77', '86'], '°F'],
    [['1 500 ºC', '2 300 ºC'], ['1500', '2300'], '°C'], [['1\u00a0500 ºC', '2\u00a0300 ºC'], ['1500', '2300'], '°C'],
    [['1 225.95 kg', '300.5 kg'], ['1225,95', '300,5'], 'kg']]) {
    const l = ler(...t);
    assert.deepEqual([l.titulos, valores(l), l.colunas[0].unidade, l.perguntas.length], [false, v, un, 0], t.join());
  }
  assert.deepEqual(valores(ler('Temperatura', '25 ºC', '30 ºC')), ['25', '30']);
  const turma = ler('1ºC', '7,5', '8,0'); // a turma em cima das notas continua título
  assert.deepEqual([turma.titulos, valores(turma)], [true, ['7,5', '8,0']]);
  // só a primeira com unidade: pode ser título, mas nunca calado
  assert.ok(ler('25 ºC', '30').avisos.some((a) => a.includes('lida como título')));
});

test('unidade em cada célula, com mais de uma coluna: vai para a coluna, com aviso; na dúvida, fica como está', () => {
  const C = new Set(['°C', 'V', 'A', 'kg', 'g', 'm', 's', '%']), ler = (t, e = {}) => lerTabela(t, e, [], C), cols = (l) => l.colunas.map((c) => [c.nome, c.unidade, c.usar]);
  let l = ler('T\tV\n25 ºC\t1,5\n30 ºC\t2,5');
  assert.deepEqual([numeros(l), cols(l), l.perguntas], [[['25', '1,5'], ['30', '2,5']], [['T', '°C', true], ['V', '', true]], []]);
  assert.ok(l.avisos.some((a) => a === 'A unidade °C saiu das células da coluna 1 e foi para a coluna.'), l.avisos.join());
  assert.match(saida(l).formulas[0].latex, /25\\\\30\\end\{bmatrix\}\\left\\lbrack \\mathrm\{°C\}/);
  l = ler('25 ºC\t10 kg\n30 ºC\t12 kg'); // sem título, a primeira linha é de dados
  assert.deepEqual([l.titulos, numeros(l), l.colunas.map((c) => c.unidade), l.perguntas], [false, [['25', '10'], ['30', '12']], ['°C', 'kg'], []]);
  l = ler('Tensão (V);t\n1,5 V;1\n\n2,5 V;2'); // o título confirma, e a linha em branco não atrapalha
  assert.deepEqual([numeros(l), l.colunas[0].unidade], [[['1,5', '1'], ['2,5', '2']], 'V']);
  assert.throws(() => ler('Massa (g)\tt\n1 kg\t1\n2 kg\t2'), /O título diz g, e as células dizem kg/);
  for (const t of ['Turma\tNota\n7 A\t8,5\n8 A\t9', 'Turma\tNota\n1ºC\t8,5\n2ºC\t9', 'x\ty\n1 kg\t1\n2 g\t2', 'x\ty\n1 zz\t1\n2 zz\t2']) { // turma, unidades diferentes, unidade desconhecida
    const d = ler(t); assert.deepEqual([d.colunas[0].usar, d.colunas[0].unidade, d.colunas[1].usar], [false, '', true], t); assert.ok(d.avisos.some((a) => /coluna 1/.test(a)), t);
  }
});

test('Turma, 1ºC, 2ºC: pode ser a turma ou a temperatura, e o quadro pergunta', () => {
  const C = new Set(['°C', 'V']), ler = (t, e = {}) => lerTabela(t, e, [], C);
  assert.deepEqual(ler('Turma\n1ºC\n2ºC').perguntas.map((p) => [p.sobre, p.texto]), [['unidade', 'Em "1ºC", °C é unidade?']]);
  assert.equal(ler('Turma\n1ºC\n2ºC', { unidade: true }).colunas[0].unidade, '°C');
  assert.equal(ler('Turma\n1ºC\n2ºC', { unidade: false }).colunas[0].usar, false);
  for (const t of ['Temperatura\n5ºC\n8ºC', 'T (°C)\n5ºC\n8ºC', '25ºC\n30ºC', '5 ºC\n8 ºC']) assert.deepEqual([ler(t).perguntas, ler(t).colunas[0].unidade], [[], '°C'], t);
});

test('um erro de digitação não parte a coluna em duas nem some como título: o quadro pergunta', () => {
  const sobres = (t, e = {}) => lerTabela(t, e).perguntas.map((p) => p.sobre);
  for (const t of ['12,5\n13,5\n14, 5', '12,5\n13,5\n14 ,5', '12.,5\n13,5\n14,5', '12,5\n14,5.\n13,5']) {
    assert.deepEqual(sobres(t), ['separador'], t);
    const s = saida(lerTabela(t, { separador: 'nenhum' })); // uma coluna: a linha com o deslize é recusada, e não lida pela metade
    assert.match(s.recusa ?? '', /^(Linha \d|Responda)/, t);
  }
  for (const t of ['12..5\n13,5\n14,5\n15,5', '1.5.2\n13,5\n14,5', '12,,5\n13\n14', 'x;12..5\n1;2\n3;4']) {
    assert.ok(sobres(t).includes('titulos'), t);
    if (!t.startsWith('x')) assert.match(saida(lerTabela(t, { titulos: false, separador: 'nenhum' })).recusa ?? '', /^Linha 1/, t);
  }
  for (const t of ['7.6,47.7\n1.2,3.4', 'x\n1,5\n2,5', 'Carga (kN)\n12,5\n13,5', 'a;b\n1;2\n3;4']) assert.deepEqual(sobres(t), [], t);
  assert.deepEqual(sobres('2024;2025\n1;2'), ['titulos']); // anos em cima de outros números
});

test('T (C) e t (S): coulomb e siemens só quando a pessoa diz', () => {
  const C = new Set(['°C', '°F', 'C', 'F', 'S', 's', 'V', 'A']), ler = (t, e = {}) => lerTabela(t, e, [], C);
  for (const t of ['T (C)', 'Temp (C)', 'Temperatura [C]', 'T_1 (C)', 'temperatura / C', 'T (F)']) {
    const l = ler(`${t}\n20\n30`); assert.deepEqual(l.perguntas.map((p) => p.sobre), ['grau'], t);
    assert.match(saida(l).recusa, /Responda/);
    const u = t.includes('F') ? 'F' : 'C';
    assert.equal(ler(`${t}\n20\n30`, { grau: true }).colunas[0].unidade, `°${u}`, t);
    assert.equal(ler(`${t}\n20\n30`, { grau: false }).colunas[0].unidade, u, t);
  }
  assert.deepEqual(ler('t (S)\n1\n2').perguntas.map((p) => p.sobre), ['segundo']);
  assert.equal(ler('Tempo (S)\n1\n2', { segundo: true }).colunas[0].unidade, 's');
  for (const t of ['Q (C)', 'Carga (C)', 'G (S)', 'T (°C)', 't (s)', 'Tensão (V)', 'C_1 (F)']) assert.deepEqual(ler(`${t}\n1\n2`).perguntas, [], t);
});

test('a coluna que ficou de fora diz por quê sem procurar palavra na mensagem', () => {
  const avisos = (c) => lerTabela(`x;y\n1;${c}\n2;b\n3;c`, { titulos: true }).avisos.join(' ');
  for (const c of ['5%', '3 abc', '3,5 mil']) assert.match(avisos(c), /ficou de fora\. Linha 2/, c);
  for (const c of ['mistura', 'porcentagem']) assert.match(avisos(c), /não tem número e ficou de fora/, c); // a palavra na célula não é o motivo
});

const UNID = new Set('A V W N m s g K °C °F Pa h min L C F S Ω'.split(' '));

test('primeira linha só de números: ano, dose e número do ensaio viram pergunta', () => {
  const sobre = (x) => lerTabela(x).perguntas.map((p) => p.sobre);
  for (const x of ['2020\t2021\n1,5\t2,5\n1,6\t2,6', '2020\t2021\n1,5\t2,5', '10\t20\t30\n1,5\t2,5\t3,5\n1,6\t2,4\t3,3', '0\t5\t10\n1,5\t2,5\t3,5\n1,6\t2,4\t3,3', '1\t2\n1,5\t2,5\n1,6\t2,6']) assert.deepEqual(sobre(x), ['titulos'], x);
  for (const x of ['2020\t2021\n2022\t2023\n2024\t2025', '2020\t15\n2021\t16\n2022\t17', '0\t100\n0,5\t98,2\n1,0\t96,3', '0\t0\n0,1\t0,2\n0,2\t0,41', '1\t2\n2\t4\n3\t6', '1\t2\n1,5\t3,1\n2\t4']) assert.deepEqual(sobre(x), [], x);
  const l = lerTabela('2020\t2021\n1,5\t2,5\n1,6\t2,6', { titulos: true });
  assert.deepEqual([l.colunas.map((c) => c.titulo), l.linhas.length], [['2020', '2021'], 2]);
});

test('unidade seguida de texto no título não some calada', () => {
  const ler = (titulo) => { const l = lerTabela(`${titulo}\n1,5\n1,6`, {}, [], UNID); return [l.colunas[0].unidade, l.avisos.length, l.avisos[0] ?? '']; };
  for (const [titulo, u] of [['d (mm) média', 'mm'], ['T/°C', '°C'], ['T/ºC', '°C'], ['T / K', 'K'], ['F (N) 2', 'N']]) assert.deepEqual(ler(titulo), [u, 0, ''], titulo);
  for (const [titulo, fator] of [['I (A) x10^-3', 'x10^-3'], ['Carga (kN) x10', 'x10'], ['I x10^-3 (A)', 'x10^-3'], ['I (10^-3 A)', '10^-3'], ['I (A) ×10³', '×10³'], ['N x10^6', 'x10^6']]) {
    const [u, n, aviso] = ler(titulo);
    assert.deepEqual([u, n], ['', 1], titulo); assert.ok(aviso.includes(`(${fator})`) && aviso.includes('não multiplicou'), aviso);
  }
  for (const [titulo, u] of [['V/mV', 'mV'], ['Carga em kN', 'kN'], ['km/h', 'km/h']]) { const r = ler(titulo); assert.ok(r[0] === '' && r[2].includes(`(${u})`), titulo); }
  for (const titulo of ['Ensaio 10', 'DN 100', 'V/I', 'v10', 'Aula em casa']) assert.deepEqual(ler(titulo), ['', 0, ''], titulo);
});

test('a linha de total em qualquer língua da tela, e escrita de outro jeito, vira pergunta', () => {
  const sobre = (nome) => lerTabela(`Item\tMassa (g)\nA\t10,5\nB\t12,5\n${nome}\t39`).perguntas.map((p) => p.sobre);
  for (const nome of ['Sum', 'SUM', 'Average', 'mean', 'Avg', 'Grand Total', 'Std Dev', 'Std. dev', 'Somatório', 'Valor médio', 'Total geral', 'Desvio padrão', 'desvio-padrao', 'Suma', 'Promedio', 'Media', 'Média', 'Subtotal', 'Massa total', 'Total de peças',
    '合计', '总计', '平均值', '平均', 'Сумма', 'Итого', 'Среднее']) assert.deepEqual(sobre(nome), ['total'], nome);
  for (const nome of ['C', 'Sumatra', 'Meander', 'Totalmente', 'Somália', 'Mediador', 'Item 3']) assert.deepEqual(sobre(nome), [], nome);
  const l = lerTabela('Sample;Mass (kg)\nA;10.5\nB;12.5\nC;16\nSum;39', { total: false });
  assert.deepEqual(l.linhas.map((x) => x.celulas[1].numero), ['10,5', '12,5', '16']);
});

test('a unidade do quadro: a do título sai na escrita certa, e a que o programa não conhece é dita antes de inserir', () => {
  const C = new Set(['m', 's', 'h', 'kg', 'V', 'W', 'K', '°C', 'Pa']);
  for (const [titulo, unidade] of [['A (m2)', 'm^2'], ['V (cm3)', 'cm^3'], ['Q (m3/h)', 'm^3/h'], ['a (m/s2)', 'm/s^2']]) {
    const l = lerTabela(tab(titulo, '1', '2'), {}, [], C), s = saida(l, { unidades: C });
    assert.deepEqual([l.colunas[0].unidade, s.recusa, s.formulas[0].unidade], [unidade, null, unidade], titulo);
  }
  const l = lerTabela(tab('n (s-1)', '1', '2'), {}, [], C); // o motor não lê [s-1]
  assert.equal(l.colunas[0].unidade, ''); assert.ok(l.avisos.some((a) => a.includes('s-1')));
  const com = (unidade) => saida(l, { unidades: C, colunas: [{ ...l.colunas[0], unidade }] });
  for (const u of ['xyz', 's-1', 'm/xyz']) assert.match(com(u).recusa, /^coluna 1: \[.*\] não é unidade que o programa conheça/, u);
  for (const u of ['', '%', 'm2', 'W/m²·K', 'kPa', '°C']) assert.equal(com(u).recusa, null, u);
  assert.match(montarSaida(l, { como: 'matriz', colunas: l.colunas, unidadeDaMatriz: 'xyz', unidades: C }).recusa, /não é unidade/);
  assert.equal(montarSaida(l, { como: 'matriz', colunas: l.colunas, unidadeDaMatriz: 'm2', unidades: C }).recusa, null);
});

test('a última linha de desvio, variância, máximo ou mínimo também pergunta, também abreviada, nas línguas da tela', () => {
  const sobre = (nome) => lerTabela(tab('Viga\tF (kN)', 'A\t10', 'B\t20', 'C\t30', `${nome}\t7`)).perguntas.map((p) => p.sobre);
  for (const nome of ['Desvio', 'DP', 'dp.', 'Desv. pad.', 'Desv.pad', 'Σ', 'Tot.', 'Variância', 'CV', 'CV (%)', 'Coeficiente de variação', 'Máximo', 'Mínimo', 'Máx.', 'Mín', 'Desvios', 'Méd.',
    'Σx', 'Σ F', 'Resultado', 'Acumulado', 'Saldo final', 'A média', 'Os totais', 'A média da turma', 'Total Geral', 'Média Ponderada', 'Total F', 'Soma (kN)', 'The mean', 'Result', 'Balance', '结果', 'Результат', 'Erro', 'Erro padrão', 'Incerteza', 'Std', 'Range', 'Amplitude', 'x\u0304', 'n', 'Error', 'Uncertainty', 'Rango', 'Incertidumbre', 'Погрешность', 'Размах', '误差', '极差',
    'Deviation', 'SD', 'Variance', 'Maximum', 'Min', 'Coefficient of variation', 'Desviación', 'Varianza', 'Mínima', 'Отклонение', 'Стандартное отклонение', 'Дисперсия', 'Максимум', 'Мин.', 'СКО',
    '方差', '最大值', '最小值', '变异系数']) assert.deepEqual(sobre(nome), sobre('Total'), nome);
  assert.ok(sobre('Total').length);
  for (const nome of ['Max Silva', 'Minas', 'Desviado', 'CVB', 'DP2', 'Maxilar', 'Totó', 'D', 'Sd3', 'Variante', 'Medeiros', 'Ernesto', 'Nina', 'x', 'N2', 'Rangel', 'Stefan', 'S', 'A', 'As', 'Resulta', 'Σίσυφος', 'σy', 'σ_e', 'La Media Luna', 'A Mina', 'O Maximiano']) assert.deepEqual(sobre(nome), [], nome);
});

test('a vírgula no fim da linha não decide de quem é a do meio', () => {
  for (const t of ['1,5,\n2,5,', 'F (N),\n1,5,\n2,5,\n']) {
    const l = lerTabela(t);
    assert.deepEqual(l.perguntas.map((p) => p.sobre), lerTabela(t.replace(/,(?=\n|$)/g, '')).perguntas.map((p) => p.sobre), t);
    if (!t.startsWith('F')) assert.ok(l.perguntas.some((p) => p.sobre === 'separador'), t); // com o título, a coluna é uma só, como sem a vírgula do fim
    assert.deepEqual(numeros(lerTabela(t, { separador: 'nenhum' })), [['1,5'], ['2,5']], t);
  }
  assert.deepEqual(numeros(lerTabela('1,5,\n2,5,', { separador: ',' })).map((r) => r.slice(0, 2)), [['1', '5'], ['2', '5']]);
  assert.deepEqual(numeros(lerTabela('a,b,\n1,5,\n2,6,')), numeros(lerTabela('a,b\n1,5\n2,6')), 'com dois títulos são duas colunas');
});

test('a coluna conserva a taxa anual inteira e recusa prefixo no ano', () => {
  const u = new Set([...UNID, 'ano']);
  assert.ok(unidadeConhecida('mm/ano', u));
  assert.ok(!unidadeConhecida('kano', u));
  const ler = titulo => lerTabela(titulo + '\n1,5\n1,6', {}, [], u);
  assert.ok(ler('mm/ano').avisos[0].includes('(mm/ano)'));
  assert.equal(ler('Chuva [mm/ano]').colunas[0].unidade, 'mm/ano');
});

test('o título solto sugere a taxa inteira sem atribuir unidade por conta própria', () => {
  const unidades = new Set([...UNID, 'd', 'ano', 't', 'Wh', 'T']);
  const ler = titulo => lerTabela(titulo + '\n365\n730', {}, [], unidades);
  const casos = [['m³/ano', 'm^3/ano'], ['m²/ano', 'm^2/ano'], ['m3/ano', 'm^3/ano'], ['m^3/ano', 'm^3/ano'],
    ['m³/d', 'm^3/d'], ['m³/h', 'm^3/h'], ['kg/ano', 'kg/ano'], ['mm/ano', 'mm/ano'], ['1/ano', '1/ano'], ['Carga/ano', 'ano'],
    ['m³/s', 'm^3/s'], ['m3/s', 'm^3/s'], ['m³/min', 'm^3/min'], ['m^3/h', 'm^3/h'], ['kg/m³', 'kg/m^3'],
    ['W/m²', 'W/m^2'], ['kWh/m²', 'kWh/m^2'], ['g/cm³', 'g/cm^3'], ['m/s²', 'm/s^2'], ['m/s^2', 'm/s^2'],
    ['N/mm²', 'N/mm^2'], ['T/K', 'K'], ['t/s', 't/s'], ['V/mV', 'mV'], ['Q/m³', 'm^3']];
  for (const [titulo, taxa] of casos) {
    const r = ler(titulo);
    assert.equal(r.colunas[0].unidade, '', titulo);
    assert.ok(r.avisos[0]?.includes('(' + taxa + ')'), titulo + ' ' + r.avisos[0]);
  }
  assert.equal(ler('Q [m³/ano]').colunas[0].unidade, 'm^3/ano');
  for (const titulo of ['Q (m³/h)', 'Vazão [m³/h]']) assert.equal(ler(titulo).colunas[0].unidade, 'm^3/h');
  const duas = lerTabela('Vazão, m³/h\n1,365\n2,730', {}, [], unidades);
  assert.equal(duas.colunas.length, 2);
  assert.ok(duas.avisos.some(a => a.includes('(m^3/h)')));
});

test('o expoente da unidade não vira parte do nome enviado ao motor', () => {
  const unidades = new Set([...UNID, 'd', 'ano']);
  for (const titulo of ['m³/ano', 'm²/ano', 'm³/d', 'm³/h', 'm^3/ano']) {
    const l = lerTabela(titulo + '\n365\n730', {}, [], unidades);
    assert.equal(l.colunas[0].nome, 'm', titulo);
    assert.equal(l.colunas[0].titulo, titulo);
    assert.equal(l.colunas[0].unidade, '');
    const s = montarSaida(l, { como: 'vetores', colunas: l.colunas, unidades });
    assert.match(s.formulas[0].latex, /^m:=/);
  }
  for (const ruim of ['m³', 'm²', 'm½', 'mⅦ']) assert.ok(problemaDoNome(ruim), ruim);
  for (const bom of ['m3', 'm_4', 'm４', 'm٤', 'θ_1']) assert.equal(problemaDoNome(bom), null, bom);
  const l = lerTabela('m³/ano;m²/ano\n365;730\n730;365', {}, [], unidades);
  assert.deepEqual(l.colunas.map(c => c.nome), ['m', 'm_2']);
});

test('o nome usual da grandeza antes da barra continua distinguindo volume e área', () => {
  for (const [nome, exp, sup] of [['V', 3, '³'], ['A', 2, '²']]) {
    for (const metro of ['m', 'cm', 'mm', 'km']) for (const fim of [sup, '^' + exp, String(exp)]) {
      const titulo = nome + '/' + metro + fim;
      const r = lerTabela(titulo + '\n365\n730', {}, [], UNID);
      assert.ok(r.avisos[0]?.includes('(' + metro + '^' + exp + ')'), titulo);
      assert.equal(r.colunas[0].unidade, '');
      assert.equal(r.colunas[0].nome, nome);
    }
  }
});

test('índices numéricos dos títulos viram índices de variáveis e expoentes ficam na legenda', () => {
  const titulos = ['x₁', 'x₂', 'x₃', 'CO₂', 'x²', 'x₁₂', 'CO₂ [kg]'];
  const l = lerTabela(titulos.join(';') + '\n1;2;3;4;5;6;7\n8;9;10;11;12;13;14', {}, [], UNID);
  assert.deepEqual(l.colunas.map(c => c.titulo), titulos);
  assert.deepEqual(l.colunas.map(c => c.nome), ['x_1', 'x_2', 'x_3', 'CO_2', 'x', 'x_12', 'CO_3']);
  assert.equal(l.colunas.at(-1).unidade, 'kg');
});
