// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A fórmula e os números no idioma da tela (src/naTela.ts), com a tela aberta em inglês: o que se mostra muda, e o que se
// guarda é a forma neutra. O editor daqui é de mentira; a digitação de verdade está em apoio/idioma-no-navegador.mjs.
import { test } from 'node:test';
import assert from 'node:assert/strict';

globalThis.__TAURI_INTERNALS__ = { invoke: async (c) => (c === 'idioma_da_tela' ? 'en' : null) };
const N = await import('../src/naTela.ts');
const { teclaNaFormula, digitarNaFormula, letrasDeVolta } = await import('../src/teclasFormula.ts');
const { folhaParaArquivo, arquivoParaFolha } = await import('../src/folha/arquivo.ts');
const { deFabrica } = await import('../src/folha/cabecalho.ts');
const { dataBr } = await import('../src/folha/impressao.ts');
const { previa } = await import('../src/folha/numeros.ts');
const { formatarNumero } = await import('../src/folha/desenhoGrafico.ts');
const { procurar } = await import('../src/folha/procurar.ts');
const { numeroBr } = await import('../src/folha.ts');
const { comTextos } = await import('../src/paleta.ts');
const { dizer } = await import('../src/mensagens.ts');
const { conferirLista } = await import('../src/folha/campos.ts');
delete globalThis.__TAURI_INTERNALS__;

/** Um editor de linha só: escreve o que as regras mandam, sem grupos. */
function editor(inicio = '') {
  const e = { texto: inicio, antes: () => e.texto, depois: () => '',
    executeCommand(c) {
      if (c === 'deleteBackward') e.texto = e.texto.replace(/\\[a-z]+ ?$|.$/, '');
      else if (Array.isArray(c) && (c[0] === 'insert' || c[0] === 'typedText')) e.texto += c[1];
      else if (typeof c === 'string') e.texto += `<${c}>`;
    } };
  return e;
}
const digitar = (teclas, inicio) => { const e = editor(inicio); digitarNaFormula(N.editorNoIdioma(e), teclas, { indice: false }, N.escritaDoIdioma()); return e.texto; };

test('o ponto é decimal, a vírgula e o ponto e vírgula separam', () => {
  assert.ok(N.comPonto());
  assert.equal(digitar('2.5'), '2.5');
  assert.equal(digitar('0..10'), '0\\ldots 10', 'o segundo ponto faz a faixa');
  assert.equal(digitar('1,2'), '1,2');
  assert.equal(digitar('1;2'), '1;2', 'o ; digitado fica à vista, e separa do mesmo jeito');
  assert.equal(N.formulaNeutra(digitar('1;2')), '1;2');
  assert.equal(N.formulaNeutra('f\\left(1.5,2\\right)'), 'f\\left(1{,}5;2\\right)');
  assert.equal(N.teclaNeutra({ key: ',' }), ';');
  assert.equal(N.teclaNeutra({ key: ',', ctrlKey: true }), ',');
});

test('o texto colado se lê como se escreve em inglês', () => {
  assert.equal(digitar([{ colar: '1.5+2' }]), '1.5+2');
  assert.equal(N.formulaNeutra(digitar([{ colar: 'max(1.5, 2)' }])).replace(/\s/g, ''), digitarPt('max(1,5; 2)').replace(/\s/g, ''));
});
function digitarPt(texto) { const e = editor(); digitarNaFormula(e, [{ colar: texto }], { indice: false }); return e.texto; }

test('o nome em inglês não vira letra grega no meio', () => {
  assert.equal(letrasDeVolta('num'), 'num', 'number');
  assert.equal(letrasDeVolta('inve'), '');
});

test('1,000 colado é recusado, sozinho e dentro de função, com as duas saídas', () => {
  assert.deepEqual(N.avisoDaVirgula('x:=1;000'), { recusa: true, texto: '1,000 is ambiguous. Write 1000 (with thousands) or 1.000 (decimal)' });
  assert.deepEqual(N.avisoDaVirgula(N.formulaNeutra('\\log\\left(1,024\\right)=')), { recusa: true, texto: 'the comma in 1,024 is ambiguous. Write 1024 for a single number, or 1, 024, with a space, for separate values' });
  assert.equal(N.avisoDaVirgula('\\log\\left(1;024\\right)='), null, 'o da folha salva aparece com espaço'); assert.equal(N.formulaNaTela('\\log\\left(1;024\\right)='), '\\log\\left(1,\\:024\\right)=');
  for (const x of ['\\log\\left(1;\\:024\\right)=', '\\operatorname{max}\\left(1{,}5;200\\right)', 'x:=0;100\\ldots 1000', '\\log\\left(1;02\\right)', '\\log\\left(1234;567\\right)', '\\text{"a(1;000)"}'])
    assert.equal(N.avisoDaVirgula(x), null, x);
});

