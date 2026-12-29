// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// desenho do gráfico 3D em SVG, sem biblioteca de fora. O motor manda a malha da
// superfície e os pontos das curvas 3D (motor/mc_motor/grafico.py); aqui se projeta (ortográfica, pela vista:
// azimute e elevação), se pinta pela altura e se ordena do fundo para a frente (algoritmo do pintor). A tela, o PDF
// (a impressão da própria tela) e a cópia como imagem chamam desenharGrafico (grafico.ts), que chega aqui: uma função
// só. Funções puras, testadas em testes/grafico3d.test.mjs.
// Falta 1.0: a altura automática conta só o que sobra dentro de x_min a y_max; a curva 3D atrás da superfície some de
// verdade, por profundidade (cada pedacinho da curva se confere contra os triângulos da superfície na tela), e é
// desenhada depois da superfície.

import { esc, formatarNumero, marcas, CORES, tamanhoDaLegenda, textoDaLegenda, cantoDaLegenda, letraQueCabe, paraCaber, LEGENDA } from './desenhoGrafico.ts';

export interface Superficie {
  nome: string; x: (number | null)[]; y: (number | null)[]; z: (number | null)[][]; legenda?: string;
}
export interface Curva3D {
  nome: string; x: (number | null)[]; y: (number | null)[]; z: (number | null)[]; cor?: string; espessura?: number;
  legenda?: string;
}
export interface Dados3D {
  tres_d: true; titulo?: string; superficie?: Superficie | null; curvas3d?: Curva3D[];
  unidade_x?: string; unidade_y?: string; unidade_z?: string; nome_x?: string; nome_y?: string; nome_z?: string;
  rotulo_x?: string; rotulo_y?: string; rotulo_z?: string; vista?: [number, number]; grade?: boolean;
  // prova no PC: a altura cortada (z_min, z_max) e a escala de cada eixo; depois, x_min a y_max também cortam
  x_min?: number; x_max?: number; y_min?: number; y_max?: number;
  z_min?: number; z_max?: number; escala_x?: string; escala_y?: string; escala_z?: string;
}

type Escala = 'linear' | 'log';
const escalaDe = (e: unknown): Escala => (e === 'log' ? 'log' : 'linear');
/** O valor no eixo: ele mesmo (linear) ou o log10 (log; zero e negativo não têm lugar, NaN). */
const noEixo = (v: number, e: Escala) => (e === 'log' ? (v > 0 ? Math.log10(v) : NaN) : v);

type P3 = [number, number, number];
/** Corta um polígono (pontos no eixo: x, y e a altura já no eixo) entre lo e hi na coordenada `eixo` (0 = x, 1 = y,
 *  2 = z), por Sutherland-Hodgman nos dois planos. Devolve o pedaço que fica dentro (vazio se nada fica). */
export function cortarNoEixo(q: P3[], eixo: 0 | 1 | 2, lo: number, hi: number): P3[] {
  const plano = (pts: P3[], dentro: (v: number) => boolean, lim: number): P3[] => {
    const saida: P3[] = [];
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i], b = pts[(i + 1) % pts.length];
      const ia = dentro(a[eixo]), ib = dentro(b[eixo]);
      if (ia !== ib) {
        const t = (lim - a[eixo]) / (b[eixo] - a[eixo]);
        const c = [0, 1, 2].map((k) => a[k] + t * (b[k] - a[k])) as P3;
        c[eixo] = lim;
        saida.push(c);
      }
      if (ib) saida.push(b);
    }
    return saida;
  };
  const baixo = plano(q, (v) => v >= lo, lo);
  return baixo.length ? plano(baixo, (v) => v <= hi, hi) : [];
}

/** Corta um polígono entre as alturas lo e hi (z_min e z_max). */
export function cortarNaAltura(q: P3[], lo: number, hi: number): P3[] {
  return cortarNoEixo(q, 2, lo, hi);
}

/** Corta um polígono na caixa inteira (x_min a z_max, já no eixo): o que sobra fica dentro dos três pares de planos. */
export function cortarNaCaixa(q: P3[], lo: P3, hi: P3): P3[] {
  let r = q;
  for (const e of [0, 1, 2] as const) {
    r = cortarNoEixo(r, e, lo[e], hi[e]);
    if (r.length < 3) return [];
  }
  return r;
}

