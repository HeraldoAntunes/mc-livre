// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// o gráfico 3D (src/folha/grafico3d.ts): a projeção, a escala de cor, o giro, o desenho,
// a mesma saída na tela, no PDF e na cópia como imagem, e o painel escrevendo as linhas certas (graficoLinhas.ts).
// Sem janela. Dados sintéticos (imitam o que o motor manda, motor/mc_motor/grafico.py).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { desenharGrafico, LEGENDA } from '../src/folha/grafico.ts';
import {
  projetar, corDaAltura, girar, textoDaVista, enquadrar, desenharGrafico3D, VISTA_PADRAO, ESCALA_DE_COR, ALTURA,
  caixaDoTexto, seTocam, cortarNaAltura, cortarSegmento, cortarNaCaixa, cortarNoEixo, cortarSegmentoNaCaixa,
} from '../src/folha/grafico3d.ts';
import { montarSvg } from '../src/folha/copiaImagem.ts';
import {
  curvasDo, tipoDaLinha, trocarTipo, acrescentarTraco, eh3D, trioParametrico, porEstilo, porChave, TIPOS_TRACO,
} from '../src/folha/graficoLinhas.ts';

const perto = (a, b, tol = 1e-12) => assert.ok(Math.abs(a - b) <= tol, `${a} ≠ ${b}`);
const malha = (n, f) => {
  const xs = Array.from({ length: n }, (_, i) => -2 + (4 * i) / (n - 1));
  return { nome: 'z', x: xs, y: xs.slice(), z: xs.map((y) => xs.map((x) => f(x, y))) };
};
const PARABOLOIDE = (extra = {}) => ({ tres_d: true, escala_x: 'linear', escala_y: 'linear', series: [],
  superficie: malha(9, (x, y) => x * x + y * y), curvas3d: [], unidade_x: 'm', unidade_y: 'm', unidade_z: 'm^2',
  nome_x: 'x', nome_y: 'y', nome_z: 'z', vista: [35, 25], ...extra });
const semId = (svg) => svg.replace(/quadro-grafico-\d+/g, 'q');

// ---------- projeção ----------

test('projeção: vista de frente, de cima e a vista padrão', () => {
  // de frente (0; 0): x para a direita, z para cima, y é a profundidade
  assert.deepEqual(projetar([1, 0, 0], 0, 0).map((v) => +v.toFixed(12)), [1, 0, 0]);
  assert.deepEqual(projetar([0, 0, 1], 0, 0).map((v) => +v.toFixed(12)), [0, 1, 0]);
  assert.deepEqual(projetar([0, 1, 0], 0, 0).map((v) => +v.toFixed(12)), [0, 0, 1], 'y vai para longe');
  // de cima (0; 90): y para cima, z mais alto fica mais perto
  const [sx, sy, pr] = projetar([0, 1, 1], 0, 90);
  perto(sx, 0); perto(sy, 1); perto(pr, -1);
  // vista padrão (35; 25): o ponto (1; 0; 0) cai em (cos 35°, sen 25°·sen 35°)
  const a = (35 * Math.PI) / 180, e = (25 * Math.PI) / 180;
  const p = projetar([1, 0, 0], ...VISTA_PADRAO);
  perto(p[0], Math.cos(a)); perto(p[1], Math.sin(e) * Math.sin(a)); perto(p[2], Math.cos(e) * Math.sin(a));
  // a projeção guarda o comprimento na horizontal (ortográfica, sem perspectiva)
  for (const [az, el] of [[0, 0], [35, 25], [-120, 60]]) {
    const q = projetar([0.3, -0.4, 0.5], az, el);
    perto(Math.hypot(...q), Math.hypot(0.3, -0.4, 0.5), 1e-12);
  }
});

test('o ponto conhecido cai no lugar certo do SVG na vista padrão', () => {
  // a superfície de um ponto só no meio (z = 0) com caixa de −1 a 1: o canto (x máx; y mín; z mín) cai em
  // centro + k·projetar([1, −1, −ALTURA])
  const { k, cx, cy } = enquadrar(480, 320, false);
  const [sx, sy] = projetar([1, -1, -ALTURA], 35, 25);
  const esperado = [cx + k * sx, cy - k * sy].map((v) => v.toFixed(1)).join(',');
  const svg = desenharGrafico3D(PARABOLOIDE({ superficie: { nome: 'z', x: [-1, 1], y: [-1, 1], z: [[0, 0], [1, 1]] } }), 480, 320);
  assert.ok(svg.includes(esperado), `o canto ${esperado} está num polígono`);
});

