// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// copiar como imagem em alta definição. A imagem é montada a partir das
// regiões, nunca capturada da tela: fórmulas em caminhos vetoriais (formulaSvg.ts, MathJax), texto em <text>, gráfico
// no SVG próprio (desenhoGrafico.ts) e imagem embutida. O SVG composto mede em milímetros; o PNG sai dele, rasterizado na
// escala pedida (300 ou 600 ppp), com os ppp gravados no bloco pHYs. Nada de rede: só endereços data:.
// Tudo puro e testado sem janela em testes/copia-imagem.test.mjs; só `rasterizar` precisa do navegador (ou de uma
// fábrica de canvas falsa, nos testes).
import { t } from '../textos.ts';
import { doMotor } from '../mensagens.ts';
import type { Regiao } from './modelo.ts';
import { formulaParaSvg as svgDoLatex, type FormulaSvg } from './formulaSvg.ts';
import { formulaNaTela, resultadoNaTela, avisoDaVirgula, avisoDaVirgulaNaRegiao, type AvisoDaVirgula } from '../naTela.ts';
/** A fórmula como a tela a mostra. */
const formulaParaSvg = (latex: string): FormulaSvg => svgDoLatex(formulaNaTela(latex));
const resultadoParaSvg = (latex: string): FormulaSvg => svgDoLatex(resultadoNaTela(latex));
import { desenharGrafico, esc } from './desenhoGrafico.ts';
import { lerTexto, corValida, fonteValida, formulasDoTexto, idDaFormulaNoTexto, type Trecho } from './texto.ts';
import { urlSegura } from './imagem.ts';
import { desenhoDoResultado, textoDasEscondidas, type BlocoResultado } from './resultado.ts';
import { svgDasFaixas, type FaixasDaPagina } from './cabecalho.ts';
import { larguraTexto } from './medidaTexto.ts';
import { aviso } from '../folha.ts';

export const PPP_ACEITOS = [300, 600] as const;
export type Ppp = (typeof PPP_ACEITOS)[number];
export type Fundo = 'branco' | 'transparente';
export interface OpcoesImagem {
  fundo: Fundo; margemMm?: number;
  /** as fórmulas com a tabela da faixa aberta inteira (o "mostrar tudo" da tela). */
  tabelasTodas?: string[];
  /** a imagem da página inteira (nada selecionado), com o cabeçalho e o rodapé de cada página. Sem isto (ou com
   *  regiões escolhidas), a imagem é só a faixa ocupada, sem cabeçalho nem rodapé. */
  paginas?: PaginasInteiras;
  /** as regiões desligadas saem em cinza claro, como na tela e no PDF (prova com janela no PC). */
  desligadas?: string[];
}
export interface PaginasInteiras {
  larguraMm: number; alturaMm: number; margemMm: number; total: number;
  faixas: (pagina: number) => FaixasDaPagina | null;
}
export interface ResultadoRegiao extends BlocoResultado {
  aviso?: string | null; grafico?: any; latex_substituida?: string | null; substituir?: boolean;
  lido?: { de: string; latex: string } | null;
}

/** o que aparece depois da fórmula quando a substituição está ligada (o motor já resolveu a escolha da região ou
 *  da folha). Na pergunta (a fórmula termina no "="): `12 V·2 A =` e o resultado; na definição: `= 12 V·2 A =` e o
 *  valor. null quando não há o que mostrar (sem variável, com erro, desligada). A tela, o PDF e a cópia como imagem
 *  usam esta mesma regra. */
export function partesDaSubstituicao(b: ResultadoRegiao | undefined): { meio: string; valor: string } | null {
  if (!b?.substituir || !b.latex_substituida || !b.valor_latex || b.erro) return null;
  if (b.tipo === 'pergunta') return { meio: `${b.latex_substituida}=`, valor: b.valor_latex };
  if (b.tipo === 'definicao') return { meio: `=${b.latex_substituida}=`, valor: b.valor_latex };
  return null;
}

const MM_POR_POL = 25.4;
const PX_MM = MM_POR_POL / 96; // 1 px CSS em mm
/** Tamanho da fórmula: o mesmo da tela (MathField.svelte, 20 px). */
export const FORMULA_EM_MM = 20 * PX_MM;
const TEXTO_PT_MM = MM_POR_POL / 72;
const ESPACO_PAGINAS_MM = 5;
const COR = '#1d1d1b';
const COR_NOTA = '#8a5a1a';
const COR_LEGENDA = '#5a5a55';
/** Limites do canvas do Chromium (WebView2): lado e área. */
export const MAX_LADO_PX = 32767;
export const MAX_AREA_PX = 268_435_456;

