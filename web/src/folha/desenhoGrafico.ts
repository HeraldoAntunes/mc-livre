// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// desenho do gráfico 2D em SVG. O motor calcula os pontos (motor/mc_motor/grafico.py); aqui só se
// desenha. SVG próprio, vetorial: sai nítido no PDF e na cópia como imagem, sem biblioteca de fora e sem
// rede. Funções puras, testadas em testes/grafico.test.mjs.

// estilo por curva (cor, traço, espessura, marcador) e eixos (limites, rótulos, grade), vindos do motor
export type Traco = 'continuo' | 'tracejado' | 'pontilhado';
export type Marcador = 'nenhum' | 'circulo' | 'quadrado' | 'triangulo';
export interface Serie {
  nome: string; x: (number | null)[]; y: (number | null)[]; modo: 'linha' | 'pontos';
  // Pares inclusivos na ordem da malha, inclusive para curvas que voltam no eixo x.
  tracado?: { trechos: [number, number][]; incerto?: boolean; aviso?: string; aviso_partes?: Parte[];
    indefinidos?: number[]; fora_escala?: number[]; refinar?: number[];
    descontinuidades?: {em:number; tipo:string}[]; intervalo?: [number, number]; parametro?: string | null };
  motivos?: Record<string, string>; // índice do ponto sem valor -> por quê, quando o motor sabe
  cor?: string; traco?: Traco; espessura?: number; marcador?: Marcador;
  legenda?: string; // o nome da linha `nome:` (o motor manda; vazio = a série não entra na caixa)
  // de onde a série veio (o desenho é o mesmo: a linha segue a ordem dos pontos, que no paramétrico e no polar
  // não é a ordem do x)
  tipo?: 'funcao' | 'parametrica' | 'polar' | 'vetores' | 'pontos';
}
export interface DadosGrafico {
  titulo?: string; escala_x: 'linear' | 'log'; escala_y: 'linear' | 'log'; series: Serie[];
  unidade_x?: string; unidade_y?: string; nome_x?: string;
  x_min?: number; x_max?: number; y_min?: number; y_max?: number; rotulo_x?: string; rotulo_y?: string; grade?: boolean;
  mesma_escala?: boolean; // com polar, a mesma escala nos dois eixos (o círculo sai redondo)
  tres_d?: boolean; // gráfico 3D (superfície e curvas 3D; os campos em grafico3d.ts, Dados3D)
  vista?: [number, number]; // azimute e elevação, em graus
}

import { t } from '../textos.ts';
import { calculadoEscrito, linearNaTela } from '../naTela.ts';
import { dizer, doMotor, type Parte } from '../mensagens.ts';
import { desenharGrafico3D, type Dados3D } from './grafico3d.ts';
import { explicar, type Explicacao, type Vazio } from './explicaGrafico.ts';

let desenhos = 0; // id único do recorte de cada gráfico (vários gráficos na mesma página)

const TRACEJADO: Record<Traco, string> = { continuo: '', tracejado: '7 4', pontilhado: '1.5 3.5' };

/** Cor que entra no SVG: só #rrggbb (o motor já confere; aqui de novo, porque o SVG vai para a tela). */
function corSegura(c: string | undefined, padrao: string): string {
  return c && /^#[0-9a-fA-F]{6}$/.test(c) ? c : padrao;
}

function marcadorSvg(tipo: Marcador, x: number, y: number, cor: string): string {
  const cx = x.toFixed(1), cy = y.toFixed(1);
  if (tipo === 'quadrado') return `<rect x="${(x - 3).toFixed(1)}" y="${(y - 3).toFixed(1)}" width="6" height="6" fill="${cor}"/>`;
  if (tipo === 'triangulo') return `<polygon points="${cx},${(y - 3.6).toFixed(1)} ${(x + 3.4).toFixed(1)},${(y + 2.6).toFixed(1)} ${(x - 3.4).toFixed(1)},${(y + 2.6).toFixed(1)}" fill="${cor}"/>`;
  return `<circle cx="${cx}" cy="${cy}" r="3" fill="${cor}"/>`;
}

export const CORES = ['#1f5f99', '#c0392b', '#2e7d32', '#8e44ad', '#d35400', '#00838f', '#6d4c41', '#ad1457', '#455a64', '#827717'];

export function esc(texto: string): string {
  return texto.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]!));
}