test('a recusa da vírgula colada com casas decimais, em qualquer argumento, e em chinês também', async () => {
  const { emLingua } = await import('./apoio/em-lingua.mjs');
  const EN = await emLingua('naTela.ts', 'en'), ZH = await emLingua('naTela.ts', 'zh');
  // o que se digita -> os dois pedaços que a nota mostra
  for (const [escrito, a, b] of [
    ['\\operatorname{mean}\\left(1,200.50,1,300.50\\right)=', '1', '200.50'],
    ['\\operatorname{mean}\\left(1,200.50,\\:1,300.50\\right)=', '1', '200.50'],
    ['\\max\\left(1,500.50,2\\right)=', '1', '500.50'],
    ['\\max\\left(1,500,2\\right)=', '1', '500'],
    ['\\max(12,345.6,2)=', '12', '345.6'],
    ['\\max\\left(\\operatorname{abs}\\left(2\\right),1,500\\right)=', '1', '500'],
    ['\\max\\left(2.5,\\:1,500.25\\right)=', '1', '500.25'],
    ['\\operatorname{total}\\left(\\left\\lbrack1,200.50,2,300.50\\right\\rbrack\\right)=', '1', '200.50'],
    ['\\operatorname{total}\\left(2\\cdot\\left(\\left\\lbrack1,200.50\\right\\rbrack\\right)\\right)=', '1', '200.50'],
    ['\\text{"a"}+\\max\\left(1,500.50,2\\right)=', '1', '500.50'],
  ]) {
    assert.deepEqual(EN.avisoDaVirgula(EN.formulaNeutra(escrito)), { recusa: true, texto: `the comma in ${a},${b} is ambiguous. Write ${a}${b} for a single number, or ${a}, ${b}, with a space, for separate values` }, escrito);
    assert.deepEqual(ZH.avisoDaVirgula(ZH.formulaNeutra(escrito)), { recusa: true, texto: `${a},${b} 中的逗号有歧义。如果是一个数，请写 ${a}${b}；如果是多个值，请加空格写成 ${a}, ${b}` }, escrito);
  }
  for (const x of ['\\max\\left(1,\\:200.50\\right)=', '\\left\\lbrack1,\\:200.50\\right\\rbrack=', '\\left\\lbrack100,\\:200,\\:300\\right\\rbrack=', 'M\\left\\lbrack1,\\:200\\right\\rbrack=', '\\left\\lbrack1.5,200.5\\right\\rbrack=', '\\left\\lbrack10,20\\right\\rbrack+1=',
    '\\max\\left(1.5,200.5\\right)=', '\\max\\left(0,200.50\\right)=', '\\max\\left(1,20.50\\right)=', '\\max\\left(1200.50,1300.50\\right)='])
    for (const L of [EN, ZH]) assert.equal(L.avisoDaVirgula(L.formulaNeutra(x)), null, x);
  // onde a vírgula é o decimal, não há o que avisar
  for (const l of ['pt-BR', 'es', 'ru']) assert.equal((await emLingua('naTela.ts', l)).avisoDaVirgula('\\max\\left(1;200{,}50\\right)='), null, l);
});

test('a recusa da vírgula colada na matriz digitada, fora de função', async () => {
  const { emLingua } = await import('./apoio/em-lingua.mjs');
  const EN = await emLingua('naTela.ts', 'en'), ZH = await emLingua('naTela.ts', 'zh'), B = (x) => `\\left\\lbrack${x}\\right\\rbrack`;
  for (const [escrito, a, b] of [[`${B('1,200.50')}\\cdot${B('2|3')}=`, '1', '200.50'], [`v:=${B('1,200.50,\\:2,300.50')}`, '1', '200.50'], [`v:=${B('5.5,\\:2,300.50')}`, '2', '300.50'], ['v:=[1,200.50, 2,300.50]', '1', '200.50'],
    [B('1,200') + '=', '1', '200'], [B('250,000|3') + '=', '250', '000'], [`2\\cdot\\left(${B('1,200.50')}\\right)=`, '1', '200.50'], [`\\max\\left(2\\right)+${B('1,200.50')}=`, '1', '200.50'], [`${B('7')}+${B('1,200')}=`, '1', '200']]) {
    assert.deepEqual(EN.avisoDaVirgula(EN.formulaNeutra(escrito)), { recusa: true, texto: `the comma in ${a},${b} is ambiguous. Write ${a}${b} for a single number, or ${a}, ${b}, with a space, for separate values` }, escrito);
    assert.deepEqual(ZH.avisoDaVirgula(ZH.formulaNeutra(escrito)), { recusa: true, texto: `${a},${b} 中的逗号有歧义。如果是一个数，请写 ${a}${b}；如果是多个值，请加空格写成 ${a}, ${b}` }, escrito);
  }
  for (const l of ['pt-BR', 'es', 'ru']) assert.equal((await emLingua('naTela.ts', l)).avisoDaVirgula(`${B('1;200{,}50')}=`), null, l);
});

