// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Ler as coordenadas do gráfico com o mouse. Perto de um ponto calculado, a leitura é a dele, com o valor que o motor deu; longe de todos, é a
// posição do cursor, com ≈. Entre dois pontos nada se inventa: a reta desenhada não é a conta. Só da tela: não vai para o papel nem para a imagem.
// Funções puras; testes em testes/leitura-grafico.test.mjs.
import { formatarNumero, nomeDaSerie, quadroDoGrafico, type DadosGrafico } from './desenhoGrafico.ts';

export interface Leitura {
  /** O ponto lido, em px do desenho (480 × 320). */
  px: number; py: number;
  /** É um ponto calculado (e não a posição do cursor)? */
  calculado: boolean;
  linhas: string[];
  /** O canto de cima à esquerda da caixa do texto, dentro do desenho, e o tamanho dela. */
  caixa: { x: number; y: number; w: number; h: number };
  quadro: { x: number; y: number; w: number; h: number };
}

/** Até esta distância, em px, a leitura gruda no ponto calculado. */
export const PERTO = 14;
const LETRA = 7, LINHA = 16;
const quadros = new WeakMap<DadosGrafico, ReturnType<typeof quadroDoGrafico>>();

export function lerNoGrafico(d: DadosGrafico, px: number, py: number, largura = 480, altura = 320): Leitura | null {
  if (d.tres_d || !d.series.length) return null;
  let q = quadros.get(d);
  if (!q) { q = quadroDoGrafico(d, largura, altura); quadros.set(d, q); }
  const { m, larg, alt, x0, x1, y0, y1, fx, fy, explicacao } = q;
  if (explicacao.tudo || px < m.esq || px > m.esq + larg || py < m.cima || py > m.cima + alt) return null;
  let melhor: { px: number; py: number; x: number; y: number; serie: number; dist: number } | null = null;
  d.series.forEach((s, serie) => s.x.forEach((x, k) => {
    const y = s.y[k];
    if (x == null || y == null || x < x0 || x > x1 || y < y0 || y > y1) return;
    const a = fx(x), b = fy(y), dist = Math.hypot(a - px, b - py);
    if (dist <= PERTO && (!melhor || dist < melhor.dist)) melhor = { px: a, py: b, x, y, serie, dist };
  }));
  const p = melhor as { px: number; py: number; x: number; y: number; serie: number } | null;
  const volta = (t: number, a: number, b: number, log: boolean) => (log ? 10 ** (Math.log10(a) + t * (Math.log10(b) - Math.log10(a))) : a + t * (b - a));
  const x = p ? p.x : volta((px - m.esq) / larg, x0, x1, d.escala_x === 'log'), y = p ? p.y : volta((m.cima + alt - py) / alt, y0, y1, d.escala_y === 'log');
  // a posição do cursor tem o tamanho de um pixel: algarismo a mais seria inventado
  const escrever = (v: number, porPixel: number) => {
    if (p) return formatarNumero(v);
    const casas = Math.max(0, Math.min(12, -Math.floor(Math.log10(Math.abs(porPixel) || 1))));
    return Math.abs(v) >= 1e5 || (v !== 0 && Math.abs(v) < 1e-3) ? formatarNumero(Number(v.toPrecision(2))) : formatarNumero(Number(v.toFixed(casas)));
  };
  const passo = (a: number, b: number, v: number, tam: number, log: boolean) => (log ? v * Math.LN10 * (Math.log10(b) - Math.log10(a)) : b - a) / tam;
  const sinal = p ? '=' : '≈', un = (u?: string) => (u ? ` ${u}` : '');
  const linhas = [`${d.nome_x || 'x'} ${sinal} ${escrever(x, passo(x0, x1, x, larg, d.escala_x === 'log'))}${un(d.unidade_x)}`,
    `y ${sinal} ${escrever(y, passo(y0, y1, y, alt, d.escala_y === 'log'))}${un(d.unidade_y)}`];
  if (p && d.series.length > 1) {
    const s = d.series[p.serie], nome = (s.legenda ?? '').trim() || nomeDaSerie(s);
    linhas.unshift(nome.length > 24 ? nome.slice(0, 23) + '…' : nome);
  }
  const lx = p ? p.px : px, ly = p ? p.py : py;
  const w = Math.max(...linhas.map((l) => l.length)) * LETRA + 12, h = linhas.length * LINHA + 8;
  const cx = lx + 12 + w <= largura ? lx + 12 : lx - 12 - w, cy = ly - 12 - h >= 0 ? ly - 12 - h : ly + 12;
  return { px: lx, py: ly, calculado: !!p, linhas, caixa: { x: Math.max(0, cx), y: Math.min(cy, altura - h), w, h }, quadro: { x: m.esq, y: m.cima, w: larg, h: alt } };
}
