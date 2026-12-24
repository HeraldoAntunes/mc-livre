// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// o desenho do paramétrico, do polar e dos pontos por vetores (src/folha/grafico.ts), a
// mesma saída na tela, no PDF e na cópia como imagem, e o painel escrevendo as linhas certas (graficoLinhas.ts).
// Sem janela. Dados sintéticos (as séries imitam o que o motor manda, motor/mc_motor/grafico.py).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { desenharGrafico, mesmaEscala } from '../src/folha/grafico.ts';
import { montarSvg } from '../src/folha/copiaImagem.ts';
import {
  curvasDo, porEstilo, trocarTipo, acrescentarTraco, tipoDaLinha, parParametrico, partirNoTopo, TIPOS_TRACO,
} from '../src/folha/graficoLinhas.ts';

const volta = (n, f) => Array.from({ length: n }, (_, k) => f((2 * Math.PI * k) / (n - 1)));
const CIRCULO = { nome: '(2 * cos(t); 2 * sin(t))', tipo: 'parametrica', modo: 'linha',
  x: volta(37, (t) => 2 * Math.cos(t)), y: volta(37, (t) => 2 * Math.sin(t)) };
const POLAR = { nome: '1', tipo: 'polar', modo: 'linha', x: volta(361, Math.cos), y: volta(361, Math.sin) };
const VETORES = { nome: 'vx; vy', tipo: 'vetores', modo: 'pontos', x: [1, 2, 3, 4], y: [2, 4, 9, 16] };
const base = (series, extra = {}) => ({ escala_x: 'linear', escala_y: 'linear', series, ...extra });
const pontosDa = (svg) => /<polyline[^>]* points="([^"]+)"/.exec(svg)[1].split(' ').map((p) => p.split(',').map(Number));
const semId = (svg) => svg.replace(/quadro-grafico-\d+/g, 'q');

// ---------- desenho de cada tipo ----------

test('paramétrico: a linha segue a ordem dos pontos e fecha o círculo', () => {
  const svg = desenharGrafico(base([CIRCULO]), 480, 320);
  assert.equal((svg.match(/<polyline/g) ?? []).length, 1);
  const p = pontosDa(svg);
  assert.equal(p.length, 37);
  assert.deepEqual(p[0], p[36], 'o último ponto volta ao primeiro');
  assert.ok(p[9][1] < p[0][1] && p[27][1] > p[0][1], 'sobe e desce: o x não é crescente');
});

test('polar: mesma escala nos dois eixos, o círculo sai redondo', () => {
  const svg = desenharGrafico(base([POLAR], { mesma_escala: true }), 480, 320);
  const p = pontosDa(svg);
  const xs = p.map((q) => q[0]), ys = p.map((q) => q[1]);
  const largura = Math.max(...xs) - Math.min(...xs), altura = Math.max(...ys) - Math.min(...ys);
  assert.ok(Math.abs(largura - altura) < 1, `largura ${largura} e altura ${altura} em px`);
  // sem a marca, cada eixo ocupa o quadro todo (a elipse)
  const sem = pontosDa(desenharGrafico(base([POLAR]), 480, 320));
  const l2 = Math.max(...sem.map((q) => q[0])) - Math.min(...sem.map((q) => q[0]));
  const a2 = Math.max(...sem.map((q) => q[1])) - Math.min(...sem.map((q) => q[1]));
  assert.ok(l2 - a2 > 50);
  // limite pedido pelo usuário vence a mesma escala
  const pedida = desenharGrafico(base([POLAR], { mesma_escala: true, x_min: -1, x_max: 1, y_min: -1, y_max: 1 }), 480, 320);
  const p3 = pontosDa(pedida);
  assert.ok(Math.max(...p3.map((q) => q[0])) - Math.min(...p3.map((q) => q[0])) > 300);
});

test('mesmaEscala alarga o eixo mais apertado em volta do centro', () => {
  assert.deepEqual(mesmaEscala(-1, 1, -1, 1, 400, 200), [-2, 2, -1, 1]);
  assert.deepEqual(mesmaEscala(-1, 1, -1, 1, 200, 400), [-1, 1, -2, 2]);
  assert.deepEqual(mesmaEscala(0, 0, 0, 1, 100, 100), [0, 0, 0, 1], 'faixa vazia fica como está');
});

