// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// cabeçalho e rodapé (src/folha/cabecalho.ts), o arquivo (arquivo.ts) e a imagem da página
// inteira (copiaImagem.ts), sem janela. Dados sintéticos; o autor dos exemplos é fictício.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  deFabrica, lerCabecalhoRodape, preencherCampos, partesDaPagina, trechosDaParte, faixasDaPagina, htmlDosTrechos,
  svgDasFaixas, limparParte, limparAutor, CAMPOS, MAX_PARTE,
} from '../src/folha/cabecalho.ts';
import { folhaParaArquivo, arquivoParaFolha } from '../src/folha/arquivo.ts';
import { novaFolha } from '../src/folha/modelo.ts';
import { montarSvg } from '../src/folha/copiaImagem.ts';

const VALORES = { titulo: 'Viga V1', arquivo: 'viga.mcl', data: '14/12/2030', paginas: 3, autor: 'Pessoa Fictícia' };
const texto = (trechos) => trechos.map((t) => t.texto).join('');
const LOGO = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==';

test('modelo de fábrica: título e data no cabeçalho, "página X de Y" no rodapé, autor vazio', () => {
  const f = deFabrica();
  assert.deepEqual(f.cabecalho, { esquerda: '{titulo}', centro: '', direita: '{data}' });
  assert.deepEqual(f.rodape, { esquerda: '', centro: 'página {pagina} de {paginas}', direita: '' });
  assert.equal(f.ligado, true);
  assert.equal(f.primeira_diferente, false);
  assert.equal(f.logo, null);
  assert.deepEqual([...CAMPOS], ['titulo', 'arquivo', 'data', 'pagina', 'paginas', 'autor']);
  // folha nova: sem autor e sem o dicionário (o arquivo não ganha linha)
  const d = folhaParaArquivo(novaFolha());
  assert.ok(!('autor' in d) && !('cabecalho_rodape' in d));
});

test('campos preenchidos como no motor (formato.preencher_campos)', () => {
  assert.equal(preencherCampos('{titulo} · {arquivo} · {data} · {pagina}/{paginas} · {autor}', { ...VALORES, pagina: 2 }),
    'Viga V1 · viga.mcl · 14/12/2030 · 2/3 · Pessoa Fictícia');
  assert.equal(preencherCampos('{desconhecido} {autor}', {}), '{desconhecido} {autor}', 'o que não veio fica como está');
  assert.equal(preencherCampos('\\{titulo}', VALORES), '{titulo}', '\\{ é a chave escrita');
  // na parte formatada, o Markdown é lido antes: o * do título não vira itálico
  const t = trechosDaParte('**Memorial** {titulo}', { titulo: 'Viga *V1*' });
  assert.deepEqual(t, [{ texto: 'Memorial', negrito: true }, { texto: ' Viga *V1*' }]);
  assert.equal(texto(trechosDaParte('\\{titulo\\} {titulo}', VALORES)), '{titulo} Viga V1');
});

test('formatação de texto nas partes, em HTML escapado', () => {
  const t = trechosDaParte('[{autor}]{sublinhado cor=#c00000 tamanho=9} *<b>*', VALORES);
  assert.equal(htmlDosTrechos(t), '<span style="text-decoration:underline;color:#c00000;font-size:9pt">Pessoa Fictícia</span> '
    + '<span style="font-style:italic">&lt;b&gt;</span>');
});

