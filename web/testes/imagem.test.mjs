// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// imagem (src/folha/imagem.ts e o modelo), sem janela.
import { test } from 'node:test';
import { readFileSync } from './apoio/fonte.mjs';
import assert from 'node:assert/strict';
import { validarImagem, tipoDaImagem, urlSegura, MAX_BYTES, MAX_ARQUIVO, bytesNoArquivo, conferirTamanhoNoArquivo } from '../src/folha/imagem.ts';
import { novaFolha, criarRegiao, redimensionar, mudarLegenda } from '../src/folha/modelo.ts';
import { folhaParaArquivo, arquivoParaFolha } from '../src/folha/arquivo.ts';

const PNG = new Uint8Array([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0, 0, 0, 13]);
const JPG = new Uint8Array([0xff, 0xd8, 0xff, 0xe0, 0, 16]);
const svg = (s) => new TextEncoder().encode(s);

test('assinatura do arquivo decide o tipo, não o nome', () => {
  assert.equal(tipoDaImagem(PNG), 'png');
  assert.equal(tipoDaImagem(JPG), 'jpeg');
  assert.equal(tipoDaImagem(svg('<?xml version="1.0"?><svg xmlns="http://www.w3.org/2000/svg"/>')), 'svg');
  assert.equal(tipoDaImagem(svg('MZ\x90\x00 executável')), null);
  assert.match(validarImagem(PNG).url, /^data:image\/png;base64,/);
});

test('recusas: tipo, tamanho e SVG com script ou evento', () => {
  assert.throws(() => validarImagem(svg('GIF89a')), /PNG, JPG ou SVG/);
  assert.throws(() => validarImagem(new Uint8Array(MAX_BYTES + 1)), /grande demais/);
  assert.throws(() => validarImagem(svg('<svg><script>alert(1)</script></svg>')), /script/);
  assert.throws(() => validarImagem(svg('<svg onload="alert(1)"/>')), /script ou evento/);
  assert.throws(() => validarImagem(svg('<svg><a href="javascript:x"/></svg>')), /script/);
});

test('só endereço data: de imagem chega ao <img>', () => {
  assert.equal(urlSegura('https://exemplo.com/x.png'), '');
  assert.equal(urlSegura('data:text/html;base64,AAAA'), '');
  assert.equal(urlSegura('data:image/png;base64,iVBORw0='), 'data:image/png;base64,iVBORw0=');
});

test('região de imagem: redimensionar encaixa na grade, legenda vai e volta no arquivo', () => {
  let [f, id] = criarRegiao(novaFolha(), 'imagem', 1, 20, 20, 'data:image/png;base64,AAAA');
  f = redimensionar(f, id, 83);
  assert.equal(f.regioes[0].w, 85);
  f = mudarLegenda(f, id, 'Figura 1: circuito');
  const volta = arquivoParaFolha(folhaParaArquivo(f));
  assert.equal(volta.regioes[0].legenda, 'Figura 1: circuito');
  assert.equal(volta.regioes[0].tipo, 'imagem');
});

// falta para a 1.0: a imagem colada lê os ppp do PNG e entra no tamanho certo
function pngFalso(wpx, hpx, ppp) {
  const partes = [Uint8Array.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])];
  const pedaco = (tipo, dados) => {
    const b = new Uint8Array(12 + dados.length);
    const dv = new DataView(b.buffer);
    dv.setUint32(0, dados.length);
    for (let i = 0; i < 4; i++) b[4 + i] = tipo.charCodeAt(i);
    b.set(dados, 8);
    return b; // o CRC não é conferido na leitura do tamanho
  };
  const ihdr = new Uint8Array(13); new DataView(ihdr.buffer).setUint32(0, wpx); new DataView(ihdr.buffer).setUint32(4, hpx);
  ihdr[8] = 8; ihdr[9] = 6;
  partes.push(pedaco('IHDR', ihdr));
  if (ppp) {
    const p = new Uint8Array(9); const dv = new DataView(p.buffer);
    dv.setUint32(0, Math.round(ppp / 0.0254)); dv.setUint32(4, Math.round(ppp / 0.0254)); p[8] = 1;
    partes.push(pedaco('pHYs', p));
  }
  partes.push(pedaco('IDAT', new Uint8Array(4)), pedaco('IEND', new Uint8Array(0)));
  const total = new Uint8Array(partes.reduce((n, x) => n + x.length, 0));
  let k = 0; for (const x of partes) { total.set(x, k); k += x.length; }
  return total;
}