// ---------- cor e giro ----------

test('a escala de cor: das pontas, no meio e sempre mais clara para cima', () => {
  assert.equal(corDaAltura(0), ESCALA_DE_COR[0]);
  assert.equal(corDaAltura(1), ESCALA_DE_COR[ESCALA_DE_COR.length - 1]);
  assert.equal(corDaAltura(0.5), ESCALA_DE_COR[2]);
  assert.equal(corDaAltura(-3), corDaAltura(0)); assert.equal(corDaAltura(NaN), corDaAltura(0));
  const luz = (c) => { const [r, g, b] = [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16)); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  let antes = -1;
  for (let t = 0; t <= 1.0001; t += 0.05) { const l = luz(corDaAltura(t)); assert.ok(l > antes, `claridade em ${t}`); antes = l; }
});

test('o giro pelo mouse: azimute dá a volta, elevação para em ±90; o texto da vista', () => {
  assert.deepEqual(girar([35, 25], 20, 10), [45, 30]);
  assert.deepEqual(girar([170, 25], 40, 0), [-170, 25]);
  assert.deepEqual(girar([0, 80], 0, 100), [0, 90]);
  assert.deepEqual(girar([0, -80], 0, -100), [0, -90]);
  assert.equal(textoDaVista([44.6, -30.2]), '45; -30');
  assert.equal(textoDaVista([-0.2, 0]), '0; 0');
});

// ---------- desenho ----------

