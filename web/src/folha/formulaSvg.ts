// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// fórmula em SVG vetorial para a cópia como imagem. O MathJax 3.2.2 (Apache 2.0)
// desenha o LaTeX que o MathLive produz como caminhos (fontCache "none"): sem fonte, sem rede e igual na janela e
// nos testes. Só pacotes importados aqui, sem o carregador do MathJax (que buscaria arquivos de fora).
import { mathjax } from 'mathjax-full/js/mathjax.js';
import { TeX } from 'mathjax-full/js/input/tex.js';
import { SVG } from 'mathjax-full/js/output/svg.js';
import { liteAdaptor } from 'mathjax-full/js/adaptors/liteAdaptor.js';
import { RegisterHTMLHandler } from 'mathjax-full/js/handlers/html.js';
import 'mathjax-full/js/input/tex/base/BaseConfiguration.js';
import 'mathjax-full/js/input/tex/ams/AmsConfiguration.js';
import 'mathjax-full/js/input/tex/newcommand/NewcommandConfiguration.js';
import 'mathjax-full/js/input/tex/configmacros/ConfigMacrosConfiguration.js';
import 'mathjax-full/js/input/tex/noundefined/NoUndefinedConfiguration.js';
import 'mathjax-full/js/input/tex/color/ColorConfiguration.js';

/** Comandos próprios do MathLive que o MathJax não conhece. */
const MACROS: Record<string, string | [string, number]> = {
  placeholder: ['\\square', 1],
  differentialD: '\\mathrm{d}',
  exponentialE: '\\mathrm{e}',
  imaginaryI: '\\mathrm{i}',
  // o motor escreve o grau da forma polar como \degree (11,18∠26,565°); sem isto, saía "\degree" em vermelho
  degree: '{^\\circ}',
};

/**
 * Largura de um texto que as fontes do MathJax não têm (ç, ã, é... dentro de \text). O adaptador "lite" mede tudo
 * com largura zero, e a letra seguinte saía em cima ou longe ("aç o 1020" na cópia como imagem; prova com janela no
 * PC). Na janela, mede de verdade (canvas, com a fonte que a imagem vai usar); fora dela (testes), meio em
 * por letra, que é a largura média de uma letra minúscula com serifa.
 */
export function larguraDoTexto(texto: string, tamanho: number, familia = 'serif', italico = false, negrito = false): number {
  const doc = (globalThis as any).document;
  const ctx = doc?.createElement?.('canvas')?.getContext?.('2d');
  if (ctx) {
    ctx.font = `${italico ? 'italic ' : ''}${negrito ? 'bold ' : ''}${tamanho}px ${familia}`;
    const w = ctx.measureText(texto).width;
    if (w > 0) return w;
  }
  return [...texto].length * tamanho * 0.5;
}

let documento: any = null;
let adaptador: any = null;

function preparar() {
  if (documento) return;
  adaptador = liteAdaptor();
  const tamanhoDoNo = adaptador.nodeSize.bind(adaptador);
  adaptador.nodeSize = (no: any, em = 1, local: any = null) => {
    if (adaptador.kind(no) !== 'text') return tamanhoDoNo(no, em, local);
    const tamanho = parseFloat(adaptador.getAttribute(no, 'font-size')) || 1000;
    const w = larguraDoTexto(adaptador.textContent(no), tamanho, adaptador.getAttribute(no, 'font-family') || 'serif',
      adaptador.getAttribute(no, 'font-style') === 'italic', adaptador.getAttribute(no, 'font-weight') === 'bold');
    return [w / em, tamanho / em];
  };
  RegisterHTMLHandler(adaptador);
  const tex = new TeX({ packages: ['base', 'ams', 'newcommand', 'configmacros', 'noundefined', 'color'], macros: MACROS });
  const svg = new SVG({ fontCache: 'none' });
  documento = mathjax.document('', { InputJax: tex, OutputJax: svg });
}

/**
 * A haste de um colchete alto, de uma raiz ou de um traço de cima é uma barra reta, esticada além da conta e cortada por
 * um <svg> interno. Nem todo leitor corta. Aqui a barra já sai no tamanho: os pontos que passam da janela vão para a
 * borda dela, o que, numa barra de lados retos, é o próprio corte.
 */