export function pixels(mm: number, ppp: number): number {
  return Math.max(1, Math.round((mm / MM_POR_POL) * ppp));
}

/** Pixels por metro do bloco pHYs (unidade 1 = metro). 300 ppp -> 11811; 600 ppp -> 23622. */
export function pixelsPorMetro(ppp: number): number {
  return Math.round(ppp / 0.0254);
}

export function cabeNoCanvas(larguraPx: number, alturaPx: number): boolean {
  return larguraPx <= MAX_LADO_PX && alturaPx <= MAX_LADO_PX && larguraPx * alturaPx <= MAX_AREA_PX;
}

const n = (v: number) => String(Math.round(v * 1000) / 1000);

// ---------- peças ----------

interface Peca { larg: number; alt: number; svg: (x: number, y: number) => string }

/** O aviso do motor e a nota da vírgula, como na tela: a recusa fica no lugar do aviso. */
const comVirgula = (motivo: string, v: AvisoDaVirgula | null): string[] => (v?.recusa && motivo ? [v.texto] : [motivo, v?.texto ?? '']);

function pecaFormula(latex: string, resultado: ResultadoRegiao | undefined, legenda: string | undefined, todas: boolean, livre: number): Peca {
  const k = FORMULA_EM_MM / 1000;
  const partes = [formulaParaSvg(latex)];
  const sub = partesDaSubstituicao(resultado);
  // o mesmo desenho da tela (folha/resultado.ts): matriz, tabela, complexo, ±, → e texto
  const desenho = sub ? null : desenhoDoResultado(resultado, latex, todas);
  if (sub) partes.push(formulaParaSvg(sub.meio), resultadoParaSvg(sub.valor));
  else if (desenho?.latex) partes.push(resultadoParaSvg(desenho.latex));
  const acima = Math.max(...partes.map((p) => -p.caixa[1])) * k;
  const abaixo = Math.max(...partes.map((p) => p.profundidade)) * k;
  const vao = 1.5;
  let larg = partes.reduce((s, p) => s + p.caixa[2] * k, 0) + vao * (partes.length - 1);
  const escondidas = desenho?.escondidas ? textoDasEscondidas(desenho.escondidas) : '';
  const nota = [resultado?.selo && doMotor(resultado.selo), ...comVirgula(aviso(resultado), avisoDaVirgulaNaRegiao('formula', latex, resultado?.lido)), escondidas].filter(Boolean).join(' · ');
  const tamNota = 3;
  const tamLeg = 3.5;
  const legLarg = legenda ? larguraTexto(legenda, tamLeg) + 3 : 0;
  larg += legLarg;
  // Reservar a caixa do selo junto do resultado, como na tela. Só usar a
  // linha inferior quando a margem ou outra coluna impedir o encaixe.
  const larguraNota = nota ? larguraTexto(nota, tamNota) : 0;
  const aoLado = !!resultado?.selo && larg + vao + larguraNota <= livre;
  const notaX = aoLado ? larg + vao : 0;
  const altura = Math.max(acima + abaixo, aoLado ? tamNota * 1.4 : 0);
  const notaY = aoLado ? altura/2 + tamNota*0.35 : altura + tamNota*1.1;
  return {
    larg: Math.max(larg, notaX + larguraNota), alt: altura + (nota && !aoLado ? tamNota * 1.4 : 0),
    svg: (x, y) => {
      const saida: string[] = [];
      let cx = x;
      const base = y + acima;
      for (const p of partes) {
        const w = p.caixa[2] * k, h = p.caixa[3] * k;
        saida.push(`<svg x="${n(cx)}" y="${n(base + p.caixa[1] * k)}" width="${n(w)}" height="${n(h)}" viewBox="${p.caixa.map(n).join(' ')}" overflow="visible" color="${COR}">${p.corpo}</svg>`);
        cx += w + vao;
      }
      if (legenda) saida.push(`<text x="${n(cx - vao + 3)}" y="${n(base)}" font-family="Segoe UI, sans-serif" font-size="${tamLeg}" font-style="italic" fill="${COR_LEGENDA}">${esc(legenda)}</text>`);
      if (nota) saida.push(`<text x="${n(x + notaX)}" y="${n(y + notaY)}" font-family="Segoe UI, sans-serif" font-size="${tamNota}" fill="${COR_NOTA}">${esc(nota)}</text>`);
      return saida.join('');
    },
  };
}