test('as funções da folha não se traduzem', () => {
  assert.deepEqual([...N.funcoesDefinidas(['f\\left(x\\right):=x^{2}', '\\operatorname{trace}\\left(M;k\\right):=M', 'soma:=3', 'f\\left(2\\right)=', '\\operatorname{media}\\left(v\\right)='])], ['f', 'trace']);
  N.funcoesDaFolha.set(new Set(['media']));
  assert.equal(N.formulaNaTela('\\operatorname{media}\\left(v\\right)='), '\\operatorname{media}\\left(v\\right)=');
  N.funcoesDaFolha.set(new Set());
  assert.equal(N.formulaNaTela('\\operatorname{media}\\left(v;1{,}5\\right)='), '\\operatorname{mean}\\left(v,1.5\\right)=');
});

test('a sugestão tem o nome em inglês e insere a forma neutra', () => {
  const s = N.sugestaoNaTela({ nome: 'media', tipo: 'funcao', titulo: 'media', uso: 'media([1 | 2]) = 1,5', inserir: '\\operatorname{media}\\left(#0\\right)', busca: ['media'] });
  assert.deepEqual([s.nome, s.titulo, s.inserir, s.busca], ['mean', 'mean', '\\operatorname{media}\\left(#0\\right)', ['mean', 'media']]);
  assert.match(s.uso, /^mean\(.*1\.5$/);
});

test('números, data e busca', () => {
  assert.equal(formatarNumero(0.25), '0.25');
  assert.equal(numeroBr('2.2e-05'), '2.2 × 10⁻⁵');
  assert.match(previa(2.5, { casas: 2, notacao: 'fixa' }), /^2\.50/);
  assert.equal(dataBr(new Date(2026, 11, 15)), '15 Dec 2026');
  const f = { regioes: [{ id: 'a', tipo: 'formula', pagina: 1, x: 0, y: 0, conteudo: 'R:=4{,}7+\\operatorname{media}\\left(v\\right)' }] };
  assert.deepEqual([procurar(f, '4.7'), procurar(f, 'mean('), procurar(f, '4,7')], [['a'], ['a'], []]);
});

test('os campos do painel do gráfico', () => {
  assert.equal(N.valorNaTela('x_min', '0,5 [m]'), '0.5 [m]');
  assert.equal(N.valorNeutro('x_min', '0.5 [m]'), '0,5 [m]');
  assert.equal(N.valorNeutro('titulo', 'a, b: 1.5'), 'a, b: 1.5', 'texto da pessoa');
  assert.equal(N.valorNaTela('malha', '41; 21'), '41, 21');
  assert.equal(N.valorNeutro('z_min', ''), '');
});

test('o rodapé de fábrica vai em português para o arquivo e volta em inglês', () => {
  const f = { ...arquivoParaFolha({ papel: 'A4', regioes: [] }), cabecalhoRodape: { ...deFabrica(), ligado: true } };
  assert.equal(f.cabecalhoRodape.rodape.centro, 'page {pagina} of {paginas}');
  const a = folhaParaArquivo(f);
  assert.equal(a.cabecalho_rodape.rodape.centro, 'página {pagina} de {paginas}');
  assert.deepEqual(arquivoParaFolha({ papel: 'A4', regioes: [], cabecalho_rodape: a.cabecalho_rodape }).cabecalhoRodape, f.cabecalhoRodape);
  const minha = { ...f.cabecalhoRodape, rodape: { esquerda: 'my page {pagina}', centro: '', direita: '' } };
  assert.equal(folhaParaArquivo({ ...f, cabecalhoRodape: minha }).cabecalho_rodape.rodape.esquerda, 'my page {pagina}');
});

test('a função da folha que ocupa o nome de uma pronta', () => {
  N.funcoesDaFolha.set(new Set(['traço', 'f']));
  assert.match(N.nomeOcupado('\\operatorname{trace}\\left(M\\right)='), /called traço/);
  assert.match(N.nomeOcupado('trace\\left(M\\right)='), /called traço/);
  assert.equal(N.nomeOcupado('f\\left(2\\right)='), null);
  N.funcoesDaFolha.set(new Set());
  assert.equal(N.nomeOcupado('trace\\left(M\\right)='), null);
});

test('as palavras do motor dentro do resultado, os sinais da paleta e os números das mensagens', () => {
  assert.equal(N.formulaNaTela('\\frac{1}{b},\\quad\\text{se }b>0{,}5'), '\\frac{1}{b},\\quad\\text{if }b>0.5');
  assert.equal(N.formulaNaTela('\\text{"se "}'), '\\text{"se "}', 'o texto da pessoa');
  assert.equal(N.formulaNaTela('{,}'), '.');
  assert.deepEqual(comTextos([{ id: 'teclado', nome: 'x', botoes: [{ id: 'virgula', rotulo: ',' }, { id: 'pontovirgula', rotulo: ';' }] }])[0].botoes.map((b) => b.rotulo), ['.', ',']);
  assert.match(dizer([{ codigo: 'calculo.lido_com_e.x', texto: 'x' }]), /x/);
  assert.equal(dizer([{ codigo: 'lista.ou', texto: '', campos: { a: 'round(2,5; 1)', b: '0,1' } }]), 'round(2.5, 1) or 0.1');
});

test('o valor da lista do aluno: o ponto é o decimal, e 1,234 deixa dúvida', () => {
  const lista = (v) => conferirLista([{ nome: 'a', valor: v, unidade: '' }, { nome: 'b', valor: '2', unidade: '' }]);
  assert.equal(lista('1.5').opcoes[0].valor, '1,5');
  assert.match(lista('1,234').erro, /1,234/);
});

test('1,234 e 1.234 na lista do aluno: as duas saídas sugeridas servem, nas cinco línguas', async () => {
  const { emLingua } = await import('./apoio/em-lingua.mjs');
  const DUAS = { 'pt-BR': '1234 ou 1,2340.', en: '1234 or 1.2340.', es: '1234 o 1,2340.', zh: '1234 或 1.2340。', ru: '1234 или 1,2340.' };
  for (const [l, fim] of Object.entries(DUAS)) {
    const { conferirLista } = await emLingua('folha/campos.ts', l);
    const lista = (v) => conferirLista([{ nome: 'a', valor: v, unidade: '' }, { nome: 'b', valor: '2', unidade: '' }]);
    for (const v of ['1,234', '1.234']) {
      const { erro } = lista(v);
      assert.ok(erro.includes(v) && erro.endsWith(fim), `${l}: ${erro}`);
    }
    assert.ok(lista('-12.345').erro.includes(fim.includes('.2') ? '-12.3450' : '-12,3450'), l);
    assert.deepEqual([lista('1234'), lista(fim.includes('.2') ? '1.2340' : '1,2340')].map((x) => [x.erro, x.opcoes[0].valor]), [[null, '1234'], [null, '1,2340']], l);
  }
});

test('ao reabrir, nada ganha dúvida: a matriz em grade, a raiz com índice e os argumentos com espaço', async () => {
  const { emLingua } = await import('./apoio/em-lingua.mjs');
  const EN = await emLingua('naTela.ts', 'en'), M = (x) => `\\begin{bmatrix}${x}\\end{bmatrix}`;
  for (const x of [`\\operatorname{media}\\left(${M('1&200{,}50&2&300{,}50')}\\right)=`, '\\sqrt[200{,}50]{1}=', `\\sum ${M('1&200')}=`, '\\max\\left(1;200\\right)=', '\\operatorname{numero}\\left(\\text{"1,000"}\\right)=']) {
    const nota = EN.avisoDaVirgula(x); assert.ok(!nota?.recusa, x); assert.equal(EN.semDuvidaNova(EN.formulaNeutra(EN.formulaNaTela(x)), x), x);
  }
});

test('a nota da vírgula nas linhas do gráfico: a do argumento, a recusa e o que não tem dúvida', async () => {
  const { emLingua } = await import('./apoio/em-lingua.mjs');
  const EN = await emLingua('naTela.ts', 'en'), ZH = await emLingua('naTela.ts', 'zh');
  const g = (linhas) => `variable: x\nfrom: 0\nto: 1\n${linhas}`;
  const separou = (a, b) => ({ recusa: true, texto: `the comma in ${a},${b} is ambiguous. Write ${a}${b} for a single number, or ${a}, ${b}, with a space, for separate values` });
  for (const [linhas, a, b] of [
    ['curve: max(1,200.50, x)', '1', '200.50'], ['curve: x\ncurve: max(2.5, x)\ncurve: max(3,400, x)', '3', '400'], ['polar: max(1,200, x)', '1', '200'],
    ['surface: max(1,200.50, x*y)', '1', '200.50'], ['curve3d: (1,200.50*x, x)', '1', '200.50'], ['curve: if(x > 1,200, 1, 0)', '1', '200'],
    ['point: 1,200.50', '1', '200.50'], ['points: [1,200.50, 2,300.50], [1,100, 2,200]', '1', '200.50'], ['curve: x\nto_y: max(1,200, 2)', '1', '200'],
  ]) assert.deepEqual(EN.avisoDaVirgulaNoGrafico(EN.graficoNeutro(g(linhas))), separou(a, b), linhas);
  assert.deepEqual(EN.avisoDaVirgulaNoGrafico(EN.graficoNeutro('variable: x\nfrom: max(1,200, 2)\nto: 2000\ncurve: x')), separou('1', '200'));
  for (const k of ['from', 'to', 'x_min', 'x_max', 'y_min', 'y_max', 'z_min', 'z_max', 'from_y', 'to_t', 'thickness'])
    assert.deepEqual(EN.avisoDaVirgulaNoGrafico(EN.graficoNeutro(`curve: max(3, 400, x)\n${k}: 1,200`)), { recusa: true, texto: '1,200 is ambiguous. Write 1200 (with thousands) or 1.200 (decimal)' }, k);
  assert.equal(EN.avisoDaVirgulaNoGrafico(EN.graficoNeutro(g('curve: 1,200.50*x'))), null, 'uma leitura só'); assert.ok(EN.graficoNeutro(g('curve: 1,200.50*x')).includes('1200,50*x'));
  for (const linhas of ['curve: max(1.5, x)', 'curve: (1.5*x, x)', 'point: 1.5, 2.25', 'curve: x\nmesh: 41, 21\nview: 35, 25', 'curve: x\ntitle: f(1,200)\nname: 1,200\nlabel_x: a(1,200)', 'curve: 1200.5*x', 'points: [1, 2], [3, 4]'])
    assert.equal(EN.avisoDaVirgulaNoGrafico(EN.graficoNeutro(g(linhas))), null, linhas);
  assert.equal(ZH.avisoDaVirgulaNoGrafico(ZH.graficoNeutro('变量: x\n从: 0\n到: 1\n曲线: max(1,200.50, x)')).texto, '1,200.50 中的逗号有歧义。如果是一个数，请写 1200.50；如果是多个值，请加空格写成 1, 200.50');
  for (const l of ['pt-BR', 'es', 'ru']) assert.equal((await emLingua('naTela.ts', l)).avisoDaVirgulaNoGrafico('curva: max(1; 200,50; x)'), null, l);
});

test('number("1,200") digitado é recusado, com as duas leituras', async () => {
  const { emLingua } = await import('./apoio/em-lingua.mjs');
  const EN = await emLingua('naTela.ts', 'en'), nota = { recusa: true, texto: '1,200 is ambiguous. Write 1200 (with thousands) or 1.200 (decimal)' };
  for (const x of ['\\operatorname{number}\\left(\\text{"1,200"}\\right)=', "\\operatorname{number}\\left(\\text{''1,200''}\\right)="]) assert.deepEqual(EN.avisoDaVirgula(EN.formulaNeutra(x)), nota, x);
  for (const x of ['1.200', '1,20', '1200', '1,2000']) assert.equal(EN.avisoDaVirgula(EN.formulaNeutra(`\\operatorname{number}\\left(\\text{"${x}"}\\right)=`)), null, x);
  assert.equal((await emLingua('naTela.ts', 'pt-BR')).avisoDaVirgula('\\operatorname{numero}\\left(\\text{"1,200"}\\right)='), null);
});

test('number() com o texto que só se conhece ao calcular: a nota diz que ali a vírgula é decimal', async () => {
  const { emLingua } = await import('./apoio/em-lingua.mjs');
  const EN = await emLingua('naTela.ts', 'en'), ZH = await emLingua('naTela.ts', 'zh'), n = (x) => `2\\cdot\\operatorname{number}\\left(${x}\\right)=`;
  for (const x of ['t', '\\operatorname{concat}\\left(\\text{"1,200"},\\text{""}\\right)', '\\operatorname{concat}\\left(t,\\text{"200"}\\right)']) {
    assert.deepEqual(EN.avisoDaVirgula(EN.formulaNeutra(n(x))), { recusa: false, texto: 'inside text, the comma is always the decimal mark: “1,200” is read as 1.2' }, x);
    assert.deepEqual(ZH.avisoDaVirgula(ZH.formulaNeutra(n(x))), { recusa: false, texto: '在文本中，逗号始终表示小数点：“1,200” 读作 1.2' }, x);
  }
  assert.equal(EN.avisoDaVirgula(EN.formulaNeutra(n('\\text{"12.5"}'))), null);
  for (const l of ['pt-BR', 'es', 'ru']) assert.equal((await emLingua('naTela.ts', l)).avisoDaVirgula('\\operatorname{numero}\\left(t\\right)='), null, l);
});

test('a imagem da folha leva a nota: fórmula, fórmula em texto e gráfico; o texto corrigido à mão também', async () => {
  const { emLingua } = await import('./apoio/em-lingua.mjs');
  const EN = await emLingua('naTela.ts', 'en'), { montarSvg } = await emLingua('folha/copiaImagem.ts', 'en'), F = '\\max\\left(1{;}200{,}50;2\\right)=';
  const bloco = { tipo: 'pergunta', valor: '200,5', valor_latex: '200{,}5', erro: null, aviso: null };
  const { escreverTexto } = await emLingua('folha/texto.ts', 'en'), texto = escreverTexto([{ tipo: 'paragrafo', trechos: [{ texto: 'O valor ' }, { texto: '', formula: F }] }]);
  const grafico = { escala_x: 'linear', escala_y: 'linear', nome_x: 'x', series: [{ nome: 'max(1; 200,50; x)', tipo: 'funcao', modo: 'linha', x: [0, 1], y: [200.5, 200.5] }] };
  const regiao = (tipo, conteudo) => ({ id: 'r1', tipo, conteudo, pagina: 1, x: 10, y: 10, w: 120, h: 20 });
  const dito = (r, resultados) => { const s = montarSvg([r], resultados, { fundoBranco: true }); return (typeof s === 'string' ? s : s.svg).replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' '); };
  const NOTA = /the comma in 1,200\.50 is ambiguous/;
  assert.match(dito(regiao('formula', F), { r1: bloco }), NOTA);
  assert.match(dito(regiao('grafico', 'variavel: x\nde: 0\nate: 1\ncurva: max(1{;}200,50; x)'), { r1: { tipo: 'grafico', valor: null, grafico } }), NOTA);
  assert.match(dito(regiao('texto', texto), { 'r1~f1': bloco }), NOTA);
  assert.equal(EN.avisoDaVirgulaNaRegiao('formula', '\\texttt{max(1; 200,50; 2) =}', { de: '\\texttt{max(1; 200,50; 2) =}', latex: '\\max\\left(1;200{,}50;2\\right)=' }), null);
  assert.equal(EN.avisoDaVirgulaNaRegiao('formula', '\\texttt{1;200 [}'), null);
  assert.equal(EN.avisoDaVirgulaNaRegiao('texto', 'max(1;200)'), null);
});