test('primeira página diferente', () => {
  const cr = { ...deFabrica(), primeira_diferente: true,
    primeira: { cabecalho: { esquerda: '', centro: '**Memorial de cálculo**', direita: '' }, rodape: { esquerda: '', centro: '', direita: '' } } };
  assert.equal(partesDaPagina(cr, 1).cabecalho.centro, '**Memorial de cálculo**');
  assert.equal(partesDaPagina(cr, 2).cabecalho.esquerda, '{titulo}');
  const p1 = faixasDaPagina(cr, 1, VALORES), p2 = faixasDaPagina(cr, 2, VALORES);
  assert.equal(texto(p1.cabecalho.partes.centro), 'Memorial de cálculo');
  assert.equal(texto(p1.rodape.partes.centro), '');
  assert.equal(texto(p2.cabecalho.partes.esquerda), 'Viga V1');
  assert.equal(texto(p2.rodape.partes.centro), 'página 2 de 3');
  // desligada: nada (vale também para a primeira)
  assert.equal(faixasDaPagina({ ...cr, ligado: false }, 1, VALORES), null);
  // com a "primeira diferente" desligada, a primeira usa as partes comuns
  assert.equal(texto(faixasDaPagina({ ...cr, primeira_diferente: false }, 1, VALORES).cabecalho.partes.esquerda), 'Viga V1');
});

test('leitura cuidadosa do que veio do arquivo', () => {
  const lido = lerCabecalhoRodape({ ligado: false, cabecalho: { esquerda: 'a\nb', centro: 5 }, logo: 'http://fora/logo.png',
    logo_lugar: 'meio', primeira: null });
  assert.equal(lido.ligado, false);
  assert.equal(lido.cabecalho.esquerda, 'a b');
  assert.equal(lido.cabecalho.centro, '', 'o que não é texto fica com a fábrica');
  assert.equal(lido.cabecalho.direita, '{data}');
  assert.equal(lido.logo, null, 'endereço de fora não entra');
  assert.equal(lido.logo_lugar, 'esquerda');
  assert.deepEqual(lido.primeira, deFabrica().primeira);
  assert.equal(lerCabecalhoRodape({ logo: LOGO }).logo, LOGO);
  assert.equal(limparParte('x'.repeat(400)).length, MAX_PARTE);
  assert.equal(limparAutor('  Pessoa   Fictícia \n'), 'Pessoa Fictícia');
});

test('ida e volta no arquivo: autor e cabeçalho e rodapé (como o motor manda ao abrir)', () => {
  const doMotor = { titulo: 'Viga V1', papel: 'A4', orientacao: 'retrato', criado_por: 'professor', autor: 'Pessoa Fictícia',
    cabecalho_extra: {}, outros_blocos: [], regioes: [],
    cabecalho_rodape: { ...deFabrica(), primeira_diferente: true, logo: LOGO, logo_lugar: 'direita' } };
  const f = arquivoParaFolha(doMotor);
  assert.equal(f.autor, 'Pessoa Fictícia');
  assert.equal(f.cabecalhoRodape.logo_lugar, 'direita');
  const volta = folhaParaArquivo(f);
  assert.equal(volta.autor, 'Pessoa Fictícia');
  assert.deepEqual(volta.cabecalho_rodape, doMotor.cabecalho_rodape);
});