/** Corta um segmento na caixa (Liang-Barsky nos três eixos); null se ele fica todo fora. */
export function cortarSegmentoNaCaixa(a: P3, b: P3, lo: P3, hi: P3): [P3, P3] | null {
  let t0 = 0, t1 = 1;
  for (const e of [0, 1, 2]) {
    const d = b[e] - a[e];
    for (const [lim, acima] of [[lo[e], true], [hi[e], false]] as [number, boolean][]) {
      if (d === 0) { if (acima ? a[e] < lim : a[e] > lim) return null; continue; }
      const t = (lim - a[e]) / d;
      if ((d > 0) === acima) t0 = Math.max(t0, t); else t1 = Math.min(t1, t);
    }
  }
  if (t0 > t1) return null;
  const em = (t: number): P3 => [a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2])];
  return [em(t0), em(t1)];
}

/** Corta um segmento entre as alturas lo e hi; null se ele fica todo fora. */
export function cortarSegmento(a: P3, b: P3, lo: number, hi: number): [P3, P3] | null {
  return cortarSegmentoNaCaixa(a, b, [-Infinity, -Infinity, lo], [Infinity, Infinity, hi]);
}

/** Um ponto na tela com profundidade: [x, y, profundidade] (maior = mais longe), como `projetar`. */
type PT = [number, number, number];

/** Falta 1.0: os triângulos da superfície na tela, guardados numa grade de quadrados de `passo` px, para achar depressa
 *  os que cobrem um ponto. */
export function gradeDeOcultacao(faces: PT[][], passo = 16) {
  const grade = new Map<string, PT[][]>();
  for (const face of faces) {
    for (let k = 1; k + 1 < face.length; k++) {
      const tri = [face[0], face[k], face[k + 1]];
      const xs = tri.map((p) => p[0]), ys = tri.map((p) => p[1]);
      for (let gx = Math.floor(Math.min(...xs) / passo); gx <= Math.floor(Math.max(...xs) / passo); gx++) {
        for (let gy = Math.floor(Math.min(...ys) / passo); gy <= Math.floor(Math.max(...ys) / passo); gy++) {
          const chave = `${gx},${gy}`;
          const lista = grade.get(chave);
          if (lista) lista.push(tri); else grade.set(chave, [tri]);
        }
      }
    }
  }
  return { grade, passo };
}

/** O ponto (tela e profundidade) está atrás de algum triângulo da superfície? `folga` evita que a curva desenhada
 *  sobre a superfície (no mesmo lugar) suma. */
export function escondido(p: PT, oc: ReturnType<typeof gradeDeOcultacao>, folga = 0.03): boolean {
  const tris = oc.grade.get(`${Math.floor(p[0] / oc.passo)},${Math.floor(p[1] / oc.passo)}`);
  if (!tris) return false;
  for (const [a, b, c] of tris) {
    const d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]);
    if (Math.abs(d) < 1e-9) continue; // triângulo visto de lado
    const l1 = ((b[1] - c[1]) * (p[0] - c[0]) + (c[0] - b[0]) * (p[1] - c[1])) / d;
    const l2 = ((c[1] - a[1]) * (p[0] - c[0]) + (a[0] - c[0]) * (p[1] - c[1])) / d;
    const l3 = 1 - l1 - l2;
    if (l1 < -1e-9 || l2 < -1e-9 || l3 < -1e-9) continue;
    if (l1 * a[2] + l2 * b[2] + l3 * c[2] < p[2] - folga) return true;
  }
  return false;
}

/** Os trechos visíveis de um segmento na tela (pedaços de até `passoPx` px, no máximo 60), cada um [início, fim]. */
export function trechosVisiveis(pa: PT, pb: PT, oc: ReturnType<typeof gradeDeOcultacao> | null, passoPx = 3): [PT, PT][] {
  if (!oc) return [[pa, pb]];
  const n = Math.min(60, Math.max(1, Math.ceil(Math.hypot(pb[0] - pa[0], pb[1] - pa[1]) / passoPx)));
  const em = (t: number): PT => [pa[0] + t * (pb[0] - pa[0]), pa[1] + t * (pb[1] - pa[1]), pa[2] + t * (pb[2] - pa[2])];
  const saida: [PT, PT][] = [];
  let inicio: number | null = null;
  for (let k = 0; k < n; k++) {
    const ve = !escondido(em((k + 0.5) / n), oc);
    if (ve && inicio === null) inicio = k;
    if (!ve && inicio !== null) { saida.push([em(inicio / n), em(k / n)]); inicio = null; }
  }
  if (inicio !== null) saida.push([em(inicio / n), pb]);
  return saida;
}

/** Azimute e elevação de fábrica, em graus (o mesmo do motor, VISTA_PADRAO). */
export const VISTA_PADRAO: [number, number] = [35, 25];
/** Altura da caixa em relação à meia largura (x e y vão de −1 a 1; z de −ALTURA a ALTURA). */
export const ALTURA = 0.75;
/** Graus por pixel no giro pelo mouse. */
export const GRAUS_POR_PX = 0.5;