test('o texto recusado vai ao arquivo igual em qualquer língua, e volta à tela na escrita dela', async () => {
  const { emLingua } = await import('./apoio/em-lingua.mjs');
  // o que se cola em português e o mesmo texto onde o ponto é o decimal
  for (const [pt, ponto] of [['1,6×10-19*2 =', '1.6×10-19*2 ='], ['3,0·108 =', '3.0·108 ='], ['9,8·10-2*2 =', '9.8·10-2*2 ='], ['2,5 x 10^3 =', '2.5 x 10^3 =']]) {
    const { cru, textoCru } = await emLingua('folha/textoCru.ts', 'pt-BR'), arquivo = cru(pt);
    for (const l of ['pt-BR', 'en', 'es', 'zh', 'ru']) {
      const N = await emLingua('naTela.ts', l), tela = N.formulaNaTela(arquivo), escrito = N.comPonto() ? ponto : pt;
      assert.equal(textoCru(tela), escrito, `${l}, na tela`);
      assert.equal(N.formulaNeutra(tela), arquivo, `${l}, no arquivo`);
      assert.equal(N.formulaNeutra(`x:=${tela}`), `x:=${arquivo}`, `${l}, no meio da fórmula`);
    }
  }
  const { textoCru } = await emLingua('folha/textoCru.ts', 'pt-BR');
  assert.equal(textoCru('\\texttt{3\\{,\\}0·108}'), '3,0·108', 'a folha já gravada com as chaves');
});