// A largura do texto pela fonte de verdade mora em medidaTexto.ts (o cabeçalho também usa); daqui sai igual a antes.
export { usarMedidor, larguraTexto, type Medidor } from './medidaTexto.ts';
/** O recuo da região de texto na tela (1 mm de cada lado e a borda de 1 px): a linha da cópia cabe no mesmo espaço. */
export const RECUO_TEXTO_MM = 2 + 2 * PX_MM;

// a fórmula em linha entra na linha como um pedaço só, desenhado pelo MathJax no tamanho da letra do texto
interface Palavra { t: Trecho; texto: string; formula?: FormulaSvg; escala?: number }

function mesmoEstilo(a: Trecho, b: Trecho): boolean {
  return !!a.negrito === !!b.negrito && !!a.italico === !!b.italico && !!a.sublinhado === !!b.sublinhado
    && a.cor === b.cor && a.fonte === b.fonte && a.tamanho === b.tamanho;
}

function pecaTexto(conteudo: string, larguraMm: number, emLinha: (BlocoResultado | undefined)[] = []): Peca {
  let k = 0; // a fórmula em linha número k recebe o resultado emLinha[k]
  const linhas: { palavras: Palavra[]; tam: number; alinhar: string; marca?: string }[] = [];
  const largura = Math.max(20, larguraMm);
  // a tela quebra o texto na largura de dentro da região (a medida dela já é a da linha mais longa)
  const util = Math.max(10, largura - RECUO_TEXTO_MM) + 0.3;
  const quebrar = (trechos: Trecho[], tamPadrao: number, alinhar: string, marca?: string, negritoPadrao = false) => {
    let atual: Palavra[] = [], usado = 0, tamLinha = tamPadrao, primeira = true;
    const recuo = marca ? 5 : 0;
    const fechar = () => { linhas.push({ palavras: atual, tam: tamLinha, alinhar, marca: primeira ? marca : marca ? '' : undefined }); atual = []; usado = 0; tamLinha = tamPadrao; primeira = false; };
    // O selo e o motivo da falha são texto de saída. Entram na mesma quebra de linha das outras palavras.
    let indice = k;
    const comSelos = trechos.flatMap((t): Trecho[] => {
      if (t.formula === undefined) return [t];
      const b = emLinha[indice++], motivo = comVirgula(aviso(b), avisoDaVirgula(t.formula)).filter(Boolean).join(' · ');
      return [t, ...(b?.selo ? [{ texto: ' ' + doMotor(b.selo), tamanho: 9, negrito: true }] : []), ...(motivo ? [{ texto: ' ' + motivo, tamanho: 9 }] : [])];
    });
    for (const t of comSelos) {
      const tam = (t.tamanho ? t.tamanho : tamPadrao / TEXTO_PT_MM) * TEXTO_PT_MM;
      if (t.formula !== undefined) {
        const formula = svgDoLatex(formulaNaTela(t.formula) + resultadoNaTela(desenhoDoResultado(emLinha[k++], t.formula).latex ?? ''));
        const escala = tam * 0.95 / 1000; // milésimos de em -> mm, na letra do texto
        const w = formula.caixa[2] * escala;
        if (usado + w > util - recuo && usado > 0) fechar();
        atual.push({ t, texto: '', formula, escala });
        usado += w;
        tamLinha = Math.max(tamLinha, tam, (formula.caixa[3] * escala) / 1.2);
        continue;
      }
      for (const pedaco of t.texto.split(/(\s+)/)) {
        if (!pedaco) continue;
        const w = larguraTexto(pedaco, tam, !!(t.negrito || negritoPadrao), !!t.italico, fonteValida(t.fonte) ?? undefined);
        if (usado + w > util - recuo && usado > 0 && pedaco.trim()) fechar();
        if (!pedaco.trim() && usado === 0) continue;
        const estilo = negritoPadrao ? { ...t, negrito: true } : t;
        const ultima = atual[atual.length - 1];
        if (ultima && !ultima.formula && mesmoEstilo(ultima.t, estilo)) ultima.texto += pedaco; // um <tspan> por trecho, não por palavra
        else atual.push({ t: estilo, texto: pedaco });
        usado += w;
        tamLinha = Math.max(tamLinha, tam);
      }
    }
    if (atual.length || primeira) fechar();
  };
  for (const b of lerTexto(conteudo)) {
    const alinhar = b.alinhar ?? 'esquerda';
    if (b.tipo === 'ul' || b.tipo === 'ol') {
      (b.itens ?? []).forEach((item, i) => quebrar(item, 11 * TEXTO_PT_MM, alinhar, b.tipo === 'ul' ? '•' : `${i + 1}.`));
    } else {
      const tam = (b.tipo === 'h1' ? 16 : b.tipo === 'h2' ? 13 : b.tipo === 'h3' ? 12 : 11) * TEXTO_PT_MM;
      quebrar(b.trechos ?? [], tam, alinhar, undefined, b.tipo !== 'p');
    }
  }
  const alturas = linhas.map((l) => l.tam * 1.35);
  const alt = alturas.reduce((s, a) => s + a, 0);
  return {
    larg: largura, alt,
    svg: (x, y) => {
      const saida: string[] = [];
      let cy = y;
      linhas.forEach((l, i) => {
        const base = cy + l.tam * 1.05;
        const recuo = l.marca !== undefined ? 5 : 0;
        if (l.marca) saida.push(`<text x="${n(x + 1)}" y="${n(base)}" font-family="Segoe UI, sans-serif" font-size="${n(l.tam)}" fill="${COR}">${esc(l.marca)}</text>`);
        if (l.palavras.some((p) => p.formula)) { // com fórmula, cada pedaço no seu x
          saida.push(linhaComFormula(l.palavras, x + recuo, largura - recuo, l.alinhar, base, l.tam));
          cy += alturas[i];
          return;
        }
        const ancora = l.alinhar === 'centro' ? ['middle', x + largura / 2] : l.alinhar === 'direita' ? ['end', x + largura] : ['start', x + recuo];
        const spans = l.palavras.map(({ t, texto }) => {
          const a: string[] = [];
          if (t.negrito) a.push('font-weight="700"');
          if (t.italico) a.push('font-style="italic"');
          if (t.sublinhado) a.push('text-decoration="underline"');
          const cor = corValida(t.cor);
          if (cor) a.push(`fill="${esc(cor)}"`);
          const fonte = fonteValida(t.fonte);
          if (fonte) a.push(`font-family="${esc(fonte)}"`);
          if (t.tamanho) a.push(`font-size="${n(t.tamanho * TEXTO_PT_MM)}"`);
          return `<tspan${a.length ? ' ' + a.join(' ') : ''}>${esc(texto)}</tspan>`;
        }).join('');
        saida.push(`<text x="${n(ancora[1] as number)}" y="${n(base)}" text-anchor="${ancora[0]}" xml:space="preserve" font-family="Segoe UI, sans-serif" font-size="${n(l.tam)}" fill="${COR}">${spans}</text>`);
        cy += alturas[i];
      });
      return saida.join('');
    },
  };
}