test('desenho: uma face por quadrado da malha, eixos com rótulos, barra de cores, título e legenda', () => {
  const svg = desenharGrafico(PARABOLOIDE({ titulo: 'Tigela', superficie: { ...malha(9, (x, y) => x * x + y * y), legenda: 'tigela' } }), 480, 320);
  const faces = (svg.match(/<polygon points="[^"]+" fill="#(?!f7f7f4)[0-9a-f]{6}" stroke/g) ?? []).length;
  assert.equal(faces, 8 * 8);
  for (const t of ['x [m]', 'y [m]', 'z [m^2]', '[m^2]', 'Tigela', 'tigela']) assert.ok(svg.includes(`>${t}</text>`), t);
  assert.ok(!svg.includes('NaN') && !svg.includes('undefined'));
  // a face mais alta (o canto) tem a cor do alto da escala; a do meio, a de baixo
  // a face do canto (z médio 6,25 de 0 a 8) e a do meio (z médio 0,25) na cor da altura delas
  assert.ok(svg.includes(`fill="${corDaAltura(6.25 / 8)}"`) && svg.includes(`fill="${corDaAltura(0.25 / 8)}"`));
});

test('buraco na malha (conta que falhou) tira só as faces dele', () => {
  const sup = malha(5, (x, y) => (x === 0 && y === 0 ? null : x + y));
  const svg = desenharGrafico3D(PARABOLOIDE({ superficie: sup }), 480, 320);
  assert.equal((svg.match(/<polygon points="[^"]+" fill="#(?!f7f7f4)[0-9a-f]{6}" stroke/g) ?? []).length, 16 - 4);
});

test('curva 3D: segmentos na cor dela, sem superfície e sem barra de cores', () => {
  const ts = Array.from({ length: 21 }, (_, k) => (k * 4 * Math.PI) / 20);
  const g = { tres_d: true, superficie: null, curvas3d: [{ nome: 'h', x: ts.map(Math.cos), y: ts.map(Math.sin), z: ts, cor: '#c0392b', legenda: 'hélice' }], vista: [35, 25] };
  const svg = desenharGrafico(g, 480, 320);
  assert.equal((svg.match(/<line [^>]*stroke="#c0392b" stroke-width="2"/g) ?? []).length, 20);
  assert.ok(svg.includes('>hélice</text>'));
  assert.ok(!svg.includes('<rect x="424"'), 'sem barra de cores');
});

test('a vista muda o desenho, e a vista inválida volta à padrão', () => {
  const a = desenharGrafico(PARABOLOIDE({ vista: [35, 25] })), b = desenharGrafico(PARABOLOIDE({ vista: [-60, 40] }));
  assert.notEqual(a, b);
  assert.equal(desenharGrafico(PARABOLOIDE({ vista: 'torta' })), desenharGrafico(PARABOLOIDE({ vista: undefined })));
  assert.equal(desenharGrafico(PARABOLOIDE({ vista: undefined })), a);
});

test('de cima, o eixo z visto de ponta não desenha marcas empilhadas', () => {
  const svg = desenharGrafico(PARABOLOIDE({ vista: [0, 90] }));
  assert.ok(!svg.includes('>z [m^2]</text>'));
});

// ---------- a mesma saída na tela, no PDF e na cópia como imagem ----------

test('tela, PDF e imagem: o mesmo desenho do 3D (uma função só)', () => {
  const g = PARABOLOIDE({ curvas3d: [{ nome: 'c', x: [0, 1], y: [0, 1], z: [0, 8] }] });
  const tela = semId(desenharGrafico(g, 480, 320));
  assert.equal(tela, desenharGrafico3D(g, 480, 320), 'a porta do 2D leva ao 3D');
  const corpo = tela.replace(/^<svg [^>]*>/, '').replace(/<\/svg>$/, '');
  const regioes = [{ id: 'g', tipo: 'grafico', pagina: 1, x: 20, y: 20, w: 130, h: 90, conteudo: 'superficie: x^2 + y^2' }];
  const m = montarSvg(regioes, { g: { grafico: g } }, { fundo: 'branco' });
  const imagem = semId(typeof m === 'string' ? m : m.svg);
  assert.ok(imagem.includes(corpo), 'a cópia como imagem leva o mesmo SVG da tela');
  // a tela (e o PDF, que imprime a tela) desenha pela mesma chamada, com a vista viva só durante o giro
  const regiao = readFileSync(new URL('../src/folha/RegiaoFolha.svelte', import.meta.url), 'utf8');
  assert.match(regiao, /desenharGrafico\(vistaViva \? \{ \.\.\.resultado\.grafico, vista: vistaViva \} : resultado\.grafico, 480, 320\)/);
  assert.match(regiao, /porChave\(regiao\.conteudo, "vista", textoDaVista\(vistaViva\)\)/);
});

// ---------- o painel ----------

test('as linhas 3D: tipo, trio e o gráfico é 3D', () => {
  assert.equal(tipoDaLinha('superficie', 'x^2 + y^2'), 'superficie');
  assert.equal(tipoDaLinha('curva3d', '(t; t; t)'), 'curva3d');
  assert.deepEqual(trioParametrico('(cos(t); f(a; b); t)'), ['cos(t)', 'f(a; b)', 't']);
  assert.equal(trioParametrico('(t; t)'), null);
  assert.ok(eh3D('superficie: x\nvariavel: x')); assert.ok(!eh3D('curva: x'));
  assert.ok(TIPOS_TRACO.some((t) => t.tipo === 'superficie' && t.nome === 'superfície z(x; y)'));
  const c = curvasDo('superficie: x^2\nnome: tigela\ncurva3d: (t; t; t)\ncor: azul');
  assert.deepEqual(c.map((k) => [k.alvo, k.tipo]), [[0, 'superficie'], [1, 'curva3d']]);
  assert.deepEqual(c[0].estilo, { nome: 'tigela' });
  assert.equal(porEstilo('superficie: x\ncurva3d: (t; t; t)', 1, 'espessura', '3'), 'superficie: x\ncurva3d: (t; t; t)\nespessura: 3');
});

test('acrescentar a superfície e a curva 3D, com um modelo que já calcula', () => {
  assert.equal(acrescentarTraco('', 'superficie'),
    'variavel: x\nde: -2\nate: 2\nvariavel_y: y\nde_y: -2\nate_y: 2\nsuperficie: x^2 + y^2');
  const comSup = acrescentarTraco(acrescentarTraco('', 'superficie'), 'curva3d');
  assert.deepEqual(comSup.split('\n').slice(-4), ['variavel_t: t', 'de_t: 0', 'ate_t: 2 * π', 'curva3d: (cos(t); sin(t); t)']);
  assert.equal(acrescentarTraco('', 'curva3d'), 'variavel: t\nde: 0\nate: 2 * π\ncurva3d: (cos(t); sin(t); t)');
  assert.equal(acrescentarTraco(acrescentarTraco('', 'superficie'), 'superficie'), acrescentarTraco('', 'superficie'), 'uma só');
});

test('trocar o tipo para superfície guarda a expressão e põe o eixo y da malha', () => {
  const t = 'variavel: x\nde: 0\nate: 10\ncurva: x^2\nnome: parábola';
  const s = trocarTipo(t, 0, 'superficie');
  assert.equal(s, 'variavel: x\nde: 0\nate: 10\nsuperficie: x^2\nnome: parábola\nvariavel_y: y\nde_y: 0\nate_y: 10');
  assert.equal(trocarTipo(s, 0, 'funcao').split('\n')[3], 'curva: x^2', 'e volta');
  assert.equal(trocarTipo('variavel: t\nde: 0\nate: 1\ncurva: (cos(t); sin(t))', 0, 'curva3d').split('\n')[3], 'curva3d: (cos(t); sin(t); 0)');
  assert.equal(trocarTipo('variavel: t\nde: 0\nate: 1\ncurva3d: (a; b; c)', 0, 'parametrica').split('\n')[3], 'curva: (a; b)');
});

test('o painel tem o tipo superfície e os campos do 3D (malha, vista)', () => {
  const painel = readFileSync(new URL('../src/folha/EditorGrafico.svelte', import.meta.url), 'utf8');
  for (const t of ['tresD', 'Rótulo z', 'Malha', 'Azimute', 'Elevação', 'Vista de fábrica', 'cor pela altura']) assert.ok(painel.includes(t), t);
  assert.match(painel, /chave\("vista", textoDaVista\(nova\)\)/);
});

test('o eixo z vai para a direita quando as marcas do x já saem para a esquerda no canto (números sem encavalar)', () => {
  // vista (95; 55), da prova na janela: a aresta do x fica quase em pé, à esquerda; o z passa para a direita
  const svg = desenharGrafico(PARABOLOIDE({ vista: [95, 55] }));
  const { cx } = enquadrar(480, 320, false);
  const xz = Number(/<text x="([\d.]+)"[^>]*>z \[m\^2\]<\/text>/.exec(svg)[1]);
  const xx = Number(/<text x="([\d.]+)"[^>]*>x \[m\]<\/text>/.exec(svg)[1]);
  assert.ok(xx < cx && xz > cx, `x em ${xx}, z em ${xz}, centro ${cx}`);
});

// ---------- prova no PC: os números das pontas do x e do y não se encostam no canto do chão ----------

test('números dos eixos não se encostam em nenhuma vista (azimute de 15 em 15°, elevação de -75 a 90)', () => {
  const textos = (svg) => [...svg.matchAll(/<text x="([-\d.]+)" y="([-\d.]+)" text-anchor="(\w+)" dominant-baseline="middle"( font-weight="600")?>([^<]*)<\/text>/g)]
    .map((m) => ({ x: Number(m[1]), y: Number(m[2]), ancora: m[3], titulo: !!m[4], texto: m[5] }));
  let vistas = 0;
  for (let az = -180; az < 180; az += 15) {
    for (const el of [-75, -45, -20, 0, 10, 25, 40, 55, 70, 90]) {
      for (const g of [PARABOLOIDE({ vista: [az, el] }), PARABOLOIDE({ vista: [az, el], superficie: malha(9, (x, y) => 1000 * x * y) })]) {
        const svg = desenharGrafico3D(g, 480, 320);
        // só os rótulos dos eixos (a barra de cores fica à direita, à parte, e tem as mesmas alturas do z)
        const barra = Number(/<rect x="([\d.]+)" y="[\d.]+" width="12"/.exec(svg)?.[1] ?? Infinity);
        const r = textos(svg).filter((t) => t.x < barra);
        const caixas = r.map((t) => ({ ...t, c: caixaDoTexto(t.x, t.y, t.texto, t.ancora) }));
        for (let i = 0; i < caixas.length; i++) {
          for (let j = i + 1; j < caixas.length; j++) {
            if (caixas[i].titulo && caixas[j].titulo) continue; // os títulos ficam sempre (é o nome do eixo)
            assert.ok(!seTocam(caixas[i].c, caixas[j].c), `vista ${az}; ${el}: "${caixas[i].texto}" e "${caixas[j].texto}"`);
          }
        }
        vistas++;
      }
    }
  }
  assert.ok(vistas > 400);
});

test('na vista de fábrica, só o número que colide sai (no máximo um por canto)', () => {
  const svg = desenharGrafico3D(PARABOLOIDE(), 480, 320);
  const numeros = [...svg.matchAll(/<text [^>]*dominant-baseline="middle">(-?[\d,]+)<\/text>/g)].length;
  const tracinhos = (svg.match(/<line [^>]*stroke="#5a5a55"\/>/g) ?? []).length - 3; // menos as 3 linhas dos eixos
  assert.ok(tracinhos - numeros <= 2, `${tracinhos} marcas, ${numeros} números (fora a barra)`);
});

// ---------- z_min e z_max, escala log e a legenda em caixa (prova no PC) ----------

test('cortar na altura: o quadrado que atravessa o plano perde o pedaço de fora, reto', () => {
  const q = [[0, 0, 0], [1, 0, 0], [1, 1, 2], [0, 1, 2]];
  const c = cortarNaAltura(q, -1, 1);
  assert.equal(c.length, 4);
  assert.ok(c.every((p) => p[2] <= 1 + 1e-12));
  assert.deepEqual(c.filter((p) => p[2] === 1).map((p) => p[1]), [0.5, 0.5], 'o corte passa no meio');
  assert.deepEqual(cortarNaAltura(q, 3, 4), [], 'todo abaixo: some');
  const ordem = (v) => v.map(String).sort();
  assert.deepEqual(ordem(cortarNaAltura(q, -5, 5)), ordem(q), 'todo dentro: os mesmos cantos');
  assert.deepEqual(cortarSegmento([0, 0, 0], [0, 0, 4], 1, 2), [[0, 0, 1], [0, 0, 2]]);
  assert.equal(cortarSegmento([0, 0, 5], [1, 0, 6], 1, 2), null);
});

test('z_max corta a superfície: nada passa do topo da caixa, e a barra de cores vai até o z_max', () => {
  const g = PARABOLOIDE({ vista: [0, 0], z_max: 4 }); // de frente: a altura na tela é o z
  const svg = desenharGrafico3D(g, 480, 320);
  const { cy, k } = enquadrar(480, 320, false);
  const topo = cy - k * ALTURA; // de frente, z = ALTURA cai aqui
  const faces = [...svg.matchAll(/<polygon points="([^"]+)" fill="#(?!f7f7f4)[0-9a-f]{6}" stroke/g)];
  assert.ok(faces.length > 0);
  for (const fc of faces) for (const par of fc[1].split(' ')) assert.ok(Number(par.split(',')[1]) >= topo - 0.11, par);
  // sem corte, a superfície (de 0 a 8) chega ao topo com a face do canto; com z_max: 4, o 8 não está na barra
  assert.ok(desenharGrafico3D(PARABOLOIDE({ vista: [0, 0] }), 480, 320).includes('>8</text>'));
  assert.ok(!svg.includes('>8</text>') && svg.includes('>4</text>'));
  // z_min sozinho também vale; z_min maior que o máximo fica de fora (automático)
  assert.ok(desenharGrafico3D(PARABOLOIDE({ z_min: 2 })).includes('>2</text>'));
  assert.equal(desenharGrafico3D(PARABOLOIDE({ z_min: 99 })), desenharGrafico3D(PARABOLOIDE()));
});

test('escala log no z: marcas nas décadas e a cor pelo logaritmo', () => {
  const sup = { nome: 'z', x: [0, 1, 2], y: [0, 1], z: [[1, 10, 100], [10, 100, 1000]] };
  const g = PARABOLOIDE({ superficie: sup, escala_z: 'log', unidade_z: '' });
  const svg = desenharGrafico3D(g, 480, 320);
  for (const t of ['1', '10', '100', '1.000']) assert.ok(svg.includes(`>${t}</text>`), t);
  // a face de baixo (1, 10, 100, 10) tem a média dos logs 1,0 de 0 a 3
  assert.ok(svg.includes(`fill="${corDaAltura(1 / 3)}"`), 'cor pela altura no eixo log');
  assert.ok(!svg.includes('NaN'));
  // no linear, as mesmas alturas dão outra cor
  assert.ok(!desenharGrafico3D({ ...g, escala_z: 'linear' }).includes(`fill="${corDaAltura(1 / 3)}"`));
});

test('escala log no x e no y: as décadas nos eixos', () => {
  const xs = [1, 10, 100], ys = [1, 10, 100, 1000];
  const g = PARABOLOIDE({ superficie: { nome: 'z', x: xs, y: ys, z: ys.map((y) => xs.map((x) => x + y)) },
    escala_x: 'log', escala_y: 'log' });
  const svg = desenharGrafico3D(g);
  for (const t of ['100', '1.000']) assert.ok(svg.includes(`>${t}</text>`), t);
  assert.ok(!svg.includes('>500</text>'), 'sem as marcas lineares');
});

test('a legenda do 3D é a caixa do 2D, no canto que menos cobre o desenho', () => {
  const ts = Array.from({ length: 21 }, (_, k) => (k * 4 * Math.PI) / 20);
  const g = PARABOLOIDE({ superficie: { ...malha(9, (x, y) => x * x + y * y), legenda: 'tigela' },
    curvas3d: [{ nome: 'h', x: ts.map(Math.cos), y: ts.map(Math.sin), z: ts.map((t) => t / 2), cor: '#c0392b', legenda: 'hélice' }] });
  const svg = desenharGrafico3D(g, 480, 320);
  const caixa = /<g class="legenda"><rect x="([\d.]+)" y="([\d.]+)" width="(\d+)" height="(\d+)" fill="#ffffff"/.exec(svg);
  assert.ok(caixa, 'a caixa da legenda');
  assert.equal(Number(caixa[4]), LEGENDA.folga * 2 + 2 * LEGENDA.linha, 'duas linhas');
  const leg = svg.slice(svg.indexOf('<g class="legenda">'));
  assert.ok(leg.includes('>tigela</text>') && leg.includes('>hélice</text>'));
  assert.ok(leg.includes('stroke="#c0392b"'), 'a amostra da curva na cor dela');
  // a caixa não cai em cima dos números dos eixos
  const [bx, by, bw, bh] = caixa.slice(1).map(Number);
  const textos = [...svg.slice(0, svg.indexOf('<g class="legenda">')).matchAll(/<text x="([-\d.]+)" y="([-\d.]+)" text-anchor="(\w+)" dominant-baseline="middle"[^>]*>([^<]*)<\/text>/g)];
  for (const t of textos) {
    assert.ok(!seTocam(caixaDoTexto(Number(t[1]), Number(t[2]), t[4], t[3]), { x0: bx, x1: bx + bw, y0: by, y1: by + bh }, 0), t[4]);
  }
  // sem nome, sem caixa
  assert.ok(!desenharGrafico3D(PARABOLOIDE()).includes('class="legenda"'));
});

test('o painel do 3D escreve z_min, z_max e a escala de cada eixo', () => {
  const painel = readFileSync(new URL('../src/folha/EditorGrafico.svelte', import.meta.url), 'utf8');
  const tres = painel.slice(painel.indexOf('{#if tresD}'), painel.indexOf('{:else}', painel.indexOf('{#if tresD}')));
  for (const t of ['z mín.', 'z máx.', 'digitou("z_min"', 'digitou("z_max"', '["x", "y", "z"]', 'escala_${eixo}', 'logarítmica']) {
    assert.ok(tres.includes(t), t);
  }
  // as linhas que o painel escreve (porChave) e o motor lê
  assert.equal(porChave('superficie: x\nz_min: 1', 'z_min', null), 'superficie: x');
  assert.equal(porChave('superficie: x', 'escala_z', 'log'), 'superficie: x\nescala_z: log');
});

// ---------- x_min, x_max, y_min e y_max no 3D ----------

test('cortar na caixa: o polígono e o segmento ficam dentro dos três pares de planos', () => {
  const q = [[-2, -2, 0], [2, -2, 0], [2, 2, 0], [-2, 2, 0]];
  const c = cortarNaCaixa(q, [-1, 0, -5], [1, 3, 5]);
  assert.ok(c.length >= 4 && c.every((p) => p[0] >= -1 - 1e-12 && p[0] <= 1 + 1e-12 && p[1] >= -1e-12 && p[1] <= 2 + 1e-12));
  assert.deepEqual(cortarNaCaixa(q, [3, -5, -5], [4, 5, 5]), [], 'todo fora no x: some');
  assert.deepEqual(cortarNoEixo(q, 1, -1, 1).map((p) => p[1]).sort(), [-1, -1, 1, 1]);
  assert.deepEqual(cortarSegmentoNaCaixa([-2, 0, 0], [2, 0, 0], [-1, -1, -1], [1, 1, 1]), [[-1, 0, 0], [1, 0, 0]]);
  assert.equal(cortarSegmentoNaCaixa([0, 2, 0], [1, 3, 0], [-1, -1, -1], [1, 1, 1]), null, 'todo fora no y');
});

test('x_max e y_min cortam a superfície no 3D, e os eixos vão até eles', () => {
  // de cima (0; 90): x para a direita, y para cima na tela
  const g = PARABOLOIDE({ vista: [0, 90], x_max: 1, y_min: -1 });
  const svg = desenharGrafico3D(g, 480, 320);
  const { cx, cy, k } = enquadrar(480, 320, false);
  const faces = [...svg.matchAll(/<polygon points="([^"]+)" fill="#(?!f7f7f4)[0-9a-f]{6}" stroke/g)];
  assert.ok(faces.length > 0);
  // a caixa vai de x = −2 a 1 e de y = −1 a 2: nada passa da direita (x = 1) nem de baixo (y = −1) da caixa
  for (const fc of faces) for (const par of fc[1].split(' ')) {
    const [px, py] = par.split(',').map(Number);
    assert.ok(px <= cx + k + 0.11 && py <= cy + k + 0.11, par);
  }
  // os números dos eixos (de cima, o z fica sem marcas): com a caixa de −1 a 1 nos dois, o 2 e o −2 somem
  const nums = (t) => [...t.matchAll(/text-anchor="\w+" dominant-baseline="middle">(-?[\d,]+)<\/text>/g)].map((m) => m[1]);
  const sem = nums(desenharGrafico3D(PARABOLOIDE({ vista: [0, 90] }), 480, 320));
  const com = nums(desenharGrafico3D(PARABOLOIDE({ vista: [0, 90], x_min: -1, x_max: 1, y_min: -1, y_max: 1 }), 480, 320));
  assert.ok(sem.includes('2') && sem.includes('-2'), sem.join(' '));
  assert.ok(!com.includes('2') && !com.includes('-2') && com.includes('1'), com.join(' '));
});

test('x_min sozinho vale no 3D, e um limite fora dos dados só aumenta a caixa', () => {
  assert.notEqual(desenharGrafico3D(PARABOLOIDE({ x_min: 0 })), desenharGrafico3D(PARABOLOIDE()));
  assert.equal(desenharGrafico3D(PARABOLOIDE({ x_min: 99 })), desenharGrafico3D(PARABOLOIDE()), 'x_min além do máximo: automático');
  const curva = { tres_d: true, superficie: null, curvas3d: [{ nome: 'r', x: [-2, 2], y: [0, 0], z: [0, 1], cor: '#c0392b' }], vista: [0, 0] };
  const linha = (svg) => /<line x1="([-\d.]+)" y1="[-\d.]+" x2="([-\d.]+)" y2="[-\d.]+" stroke="#c0392b"/.exec(svg);
  const cheio = linha(desenharGrafico3D(curva)), cortado = linha(desenharGrafico3D({ ...curva, x_min: -1, x_max: 1 }));
  assert.ok(cheio && cortado);
  // de frente, a reta vai de ponta a ponta da caixa nos dois casos (a caixa agora é de −1 a 1)
  perto(Number(cortado[1]), Number(cheio[1]), 0.11); perto(Number(cortado[2]), Number(cheio[2]), 0.11);
  const fora = desenharGrafico3D({ ...curva, x_min: 3, x_max: 4 });
  assert.ok(!linha(fora), 'a curva toda fora do x pedido some');
});

test('o painel do 3D escreve x_min, x_max, y_min e y_max', () => {
  const painel = readFileSync(new URL('../src/folha/EditorGrafico.svelte', import.meta.url), 'utf8');
  const tres = painel.slice(painel.indexOf('{#if tresD}'), painel.indexOf('{:else}', painel.indexOf('{#if tresD}')));
  for (const t of ['["x", "y"] as eixo', '{eixo} mín.', '{eixo} máx.', 'digitou(`${eixo}_min`', 'digitou(`${eixo}_max`']) {
    assert.ok(tres.includes(t), t);
  }
  assert.equal(porChave('superficie: x', 'x_min', '-1'), 'superficie: x\nx_min: -1');
  assert.equal(porChave('superficie: x\ny_max: 2', 'y_max', null), 'superficie: x');
});