test('1.234,5 colado onde o ponto é o decimal: a mensagem mostra a escrita certa', async () => {
  const { emLingua } = await import('./apoio/em-lingua.mjs');
  const EN = await emLingua('naTela.ts', 'en'), aviso = (x) => EN.avisoDaVirgula(EN.formulaNeutra(x));
  for (const x of ['1.234,5=', '1.234,5\\cdot 2=']) assert.deepEqual(aviso(x), { recusa: true, texto: '1.234,5 is ambiguous. Write 1234.5, without a thousands separator' }, x);
  for (const x of ['\\max\\left(1.234,5\\right)=', '\\left\\lbrack1.234,5\\right\\rbrack=', '1.234=', '1.234\\cdot5=']) assert.ok(!aviso(x)?.recusa, x);
});

test('a barra não tira a dúvida do milhar: 4,115/2,263 dentro de função', async () => {
  const { emLingua } = await import('./apoio/em-lingua.mjs'), EN = await emLingua('naTela.ts', 'en');
  for (const x of ['\\max\\left(4,\\frac{115}{2},263,2\\right)=', '\\max\\left(4,\\frac{115}{7},2\\right)=', '\\max\\left(9,\\frac{1}{2},263\\right)=']) {
    const neutra = EN.formulaNeutra(x); assert.ok(neutra.includes('{;}'), neutra); assert.equal(EN.avisoDaVirgula(neutra)?.recusa, true, x); assert.equal(EN.formulaNaTela(neutra), x);
  }
  // o que veio do arquivo não tem dúvida: aparece com espaço, e volta igual
  for (const x of ['\\max\\left(4;\\frac{115}{2};263;2\\right)=', '\\max\\left(4;\\frac{11}{2};26\\right)=', '\\max\\left(\\frac{1}{2};200\\right)=', '\\max\\left(4{,}5;\\frac{115}{2}\\right)=']) {
    assert.equal(EN.formulaNeutra(EN.formulaNaTela(x)), x); assert.equal(EN.avisoDaVirgula(x), null, x);
  }
  assert.equal(EN.formulaNeutra('\\max\\left(4,\\frac{x}{2},26\\right)='), '\\max\\left(4;\\frac{x}{2};26\\right)=');
});