/** uma linha do texto com fórmula em linha: o texto em pedaços com x medido e a fórmula como <svg> no meio. */
function linhaComFormula(palavras: Palavra[], x0: number, largura: number, alinhar: string, base: number, tamLinha: number): string {
  const larguraDe = (p: Palavra) => p.formula ? p.formula.caixa[2] * p.escala!
    : larguraTexto(p.texto, p.t.tamanho ? p.t.tamanho * TEXTO_PT_MM : tamLinha, !!p.t.negrito, !!p.t.italico, fonteValida(p.t.fonte) ?? undefined);
  const total = palavras.reduce((s, p) => s + larguraDe(p), 0);
  let cx = alinhar === 'centro' ? x0 + (largura - total) / 2 : alinhar === 'direita' ? x0 + largura - total : x0;
  const saida: string[] = [];
  for (const p of palavras) {
    const w = larguraDe(p);
    if (p.formula) {
      const e = p.escala!, f = p.formula;
      saida.push(`<svg x="${n(cx)}" y="${n(base + f.caixa[1] * e)}" width="${n(w)}" height="${n(f.caixa[3] * e)}" viewBox="${f.caixa.map(n).join(' ')}" overflow="visible" color="${COR}">${f.corpo}</svg>`);
    } else if (p.texto) {
      const a: string[] = [];
      if (p.t.negrito) a.push('font-weight="700"');
      if (p.t.italico) a.push('font-style="italic"');
      if (p.t.sublinhado) a.push('text-decoration="underline"');
      const cor = corValida(p.t.cor);
      const fonte = fonteValida(p.t.fonte);
      saida.push(`<text x="${n(cx)}" y="${n(base)}" xml:space="preserve" font-family="${esc(fonte ?? 'Segoe UI, sans-serif')}" font-size="${n(p.t.tamanho ? p.t.tamanho * TEXTO_PT_MM : tamLinha)}" fill="${esc(cor ?? COR)}"${a.length ? ' ' + a.join(' ') : ''}>${esc(p.texto)}</text>`);
    }
    cx += w;
  }
  return saida.join('');
}