/** O nome que a série tem quando a pessoa não deu um: a expressão, na escrita do idioma (o motor a manda na do arquivo). */
export function nomeDaSerie(s: { nome: string; tipo?: string }): string {
  return s.tipo === 'pontos' ? t('grafico.pontos_soltos') : linearNaTela(s.nome);
}

/** Número para os eixos: até 4 algarismos significativos, vírgula decimal. */
export function formatarNumero(v: number): string {
  if (v === 0) return '0';
  const a = Math.abs(v);
  const texto = a >= 1e5 || a < 1e-3 ? v.toExponential(2).replace(/\.?0+e/, 'e').replace('e+', 'e') : String(Number(v.toPrecision(4)));
  return calculadoEscrito(texto.replace('.', ','));
}

/** Marcas do eixo: 1, 2 ou 5 vezes uma potência de 10 (linear); as décadas (log). */
export function marcas(min: number, max: number, escala: 'linear' | 'log'): number[] {
  if (!isFinite(min) || !isFinite(max) || min > max || (escala === 'log' && min <= 0)) return [];
  if (min === max) return [min];
  const saida: number[] = [];
  if (escala === 'log') {
    const a = Math.ceil(Math.log10(min) - 1e-9), b = Math.floor(Math.log10(max) + 1e-9);
    const passo = Math.max(1, Math.ceil((b - a + 1) / 40));
    for (let k = a; k <= b; k += passo) {
      const v = Number('1e' + k);
      if (v >= min && v <= max) saida.push(v);
    }
  } else {
    const bruto = (max - min) / 6;
    const expoente = Math.floor(Math.log10(bruto));
    const fator = [1, 2, 5, 10].find((m) => Number(m + 'e' + expoente) >= bruto);
    if (!fator) return [min, max];
    const passo = Number(fator + 'e' + expoente);
    const inicio = Math.floor(min / passo);
    // Partir do índice inteiro evita acumular erro ao somar o passo.
    for (let i = 0; i < 10; i++) {
      const v = Number(((inicio + i) * fator) + 'e' + expoente);
      if (v > max) break;
      if (v >= min && v !== saida.at(-1)) saida.push(v);
    }
  }
  return saida.length >= 2 ? saida : [min, max];
}

function rotulos(min: number, max: number, escala: 'linear' | 'log') {
  const valores = marcas(min, max, escala);
  const curtos = valores.map(formatarNumero);
  const distintos = new Set(curtos).size === valores.length;
  return valores.map((v, i) => ({ v, texto: distintos ? curtos[i] : calculadoEscrito(String(v).replace('.', ',')) }));
}

function limites(valores: number[], escala: 'linear' | 'log'): [number, number] {
  const ok = valores.filter((v) => isFinite(v) && (escala === 'linear' || v > 0));
  if (!ok.length) return escala === 'log' ? [1, 10] : [0, 1];
  let lo = Math.min(...ok), hi = Math.max(...ok);
  if (lo === hi) { const d = lo === 0 ? 1 : Math.abs(lo) * 0.1; lo = escala === 'log' ? lo / 10 : lo - d; hi = escala === 'log' ? hi * 10 : hi + d; }
  return [lo, hi];
}

// ---- a caixa da legenda, dentro do quadro, no canto que menos cobre as curvas ----
export type Canto = 'sup-dir' | 'sup-esq' | 'inf-dir' | 'inf-esq';
const CANTOS: Canto[] = ['sup-dir', 'sup-esq', 'inf-dir', 'inf-esq'];
export const LEGENDA = { linha: 16, folga: 6, amostra: 22, letra: 6.2, maxLetras: 30 };

export function textoDaLegenda(t: string): string {
  const limpo = t.replace(/\s+/g, ' ').trim();
  return limpo.length > LEGENDA.maxLetras ? limpo.slice(0, LEGENDA.maxLetras - 1) + '…' : limpo;
}

/** O texto em larguras de letra: o ideograma, o sinal largo e o hangul ocupam perto de duas. */
export const larguraEmLetras = (t: string) => t.length + 0.8 * (t.match(/[\u1100-\u11ff\u2e80-\ua4cf\uac00-\ud7af\uf900-\ufaff\uff00-\uff60]/g)?.length ?? 0);