test('vetores: pontos soltos com círculo; com traço, ligados', () => {
  const soltos = desenharGrafico(base([VETORES]), 480, 320);
  assert.equal((soltos.match(/<polyline/g) ?? []).length, 0);
  assert.equal((soltos.match(/<circle/g) ?? []).length, 4);
  const ligados = desenharGrafico(base([{ ...VETORES, modo: 'linha', traco: 'tracejado', marcador: 'quadrado' }]), 480, 320);
  assert.equal(pontosDa(ligados).length, 4);
  assert.match(ligados, /stroke-dasharray="7 4"/);
  assert.equal((ligados.match(/<rect x="[\d.]+" y="[\d.]+" width="6"/g) ?? []).length, 4);
});

test('todos os tipos juntos, com legenda, cor e buraco', () => {
  const g = base([
    { ...CIRCULO, legenda: 'círculo', cor: '#c0392b' },
    { ...POLAR, legenda: 'unitário', traco: 'pontilhado' },
    { ...VETORES, legenda: 'dados' },
    { nome: 'x', tipo: 'funcao', modo: 'linha', x: [-2, -1, 0, 1, 2], y: [-2, -1, null, 1, 2], legenda: 'reta' },
  ], { mesma_escala: true, rotulo_x: 'Horizontal', unidade_x: 'm' });
  const svg = desenharGrafico(g, 480, 320);
  for (const nome of ['círculo', 'unitário', 'dados', 'reta']) assert.match(svg, new RegExp(`>${nome}</text>`));
  assert.match(svg, /stroke="#c0392b"/);
  assert.match(svg, /stroke-dasharray="1.5 3.5"/);
  assert.match(svg, /Horizontal \[m\]/);
  assert.equal((svg.match(/<polyline/g) ?? []).length, 4, 'círculo, polar e a reta cortada em dois trechos');
});

test('escala log no x não desenha x não positivo de um paramétrico', () => {
  const svg = desenharGrafico({ escala_x: 'log', escala_y: 'linear', series: [{ nome: 'p', tipo: 'parametrica', modo: 'linha', x: [1, 10, -5, 100], y: [1, 2, 3, 4] }] });
  assert.ok(!svg.includes('NaN'));
});

// ---------- a mesma saída na tela, no PDF e na cópia como imagem ----------

test('tela, PDF e imagem: o mesmo desenho do gráfico (uma função só)', () => {
  // a tela (RegiaoFolha.svelte) e o PDF (a impressão da própria tela) usam desenharGrafico(…, 480, 320)
  const g = base([{ ...CIRCULO, legenda: 'círculo' }, { ...POLAR }, { ...VETORES, legenda: 'dados' }], { mesma_escala: true });
  const tela = semId(desenharGrafico(g, 480, 320));
  const corpo = tela.replace(/^<svg [^>]*>/, '').replace(/<\/svg>$/, '');
  const regioes = [{ id: 'g', tipo: 'grafico', pagina: 1, x: 20, y: 20, w: 130, h: 90, conteudo: 'polar: 1' }];
  const m = montarSvg(regioes, { g: { grafico: g } }, { fundo: 'branco' });
  const imagem = semId(typeof m === 'string' ? m : m.svg);
  assert.ok(imagem.includes(corpo), 'a cópia como imagem leva o mesmo SVG da tela');
});

// ---------- o painel escreve as linhas certas ----------

const MISTO = 'variavel: t\nde: 0\nate: 2 * π\ncurva: t^2\ncor: azul\ncurva: (cos(t); sin(t))\npolar: 1\npontos: vx; vy\npontos: 50\nponto: 1; 2';

test('as linhas de traço e o tipo de cada uma (a regra do motor)', () => {
  assert.equal(tipoDaLinha('curva', 'x^2'), 'funcao');
  assert.equal(tipoDaLinha('curva', '(x(t); y(t))'), 'parametrica');
  assert.equal(tipoDaLinha('curva', '(t + 1) * (t - 1)'), 'funcao');
  assert.equal(tipoDaLinha('polar', 'cos(3 * θ)'), 'polar');
  assert.equal(tipoDaLinha('pontos', '[1; 2]; [3; 4]'), 'vetores');
  assert.equal(tipoDaLinha('pontos', '101'), null, 'o número de pontos não é traço');
  assert.deepEqual(parParametrico('(2 * cos(t); f(a; b))'), ['2 * cos(t)', 'f(a; b)']);
  assert.deepEqual(partirNoTopo('[1; 2]; [3; 4]'), ['[1; 2]', ' [3; 4]']);
  assert.deepEqual(TIPOS_TRACO.map((t) => t.tipo), ['funcao', 'parametrica', 'polar', 'vetores', 'superficie', 'curva3d']); // os dois do 3D
  const c = curvasDo(MISTO);
  assert.deepEqual(c.map((k) => [k.alvo, k.tipo]), [[0, 'funcao'], [1, 'parametrica'], [2, 'polar'], [3, 'vetores'], ['pontos', 'pontos']]);
  assert.deepEqual(c[0].estilo, { cor: 'azul' });
});