export function hastesNoTamanho(corpo: string): string {
  return corpo.replace(/<svg ([^>]*)><path ([^>]*?)d="([^"]*)" transform="scale\(([-\d.]+),\s*([-\d.]+)\)"([^>]*)>\s*<\/path><\/svg>/g,
    (tudo, janela: string, antes: string, d: string, sx: string, sy: string, depois: string) => {
      const num = (nome: string) => Number(new RegExp(`(?:^|\\s)${nome}="([-\\d.]+)"`).exec(janela)?.[1] ?? NaN);
      const [vx, vy, vw, vh] = (/viewBox="([^"]+)"/.exec(janela)?.[1] ?? '').split(/\s+/).map(Number);
      const [x, y, w, h] = ['x', 'y', 'width', 'height'].map(num);
      if (![vx, vy, vw, vh, x, y].every(Number.isFinite) || Math.abs(w - vw) > 1e-6 || Math.abs(h - vh) > 1e-6) return tudo;
      const novo = curvaNaJanela(d, Number(sx), Number(sy), [vx, vy, vw, vh]);
      return novo === null ? tudo : `<path ${antes}d="${novo}" transform="translate(${curto(x - vx)},${curto(y - vy)})"${depois}></path>`;
    });
}

const curto = (v: number) => String(Math.round(v * 1000) / 1000);

/** A curva escalada, com cada ponto preso à janela; null se tiver um comando que o MathJax não usa nas hastes. */
function curvaNaJanela(d: string, sx: number, sy: number, [vx, vy, vw, vh]: number[]): string | null {
  const px = (v: number) => Math.min(vx + vw, Math.max(vx, v * sx)), py = (v: number) => Math.min(vy + vh, Math.max(vy, v * sy));
  let x = 0, y = 0, cx = 0, cy = 0, saida = '';
  for (const [, letra, resto] of d.matchAll(/([A-Za-z])([^A-Za-z]*)/g)) {
    const v = (resto.match(/-?(?:\d+\.?\d*|\.\d+)/g) ?? []).map(Number);
    if (letra === 'Z') { saida += 'Z'; continue; }
    const passo = { M: 2, L: 2, H: 1, V: 1, Q: 4, T: 2 }[letra];
    if (!passo || !v.length || v.length % passo) return null;
    for (let i = 0; i < v.length; i += passo) {
      let qx = x, qy = y; // o controle da curva; fora dela, o próprio ponto
      if (letra === 'Q') { qx = v[i]; qy = v[i + 1]; } else if (letra === 'T') { qx = 2 * x - cx; qy = 2 * y - cy; }
      if (letra === 'H') x = v[i];
      else if (letra === 'V') y = v[i];
      else { x = v[i + passo - 2]; y = v[i + passo - 1]; }
      const fim = `${curto(px(x))} ${curto(py(y))}`;
      if (letra === 'Q' || letra === 'T') { cx = qx; cy = qy; saida += `Q${curto(px(qx))} ${curto(py(qy))} ${fim}`; }
      else { cx = x; cy = y; saida += `${letra === 'M' && i === 0 ? 'M' : 'L'}${fim}`; }
    }
  }
  return saida || null;
}

export interface FormulaSvg {
  /** Conteúdo do <svg> do MathJax (só o que vai dentro). */
  corpo: string;
  /** viewBox do MathJax, em milésimos de em: [x, y, largura, altura]. */
  caixa: [number, number, number, number];
  /** Quanto a base fica acima do pé da caixa, em milésimos de em. */
  profundidade: number;
}

/** LaTeX -> SVG em milésimos de em, no estilo de exibição (frações e limites do tamanho da tela do MathLive). Erro de LaTeX vira o texto em vermelho (o MathJax mostra, não lança). */
export function formulaParaSvg(latex: string): FormulaSvg {
  preparar();
  const no = documento.convert(latex || '\\square', { display: true, em: 16, ex: 8, containerWidth: 80 * 16 });
  const svg = adaptador.firstChild(no);
  const vb = String(adaptador.getAttribute(svg, 'viewBox')).split(/\s+/).map(Number) as [number, number, number, number];
  const corpo = hastesNoTamanho(String(adaptador.innerHTML(svg)))
    .replace(/<rect data-background="true"[^>]*><\/rect>/g, '') // fundo que o CSS do MathJax esconderia
    // traço de tabela (o | do array da faixa): a espessura vem do CSS do MathJax, que a imagem não leva; sem ela, o
    // traço herdava stroke-width 0 e sumia (prova com janela no PC)
    .replace(/<(line|rect) (?![^>]*stroke-width)([^>]*data-(?:line|frame)|class="mjx-(?:solid|dashed|dotted)")/g, '<$1 stroke-width="70" $2')
    .replace(/ data-[a-z-]+="[^"]*"/g, ''); // marcas internas do MathJax, só peso
  return { corpo, caixa: vb, profundidade: vb[1] + vb[3] };
}