const LETRA_DO_TITULO = 0.6; // largura média de uma letra em negrito, em partes do tamanho dela
/** O tamanho da letra com que o título ou o rótulo cabe em `espaco` px, e a largura a forçar quando nem a menor letra basta. O que já cabe fica como sempre. */
export function letraQueCabe(texto: string, espaco: number, tam: number, menor = 7): { tam: number; largura: number; apertar: boolean } {
  const cheia = larguraEmLetras(texto) * LETRA_DO_TITULO, t = cheia * tam <= espaco ? tam : Math.max(menor, Math.floor(espaco / cheia * 10) / 10);
  return { tam: t, largura: Math.min(cheia * t, espaco), apertar: cheia * t > espaco };
}
/** Os atributos do texto que tem de caber em `espaco` px. */
export function paraCaber(texto: string, espaco: number, tam: number): string {
  const l = letraQueCabe(texto, espaco, tam);
  return (l.tam === tam ? '' : ` font-size="${l.tam}"`) + (l.apertar ? ` textLength="${Math.floor(espaco)}" lengthAdjust="spacingAndGlyphs"` : '');
}

/** Largura e altura da caixa (px), pelo número de letras: a mesma conta na tela, no PDF e na cópia como imagem. */
export function tamanhoDaLegenda(nomes: string[]): [number, number] {
  const letras = Math.max(1, ...nomes.map((n) => larguraEmLetras(textoDaLegenda(n))));
  return [Math.ceil(LEGENDA.folga * 2 + LEGENDA.amostra + 4 + letras * LEGENDA.letra), LEGENDA.folga * 2 + nomes.length * LEGENDA.linha];
}

/** O canto (e o canto de cima à esquerda da caixa) que cobre menos pontos das curvas; empate fica com o primeiro da
 *  ordem: em cima à direita, em cima à esquerda, embaixo à direita, embaixo à esquerda. */
export function cantoDaLegenda(pontos: [number, number][], quadro: { x: number; y: number; w: number; h: number },
  caixa: [number, number], margem = 6): { canto: Canto; x: number; y: number } {
  const [cw, ch] = caixa;
  let melhor: { canto: Canto; x: number; y: number; n: number } | null = null;
  for (const canto of CANTOS) {
    const x = canto.endsWith('dir') ? quadro.x + quadro.w - margem - cw : quadro.x + margem;
    const y = canto.startsWith('sup') ? quadro.y + margem : quadro.y + quadro.h - margem - ch;
    const n = pontos.filter(([px, py]) => px >= x - 2 && px <= x + cw + 2 && py >= y - 2 && py <= y + ch + 2).length;
    if (!melhor || n < melhor.n) melhor = { canto, x, y, n };
  }
  const { canto, x, y } = melhor!;
  return { canto, x, y };
}

/** alarga o eixo de menos unidades por pixel, em volta do centro, para os dois terem a mesma escala. */
export function mesmaEscala(x0: number, x1: number, y0: number, y1: number, larg: number, alt: number): [number, number, number, number] {
  const ux = (x1 - x0) / larg, uy = (y1 - y0) / alt;
  if (!(ux > 0 && uy > 0)) return [x0, x1, y0, y1];
  if (ux > uy) { const c = (y0 + y1) / 2, meia = (ux * alt) / 2; return [x0, x1, c - meia, c + meia]; }
  const c = (x0 + x1) / 2, meia = (uy * larg) / 2;
  return [c - meia, c + meia, y0, y1];
}

/** Onde fica o quadro do gráfico (px) e como um valor vira um ponto dele. O desenho e a leitura com o mouse (leituraGrafico.ts) usam a mesma conta. */
export interface QuadroDoGrafico {
  m: { esq: number; dir: number; cima: number; baixo: number }; larg: number; alt: number;
  x0: number; x1: number; y0: number; y1: number; fx: (v: number) => number; fy: (v: number) => number;
}