test('PNG colado: tamanho pelos ppp gravados no arquivo', async () => {
  const { tamanhoDoPngMm } = await import('../src/folha/imagem.ts');
  const { novaFolha, criarRegiao } = await import('../src/folha/modelo.ts');
  const perto = (a, b) => Math.abs(a - b) < 0.05;
  // 600 px a 300 ppp: 2 polegadas, 50,8 mm (o que o próprio MC Livre copia como imagem)
  const [w, h] = tamanhoDoPngMm(pngFalso(600, 300, 300));
  assert.ok(perto(w, 50.8) && perto(h, 25.4), `${w} × ${h}`);
  // sem pHYs: 96 ppp
  const [w96] = tamanhoDoPngMm(pngFalso(96, 96, 0));
  assert.ok(perto(w96, 25.4), String(w96));
  assert.equal(tamanhoDoPngMm(Uint8Array.from([0xff, 0xd8, 0xff, 0xe0])), null, 'JPG: fica o de fábrica');
  // na folha: a largura é a do papel, e o que passa da área útil encolhe na mesma proporção
  const [f1, id1] = criarRegiao(novaFolha(), 'imagem', 1, 20, 20, 'data:', tamanhoDoPngMm(pngFalso(600, 300, 300)));
  assert.ok(perto(f1.regioes.find((r) => r.id === id1).w, 50.8));
  const [f2, id2] = criarRegiao(novaFolha(), 'imagem', 1, 20, 20, 'data:', tamanhoDoPngMm(pngFalso(3000, 1500, 96)));
  const r2 = f2.regioes.find((r) => r.id === id2);
  assert.equal(r2.w, 180, 'A4 com 15 mm de margem: 180 mm úteis');
  assert.ok(perto(r2.h, 90));
  const [f3, id3] = criarRegiao(novaFolha(), 'imagem', 1, 20, 20, 'data:');
  assert.equal(f3.regioes.find((r) => r.id === id3).w, 60, 'sem tamanho: o de fábrica');
});

// Auditoria B03: três imagens de cerca de 5 MB cabem uma a uma, mas o arquivo passaria de 20 MiB.
function svgDe(tamanho) {
  const cabeca = '<svg xmlns="http://www.w3.org/2000/svg"><!--', rabo = '--></svg>';
  return svg(cabeca + 'a'.repeat(tamanho - cabeca.length - rabo.length) + rabo);
}

test('B03: a terceira imagem de 5 MB é recusada antes de entrar na folha', () => {
  const { url } = validarImagem(svgDe(5_190_067));
  let folha = novaFolha();
  for (const k of [0, 1]) {
    conferirTamanhoNoArquivo(folha, url);
    [folha] = criarRegiao(folha, 'imagem', 1, 20, 20 + 50 * k, url);
  }
  assert.ok(bytesNoArquivo(folha) < MAX_ARQUIVO);
  assert.throws(() => conferirTamanhoNoArquivo(folha, url), /passaria do limite do arquivo \(20,1 MB de 20,0 MB\)/);
});

test('B03: a conta nunca fica abaixo do arquivo que o motor escreve (base64 em linhas de 76)', () => {
  const { url } = validarImagem(svgDe(1_000_000));
  const b64 = url.split(',')[1].length;
  assert.ok(bytesNoArquivo(novaFolha(), url) >= b64 + Math.ceil(b64 / 76));
  assert.ok(bytesNoArquivo(novaFolha()) < 2000);
});

test('B03 na tela: inserirImagem confere o tamanho do arquivo depois de validar e antes de pôr na folha', () => {
  const fonte = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8').replace(/\r\n/g, '\n');
  const i = fonte.indexOf('async function inserirImagem(');
  assert.ok(i >= 0, 'inserirImagem não achada em Folha.svelte');
  const corpo = fonte.slice(i, fonte.indexOf('\n  }\n', i));
  const validar = corpo.indexOf('validarImagem(bytes)');
  const conferir = corpo.indexOf('conferirTamanhoNoArquivo(folha, url)');
  const criar = corpo.indexOf('criarRegiao(');
  assert.ok(validar >= 0 && conferir > validar && criar > conferir,
    'a conferência do tamanho vem logo depois do validarImagem e antes de criar a região');
  // a recusa cai no catch de sempre: aviso na barra, folha sem mudança
  assert.match(corpo, /catch \(e\) \{\s*situacao = `Imagem recusada:/);
});