test('com ponto decimal, a vírgula entre inteiros numa lista com ; tem duas leituras', async () => {
  const { emLingua } = await import('./apoio/em-lingua.mjs');
  for (const l of ['en', 'zh']) {
    const T = await emLingua('naTela.ts', l), duvida = (x) => T.avisoDaVirgula(T.formulaNeutra(x));
    for (const x of ['\\max\\left(1,5;2\\right)=', '\\operatorname{media}\\left(1,5;2,5\\right)=', 'v:=\\left\\lbrack1,5;2\\right\\rbrack', '\\max\\left(2;1,5\\right)=', '\\max\\left(-1,5;2\\right)=', '\\left\\lbrack1,5\\mid2;3\\right\\rbrack',
      '2+\\max\\left(\\sin\\left(3\\right);1,5\\right)=', '\\max\\left(1,\\frac{5}{2};3\\right)=', '\\max\\left(\\frac{3}{2},5;2\\right)=', '\\max\\left(1,5\\left\\lbrack m\\right\\rbrack;2\\left\\lbrack m\\right\\rbrack\\right)=', '\\max\\left(12,75;2\\right)=']) {
      const neutra = T.formulaNeutra(x); assert.ok(neutra.includes('{;}'), `${x} ${neutra}`); assert.equal(duvida(x)?.recusa, true, x);
      assert.equal(T.formulaNeutra(T.formulaNaTela(neutra)), neutra, `volta igual: ${x}`); assert.match(T.formulaNaTela(neutra), /;/, 'o ; continua à vista');
    }
    for (const x of ['\\max\\left(1,2\\right)=', '\\max\\left(1,\\:2\\right)=', '\\max\\left(1.5,2\\right)=', '\\max\\left(1.5;2\\right)=', '\\max\\left(1,\\:5;2\\right)=', '\\max\\left(x,5;2\\right)=', '\\max\\left(1,2.5;3\\right)=', '\\max\\left(1.5,2;3\\right)=',
      '\\left\\lbrack1,2\\mid3,4\\right\\rbrack', '\\max\\left(\\min\\left(1,2\\right);3\\right)=', '\\max\\left(1,2,3;4\\right)=', '\\left\\lbrack1,2\\right\\rbrack+\\max\\left(1;2\\right)=', 'a_{1,2}+\\max\\left(1;2\\right)=']) {
      assert.ok(!T.formulaNeutra(x).includes('{;}'), `${x} ${T.formulaNeutra(x)}`);
    }
    assert.match(duvida('\\max\\left(1,5;2\\right)=').texto, /1\.5.*1, 5/);
  }
  // o que já está no arquivo não ganha dúvida, e o português com vírgula decimal não muda
  const EN = await emLingua('naTela.ts', 'en');
  for (const x of ['\\max\\left(1{,}5;2\\right)=', '\\max\\left(1;5;2\\right)=', '\\left\\lbrack1;2\\mid3;4\\right\\rbrack']) assert.equal(EN.formulaNeutra(EN.formulaNaTela(x)), x);
  const PT = await emLingua('naTela.ts', 'pt-BR'); assert.equal(PT.formulaNeutra('\\max\\left(1{,}5;2\\right)='), '\\max\\left(1{,}5;2\\right)=');
  assert.ok(EN.linearNeutro('max(1,5;2) =').includes('{;}') && !EN.linearNeutro('max(1, 5; 2) =').includes('{;}') && !EN.linearNeutro('max(1,5,2) =').includes('{;}'));
  assert.equal(EN.avisoDaVirgulaNoGrafico(EN.graficoNeutro('variavel: x\ncurva: max(1,5;x)'))?.recusa, true);
});