/** Escala de cor própria, da altura mais baixa (azul-escuro) à mais alta (amarelo-claro): a claridade sobe sem voltar,
 *  então a ordem das alturas se lê também em cinza e por quem não distingue vermelho e verde. */
export const ESCALA_DE_COR = ['#23306b', '#2f6f9e', '#3fa39a', '#9cc86b', '#f2e27a'];

/** A cor da altura t (0 = a mais baixa, 1 = a mais alta), interpolada na ESCALA_DE_COR. */
export function corDaAltura(t: number): string {
  const u = Math.min(1, Math.max(0, isFinite(t) ? t : 0)) * (ESCALA_DE_COR.length - 1);
  const k = Math.min(ESCALA_DE_COR.length - 2, Math.floor(u)), f = u - k;
  const rgb = (c: string) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
  const a = rgb(ESCALA_DE_COR[k]), b = rgb(ESCALA_DE_COR[k + 1]);
  return '#' + a.map((v, i) => Math.round(v + (b[i] - v) * f).toString(16).padStart(2, '0')).join('');
}

/** Projeção ortográfica de um ponto da caixa (x, y, z já normalizados): [horizontal, vertical (para cima),
 *  profundidade (maior = mais longe)]. Com azimute 0 e elevação 0, olha-se de frente, ao longo de +y: x para a
 *  direita e z para cima; com elevação 90, de cima: x para a direita e y para cima. */
export function projetar(p: [number, number, number], azimute: number, elevacao: number): [number, number, number] {
  const a = (azimute * Math.PI) / 180, e = (elevacao * Math.PI) / 180;
  const [x, y, z] = p;
  const sx = x * Math.cos(a) - y * Math.sin(a);
  const d = x * Math.sin(a) + y * Math.cos(a);
  return [sx, z * Math.cos(e) + d * Math.sin(e), d * Math.cos(e) - z * Math.sin(e)];
}

/** O giro pelo mouse: arrastar para a direita gira o azimute; para baixo, sobe a elevação (de −90 a 90). */
export function girar(vista: [number, number], dx: number, dy: number): [number, number] {
  const az = ((((vista[0] + dx * GRAUS_POR_PX + 180) % 360) + 360) % 360) - 180;
  return [az, Math.min(90, Math.max(-90, vista[1] + dy * GRAUS_POR_PX))];
}

/** A linha `vista:` do texto do gráfico, em graus inteiros (o motor lê de volta). */
export function textoDaVista(vista: [number, number]): string {
  const r = (v: number) => String(Math.round(v) === 0 ? 0 : Math.round(v));
  return `${r(vista[0])}; ${r(vista[1])}`;
}

function vistaValida(v: unknown): [number, number] {
  return Array.isArray(v) && v.length === 2 && v.every((n) => typeof n === 'number' && isFinite(n))
    ? [v[0], Math.min(90, Math.max(-90, v[1]))] : VISTA_PADRAO;
}

function faixa(valores: number[]): [number, number] {
  const ok = valores.filter((v) => isFinite(v));
  if (!ok.length) return [-1, 1];
  let lo = Math.min(...ok), hi = Math.max(...ok);
  if (lo === hi) { const d = lo === 0 ? 1 : Math.abs(lo) * 0.1; lo -= d; hi += d; }
  return [lo, hi];
}

const numeros = (v: (number | null)[]) => v.filter((n): n is number => typeof n === 'number' && isFinite(n));

function corSegura(c: string | undefined, padrao: string): string {
  return c && /^#[0-9a-fA-F]{6}$/.test(c) ? c : padrao;
}

/** A geometria do desenho (a caixa na tela): exportada para os testes conferirem onde cai um ponto. */
export function enquadrar(largura: number, altura: number, titulo: boolean) {
  const m = { esq: 18, dir: 78, cima: titulo ? 30 : 14, baixo: 18 };
  const larg = largura - m.esq - m.dir, alt = altura - m.cima - m.baixo;
  const raio = Math.sqrt(2 + ALTURA * ALTURA);
  const k = Math.min(larg / (2 * Math.SQRT2), alt / (2 * raio)) * 0.95;
  return { m, larg, alt, k, cx: m.esq + larg / 2, cy: m.cima + alt / 2 };
}

/** A caixa (px) de um texto de 11 px no SVG, pela conta de letras (a mesma da legenda, LEGENDA.letra), com a âncora
 *  dada e `dominant-baseline="middle"`. Exportada para os testes conferirem que os números não se encostam. */