/** `linhas`: quantas linhas de texto vão embaixo do gráfico. */
function quadroCom(d: DadosGrafico, largura: number, altura: number, linhas: number): QuadroDoGrafico {
  const m = { esq: 62, dir: 16, cima: d.titulo ? 30 : 14, baixo: 46 + 18 * linhas };
  const series = d.series, legenda = legendaAoLado(d);
  const alt = altura - m.cima - m.baixo;
  const todosX = series.flatMap((s) => s.x.filter((v): v is number => v !== null));
  const todosY = series.flatMap((s) => s.y.filter((v): v is number => v !== null));
  let [x0, x1] = limites(todosX, d.escala_x), [y0, y1] = limites(todosY, d.escala_y);
  // limites pedidos pelo usuário valem sobre os automáticos (cada um sozinho, se o par fizer sentido)
  const pedido = (v: number | undefined, log: boolean) => typeof v === 'number' && isFinite(v) && (!log || v > 0);
  if (pedido(d.x_min, d.escala_x === 'log')) x0 = d.x_min!;
  if (pedido(d.x_max, d.escala_x === 'log')) x1 = d.x_max!;
  if (pedido(d.y_min, d.escala_y === 'log')) y0 = d.y_min!;
  if (pedido(d.y_max, d.escala_y === 'log')) y1 = d.y_max!;
  if (!(x1 > x0)) [x0, x1] = limites(todosX, d.escala_x);
  if (!(y1 > y0)) [y0, y1] = limites(todosY, d.escala_y);
  // mesma escala nos dois eixos (polar), só com os limites automáticos e as duas escalas lineares
  const algumLimite = [d.x_min, d.x_max, d.y_min, d.y_max].some((v) => typeof v === 'number');
  if (!d.mesma_escala || algumLimite) {
    const medir = (a: number, b: number, tipo: 'linear' | 'log') =>
      Math.max(...rotulos(a, b, tipo).map(({ texto }) => texto.length * 6.5));
    m.esq = Math.max(m.esq, medir(y0, y1, d.escala_y) + 26);
    m.dir = Math.max(m.dir, medir(x0, x1, d.escala_x) / 2 + 2);
  }
  const larg = largura - m.esq - m.dir - (legenda ? 120 : 0);
  if (d.mesma_escala && !algumLimite && d.escala_x === 'linear' && d.escala_y === 'linear') {
    [x0, x1, y0, y1] = mesmaEscala(x0, x1, y0, y1, larg, alt);
  }
  const fx = (v: number) => m.esq + (d.escala_x === 'log' ? (Math.log10(v) - Math.log10(x0)) / (Math.log10(x1) - Math.log10(x0)) : (v - x0) / (x1 - x0)) * larg;
  const fy = (v: number) => m.cima + alt - (d.escala_y === 'log' ? (Math.log10(v) - Math.log10(y0)) / (Math.log10(y1) - Math.log10(y0)) : (v - y0) / (y1 - y0)) * alt;
  return { m, larg, alt, x0, x1, y0, y1, fx, fy };
}

const nomeadasDe = (d: DadosGrafico) => d.series.map((s, i) => ({ s, i })).filter(({ s }) => (s.legenda ?? '').trim());
// com um nome (linha `nome:`) ou mais, a legenda vira caixa dentro do quadro; sem nome, como antes: as
// expressões ao lado, quando há mais de uma curva
const legendaAoLado = (d: DadosGrafico) => !nomeadasDe(d).length && d.series.length > 1;

function avisoDaCurva(d: DadosGrafico): string | undefined {
  const dito = (d.series.find(s => s.tracado?.incerto && s.tracado.aviso) ?? d.series.find(s => s.tracado?.aviso))?.tracado;
  return dito?.aviso_partes ? dizer(dito.aviso_partes) : dito?.aviso && doMotor(dito.aviso);
}

const LETRA_AVISO = 6.6; // a do aviso, em negrito; em gráfico estreito a letra diminui para caber
const LETRA_PORQUE = 5.6; // largura média de uma letra da explicação, em px

/** O quadro, a explicação do que ficou vazio (explicaGrafico.ts) e o que dela vai embaixo, por não caber dentro do pedaço vazio. */
export function quadroDoGrafico(d: DadosGrafico, largura = 480, altura = 320): QuadroDoGrafico & { explicacao: Explicacao; embaixo: string } {
  const aviso = avisoDaCurva(d), q = quadroCom(d, largura, altura, aviso ? 1 : 0), explicacao = explicar(d, q);
  const cabe = (v: Vazio) => Math.abs(q.fx(Math.min(v.ate, q.x1)) - q.fx(Math.max(v.de, q.x0))) >= Math.max(...v.linhas.map((l) => l.length)) * LETRA_PORQUE + 8;
  const fora = explicacao.vazios.filter((v) => v.ate > q.x0 && v.de < q.x1 && !cabe(v));
  explicacao.vazios = explicacao.vazios.filter((v) => v.ate > q.x0 && v.de < q.x1 && cabe(v));
  if (aviso || !fora.length) return { ...q, explicacao, embaixo: '' };
  // dois pedaços iguais no motivo (√(x²−1) tem um só; ln|…| pode ter vários): os primeiros, e quantos mais
  const texto = fora.slice(0, 2).map((v) => v.linhas.slice(0, 2).join(' ')).join('; ');
  const causa = fora.every((v) => v.linhas[2] && v.linhas[2] === fora[0].linhas[2]) ? `: ${fora[0].linhas[2]}` : '';
  return { ...quadroCom(d, largura, altura, 1), explicacao, embaixo: (fora.length > 2 ? t('grafico.vazio.e_mais', { pedacos: texto, n: fora.length - 2 }) : texto) + causa };
}