test('1,234.50 solto tem uma leitura só, e entra; 1,234, 1,23.4 e a lista continuam recusados', async () => {
  const { emLingua } = await import('./apoio/em-lingua.mjs');
  for (const l of ['en', 'zh']) {
    const T = await emLingua('naTela.ts', l), recusa = (x) => T.avisoDaVirgula(T.formulaNeutra(x))?.recusa === true;
    for (const [x, neutra] of [['1,234.50+1=', '1234{,}50+1='], ['12,345,678.9=', '12345678{,}9='], ['x:=1,234.5', 'x:=1234{,}5'], ['-1,234.5\\cdot2=', '-1234{,}5\\cdot2='], ['2+1,234.5\\left\\lbrack m\\right\\rbrack=', '2+1234{,}5\\left\\lbrack m\\right\\rbrack=']]) {
      assert.equal(T.formulaNeutra(x), neutra); assert.ok(!recusa(x), x);
    }
    assert.equal(T.linearNeutro('1,234.50 + 1 ='), '1234,50 + 1 =');
    for (const x of ['1,234+1=', '1,234,567=', '\\max\\left(1,234.50,2\\right)=', '\\left\\lbrack1,234.50\\mid2\\right\\rbrack=']) assert.ok(recusa(x), x);
    for (const x of ['1,23.4=', '1234,567.8=', '0,234.5=', '1,234.5\\ldots2000', 'a_1,234.5']) assert.ok(!T.formulaNeutra(x).includes('1234{,}'), `${x} ${T.formulaNeutra(x)}`);
  }
  const { semPontoDigitado } = await import('../src/teclasFormula.ts'); // o espelho, em português
  assert.equal(semPontoDigitado('1\\mathord{,}234{,}50+1=').replace(/\{,\}/g, ','), '1234,50+1=');
});