export function caixaDoTexto(x: number, y: number, texto: string, ancora: 'start' | 'middle' | 'end', letra = 6.2):
  { x0: number; x1: number; y0: number; y1: number } {
  const w = texto.length * letra;
  const x0 = ancora === 'start' ? x : ancora === 'end' ? x - w : x - w / 2;
  return { x0, x1: x0 + w, y0: y - 6.5, y1: y + 6.5 };
}

/** Duas caixas se tocam (com folga de `folga` px)? */
export function seTocam(a: { x0: number; x1: number; y0: number; y1: number },
  b: { x0: number; x1: number; y0: number; y1: number }, folga = 1): boolean {
  return a.x0 < b.x1 + folga && b.x0 < a.x1 + folga && a.y0 < b.y1 + folga && b.y0 < a.y1 + folga;
}

/** O gráfico 3D inteiro como SVG (texto), do tamanho pedido em px. */
export function desenharGrafico3D(d: Dados3D, largura = 480, altura = 320): string {
  const [az, el] = vistaValida(d.vista);
  const sup = d.superficie && d.superficie.z?.length ? d.superficie : null;
  const curvas = d.curvas3d ?? [];
  const ex = escalaDe(d.escala_x), ey = escalaDe(d.escala_y), ez = escalaDe(d.escala_z);
  // as faixas no eixo (no log, em décadas); x_min a z_max (cada um sozinho) valem sobre a automática
  const noX = (v: number) => noEixo(v, ex), noY = (v: number) => noEixo(v, ey), noZ = (v: number) => noEixo(v, ez);
  const comPedido = ([a, b]: [number, number], vmin: unknown, vmax: unknown, no: (v: number) => number): [number, number] => {
    const pedido = (v: unknown) => (typeof v === 'number' && isFinite(no(v)) ? no(v) : null);
    const [lo, hi] = [pedido(vmin), pedido(vmax)];
    if (lo !== null && hi !== null && lo < hi) return [lo, hi];
    if (lo !== null && lo < b) return [lo, b];
    if (hi !== null && hi > a) return [a, hi];
    return [a, b];
  };
  const [x0, x1] = comPedido(faixa([...numeros(sup?.x ?? []), ...curvas.flatMap((c) => numeros(c.x))].map(noX)), d.x_min, d.x_max, noX);
  const [y0, y1] = comPedido(faixa([...numeros(sup?.y ?? []), ...curvas.flatMap((c) => numeros(c.y))].map(noY)), d.y_min, d.y_max, noY);
  // as faces da superfície e os segmentos das curvas, já no eixo (o buraco e o zero do log ficam de fora)
  const facesNoEixo: P3[][] = [];
  if (sup) {
    const X = sup.x, Y = sup.y, Z = sup.z;
    for (let j = 0; j + 1 < Y.length; j++) {
      for (let i = 0; i + 1 < X.length; i++) {
        const cantos: [number, number][] = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]];
        const bruto = cantos.map(([a, b]) => [X[a], Y[b], Z[b]?.[a]] as (number | null | undefined)[]);
        if (bruto.some((c) => c.some((v) => typeof v !== 'number' || !isFinite(v)))) continue; // buraco
        const noE = bruto.map(([a, b, c]) => [noX(a!), noY(b!), noZ(c!)] as P3);
        if (noE.some((c) => c.some((v) => !isFinite(v)))) continue; // zero ou negativo num eixo log: buraco
        facesNoEixo.push(noE);
      }
    }
  }
  const segmentosNoEixo = curvas.map((c) => {
    const segs: [P3, P3][] = [];
    for (let t = 0; t + 1 < c.x.length; t++) {
      const a = [c.x[t], c.y[t], c.z[t]], b = [c.x[t + 1], c.y[t + 1], c.z[t + 1]];
      if ([...a, ...b].some((v) => typeof v !== 'number' || !isFinite(v))) continue;
      const ea: P3 = [noX(a[0]!), noY(a[1]!), noZ(a[2]!)], eb: P3 = [noX(b[0]!), noY(b[1]!), noZ(b[2]!)];
      if ([...ea, ...eb].some((v) => !isFinite(v))) continue;
      segs.push([ea, eb]);
    }
    return segs;
  });
  // falta 1.0: a altura automática conta só o que sobra dentro de x_min a y_max (a face e o segmento cortados no x e
  // no y, com o z livre)
  const loXY: P3 = [x0, y0, -Infinity], hiXY: P3 = [x1, y1, Infinity];
  const alturas: number[] = [];
  for (const q of facesNoEixo) for (const c of cortarNaCaixa(q, loXY, hiXY)) alturas.push(c[2]);
  for (const segs of segmentosNoEixo) {
    for (const [a, b] of segs) { const c = cortarSegmentoNaCaixa(a, b, loXY, hiXY); if (c) alturas.push(c[0][2], c[1][2]); }
  }
  const [z0, z1] = comPedido(faixa(alturas), d.z_min, d.z_max, noZ);
  const lo3: P3 = [x0, y0, z0], hi3: P3 = [x1, y1, z1];
  // a posição na caixa (−1 a 1; o z de −ALTURA a ALTURA) do valor já no eixo
  const nx = (t: number) => ((t - x0) / (x1 - x0)) * 2 - 1;
  const ny = (t: number) => ((t - y0) / (y1 - y0)) * 2 - 1;
  const nz = (t: number) => (((t - z0) / (z1 - z0)) * 2 - 1) * ALTURA;
  // as marcas de cada eixo (no log, as décadas), já no eixo
  const marcasNoEixo = (a: number, b: number, e: Escala) => (e === 'log'
    ? marcas(10 ** a, 10 ** b, 'log').filter((v) => Math.log10(v) >= a - 1e-9 && Math.log10(v) <= b + 1e-9)
    : marcas(a, b, 'linear').filter((v) => v >= a - 1e-12 && v <= b + 1e-12)).map((v) => ({ v, t: noEixo(v, e) }));
  const { m, k, cx, cy, alt } = enquadrar(largura, altura, !!d.titulo);
  const tela = (p: [number, number, number]): [number, number, number] => {
    const [sx, sy, pr] = projetar(p, az, el);
    return [cx + k * sx, cy - k * sy, pr];
  };
  const f = (v: number) => v.toFixed(1);
  const pts = (q: [number, number, number][]) => q.map((p) => `${f(p[0])},${f(p[1])}`).join(' ');
  const grade = d.grade !== false;

  const p: string[] = [`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${largura} ${altura}" width="${largura}" height="${altura}" font-family="Segoe UI, sans-serif" font-size="11">`];
  if (d.titulo) p.push(`<text x="${largura / 2}" y="18" text-anchor="middle"${paraCaber(d.titulo, largura - 12, 13) || ' font-size="13"'} font-weight="600">${esc(d.titulo)}</text>`);

  // ---- as paredes do fundo (as faces da caixa mais longe de quem olha), com a grade nas marcas ----
  const H = ALTURA;
  const mx = marcasNoEixo(x0, x1, ex), my = marcasNoEixo(y0, y1, ey), mz = marcasNoEixo(z0, z1, ez);
  // o lado do fundo em cada eixo: o sinal (−1 ou 1) da face cujo centro está mais longe
  const fundo = (eixo: 0 | 1 | 2) => {
    const c = (s: number) => projetar(eixo === 0 ? [s, 0, 0] : eixo === 1 ? [0, s, 0] : [0, 0, s * H], az, el)[2];
    return c(1) > c(-1) ? 1 : -1;
  };
  const fx = fundo(0), fy = fundo(1), fz = fundo(2);
  const parede = (canto: [number, number, number][]) =>
    p.push(`<polygon points="${pts(canto.map(tela))}" fill="#f7f7f4" stroke="#c9c9c4" stroke-width="0.8"/>`);
  parede([[fx, -1, -H], [fx, 1, -H], [fx, 1, H], [fx, -1, H]]);
  parede([[-1, fy, -H], [1, fy, -H], [1, fy, H], [-1, fy, H]]);
  parede([[-1, -1, fz * H], [1, -1, fz * H], [1, 1, fz * H], [-1, 1, fz * H]]);
  if (grade) {
    const linha = (a: [number, number, number], b: [number, number, number]) => {
      const [pa, pb] = [tela(a), tela(b)];
      p.push(`<line x1="${f(pa[0])}" y1="${f(pa[1])}" x2="${f(pb[0])}" y2="${f(pb[1])}" stroke="#e3e3df" stroke-width="0.8"/>`);
    };
    for (const m0 of mx) { const t = nx(m0.t); linha([t, fy, -H], [t, fy, H]); linha([t, -1, fz * H], [t, 1, fz * H]); }
    for (const m0 of my) { const t = ny(m0.t); linha([fx, t, -H], [fx, t, H]); linha([-1, t, fz * H], [1, t, fz * H]); }
    for (const m0 of mz) { const t = nz(m0.t); linha([fx, -1, t], [fx, 1, t]); linha([-1, fy, t], [1, fy, t]); }
  }

  // ---- a superfície e as curvas, do fundo para a frente ----
  const pecas: { pr: number; svg: string }[] = [];
  const pontosDoDesenho: [number, number][] = []; // onde há tinta: a legenda vai para o canto que menos cobre
  const caixa = (p3: P3): [number, number, number] => tela([nx(p3[0]), ny(p3[1]), nz(p3[2])]);
  const facesNaTela: PT[][] = [];
  for (const noE of facesNoEixo) {
    // os limites (x_min a z_max) cortam a face na caixa (o corte passa no meio dela, reto)
    const q = cortarNaCaixa(noE, lo3, hi3);
    if (q.length < 3) continue;
    const proj = q.map(caixa);
    facesNaTela.push(proj);
    for (const c of proj) pontosDoDesenho.push([c[0], c[1]]);
    const media = q.reduce((s, c) => s + c[2], 0) / q.length;
    const cor = corDaAltura((media - z0) / (z1 - z0));
    const borda = grade ? 'stroke="#1d1d1b" stroke-opacity="0.28" stroke-width="0.35"' : `stroke="${cor}" stroke-width="0.4"`;
    pecas.push({ pr: proj.reduce((s, c) => s + c[2], 0) / proj.length, svg: `<polygon points="${pts(proj)}" fill="${cor}" ${borda}/>` });
  }
  pecas.sort((a, b) => b.pr - a.pr);
  for (const peca of pecas) p.push(peca.svg);
  // falta 1.0: a curva vem depois da superfície, só nos trechos que nenhuma face cobre (profundidade de verdade, não a
  // ordem do pintor); entre as curvas, do fundo para a frente
  const oc = facesNaTela.length ? gradeDeOcultacao(facesNaTela) : null;
  const linhas: { pr: number; svg: string }[] = [];
  segmentosNoEixo.forEach((segs, i) => {
    const c = curvas[i];
    const cor = corSegura(c.cor, CORES[(i + 1) % CORES.length]);
    const esp = typeof c.espessura === 'number' && c.espessura >= 0.5 && c.espessura <= 6 ? c.espessura : 2;
    for (const [ea, eb] of segs) {
      const corte = cortarSegmentoNaCaixa(ea, eb, lo3, hi3);
      if (!corte) continue;
      for (const [pa, pb] of trechosVisiveis(caixa(corte[0]), caixa(corte[1]), oc)) {
        pontosDoDesenho.push([pa[0], pa[1]], [pb[0], pb[1]]);
        linhas.push({ pr: (pa[2] + pb[2]) / 2, svg: `<line x1="${f(pa[0])}" y1="${f(pa[1])}" x2="${f(pb[0])}" y2="${f(pb[1])}" stroke="${cor}" stroke-width="${esp}" stroke-linecap="round"/>` });
      }
    }
  });
  linhas.sort((a, b) => b.pr - a.pr);
  for (const l of linhas) p.push(l.svg);

  // ---- os eixos: x e y na aresta da frente do chão, z na aresta vertical mais à esquerda ----
  const centro = tela([0, 0, 0]);
  const rotulo = (r: string | undefined, nome: string | undefined, un: string | undefined, padrao: string) =>
    `${r || nome || padrao}${un ? ` [${un}]` : ''}`;
  // para fora da caixa: do centro da caixa para o meio da aresta, na tela
  const fora = (a: [number, number, number], b: [number, number, number]): [number, number] => {
    const [pa, pb] = [tela(a), tela(b)];
    const ox = (pa[0] + pb[0]) / 2 - centro[0], oy = (pa[1] + pb[1]) / 2 - centro[1];
    const n = Math.hypot(ox, oy) || 1;
    return [ox / n, oy / n];
  };
  // prova no PC: nas vistas inclinadas, os números das pontas do x e do y se encostavam no canto do chão. Os
  // títulos dos eixos entram primeiro; cada número só entra se não toca em nada já posto (o que colide fica sem número,
  // o tracinho fica)
  type Rotulo = { x: number; y: number; texto: string; ancora: 'start' | 'middle' | 'end'; titulo: boolean };
  const numerosDosEixos: Rotulo[] = [], titulosDosEixos: Rotulo[] = [];
  const eixo = (a: [number, number, number], b: [number, number, number], valores: { v: number; t: number }[], norm: (t: number) => number,
    ponto: (t: number) => [number, number, number], titulo: string) => {
    const [pa, pb] = [tela(a), tela(b)];
    if (Math.hypot(pb[0] - pa[0], pb[1] - pa[1]) < 12) return; // o eixo visto de ponta (de cima, o z): sem marcas
    p.push(`<line x1="${f(pa[0])}" y1="${f(pa[1])}" x2="${f(pb[0])}" y2="${f(pb[1])}" stroke="#5a5a55"/>`);
    // para fora da caixa: do centro da caixa para o meio da aresta
    const meio = [(pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2];
    const [ox, oy] = fora(a, b);
    const ancora = ox > 0.35 ? 'start' : ox < -0.35 ? 'end' : 'middle';
    for (const { v, t } of valores) {
      const q = tela(ponto(norm(t)));
      p.push(`<line x1="${f(q[0])}" y1="${f(q[1])}" x2="${f(q[0] + ox * 4)}" y2="${f(q[1] + oy * 4)}" stroke="#5a5a55"/>`);
      numerosDosEixos.push({ x: q[0] + ox * 9, y: q[1] + oy * 9, texto: formatarNumero(v), ancora, titulo: false });
    }
    titulosDosEixos.push({ x: meio[0] + ox * 30, y: meio[1] + oy * 30, texto: titulo, ancora, titulo: true });
  };
  const porRotulos = () => {
    const postas: ReturnType<typeof caixaDoTexto>[] = [];
    const fim = sup ? largura - m.dir + 16 : largura - 4; // a barra de cores fica à direita
    for (const r of [...titulosDosEixos, ...numerosDosEixos]) {
      const espaco = r.ancora === 'start' ? fim - r.x : r.ancora === 'end' ? r.x - 4 : 2 * Math.min(r.x - 4, fim - r.x);
      if (r.titulo && letraQueCabe(r.texto, espaco, 11).tam < 11) { // o rótulo comprido: o do z fica em pé, ao lado do eixo; o do chão encolhe e anda para dentro
        if (r.texto === rotuloZ) {
          const x = Math.min(Math.max(r.x, 10), fim - 8), topo = d.titulo ? 28 : 8, pe = Math.min(altura - 30, r.y + 70) - topo, l = letraQueCabe(r.texto, pe, 11), y = Math.max(r.y - 20, topo + l.largura / 2) + l.largura / 2 > topo + pe ? topo + pe - l.largura / 2 : Math.max(r.y - 20, topo + l.largura / 2); // para cima do rótulo do chão
          postas.push({ x0: x - l.tam, x1: x + l.tam, y0: y - l.largura / 2, y1: y + l.largura / 2 });
          p.push(`<text x="${f(x)}" y="${f(y)}" text-anchor="middle" dominant-baseline="middle" font-weight="600" transform="rotate(-90 ${f(x)} ${f(y)})"${paraCaber(r.texto, pe, 11)}>${esc(r.texto)}</text>`);
        } else {
          const l = letraQueCabe(r.texto, Math.max(espaco, Math.min(fim - 8, 220)), 11), x = Math.min(Math.max(r.ancora === 'start' ? r.x + l.largura / 2 : r.ancora === 'end' ? r.x - l.largura / 2 : r.x, 4 + l.largura / 2), fim - l.largura / 2);
          postas.push({ x0: x - l.largura / 2, x1: x + l.largura / 2, y0: r.y - l.tam / 2, y1: r.y + l.tam / 2 });
          p.push(`<text x="${f(x)}" y="${f(r.y)}" text-anchor="middle" dominant-baseline="middle" font-weight="600"${paraCaber(r.texto, Math.max(espaco, Math.min(fim - 8, 220)), 11)}>${esc(r.texto)}</text>`);
        }
        continue;
      }
      const cx = caixaDoTexto(r.x, r.y, r.texto, r.ancora);
      if (!r.titulo && postas.some((c) => seTocam(c, cx))) continue;
      postas.push(cx);
      p.push(`<text x="${f(r.x)}" y="${f(r.y)}" text-anchor="${r.ancora}" dominant-baseline="middle"${r.titulo ? ' font-weight="600"' : ''}>${esc(r.texto)}</text>`);
    }
    return postas;
  };
  const rotuloZ = rotulo(d.rotulo_z, d.nome_z, d.unidade_z, 'z');
  const zc = fz * H; // o chão do desenho é a face z do fundo (de cima, a de baixo)
  eixo([-1, -fy, zc], [1, -fy, zc], mx, nx, (t) => [t, -fy, zc], rotulo(d.rotulo_x, d.nome_x, d.unidade_x, 'x'));
  eixo([-fx, -1, zc], [-fx, 1, zc], my, ny, (t) => [-fx, t, zc], rotulo(d.rotulo_y, d.nome_y, d.unidade_y, 'y'));
  // z: a aresta vertical mais à esquerda na tela; se as marcas do x ou do y já saem para a esquerda naquele canto (o
  // eixo do chão quase em pé na tela), a mais à direita, para os números não se encavalarem
  const verticais: [number, number][] = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
  const naTela = (c: [number, number]) => tela([c[0], c[1], 0])[0];
  const esquerda = verticais.reduce((a, b) => (naTela(b) < naTela(a) ? b : a));
  const direita = verticais.reduce((a, b) => (naTela(b) > naTela(a) ? b : a));
  const foraX = fora([-1, -fy, zc], [1, -fy, zc]), foraY = fora([-fx, -1, zc], [-fx, 1, zc]);
  const choca = (c: [number, number], lado: number) =>
    (c[1] === -fy && foraX[0] * lado > 0.5) || (c[0] === -fx && foraY[0] * lado > 0.5);
  const [vx, vy] = choca(esquerda, -1) && !choca(direita, 1) ? direita : esquerda;
  eixo([vx, vy, -H], [vx, vy, H], mz, nz, (t) => [vx, vy, t], rotuloZ);
  const caixasDosRotulos = porRotulos();

  // ---- a barra de cores (só com superfície), com as alturas ----
  if (sup) {
    const bx = largura - m.dir + 22, by = m.cima + 14, bh = alt - 28, bw = 12, passos = 32;
    for (let s = 0; s < passos; s++) {
      const t0 = s / passos;
      p.push(`<rect x="${bx}" y="${f(by + bh * (1 - t0 - 1 / passos))}" width="${bw}" height="${f(bh / passos + 0.3)}" fill="${corDaAltura(t0 + 0.5 / passos)}"/>`);
    }
    p.push(`<rect x="${bx}" y="${by}" width="${bw}" height="${bh}" fill="none" stroke="#5a5a55" stroke-width="0.8"/>`);
    for (const { v, t } of mz) {
      const yy = by + bh * (1 - (t - z0) / (z1 - z0));
      p.push(`<line x1="${bx + bw}" y1="${f(yy)}" x2="${bx + bw + 3}" y2="${f(yy)}" stroke="#5a5a55"/>`);
      p.push(`<text x="${bx + bw + 5}" y="${f(yy)}" dominant-baseline="middle">${esc(formatarNumero(v))}</text>`);
    }
    if (d.unidade_z) p.push(`<text x="${bx + bw / 2}" y="${by - 6}" text-anchor="middle">${esc(`[${d.unidade_z}]`)}</text>`);
  }

  // ---- a legenda (nomes da linha `nome:`): a caixa do 2D, no canto que menos cobre o desenho ----
  const nomes: { texto: string; cor: string; sup: boolean; esp: number }[] = [];
  if (sup?.legenda?.trim()) nomes.push({ texto: sup.legenda, cor: corDaAltura(0.5), sup: true, esp: 0 });
  curvas.forEach((c, i) => {
    if (c.legenda?.trim()) {
      const esp = typeof c.espessura === 'number' && c.espessura >= 0.5 && c.espessura <= 6 ? c.espessura : 2;
      nomes.push({ texto: c.legenda, cor: corSegura(c.cor, CORES[(i + 1) % CORES.length]), sup: false, esp });
    }
  });
  if (nomes.length) {
    const tam = tamanhoDaLegenda(nomes.map((nm) => nm.texto));
    // os números e os títulos dos eixos também contam como tinta (a caixa não cai em cima deles)
    for (const c of caixasDosRotulos) {
      for (let u = 0; u <= 1; u += 0.25) for (const yy of [c.y0, (c.y0 + c.y1) / 2, c.y1]) pontosDoDesenho.push([c.x0 + u * (c.x1 - c.x0), yy]);
    }
    const quadro = { x: m.esq, y: m.cima, w: largura - m.esq - m.dir, h: altura - m.cima - m.baixo };
    const { x: bx, y: by } = cantoDaLegenda(pontosDoDesenho, quadro, tam);
    p.push(`<g class="legenda"><rect x="${f(bx)}" y="${f(by)}" width="${tam[0]}" height="${tam[1]}" fill="#ffffff" fill-opacity="0.92" stroke="#8a8a85" stroke-width="0.8"/>`);
    nomes.forEach((nm, k) => {
      const ly = by + LEGENDA.folga + LEGENDA.linha * (k + 0.5), lx = bx + LEGENDA.folga;
      p.push(nm.sup ? `<rect x="${f(lx)}" y="${f(ly - 5)}" width="${LEGENDA.amostra}" height="10" fill="${nm.cor}"/>`
        : `<line x1="${f(lx)}" y1="${f(ly)}" x2="${f(lx + LEGENDA.amostra)}" y2="${f(ly)}" stroke="${nm.cor}" stroke-width="${Math.max(nm.esp, 2.5)}"/>`);
      p.push(`<text x="${f(lx + LEGENDA.amostra + 4)}" y="${f(ly)}" dominant-baseline="middle">${esc(textoDaLegenda(nm.texto))}</text>`);
    });
    p.push('</g>');
  }
  p.push('</svg>');
  return p.join('');
}