/** O gráfico inteiro como SVG (texto), do tamanho pedido em px. o 3D (`tres_d`) vai para grafico3d.ts, pela mesma
 *  porta, então a tela, o PDF e a cópia como imagem continuam numa função só. */
export function desenharGrafico(d: DadosGrafico, largura = 480, altura = 320): string {
  if (d.tres_d) return desenharGrafico3D(d as unknown as Dados3D, largura, altura);
  const aviso = avisoDaCurva(d), series = d.series, nomeadas = nomeadasDe(d), legenda = legendaAoLado(d);
  const { m, larg, alt, x0, x1, y0, y1, fx, fy, explicacao, embaixo } = quadroDoGrafico(d, largura, altura);
  const rodape = aviso || embaixo ? 18 : 0;
  const grade = d.grade !== false;
  const dentro = (xv: number, yv: number) => xv >= x0 && xv <= x1 && yv >= y0 && yv <= y1;
  const p: string[] = [`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${largura} ${altura}" width="${largura}" height="${altura}" font-family="Segoe UI, sans-serif" font-size="11">`];
  if (d.titulo) p.push(`<text x="${largura / 2}" y="18" text-anchor="middle"${paraCaber(d.titulo, largura - 12, 13) || ' font-size="13"'} font-weight="600">${esc(d.titulo)}</text>`);
  const eixoX = rotulos(x0, x1, d.escala_x);
  const comprimento = Math.max(...eixoX.map(({ texto }) => texto.length * 6.5 + 6));
  let ultimo = -Infinity;
  for (const { v, texto } of eixoX) {
    if (fx(v) - ultimo < comprimento && larg >= comprimento) continue;
    ultimo = fx(v);
    const x = fx(v).toFixed(1);
    if (grade) p.push(`<line x1="${x}" y1="${m.cima}" x2="${x}" y2="${m.cima + alt}" stroke="#e3e3df"/>`);
    else p.push(`<line x1="${x}" y1="${m.cima + alt}" x2="${x}" y2="${m.cima + alt + 4}" stroke="#5a5a55"/>`);
    p.push(`<text x="${x}" y="${m.cima + alt + 15}" text-anchor="middle">${esc(texto)}</text>`);
  }
  let anterior = Infinity;
  for (const { v, texto } of rotulos(y0, y1, d.escala_y)) {
    if (anterior - fy(v) < 14) continue;
    anterior = fy(v);
    const y = fy(v).toFixed(1);
    if (grade) p.push(`<line x1="${m.esq}" y1="${y}" x2="${m.esq + larg}" y2="${y}" stroke="#e3e3df"/>`);
    else p.push(`<line x1="${m.esq - 4}" y1="${y}" x2="${m.esq}" y2="${y}" stroke="#5a5a55"/>`);
    p.push(`<text x="${m.esq - 6}" y="${y}" text-anchor="end" dominant-baseline="middle">${esc(texto)}</text>`);
  }
  p.push(`<rect x="${m.esq}" y="${m.cima}" width="${larg}" height="${alt}" fill="none" stroke="#5a5a55"/>`);
  const rotuloX = `${d.rotulo_x || d.nome_x || 'x'}${d.unidade_x ? ` [${d.unidade_x}]` : ''}`;
  p.push(`<text x="${m.esq + larg / 2}" y="${altura - 8 - rodape}" text-anchor="middle"${paraCaber(rotuloX, 2 * Math.min(m.esq + larg / 2, largura - m.esq - larg / 2) - 8, 11)}>${esc(rotuloX)}</text>`);
  const rotuloY = [d.rotulo_y, d.unidade_y ? `[${d.unidade_y}]` : ''].filter(Boolean).join(' ');
  if (rotuloY) p.push(`<text x="14" y="${m.cima + alt / 2}" text-anchor="middle"${paraCaber(rotuloY, 2 * Math.min(m.cima + alt / 2, altura - m.cima - alt / 2) - 8, 11)} transform="rotate(-90 14 ${m.cima + alt / 2})">${esc(rotuloY)}</text>`);
  // as curvas não saem do quadro quando o usuário estreita os limites
  const recorte = `quadro-grafico-${++desenhos}`;
  p.push(`<clipPath id="${recorte}"><rect x="${m.esq}" y="${m.cima}" width="${larg}" height="${alt}"/></clipPath><g clip-path="url(#${recorte})">`);
  const estilo = series.map((s, i) => {
    const cor = corSegura(s.cor, CORES[i % CORES.length]);
    const esp = typeof s.espessura === 'number' && s.espessura >= 0.5 && s.espessura <= 6 ? s.espessura : 1.8;
    const traco = TRACEJADO[s.traco ?? 'continuo'] ?? '';
    const marcador: Marcador = s.marcador ?? (s.modo === 'pontos' ? 'circulo' : 'nenhum');
    return { cor, esp, traco, marcador };
  });
  series.forEach((s, i) => {
    const { cor, esp, traco, marcador } = estilo[i];
    if (s.modo !== 'pontos') {
      // As decisões de domínio vêm da mesma conta que produziu x e y.
      const trechos = s.tracado?.trechos ?? [[0, s.x.length-1]];
      let trecho: string[] = [];
      const fechar = () => {
        if (trecho.length > 1) p.push(`<polyline fill="none" stroke="${cor}" stroke-width="${esp}"${traco ? ` stroke-dasharray="${traco}"` : ''} points="${trecho.join(' ')}"/>`);
        trecho = [];
      };
      let fimAnterior = -1;
      for (const [inicio, fim] of trechos) {
        if (!Number.isInteger(inicio) || !Number.isInteger(fim) || inicio <= fimAnterior ||
            fim < inicio || fim >= s.x.length) continue;
        fimAnterior = fim;
        for (let k=inicio; k<=fim; k++) {
          const xv = s.x[k], yv = s.y[k];
          if (xv == null || yv == null || !Number.isFinite(xv) || !Number.isFinite(yv) ||
              (d.escala_y === 'log' && yv <= 0) || (d.escala_x === 'log' && xv <= 0)) {
            fechar();
            continue;
          }
          if (inicio === fim && (marcador === 'nenhum' || s.x.length > 60)) {
            if (dentro(xv,yv)) p.push(marcadorSvg('circulo',fx(xv),fy(yv),cor));
          } else {
            trecho.push(`${fx(xv).toFixed(1)},${fy(yv).toFixed(1)}`);
          }
        }
        fechar();
      }
    }
    if (marcador !== 'nenhum') {
      s.x.forEach((xv, k) => {
        const yv = s.y[k];
        if (xv !== null && yv !== null && dentro(xv, yv) && (s.modo === 'pontos' || s.x.length <= 60)) p.push(marcadorSvg(marcador, fx(xv), fy(yv), cor));
      });
    }
  });
  p.push('</g>');
  let caixaDaLegenda: { x: number; y: number; h: number; w: number } | null = null;
  if (nomeadas.length) {
    const caixa = tamanhoDaLegenda(nomeadas.map(({ s }) => s.legenda!));
    const pontos: [number, number][] = [];
    series.forEach((s) => s.x.forEach((xv, k) => {
      const yv = s.y[k];
      if (xv !== null && yv !== null && dentro(xv, yv) && (d.escala_y !== 'log' || yv > 0) && (d.escala_x !== 'log' || xv > 0)) pontos.push([fx(xv), fy(yv)]);
    }));
    const { x: bx, y: by } = cantoDaLegenda(pontos, { x: m.esq, y: m.cima, w: larg, h: alt }, caixa);
    caixaDaLegenda = { x: bx, y: by, w: caixa[0], h: caixa[1] };
    p.push(`<g class="legenda"><rect x="${bx.toFixed(1)}" y="${by.toFixed(1)}" width="${caixa[0]}" height="${caixa[1]}" fill="#ffffff" fill-opacity="0.92" stroke="#8a8a85" stroke-width="0.8"/>`);
    nomeadas.forEach(({ s, i }, k) => {
      const { cor, esp, traco, marcador } = estilo[i];
      const ly = by + LEGENDA.folga + LEGENDA.linha * (k + 0.5), lx = bx + LEGENDA.folga;
      if (s.modo !== 'pontos') p.push(`<line x1="${lx.toFixed(1)}" y1="${ly.toFixed(1)}" x2="${(lx + LEGENDA.amostra).toFixed(1)}" y2="${ly.toFixed(1)}" stroke="${cor}" stroke-width="${Math.max(esp, 2)}"${traco ? ` stroke-dasharray="${traco}"` : ''}/>`);
      if (marcador !== 'nenhum') p.push(marcadorSvg(marcador, lx + LEGENDA.amostra / 2, ly, cor));
      p.push(`<text x="${(lx + LEGENDA.amostra + 4).toFixed(1)}" y="${ly.toFixed(1)}" dominant-baseline="middle">${esc(textoDaLegenda(s.legenda!))}</text>`);
    });
    p.push('</g>');
  }
  if (legenda) series.forEach((s, i) => {
    const { cor, esp, traco, marcador } = estilo[i];
    const ly = m.cima + 10 + i * 16, lx = m.esq + larg + 12, nome = nomeDaSerie(s);
    if (s.modo !== 'pontos') p.push(`<line x1="${lx}" y1="${ly}" x2="${lx + 16}" y2="${ly}" stroke="${cor}" stroke-width="${Math.max(esp, 2)}"${traco ? ` stroke-dasharray="${traco}"` : ''}/>`);
    if (marcador !== 'nenhum') p.push(marcadorSvg(marcador, lx + 8, ly, cor));
    p.push(`<text x="${lx + 20}" y="${ly}" dominant-baseline="middle">${esc(nome.length > 18 ? nome.slice(0, 17) + '…' : nome)}</text>`);
  });
  p.push(porQue(explicacao, embaixo, { m, larg, alt, x0, x1, fx, altura, largura }, caixaDaLegenda));
  if (aviso) p.push(`<text x="${largura/2}" y="${altura-6}" text-anchor="middle" fill="#783d07" font-weight="600"${aviso.length * LETRA_AVISO > largura ? ` font-size="${(11 * largura / (aviso.length * LETRA_AVISO)).toFixed(1)}"` : ''}>${esc(aviso)}</text>`);
  p.push('</svg>');
  return p.join('');
}

