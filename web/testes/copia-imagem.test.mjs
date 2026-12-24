// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// copiar como imagem em alta definição (src/folha/copiaImagem.ts e formulaSvg.ts), sem janela.; o
// (colar no Word, no PowerPoint e no Giz Livre) fica para a VM. Dados sintéticos.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { deflateSync, crc32 as crcNode } from 'node:zlib';
import {
  pixels, pixelsPorMetro, cabeNoCanvas, montarSvg, pngComPpp, rasterizar, crc32, dimensoesImagem, nomeDaImagem,
  FORMULA_EM_MM,
} from '../src/folha/copiaImagem.ts';
import { formulaParaSvg } from '../src/folha/formulaSvg.ts';
import { conferirXml } from './apoio/xml.ts';

// ---------- apoio ----------

function bloco(tipo, dados) {
  const t = Buffer.from(tipo, 'latin1');
  const tam = Buffer.alloc(4); tam.writeUInt32BE(dados.length);
  const crc = Buffer.alloc(4); crc.writeUInt32BE(crcNode(Buffer.concat([t, dados])) >>> 0);
  return Buffer.concat([tam, t, dados, crc]);
}

/** PNG de verdade (RGBA), w x h, todo cinza; com `phys` já traz um pHYs de 72 ppp. */
function pngFalso(w, h, phys = false) {
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 6;
  const linhas = Buffer.alloc((w * 4 + 1) * h, 0x80);
  for (let y = 0; y < h; y++) linhas[y * (w * 4 + 1)] = 0;
  const partes = [Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), bloco('IHDR', ihdr)];
  if (phys) { const p = Buffer.alloc(9); p.writeUInt32BE(2835, 0); p.writeUInt32BE(2835, 4); p[8] = 1; partes.push(bloco('pHYs', p)); }
  partes.push(bloco('IDAT', deflateSync(linhas)), bloco('IEND', Buffer.alloc(0)));
  return new Uint8Array(Buffer.concat(partes));
}

function blocosPng(png) {
  const b = Buffer.from(png);
  const saida = [];
  let i = 8;
  while (i < b.length) {
    const tam = b.readUInt32BE(i), tipo = b.toString('latin1', i + 4, i + 8);
    const dados = b.subarray(i + 8, i + 8 + tam);
    const crcOk = b.readUInt32BE(i + 8 + tam) === (crcNode(b.subarray(i + 4, i + 8 + tam)) >>> 0);
    saida.push({ tipo, dados, crcOk });
    i += 12 + tam;
  }
  return saida;
}

const PNG_URL = `data:image/png;base64,${Buffer.from(pngFalso(40, 20)).toString('base64')}`;

const REGIOES = [
  { id: 'r1', tipo: 'texto', pagina: 1, x: 20, y: 20, w: 120, h: 10, conteudo: '# Divisor de tensão\nEntrada de **12 V**, saída para o conversor.' },
  { id: 'r2', tipo: 'formula', pagina: 1, x: 20, y: 40, w: 40, h: 10, conteudo: 'R_{2}:=4{,}7\\,\\mathrm{kΩ}', legenda: 'resistor de baixo' },
  { id: 'r3', tipo: 'formula', pagina: 1, x: 20, y: 55, w: 40, h: 14, conteudo: 'V_{s}:=\\frac{V_{e}\\cdot R_{2}}{R_{1}+R_{2}}' },
  { id: 'r4', tipo: 'formula', pagina: 1, x: 20, y: 75, w: 30, h: 10, conteudo: 'V_{s}=' },
  { id: 'r5', tipo: 'grafico', pagina: 1, x: 20, y: 95, w: 130, h: 90, conteudo: 'variavel: R_2' },
  { id: 'r6', tipo: 'imagem', pagina: 2, x: 30, y: 20, w: 60, h: 40, conteudo: PNG_URL, legenda: 'Figura 1: circuito <sintético>' },
];
const RESULTADOS = {
  r4: { tipo: 'pergunta', valor_latex: '3{,}84\\,\\mathrm{V}', erro: null, aviso: null },
  r5: { grafico: { escala_x: 'linear', escala_y: 'linear', nome_x: 'R_2', unidade_x: 'kΩ', unidade_y: 'V',
    series: [{ nome: 'V_s', x: [1, 2, 3], y: [1, 2, 2.5], modo: 'linha' }] } },
};

// ---------- tamanho em pixels e ppp ----------