test('estilo e legenda de cada tipo vão logo abaixo da linha dele', () => {
  let t = porEstilo(MISTO, 2, 'nome', 'unitário');
  t = porEstilo(t, 3, 'traco', 'continuo');
  t = porEstilo(t, 1, 'cor', '#c00000');
  assert.deepEqual(t.split('\n'), ['variavel: t', 'de: 0', 'ate: 2 * π', 'curva: t^2', 'cor: azul', 'curva: (cos(t); sin(t))',
    'cor: #c00000', 'polar: 1', 'nome: unitário', 'pontos: vx; vy', 'traco: continuo', 'pontos: 50', 'ponto: 1; 2']);
});

test('trocar o tipo guarda a expressão e o estilo', () => {
  const t = 'variavel: x\nde: 0\nate: 1\ncurva: x^2\nnome: parábola\nponto: 1; 1';
  const par = trocarTipo(t, 0, 'parametrica');
  assert.equal(par, 'variavel: x\nde: 0\nate: 1\ncurva: (x; x^2)\nnome: parábola\nponto: 1; 1');
  assert.equal(trocarTipo(par, 0, 'funcao'), t, 'e volta');
  assert.equal(trocarTipo(t, 0, 'polar').split('\n')[3], 'polar: x^2');
  assert.equal(trocarTipo(t, 0, 'vetores').split('\n')[3], 'pontos: x; x^2');
  assert.equal(trocarTipo('pontos: vx; vy', 0, 'funcao'), 'curva: vy');
  assert.equal(trocarTipo(t, 0, 'funcao'), t, 'o mesmo tipo: nada muda');
  assert.equal(trocarTipo(t, 5, 'polar'), t, 'traço que não existe: nada muda');
});

test('acrescentar um traço de cada tipo, com um modelo que já calcula', () => {
  assert.equal(acrescentarTraco('', 'funcao'), 'variavel: x\nde: 0\nate: 10\ncurva: x');
  assert.equal(acrescentarTraco('', 'parametrica'), 'variavel: t\nde: 0\nate: 2 * π\ncurva: (cos(t); sin(t))');
  assert.equal(acrescentarTraco('', 'polar'), 'polar: 1 + cos(θ)');
  assert.equal(acrescentarTraco('', 'vetores'), 'pontos: vx; vy');
  // com variável, de e ate já escritos, só a linha nova; antes dos pontos soltos
  const t = 'variavel: s\nde: 0\nate: 1\ncurva: s\nponto: 1; 1\nmarcador: quadrado\n';
  assert.equal(acrescentarTraco(t, 'polar'), 'variavel: s\nde: 0\nate: 1\ncurva: s\npolar: 1 + cos(s)\nponto: 1; 1\nmarcador: quadrado');
  assert.deepEqual(curvasDo(acrescentarTraco(t, 'parametrica')).map((c) => c.tipo), ['funcao', 'parametrica', 'pontos']);
});

// ----, etapa 5: `mesma_escala: sim` também no paramétrico (o círculo sai redondo) ----
import { porChave as porChaveG, lerChave as lerChaveG } from '../src/folha/graficoLinhas.ts';

test('mesma_escala: sim deixa o círculo paramétrico redondo; o painel escreve a chave', () => {
  const p = pontosDa(desenharGrafico(base([CIRCULO], { mesma_escala: true }), 480, 320));
  const l = Math.max(...p.map((q) => q[0])) - Math.min(...p.map((q) => q[0]));
  const a = Math.max(...p.map((q) => q[1])) - Math.min(...p.map((q) => q[1]));
  assert.ok(Math.abs(l - a) < 1, `largura ${l} e altura ${a} em px`);
  const texto = 'variavel: t\nde: 0\nate: 2*pi\ncurva: (2 * cos(t); 2 * sin(t))';
  const com = porChaveG(texto, 'mesma_escala', 'sim');
  assert.equal(lerChaveG(com, 'mesma_escala'), 'sim');
  assert.equal(lerChaveG(porChaveG(com, 'mesma_escala', 'nao'), 'mesma_escala'), 'nao');
});