/** A explicação do vazio: dentro do pedaço sem curva, longe da caixa da legenda, ou embaixo do gráfico. */
function porQue(e: Explicacao, embaixo: string, q: Pick<QuadroDoGrafico, 'm' | 'larg' | 'alt' | 'x0' | 'x1' | 'fx'> & { largura: number; altura: number },
  caixa: { x: number; y: number; w: number; h: number } | null): string {
  const { m, larg, alt, fx } = q, p: string[] = [];
  const bloco = (linhas: string[], cx: number, tam: number) => {
    const meia = Math.max(...linhas.map((l) => l.length)) * LETRA_PORQUE / 2, h = linhas.length * 14;
    const bate = caixa && cx + meia > caixa.x && cx - meia < caixa.x + caixa.w;
    const cy = !bate ? m.cima + alt / 2 : caixa.y + caixa.h / 2 < m.cima + alt / 2 ? (caixa.y + caixa.h + m.cima + alt) / 2 : (m.cima + caixa.y) / 2;
    linhas.forEach((l, k) => p.push(`<text x="${cx.toFixed(1)}" y="${(cy - h / 2 + 11 + k * 14).toFixed(1)}" text-anchor="middle" font-size="${tam}">${esc(l)}</text>`));
  };
  if (e.tudo) bloco(e.tudo, m.esq + larg / 2, 12);
  for (const v of e.vazios) bloco(v.linhas, (fx(Math.max(v.de, q.x0)) + fx(Math.min(v.ate, q.x1))) / 2, 11);
  if (embaixo) p.push(`<text x="${q.largura / 2}" y="${q.altura - 6}" text-anchor="middle">${esc(embaixo)}</text>`);
  if (e.cortes.length) p.push(`<text x="${(m.esq + larg).toFixed(1)}" y="${m.cima - 4}" text-anchor="end" font-size="9.5">${esc(t('grafico.curva_continua_fora', { limites: e.cortes.join(', ') }))}</text>`);
  return p.length ? `<g class="porque" fill="#5a5a55">${p.join('')}</g>` : '';
}