test('SVG das faixas: campos preenchidos, logo no lugar, texto escapado', () => {
  const cr = { ...deFabrica(), logo: LOGO, cabecalho: { esquerda: '{titulo}', centro: '<x>', direita: '{data}' } };
  const svg = svgDasFaixas(faixasDaPagina(cr, 1, VALORES), 210, 297, 15);
  assert.match(svg, /<image x="15" y="3.5" width="8" height="8"[^>]*href="data:image\/png;base64,/);
  assert.match(svg, /text-anchor="start"[^>]*><tspan>Viga V1<\/tspan>/);
  assert.match(svg, /text-anchor="end"[^>]*><tspan>14\/12\/2030<\/tspan>/);
  assert.match(svg, /&lt;x&gt;/);
  assert.match(svg, /página 1 de 3/);
  // o rodapé fica no meio da margem de baixo: 297 − 7,5 + 1,05
  assert.match(svg, /y="290.55"[^>]*><tspan>página 1 de 3/);
});

test('imagem da página inteira leva cabeçalho e rodapé; a cópia de regiões selecionadas não', () => {
  const regioes = [
    { id: 'r1', tipo: 'texto', pagina: 1, x: 20, y: 30, w: 60, h: 10, conteudo: 'Primeira página' },
    { id: 'r2', tipo: 'texto', pagina: 2, x: 20, y: 30, w: 60, h: 10, conteudo: 'Segunda página' },
  ];
  const cr = { ...deFabrica(), primeira_diferente: true,
    primeira: { cabecalho: { esquerda: '', centro: 'Capa {autor}', direita: '' }, rodape: { esquerda: '', centro: '', direita: '' } } };
  const paginas = { larguraMm: 210, alturaMm: 297, margemMm: 15, total: 2, faixas: (p) => faixasDaPagina(cr, p, { ...VALORES, paginas: 2 }) };
  const inteira = montarSvg(regioes, {}, { fundo: 'branco', paginas });
  assert.equal(inteira.larguraMm, 210);
  assert.equal(inteira.alturaMm, 297 * 2 + 5);
  assert.ok(inteira.svg.includes('Capa Pessoa Fictícia'), 'primeira página diferente');
  assert.ok(inteira.svg.includes('página 2 de 2'));
  assert.ok(!inteira.svg.includes('página 1 de 2'), 'a primeira não tem rodapé');
  assert.ok(inteira.svg.includes('Segunda página'));
  // regiões selecionadas: só a faixa ocupada, sem cabeçalho nem rodapé, mesmo com as páginas pedidas
  const sel = montarSvg(regioes, {}, { fundo: 'branco', paginas }, ['r2']);
  assert.ok(!sel.svg.includes('Viga V1') && !sel.svg.includes('página 2 de 2') && !sel.svg.includes('14/12/2030'));
  assert.ok(sel.alturaMm < 50);
  // sem as páginas (cabeçalho desligado na folha), a folha toda também sai recortada, como antes
  const recortada = montarSvg(regioes, {}, { fundo: 'branco' });
  assert.ok(!recortada.svg.includes('página 2 de 2'));
});

// falta para a 1.0: a largura do texto ao lado do logo vem da fonte de verdade (medidaTexto.ts), não da média
test('texto ao lado do logo: largura medida na fonte, com negrito e tamanho de cada trecho', async () => {
  const { usarMedidor } = await import('../src/folha/copiaImagem.ts');
  const { larguraDaParte, svgDaFaixa } = await import('../src/folha/cabecalho.ts');
  const pedidos = [];
  // um medidor falso: 1 px por letra estreita (i, l) e 3 px pelas outras, na letra de 10 px
  usarMedidor((t, fonte) => { pedidos.push(fonte); return [...t].reduce((s, c) => s + ('il'.includes(c) ? 1 : 3), 0) * parseFloat(/(\d+(\.\d+)?)px/.exec(fonte)[1]) / 10; });
  try {
    const estreito = [{ texto: 'iiii' }], largo = [{ texto: 'MMMM' }];
    assert.ok(larguraDaParte(estreito) < larguraDaParte(largo) / 2, 'a média dava o mesmo para os dois');
    larguraDaParte([{ texto: 'a', negrito: true, tamanho: 12 }]);
    assert.match(pedidos.at(-1), /^700 /, 'negrito vai para a fonte medida');
    // o logo do centro fica encostado no texto medido: logo, vão de 2 mm e o texto, centrados juntos
    const f = { logo: 'data:image/png;base64,AAAA', logoLugar: 'centro', partes: { esquerda: [], centro: largo, direita: [] } };
    const svg = svgDaFaixa(f, 15, 195, 7.5);
    const xLogo = Number(/<image x="([\d.]+)"/.exec(svg)[1]);
    const xTexto = Number(/<text x="([\d.]+)"/.exec(svg)[1]);
    const w = larguraDaParte(largo);
    assert.ok(Math.abs((xLogo + (xTexto + w)) / 2 - 105) < 0.1, 'o grupo logo + texto fica no meio da página');
  } finally { usarMedidor(undefined); }
});