test('o resultado copiado leva a unidade entre colchetes para a conta', async () => {
  const { emLingua } = await import('./apoio/em-lingua.mjs');
  for (const l of ['pt-BR', 'en']) {
    const { unidadeEntreColchetes: u } = await emLingua('copiaDoResultado.ts', l);
    assert.equal(u('1234{,}5\\,\\mathrm{m}'), '1234{,}5\\left\\lbrack \\mathrm{m}\\right\\rbrack ');
    assert.equal(u('9{,}8\\,\\frac{\\mathrm{m}}{\\mathrm{s}^{2}}'), '9{,}8\\left\\lbrack \\frac{\\mathrm{m}}{\\mathrm{s}^{2}}\\right\\rbrack ');
    assert.equal(u('5\\,\\mathrm{kN}\\cdot \\mathrm{m}'), '5\\left\\lbrack \\mathrm{kN}\\cdot \\mathrm{m}\\right\\rbrack ');
    for (const x of ['1234{,}5', '\\mathrm{m}', '\\left(2+3\\mathrm{i}\\right)\\,\\mathrm{m}', '\\frac{\\pi}{2}', '2+3\\mathrm{i}']) assert.equal(u(x), null, x);
  }
});

test('no gráfico, a vírgula entre os argumentos leva espaço, e 1, 100 volta sem dúvida de milhar', async () => {
  const { graficoParaTela, graficoParaNeutro } = await import('../src/sintaxe.ts');
  for (const [idioma, chave] of [['en', 'curve'], ['zh', '曲线']]) {
    const tela = graficoParaTela('curva: sum(k;1;100;x^k)', idioma);
    assert.equal(tela, `${chave}: sum(k, 1, 100, x^k)`);
    assert.equal(graficoParaNeutro(tela, idioma), 'curva: sum(k; 1; 100; x^k)');
  }
  assert.equal(graficoParaTela('curva: sum(k;1;100;x^k)', 'es'), graficoParaTela('curva: sum(k;1;100;x^k)', 'ru').replace('кривая', 'curva'));
});

test('a sugestão do ano explica a duração em inglês e mantém a unidade no arquivo', () => {
  const s = N.sugestaoNaTela({ nome: 'ano', tipo: 'unidade', titulo: 'ano de 365 dias', inserir: '[ano]', busca: ['ano'] });
  assert.match(s.titulo, /365 days/);
  assert.equal(s.inserir, '[ano]');
});