test('pixels pela medida em mm e pelos ppp', () => {
  assert.equal(pixels(210, 300), 2480); // A4: 8,27 pol
  assert.equal(pixels(210, 600), 4961);
  assert.equal(pixels(25.4, 300), 300);
  assert.equal(pixels(25.4, 600), 600);
  assert.equal(pixels(0.001, 300), 1);
  assert.equal(pixelsPorMetro(300), 11811);
  assert.equal(pixelsPorMetro(600), 23622);
});

test('limite do canvas do WebView2', () => {
  assert.ok(cabeNoCanvas(4961, 7016)); // A4 inteiro a 600 ppp
  assert.ok(!cabeNoCanvas(40000, 10));
  assert.ok(!cabeNoCanvas(20000, 20000));
});

// ---------- SVG ----------

test('a folha de exemplo vira um SVG válido, em mm, com tudo dentro', () => {
  const m = montarSvg(REGIOES, RESULTADOS, { fundo: 'branco' });
  const x = conferirXml(m.svg);
  assert.deepEqual(x.erros, []);
  assert.equal(x.raiz, 'svg');
  assert.equal(x.atributosRaiz.xmlns, 'http://www.w3.org/2000/svg');
  assert.equal(x.atributosRaiz.width, `${Math.round(m.larguraMm * 1000) / 1000}mm`);
  assert.equal(x.atributosRaiz.viewBox, `0 0 ${Math.round(m.larguraMm * 1000) / 1000} ${Math.round(m.alturaMm * 1000) / 1000}`);
  assert.deepEqual(m.regioes, ['r1', 'r2', 'r3', 'r4', 'r5', 'r6']);
  // fórmulas em caminhos (vetor), gráfico com a curva, imagem embutida, texto e legendas escritos
  assert.ok(x.marcas.filter((t) => t === 'path').length > 20);
  assert.ok(x.marcas.includes('polyline'));
  assert.ok(x.marcas.includes('image'));
  assert.match(m.svg, /Divisor de tensão/);
  assert.match(m.svg, /resistor de baixo/);
  assert.match(m.svg, /Figura 1: circuito &lt;sintético&gt;/);
  assert.match(m.svg, /<rect width="[\d.]+" height="[\d.]+" fill="#ffffff"\/>/);
  // nada que rode nem que busque de fora
  assert.ok(!x.marcas.some((t) => ['script', 'foreignObject', 'iframe', 'use'].includes(t)));
  assert.deepEqual([...m.svg.matchAll(/https?:\/\/[^"\s]+/g)].map((a) => a[0]).filter((u) => u !== 'http://www.w3.org/2000/svg'), []);
  assert.deepEqual([...m.svg.matchAll(/href="([^"]*)"/g)].map((a) => a[1].slice(0, 22)), ['data:image/png;base64,']);
});

test('fundo transparente não pinta o fundo', () => {
  const m = montarSvg(REGIOES, RESULTADOS, { fundo: 'transparente' });
  assert.doesNotMatch(m.svg, /fill="#ffffff"/);
  assert.deepEqual(conferirXml(m.svg).erros, []);
});

test('só as regiões selecionadas entram, e a imagem fica do tamanho delas', () => {
  const tudo = montarSvg(REGIOES, RESULTADOS, { fundo: 'branco' });
  const duas = montarSvg(REGIOES, RESULTADOS, { fundo: 'branco' }, ['r2', 'r3']);
  assert.deepEqual(duas.regioes, ['r2', 'r3']);
  assert.ok(duas.alturaMm < 40 && duas.alturaMm < tudo.alturaMm);
  assert.doesNotMatch(duas.svg, /Divisor de tensão|polyline|<image/);
});

test('páginas diferentes ficam uma embaixo da outra, sem a página em branco no meio', () => {
  const m = montarSvg(REGIOES, RESULTADOS, { fundo: 'branco' });
  assert.ok(m.alturaMm < 297, `altura ${m.alturaMm}`); // duas páginas viram uma tira, não 594 mm
  const img = /<image x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"/.exec(m.svg);
  assert.equal(Number(img[3]), 60);
  assert.equal(Number(img[4]), 30); // 40 x 20 px, na largura de 60 mm
  assert.ok(Number(img[2]) > 160, 'a imagem da página 2 vem depois do gráfico da página 1');
});

test('sem conteúdo, recusa com motivo em português', () => {
  assert.throws(() => montarSvg([{ id: 'a', tipo: 'formula', pagina: 1, x: 0, y: 0, w: 1, h: 1, conteudo: ' ' }], {}, { fundo: 'branco' }), /nada para copiar/);
});

test('fórmula 2D nítida: fração com barra, índices menores, resultado ao lado', () => {
  const frac = formulaParaSvg('V_{s}:=\\frac{V_{e}\\cdot R_{2}}{R_{1}+R_{2}}');
  assert.match(frac.corpo, /<rect /, 'a barra da fração é um retângulo vetorial');
  assert.match(frac.corpo, /scale\(0\.707\)/, 'o índice sai em tamanho de índice (70,7%)');
  assert.ok(frac.caixa[3] > 2000, 'a fração tem altura de duas linhas');
  const simples = formulaParaSvg('x');
  assert.ok(frac.caixa[3] > 1.8 * simples.caixa[3]);
  // na escala de 600 ppp, a fração tem mais de 250 px de altura: nítida para ampliar a 400% (A11)
  assert.ok(pixels((frac.caixa[3] / 1000) * FORMULA_EM_MM, 600) > 250);
  // pergunta: o resultado entra ao lado, como na tela
  const m = montarSvg(REGIOES, RESULTADOS, { fundo: 'branco' }, ['r4']);
  assert.equal(formulasDoSvg(m.svg).length, 2);
  // erro de LaTeX não derruba a cópia
  assert.doesNotThrow(() => formulaParaSvg('\\frac{'));
});

test('erro e aviso aparecem embaixo da fórmula, como no PDF', () => {
  const m = montarSvg([REGIOES[1]], { r2: { tipo: 'definicao', erro: 'unidade desconhecida' } }, { fundo: 'branco' });
  assert.match(m.svg, /unidade desconhecida/);
});

test('texto escapado: nada de marca vinda do memorial', () => {
  const r = [{ id: 't', tipo: 'texto', pagina: 1, x: 20, y: 20, w: 80, h: 10, conteudo: 'a <script>x</script> & b' }];
  const m = montarSvg(r, {}, { fundo: 'branco' });
  assert.deepEqual(conferirXml(m.svg).erros, []);
  assert.ok(!conferirXml(m.svg).marcas.includes('script'));
});

test('texto longo quebra na largura da região', () => {
  const r = [{ id: 't', tipo: 'texto', pagina: 1, x: 20, y: 20, w: 40, h: 10, conteudo: 'palavra '.repeat(30) }];
  const m = montarSvg(r, {}, { fundo: 'branco' });
  assert.ok((m.svg.match(/<text /g) || []).length > 5);
  assert.ok(m.larguraMm <= 40 + 6 + 0.001);
});

test('medidas da imagem embutida (PNG, JPEG, SVG)', () => {
  assert.deepEqual(dimensoesImagem(PNG_URL), [40, 20]);
  const jpeg = Buffer.from([0xff, 0xd8, 0xff, 0xe0, 0, 4, 0, 0, 0xff, 0xc0, 0, 11, 8, 0, 30, 0, 50, 3, 1, 1, 1, 0, 0]);
  assert.deepEqual(dimensoesImagem(`data:image/jpeg;base64,${jpeg.toString('base64')}`), [50, 30]);
  const svg = Buffer.from('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 60"></svg>');
  assert.deepEqual(dimensoesImagem(`data:image/svg+xml;base64,${svg.toString('base64')}`), [120, 60]);
  assert.equal(dimensoesImagem('https://exemplo.invalido/a.png'), null);
});

// ---------- PNG ----------

test('o PNG ganha os ppp no bloco pHYs, logo depois do IHDR, com CRC certo', () => {
  const saida = pngComPpp(pngFalso(3, 2), 600);
  const bl = blocosPng(saida);
  assert.deepEqual(bl.map((b) => b.tipo), ['IHDR', 'pHYs', 'IDAT', 'IEND']);
  assert.ok(bl.every((b) => b.crcOk));
  const p = bl[1].dados;
  assert.deepEqual([p.readUInt32BE(0), p.readUInt32BE(4), p[8]], [23622, 23622, 1]);
});

test('o pHYs que já existia é trocado, não repetido', () => {
  const bl = blocosPng(pngComPpp(pngFalso(3, 2, true), 300));
  assert.equal(bl.filter((b) => b.tipo === 'pHYs').length, 1);
  assert.equal(bl.find((b) => b.tipo === 'pHYs').dados.readUInt32BE(0), 11811);
});

test('crc32 igual ao do zlib', () => {
  const b = new TextEncoder().encode('MC Livre 300 ppp');
  assert.equal(crc32(b), crcNode(b) >>> 0);
  assert.throws(() => pngComPpp(new Uint8Array(40), 300), /não é um PNG/);
});

// ---------- rasterizar (fábrica falsa, sem janela) ----------

function fabricaFalsa(registro) {
  return {
    imagem: async (svg) => { registro.svg = svg; return { falsa: true }; },
    canvas: () => {
      const tela = {
        width: 0, height: 0,
        getContext: () => ({ drawImage: (img, x, y, w, h) => { registro.desenho = [x, y, w, h]; } }),
        toBlob: (cb, tipo) => { registro.tipo = tipo; cb(new Blob([pngFalso(tela.width % 50 || 1, 1)])); },
      };
      registro.tela = tela;
      return tela;
    },
  };
}

test('rasterizar pede o canvas no tamanho exato dos ppp e grava os ppp no PNG', async () => {
  const m = montarSvg(REGIOES, RESULTADOS, { fundo: 'branco' }, ['r2', 'r3', 'r4']);
  for (const ppp of [300, 600]) {
    const reg = {};
    const png = await rasterizar(m, ppp, fabricaFalsa(reg));
    assert.equal(reg.tela.width, pixels(m.larguraMm, ppp));
    assert.equal(reg.tela.height, pixels(m.alturaMm, ppp));
    assert.deepEqual(reg.desenho, [0, 0, reg.tela.width, reg.tela.height]);
    assert.equal(reg.tipo, 'image/png');
    assert.equal(reg.svg, m.svg);
    const phys = blocosPng(png).find((b) => b.tipo === 'pHYs').dados;
    assert.equal(phys.readUInt32BE(0), pixelsPorMetro(ppp));
  }
  // 600 ppp tem o dobro de pixels de 300 ppp em cada lado (com o arredondamento de um pixel)
  const a = {}, b = {};
  await rasterizar(m, 300, fabricaFalsa(a));
  await rasterizar(m, 600, fabricaFalsa(b));
  assert.ok(Math.abs(b.tela.width - 2 * a.tela.width) <= 1);
});

test('rasterizar recusa ppp fora da lista e imagem grande demais', async () => {
  const m = montarSvg(REGIOES, RESULTADOS, { fundo: 'branco' });
  await assert.rejects(rasterizar(m, 450, fabricaFalsa({})), /300 ou 600/);
  await assert.rejects(rasterizar({ ...m, alturaMm: 2000 }, 600, fabricaFalsa({})), /grande demais/);
});

// ---------- sem rede ----------

test('montar e rasterizar não usam rede', async () => {
  const usos = [];
  const guardado = { fetch: globalThis.fetch, XMLHttpRequest: globalThis.XMLHttpRequest, WebSocket: globalThis.WebSocket, EventSource: globalThis.EventSource };
  globalThis.fetch = (...a) => { usos.push(['fetch', String(a[0])]); throw new Error('rede'); };
  globalThis.XMLHttpRequest = function () { usos.push(['xhr']); throw new Error('rede'); };
  globalThis.WebSocket = function () { usos.push(['ws']); throw new Error('rede'); };
  globalThis.EventSource = function () { usos.push(['sse']); throw new Error('rede'); };
  try {
    const m = montarSvg(REGIOES, RESULTADOS, { fundo: 'transparente' });
    formulaParaSvg('\\sum_{i=1}^{n}i^{2}+\\sqrt[3]{x}+\\prod_{k=1}^{3}k+\\sin\\left(\\alpha\\right)');
    await rasterizar(montarSvg(REGIOES, RESULTADOS, { fundo: 'branco' }, ['r2']), 600, fabricaFalsa({}));
    assert.ok(m.svg.length > 1000);
  } finally {
    Object.assign(globalThis, guardado);
  }
  assert.deepEqual(usos, []);
});

test('nome sugerido para salvar', () => {
  assert.equal(nomeDaImagem('Divisor: 12 V', 'x.mcl', 'png'), 'Divisor_ 12 V.png');
  assert.equal(nomeDaImagem(undefined, 'ponte.mcl', 'svg'), 'ponte.svg');
});

// a legenda sai igual na cópia como imagem (o mesmo desenho do gráfico da tela)
test('legenda do gráfico na cópia como imagem', () => {
  const res = { ...RESULTADOS, r5: { grafico: { ...RESULTADOS.r5.grafico, series: [{ ...RESULTADOS.r5.grafico.series[0], legenda: 'saída' }] } } };
  const m = montarSvg(REGIOES, res, { fundo: 'branco' });
  const svg = typeof m === 'string' ? m : m.svg;
  assert.match(svg, /class="legenda"/);
  assert.match(svg, />saída<\/text>/);
});

// a substituição sai igual na cópia como imagem
import { partesDaSubstituicao } from '../src/folha/copiaImagem.ts';
import { formulasDoSvg } from './apoio/formulas-svg.mjs';

test('a linha substituída entra entre a fórmula e o resultado', () => {
  const b = { tipo: 'pergunta', valor_latex: '24\\ \\mathrm{W}', latex_substituida: '12\\ \\mathrm{V}\\cdot2\\ \\mathrm{A}', substituir: true };
  assert.deepEqual(partesDaSubstituicao(b), { meio: '12\\ \\mathrm{V}\\cdot2\\ \\mathrm{A}=', valor: '24\\ \\mathrm{W}' });
  assert.equal(partesDaSubstituicao({ ...b, tipo: 'definicao' }).meio, '=12\\ \\mathrm{V}\\cdot2\\ \\mathrm{A}=');
  assert.equal(partesDaSubstituicao({ ...b, substituir: false }), null);
  assert.equal(partesDaSubstituicao({ ...b, latex_substituida: null }), null, 'sem variável não mostra');
  assert.equal(partesDaSubstituicao({ ...b, erro: 'x' }), null);
  assert.equal(partesDaSubstituicao({ ...b, tipo: 'desligada' }), null);
  const regiao = [{ id: 'r1', tipo: 'formula', pagina: 1, x: 20, y: 20, w: 40, h: 10, conteudo: 'P=V\\cdot I=' }];
  const com = montarSvg(regiao, { r1: b }, { fundo: 'branco' });
  const sem = montarSvg(regiao, { r1: { ...b, substituir: false } }, { fundo: 'branco' });
  assert.ok(com.larguraMm > sem.larguraMm + 10, 'a imagem com a substituição é mais larga');
  assert.equal(formulasDoSvg(com.svg).length, 3, 'fórmula, substituição e resultado');
});

// ---- ----
test('a linha da seção sai na imagem, com o título; o título 3 sai em negrito', async () => {
  const { montarSvg } = await import('../src/folha/copiaImagem.ts');
  const regioes = [
    { id: 's1', tipo: 'secao', pagina: 1, x: 15, y: 20, w: 180, h: 7, conteudo: 'Cargas & fontes', fechada: true },
    { id: 't1', tipo: 'texto', pagina: 1, x: 15, y: 30, w: 60, h: 10, conteudo: '### Nível 3' },
  ];
  const m = montarSvg(regioes, {}, { fundo: 'branco' });
  assert.match(m.svg, /Cargas &amp; fontes<\/text>/);
  assert.match(m.svg, /font-weight="700"[^>]*>Nível 3/);
  assert.deepEqual(m.regioes, ['s1', 't1']);
});

// Prova com janela no PC: o grau da forma polar saía "\degree" em vermelho, e a letra com acento ou
// cedilha (fora das fontes do MathJax) ficava com a largura errada ("aç o 1020").
test('o \\degree do motor vira o sinal de grau na imagem', async () => {
  const { formulaParaSvg } = await import('../src/folha/formulaSvg.ts');
  const r = formulaParaSvg('11{,}18\\angle 26{,}565\\degree \\,\\mathrm{\\Omega}');
  assert.doesNotMatch(r.corpo, /degree/);
  assert.doesNotMatch(r.corpo, /fill="red"|color="red"/);
});

test('letra com cedilha ou til no texto ocupa a largura de uma letra', async () => {
  const { formulaParaSvg, larguraDoTexto } = await import('../src/folha/formulaSvg.ts');
  const com = formulaParaSvg('\\text{"ação"}');
  const sem = formulaParaSvg('\\text{"ao"}');
  const extra = com.caixa[2] - sem.caixa[2];
  assert.ok(extra > 350 && extra < 1000, `as duas letras somaram ${extra}`);
  // depois do ç, o ã começa meio em adiante (e não em cima do ç nem longe dele)
  const xs = [...com.corpo.matchAll(/<text transform="translate\(([\d.]+),/g)].map((m) => Number(m[1]));
  assert.equal(xs.length, 2);
  assert.ok(xs[1] - xs[0] > 350 && xs[1] - xs[0] < 520, `distância ${xs[1] - xs[0]}`);
  assert.equal(larguraDoTexto('ab', 100), 100);
});

test('o traço entre as colunas da tabela da faixa tem espessura na imagem', async () => {
  const { formulaParaSvg } = await import('../src/folha/formulaSvg.ts');
  const r = formulaParaSvg('\\begin{array}{c|c}\\underline{x}&\\underline{y}\\\\0&0\\\\1&1\\end{array}');
  const linhas = r.corpo.match(/<line[^>]*>/g) ?? [];
  assert.equal(linhas.length, 1);
  assert.match(linhas[0], /stroke-width="70"/);
});

test('região desligada sai em cinza na imagem, como na tela e no PDF', () => {
  const com = montarSvg(REGIOES, RESULTADOS, { fundo: 'branco', desligadas: ['r4'] }, ['r4']);
  assert.match(com.svg, /<g opacity="0\.45">/);
  const sem = montarSvg(REGIOES, RESULTADOS, { fundo: 'branco' }, ['r4']);
  assert.doesNotMatch(sem.svg, /opacity="0\.45"/);
});

// prova no PC: na cópia, o texto quebrava antes da tela (a largura das palavras era uma média, maior que
// a da fonte). Na janela, a largura vem da fonte (measureText); aqui, um medidor de mentira no lugar dele.
test('texto da cópia quebra pela largura medida na fonte, no mesmo espaço de dentro da região da tela', async () => {
  const { usarMedidor, larguraTexto, RECUO_TEXTO_MM } = await import('../src/folha/copiaImagem.ts');
  const fontes = [];
  usarMedidor((t, f) => { fontes.push(f); return [...t].length * parseFloat(/(\d+(\.\d+)?)px/.exec(f)[1]) * 0.45; });
  try {
    assert.ok(Math.abs(larguraTexto('abcd', 4) - 4 * 4 * 0.45) < 1e-9);
    larguraTexto('x', 4, true, true, 'Georgia');
    assert.match(fontes.at(-1), /^italic 700 40px "Georgia", "Segoe UI", sans-serif$/);
    // 41 letras de 11 pt numa linha: pela média (0,52 em) não cabiam; pela fonte (0,45 em), cabem
    const frase = 'abcde fghij klmno pqrst uvwxy zabcd efghi';
    const w = frase.length * 11 * 25.4 / 72 * 0.45 + RECUO_TEXTO_MM + 0.2;
    const r = [{ id: 't', tipo: 'texto', pagina: 1, x: 20, y: 20, w, h: 10, conteudo: frase }];
    assert.equal((montarSvg(r, {}, { fundo: 'branco' }).svg.match(/<text /g) || []).length, 1, 'uma linha, como na tela');
    const estreita = [{ ...r[0], w: w - 8 }];
    assert.equal((montarSvg(estreita, {}, { fundo: 'branco' }).svg.match(/<text /g) || []).length, 2);
  } finally {
    usarMedidor(undefined);
  }
});

// prova no PC: pelo navigator.clipboard, o WebView2 regravava o PNG e tirava os ppp. Na janela, a cópia
// vai pela janela (janela/src/area_transferencia.rs, com testes no cargo test), e a página confere os ppp lidos de volta.
test('cópia como imagem vai pela janela e confere os ppp lidos da área de transferência', async () => {
  const { avisoDaCopia } = await import('../src/folha.ts');
  assert.equal(avisoDaCopia(300, 300, '2 regiões'), 'Imagem copiada: 2 regiões, 300 ppp. Cole no outro programa.');
  assert.match(avisoDaCopia(600, 96, '1 região'), /ficou com 96 ppp \(pedidos 600\)/);
  assert.match(avisoDaCopia(300, null, '1 região'), /sem os ppp/);
  const { readFileSync } = await import('node:fs');
  const folha = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8');
  const copiar = folha.slice(folha.indexOf('async function copiarComoImagem'), folha.indexOf('async function salvarComoImagem'));
  assert.ok(copiar.indexOf('copiarImagemPelaJanela(png)') > 0 && copiar.indexOf('copiarImagemPelaJanela(png)') < copiar.indexOf('navigator.clipboard'),
    'na janela, a cópia não passa pelo navigator.clipboard');
  const main = readFileSync(new URL('../../janela/src/main.rs', import.meta.url), 'utf8');
  assert.match(main, /fn copiar_imagem\(/);
  assert.match(main, /generate_handler!\[[^\]]*copiar_imagem/);
});