function pecaGrafico(conteudo: string, resultado: ResultadoRegiao | undefined): Peca | null {
  if (!resultado?.grafico) return null;
  const larg = 480 * PX_MM, alt = 320 * PX_MM; // o mesmo tamanho da tela (RegiaoFolha.svelte)
  const svg = desenharGrafico(resultado.grafico, 480, 320);
  const selo = [resultado.selo && doMotor(resultado.selo), ...comVirgula(aviso(resultado), avisoDaVirgulaNaRegiao('grafico', conteudo))].filter(Boolean).join(' · ');
  return {
    larg, alt: alt + (selo ? 5 : 0),
    svg: (x, y) => svg.replace(/^<svg ([^>]*?) width="480" height="320"/, `<svg $1 x="${n(x)}" y="${n(y)}" width="${n(larg)}" height="${n(alt)}"`)
      + (selo ? `<text x="${n(x)}" y="${n(y+alt+4)}" font-size="3" fill="${COR_NOTA}">${esc(selo)}</text>` : ''),
  };
}

/** Largura e altura da imagem (PNG, JPEG ou SVG) a partir do endereço data:, ou null. */
export function dimensoesImagem(url: string): [number, number] | null {
  const m = /^data:image\/(png|jpeg|svg\+xml);base64,(.*)$/.exec(url);
  if (!m) return null;
  const bin = atob(m[2].slice(0, m[1] === 'jpeg' ? undefined : 4096));
  const b = (i: number) => bin.charCodeAt(i);
  if (m[1] === 'png') return bin.length >= 24 ? [((b(16) << 24) | (b(17) << 16) | (b(18) << 8) | b(19)) >>> 0, ((b(20) << 24) | (b(21) << 16) | (b(22) << 8) | b(23)) >>> 0] : null;
  if (m[1] === 'jpeg') {
    let i = 2;
    while (i + 9 < bin.length) {
      if (b(i) !== 0xff) return null;
      const marca = b(i + 1), tam = (b(i + 2) << 8) | b(i + 3);
      if (marca >= 0xc0 && marca <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(marca)) return [(b(i + 7) << 8) | b(i + 8), (b(i + 5) << 8) | b(i + 6)];
      i += 2 + tam;
    }
    return null;
  }
  const vb = /viewBox\s*=\s*["']\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)/.exec(bin);
  if (vb) return [Number(vb[1]), Number(vb[2])];
  const w = /\swidth\s*=\s*["']([\d.]+)/.exec(bin), h = /\sheight\s*=\s*["']([\d.]+)/.exec(bin);
  return w && h ? [Number(w[1]), Number(h[1])] : null;
}

function pecaImagem(r: Regiao): Peca | null {
  const url = urlSegura(r.conteudo);
  if (!url) return null;
  const dim = dimensoesImagem(url);
  const larg = r.w;
  const altImg = dim && dim[0] > 0 ? (larg * dim[1]) / dim[0] : Math.max(5, r.h - (r.legenda ? 6 : 0));
  const tamLeg = 3;
  const alt = altImg + (r.legenda ? tamLeg * 1.6 : 0);
  return {
    larg, alt,
    svg: (x, y) => `<image x="${n(x)}" y="${n(y)}" width="${n(larg)}" height="${n(altImg)}" preserveAspectRatio="xMidYMid meet" href="${url}"/>`
      + (r.legenda ? `<text x="${n(x + larg / 2)}" y="${n(y + altImg + tamLeg * 1.2)}" text-anchor="middle" font-family="Segoe UI, sans-serif" font-size="${tamLeg}" fill="${COR}">${esc(r.legenda)}</text>` : ''),
  };
}

/** a linha da seção (seta, título e um traço até o fim da largura), como na tela. */
function pecaSecao(r: Regiao): Peca {
  const alt = 7, tam = 4;
  return {
    larg: r.w, alt,
    svg: (x, y) => {
      const meio = y + alt / 2;
      const seta = r.fechada ? `M${n(x + 2)} ${n(meio - 2)}l2 2-2 2` : `M${n(x + 1)} ${n(meio - 1)}l2 2 2-2`;
      const fimTitulo = x + 7 + larguraTexto(r.conteudo, tam, true) + 2;
      return `<path d="${seta}" fill="none" stroke="#2e5e48" stroke-width="0.4" stroke-linecap="round" stroke-linejoin="round"/>`
        + `<text x="${n(x + 7)}" y="${n(meio + tam * 0.35)}" font-family="Segoe UI, sans-serif" font-size="${tam}" font-weight="600" fill="#2e5e48">${esc(r.conteudo)}</text>`
        + (fimTitulo < x + r.w ? `<path d="M${n(fimTitulo)} ${n(meio)}H${n(x + r.w)}" stroke="#c4d6cb" stroke-width="0.3"/>` : '');
    },
  };
}

function peca(r: Regiao, res: ResultadoRegiao | undefined, todas = false, emLinha: (BlocoResultado | undefined)[] = [], livre = 0): Peca | null {
  if (r.tipo === 'formula') return r.conteudo.trim() ? pecaFormula(r.conteudo, res, r.legenda, todas, livre) : null;
  if (r.tipo === 'texto') return r.conteudo.trim() ? pecaTexto(r.conteudo, r.w, emLinha) : null;
  if (r.tipo === 'grafico') return pecaGrafico(r.conteudo, res);
  if (r.tipo === 'imagem') return pecaImagem(r);
  if (r.tipo === 'secao') return pecaSecao(r);
  return null;
}

/** a peça de uma região desligada, num grupo meio transparente (o cinza da tela: opacity 0.45). */
function emCinza(p: Peca | null, desligada: boolean): Peca | null {
  if (!p || !desligada) return p;
  return { ...p, svg: (x: number, y: number) => `<g opacity="0.45">${p.svg(x, y)}</g>` };
}

// ---------- montagem ----------

export interface ImagemMontada { svg: string; larguraMm: number; alturaMm: number; regioes: string[] }

/**
 * Monta o SVG das regiões pedidas (todas, se a lista vier vazia). As posições da folha se mantêm; páginas
 * diferentes ficam uma embaixo da outra, só com a faixa ocupada de cada página e 5 mm entre elas.
 */
export function montarSvg(regioes: Regiao[], resultados: Record<string, ResultadoRegiao>, opcoes: OpcoesImagem,
  ids: string[] = []): ImagemMontada {
  const margem = opcoes.margemMm ?? 3;
  const selecionadas = ids.length ? regioes.filter((r) => ids.includes(r.id)) : regioes;
  function larguraLivre(r: Regiao): number {
    if (r.tipo !== 'formula' || !resultados[r.id]?.selo) return 0;
    const pg = !ids.length && opcoes.paginas;
    let direita = pg ? pg.larguraMm - pg.margemMm : Infinity;
    for (const outra of selecionadas) {
      if (outra.pagina === r.pagina && outra.x > r.x && outra.y < r.y + r.h && r.y < outra.y + outra.h)
        direita = Math.min(direita, outra.x - 1);
    }
    return direita - r.x;
  }
  const escolhidas = selecionadas
    .map((r) => ({ r, p: emCinza(peca(r, resultados[r.id], opcoes.tabelasTodas?.includes(r.id) ?? false,
      r.tipo === 'texto' ? formulasDoTexto(r.conteudo).map((_, k) => resultados[idDaFormulaNoTexto(r.id, k + 1)] as BlocoResultado | undefined) : [], larguraLivre(r)),
      opcoes.desligadas?.includes(r.id) ?? false) }))
    .filter((q): q is { r: Regiao; p: Peca } => q.p !== null);
  if (!escolhidas.length) throw new Error(t('imagem.nada_copiar_escolha_regioes_conteudo'));
  if (opcoes.paginas && !ids.length) return paginasInteiras(escolhidas, opcoes.paginas, opcoes.fundo);
  const paginas = [...new Set(escolhidas.map((q) => q.r.pagina))].sort((a, b) => a - b);
  const x0 = Math.min(...escolhidas.map((q) => q.r.x));
  const x1 = Math.max(...escolhidas.map((q) => q.r.x + q.p.larg));
  const deslocamento = new Map<number, number>();
  let topo = margem;
  for (const pg of paginas) {
    const nela = escolhidas.filter((q) => q.r.pagina === pg);
    const y0 = Math.min(...nela.map((q) => q.r.y));
    const y1 = Math.max(...nela.map((q) => q.r.y + q.p.alt));
    deslocamento.set(pg, topo - y0);
    topo += y1 - y0 + ESPACO_PAGINAS_MM;
  }
  const larguraMm = x1 - x0 + 2 * margem;
  const alturaMm = topo - ESPACO_PAGINAS_MM + margem;
  const corpo = escolhidas.map(({ r, p }) => p.svg(r.x - x0 + margem, r.y + deslocamento.get(r.pagina)!)).join('');
  const fundo = opcoes.fundo === 'branco' ? `<rect width="${n(larguraMm)}" height="${n(alturaMm)}" fill="#ffffff"/>` : '';
  const svg = `<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" version="1.1" `
    + `width="${n(larguraMm)}mm" height="${n(alturaMm)}mm" viewBox="0 0 ${n(larguraMm)} ${n(alturaMm)}">`
    + `<title>MC Livre</title>${fundo}${corpo}</svg>\n`;
  return { svg: svgPlano(svg), larguraMm, alturaMm, regioes: escolhidas.map((q) => q.r.id) };
}

/** Troca cada <svg> interno (fórmula, colchete alto do MathJax, gráfico) por um <g> com a mesma posição, escala e
 *  recorte. O resultado é igual nos leitores que seguem o padrão, e os que ignoram o <svg> interno deixam de
 *  empilhar as fórmulas no canto. */
export function svgPlano(svg: string): string {
  const fina = (v: number) => String(Number(v.toFixed(9)));
  let nivel = 0, recortes = 0;
  return svg.replace(/<svg\b([^>]*?)(\/?)>|<\/svg>/g, (tudo, atributos?: string, vazio?: string) => {
    if (atributos === undefined) return --nivel === 0 ? tudo : '</g>';
    if (vazio) return nivel ? '' : tudo;
    if (nivel++ === 0) return tudo;
    const a = new Map([...atributos.matchAll(/([\w:-]+)="([^"]*)"/g)].map((m) => [m[1], m[2]]));
    const num = (nome: string, padrao: number) => { const v = parseFloat(a.get(nome) ?? ''); return Number.isFinite(v) ? v : padrao; };
    const [vx, vy, vw, vh] = (a.get('viewBox') ?? '').split(/[\s,]+/).map(Number);
    const temCaixa = vw > 0 && vh > 0;
    const x = num('x', 0), y = num('y', 0), w = num('width', temCaixa ? vw : 0), h = num('height', temCaixa ? vh : 0);
    const k = temCaixa ? Math.min(w / vw, h / vh) : 1;
    const dx = x + (temCaixa ? (w - k * vw) / 2 - k * vx : 0), dy = y + (temCaixa ? (h - k * vh) / 2 - k * vy : 0);
    let recorte = '', antes = '';
    if (a.get('overflow') !== 'visible' && w > 0 && h > 0 && k > 0) {
      const id = `mc-recorte-${++recortes}`;
      // o recorte vale nas medidas de dentro do grupo: a janela do <svg> interno, inteira
      antes = `<clipPath id="${id}"><rect x="${fina((x - dx) / k)}" y="${fina((y - dy) / k)}" width="${fina(w / k)}" height="${fina(h / k)}"/></clipPath>`;
      recorte = ` clip-path="url(#${id})"`;
    }
    const resto = [...a].filter(([nome]) => !['x', 'y', 'width', 'height', 'viewBox', 'overflow', 'xmlns', 'version', 'preserveAspectRatio'].includes(nome))
      .map(([nome, valor]) => ` ${nome}="${valor}"`).join('');
    return `${antes}<g transform="translate(${fina(dx)} ${fina(dy)}) scale(${fina(k)})"${recorte}${resto}>`;
  });
}

/** as páginas inteiras, uma embaixo da outra (5 mm entre elas), cada uma com o cabeçalho e o rodapé. */
function paginasInteiras(escolhidas: { r: Regiao; p: Peca }[], pg: PaginasInteiras, fundo: Fundo): ImagemMontada {
  const total = Math.max(1, pg.total, ...escolhidas.map((q) => q.r.pagina));
  const passo = pg.alturaMm + ESPACO_PAGINAS_MM;
  const larguraMm = pg.larguraMm;
  const alturaMm = total * pg.alturaMm + (total - 1) * ESPACO_PAGINAS_MM;
  const partes: string[] = [];
  for (let i = 0; i < total; i++) {
    const topo = i * passo;
    if (fundo === 'branco') partes.push(`<rect y="${n(topo)}" width="${n(larguraMm)}" height="${n(pg.alturaMm)}" fill="#ffffff"/>`);
    const fx = pg.faixas(i + 1);
    if (fx) partes.push(`<g transform="translate(0 ${n(topo)})">${svgDasFaixas(fx, pg.larguraMm, pg.alturaMm, pg.margemMm)}</g>`);
  }
  for (const { r, p } of escolhidas) partes.push(p.svg(r.x, r.y + (r.pagina - 1) * passo));
  const svg = `<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" version="1.1" `
    + `width="${n(larguraMm)}mm" height="${n(alturaMm)}mm" viewBox="0 0 ${n(larguraMm)} ${n(alturaMm)}">`
    + `<title>MC Livre</title>${partes.join('')}</svg>\n`;
  return { svg: svgPlano(svg), larguraMm, alturaMm, regioes: escolhidas.map((q) => q.r.id) };
}

// ---------- PNG ----------

let tabelaCrc: Uint32Array | null = null;
export function crc32(bytes: Uint8Array): number {
  if (!tabelaCrc) {
    tabelaCrc = new Uint32Array(256);
    for (let i = 0; i < 256; i++) { let c = i; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; tabelaCrc[i] = c >>> 0; }
  }
  let c = 0xffffffff;
  for (const b of bytes) c = tabelaCrc[(c ^ b) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

const ASSINATURA_PNG = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];

/** Grava (ou troca) o bloco pHYs do PNG com os ppp pedidos, logo depois do IHDR. */
export function pngComPpp(png: Uint8Array, ppp: number): Uint8Array {
  if (png.length < 33 || !ASSINATURA_PNG.every((b, i) => png[i] === b)) throw new Error(t('imagem.nao_png'));
  const dv = new DataView(png.buffer, png.byteOffset, png.byteLength);
  const pedacos: Uint8Array[] = [png.subarray(0, 8)];
  let i = 8;
  while (i + 12 <= png.length) {
    const tam = dv.getUint32(i);
    const tipo = String.fromCharCode(...png.subarray(i + 4, i + 8));
    const fim = i + 12 + tam;
    if (tipo !== 'pHYs') pedacos.push(png.subarray(i, fim));
    if (tipo === 'IHDR') {
      const ppm = pixelsPorMetro(ppp);
      const bloco = new Uint8Array(21);
      const d = new DataView(bloco.buffer);
      d.setUint32(0, 9);
      bloco.set([0x70, 0x48, 0x59, 0x73], 4); // "pHYs"
      d.setUint32(8, ppm);
      d.setUint32(12, ppm);
      bloco[16] = 1; // metro
      d.setUint32(17, crc32(bloco.subarray(4, 17)));
      pedacos.push(bloco);
    }
    i = fim;
    if (tipo === 'IEND') break;
  }
  const total = pedacos.reduce((s, p) => s + p.length, 0);
  const saida = new Uint8Array(total);
  let pos = 0;
  for (const p of pedacos) { saida.set(p, pos); pos += p.length; }
  return saida;
}

// ---------- rasterizar (navegador) ----------

export interface Tela { width: number; height: number; getContext(t: '2d'): any; toBlob(cb: (b: Blob | null) => void, tipo: string): void }
export interface Fabrica { canvas(): Tela; imagem(svg: string): Promise<any> }

/** Fábrica do navegador: o SVG vira <img> por endereço data: (nenhum script roda e nada sai para a rede). */
export const FABRICA_NAVEGADOR: Fabrica = {
  canvas: () => document.createElement('canvas') as unknown as Tela,
  imagem: (svg) => new Promise((ok, falha) => {
    const img = new Image();
    img.onload = () => ok(img);
    img.onerror = () => falha(new Error(t('imagem.nao_navegador_conseguiu_desenhar_imagem')));
    img.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
  }),
};

/** SVG -> PNG na escala dos ppp pedidos, com os ppp gravados. */
export async function rasterizar(m: ImagemMontada, ppp: number, fabrica: Fabrica = FABRICA_NAVEGADOR): Promise<Uint8Array> {
  if (!(PPP_ACEITOS as readonly number[]).includes(ppp)) throw new Error(t('imagem.ppp_aceitos_300_600'));
  const largura = pixels(m.larguraMm, ppp), altura = pixels(m.alturaMm, ppp);
  if (!cabeNoCanvas(largura, altura)) throw new Error(t('imagem.imagem_grande_demais_use_300'));
  const img = await fabrica.imagem(m.svg);
  const tela = fabrica.canvas();
  tela.width = largura;
  tela.height = altura;
  const ctx = tela.getContext('2d');
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(img, 0, 0, largura, altura);
  const blob: Blob = await new Promise((ok, falha) => tela.toBlob((b) => (b ? ok(b) : falha(new Error(t('imagem.nao_png_saiu')))), 'image/png'));
  return pngComPpp(new Uint8Array(await blob.arrayBuffer()), ppp);
}

/** Nome sugerido para a imagem, sem os sinais que o Windows recusa. */
export function nomeDaImagem(titulo: string | undefined, arquivo: string, extensao: 'png' | 'svg'): string {
  const base = (titulo || arquivo.replace(/\.mcl$/i, '') || 'memorial').replace(/[\\/:*?"<>|]/g, '_').trim() || 'memorial';
  return `${base}.${extensao}`;
}
