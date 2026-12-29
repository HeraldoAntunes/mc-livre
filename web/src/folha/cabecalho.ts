// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// cabeçalho e rodapé da página. O arquivo e o motor são da etapa 3 (docs/FORMATO.md,
// seção 10; motor/mc_motor/formato.py); aqui ficam as regras da tela: o modelo de fábrica, a leitura cuidadosa do que
// veio do arquivo, a troca dos campos ({titulo}, {data}...), qual parte vale em cada página ("primeira diferente") e o
// desenho de cada faixa em HTML (tela, PDF e impressão, que imprimem a tela) e em SVG (imagem da página inteira). O
// texto de cada parte usa a formatação (o Markdown pequeno de texto.ts). O autor começa vazio e o programa
// nunca o preenche sozinho. Funções puras; testes em testes/cabecalho.test.mjs.
import { t, tAgente } from '../textos.ts';
import { lerTexto, corValida, fonteValida, esc, textoParaHtml, htmlParaTexto, escreverTexto, type Trecho } from './texto.ts';
import { urlSegura } from './imagem.ts';
import { larguraTexto } from './medidaTexto.ts';

export type Lugar = 'esquerda' | 'centro' | 'direita';
export const LUGARES: Lugar[] = ['esquerda', 'centro', 'direita'];
export interface Partes { esquerda: string; centro: string; direita: string }
export interface CabecalhoRodape {
  ligado: boolean;
  primeira_diferente: boolean;
  cabecalho: Partes;
  rodape: Partes;
  primeira: { cabecalho: Partes; rodape: Partes };
  logo: string | null;   // data URL (PNG, JPEG ou SVG) até 256 KB
  logo_lugar: Lugar;
}

export const CAMPOS = ['titulo', 'arquivo', 'data', 'pagina', 'paginas', 'autor'] as const;
export type Campo = (typeof CAMPOS)[number];
export const ROTULO_CAMPO: Record<Campo, string> = {
  titulo: t('faixa.titulo'), arquivo: t('faixa.arquivo'), data: t('faixa.data'), pagina: t('faixa.pagina'), paginas: t('faixa.total_paginas'), autor: t('faixa.autor'),
};
export const MAX_PARTE = 300;
export const MAX_AUTOR = 200;
export const MAX_LOGO = 256 * 1024;

const FABRICA_CAB: Partes = { esquerda: '{titulo}', centro: '', direita: '{data}' };
const FABRICA_ROD: Partes = { esquerda: '', centro: t('faixa.pagina_2'), direita: '' };

/** O rodapé de fábrica no arquivo é o português, em qualquer idioma da tela: assim a folha feita em inglês abre em português com "página 1 de 2".
 *  Só a parte igual à de fábrica muda; o que a pessoa escreveu fica. */
const FABRICA_NO_ARQUIVO = tAgente('faixa.pagina_2');
function trocarFabrica(cr: CabecalhoRodape, de: string, para: string): CabecalhoRodape {
  if (de === para) return cr;
  const p = (x: Partes) => Object.fromEntries(LUGARES.map((l) => [l, x[l] === de ? para : x[l]])) as unknown as Partes;
  return { ...cr, cabecalho: p(cr.cabecalho), rodape: p(cr.rodape), primeira: { cabecalho: p(cr.primeira.cabecalho), rodape: p(cr.primeira.rodape) } };
}
export const faixasDoArquivo = (cr: CabecalhoRodape): CabecalhoRodape => trocarFabrica(cr, FABRICA_NO_ARQUIVO, FABRICA_ROD.centro);
export const faixasParaArquivo = (cr: CabecalhoRodape): CabecalhoRodape => trocarFabrica(cr, FABRICA_ROD.centro, FABRICA_NO_ARQUIVO);

/** O modelo de fábrica: título à esquerda e data à direita no cabeçalho; "página X de Y" no rodapé. */
export function deFabrica(): CabecalhoRodape {
  return { ligado: true, primeira_diferente: false, cabecalho: { ...FABRICA_CAB }, rodape: { ...FABRICA_ROD },
    primeira: { cabecalho: { ...FABRICA_CAB }, rodape: { ...FABRICA_ROD } }, logo: null, logo_lugar: 'esquerda' };
}

/** Uma parte: texto de uma linha, até 300 caracteres (como o motor grava). */
export function limparParte(v: unknown): string {
  return String(v ?? '').replace(/[\r\n]+/g, ' ').trim().slice(0, MAX_PARTE);
}

export function limparAutor(v: unknown): string {
  return String(v ?? '').split(/\s+/).filter(Boolean).join(' ').slice(0, MAX_AUTOR);
}

function lerPartes(d: any, fabrica: Partes): Partes {
  const p = d && typeof d === 'object' ? d : {};
  return Object.fromEntries(LUGARES.map((l) => [l, typeof p[l] === 'string' ? limparParte(p[l]) : fabrica[l]])) as unknown as Partes;
}

/** O que veio do arquivo (o motor manda sempre completo) -> o dicionário limpo; o que faltar vale a fábrica. */
export function lerCabecalhoRodape(d: any): CabecalhoRodape {
  if (!d || typeof d !== 'object') return deFabrica();
  const logo = typeof d.logo === 'string' && urlSegura(d.logo) && tamanhoDoLogo(d.logo) <= MAX_LOGO ? d.logo : null;
  return {
    ligado: d.ligado !== false,
    primeira_diferente: d.primeira_diferente === true,
    cabecalho: lerPartes(d.cabecalho, FABRICA_CAB),
    rodape: lerPartes(d.rodape, FABRICA_ROD),
    primeira: { cabecalho: lerPartes(d.primeira?.cabecalho, FABRICA_CAB), rodape: lerPartes(d.primeira?.rodape, FABRICA_ROD) },
    logo,
    logo_lugar: LUGARES.includes(d.logo_lugar) ? d.logo_lugar : 'esquerda',
  };
}

/** Bytes da imagem de um endereço data: em base64. */
export function tamanhoDoLogo(url: string): number {
  const b64 = url.split(',')[1] ?? '';
  return Math.floor((b64.length * 3) / 4) - (b64.endsWith('==') ? 2 : b64.endsWith('=') ? 1 : 0);
}

export type Valores = Partial<Record<Campo, string | number>>;
const CAMPO = new RegExp(`(\\\\?)\\{(${CAMPOS.join('|')})\\}`, 'g');

/** Troca {titulo}, {data}... pelo valor, como `formato.preencher_campos` do motor: campo que não veio fica como está;
 *  `\{` é a chave escrita (a barra sai). */
export function preencherCampos(texto: string, valores: Valores): string {
  return texto.replace(CAMPO, (todo, barra: string, nome: Campo) => {
    if (barra) return todo.slice(1);
    return valores[nome] !== undefined ? String(valores[nome]) : todo;
  });
}

/** As partes que valem nesta página (a primeira usa as suas quando "primeira página diferente" está ligado). */
export function partesDaPagina(cr: CabecalhoRodape, pagina: number): { cabecalho: Partes; rodape: Partes } {
  return cr.primeira_diferente && pagina === 1 ? cr.primeira : { cabecalho: cr.cabecalho, rodape: cr.rodape };
}

/** Uma parte já formatada e com os campos trocados: os trechos de uma linha. O Markdown é lido antes da troca,
 *  então um título com `*` não vira itálico. */
export function trechosDaParte(texto: string, valores: Valores): Trecho[] {
  if (!texto.trim()) return [];
  // `\{` é a chave escrita: guardada num sinal de uso privado enquanto o Markdown é lido (ele tira a barra)
  const CHAVE = '\uE000';
  const blocos = lerTexto(texto.replace(/\\\{/g, CHAVE));
  const trechos: Trecho[] = blocos.flatMap((b) => b.trechos ?? (b.itens ?? []).flat());
  return trechos.map((t) => ({ ...t, texto: preencherCampos(t.texto, valores).split(CHAVE).join('{') })).filter((t) => t.texto);
}

export interface Faixa { partes: Record<Lugar, Trecho[]>; logo: string | null; logoLugar: Lugar }
export interface FaixasDaPagina { cabecalho: Faixa; rodape: Faixa }

/** O que desenhar na página (null: cabeçalho e rodapé desligados). `valores` sem `pagina`: ela entra aqui. */
export function faixasDaPagina(cr: CabecalhoRodape, pagina: number, valores: Valores): FaixasDaPagina | null {
  if (!cr.ligado) return null;
  const v = { ...valores, pagina };
  const p = partesDaPagina(cr, pagina);
  const faixa = (pt: Partes, logo: boolean): Faixa => ({
    partes: Object.fromEntries(LUGARES.map((l) => [l, trechosDaParte(pt[l], v)])) as Record<Lugar, Trecho[]>,
    logo: logo ? cr.logo : null, logoLugar: cr.logo_lugar,
  });
  return { cabecalho: faixa(p.cabecalho, true), rodape: faixa(p.rodape, false) };
}

/** Uma parte em HTML (spans com a formatação; tudo escapado). */
export function htmlDosTrechos(trechos: Trecho[]): string {
  return trechos.map((t) => {
    const estilo: string[] = [];
    if (t.negrito) estilo.push('font-weight:700');
    if (t.italico) estilo.push('font-style:italic');
    if (t.sublinhado) estilo.push('text-decoration:underline');
    const cor = corValida(t.cor);
    if (cor) estilo.push(`color:${cor}`);
    const fonte = fonteValida(t.fonte);
    if (fonte) estilo.push(`font-family:${fonte}`);
    if (t.tamanho) estilo.push(`font-size:${t.tamanho}pt`);
    return estilo.length ? `<span style="${esc(estilo.join(';'))}">${esc(t.texto)}</span>` : esc(t.texto);
  }).join('');
}

// ---- desenho em SVG (imagem da página inteira; mesmas medidas da tela) ----

/** Tamanho do texto das faixas (mm) e altura do logo (mm), iguais na tela (Folha.svelte) e no SVG. */
export const TEXTO_FAIXA_MM = 3;
export const ALTURA_LOGO_MM = 8;
const n = (v: number) => String(Math.round(v * 1000) / 1000);
const TEXTO_PT_MM = 25.4 / 72;

function tspans(trechos: Trecho[]): string {
  return trechos.map((t) => {
    const a: string[] = [];
    if (t.negrito) a.push('font-weight="700"');
    if (t.italico) a.push('font-style="italic"');
    if (t.sublinhado) a.push('text-decoration="underline"');
    const cor = corValida(t.cor);
    if (cor) a.push(`fill="${esc(cor)}"`);
    const fonte = fonteValida(t.fonte);
    if (fonte) a.push(`font-family="${esc(fonte)}"`);
    if (t.tamanho) a.push(`font-size="${n(t.tamanho * TEXTO_PT_MM)}"`);
    return `<tspan${a.length ? ' ' + a.join(' ') : ''}>${esc(t.texto)}</tspan>`;
  }).join('');
}

/** Largura do texto da faixa em mm, pela fonte de verdade (medidaTexto.ts: o canvas do navegador, com negrito,
 *  itálico, fonte e tamanho de cada trecho), para pôr o logo do centro ao lado. Fora do navegador, a média. */
export function larguraDaParte(trechos: Trecho[]): number {
  return trechos.reduce((s, t) => s + larguraTexto(t.texto, t.tamanho ? t.tamanho * TEXTO_PT_MM : TEXTO_FAIXA_MM,
    !!t.negrito, !!t.italico, fonteValida(t.fonte) ?? undefined), 0);
}

/** A faixa em SVG, na largura útil da página (x0 até x1), centrada na altura `meio` (mm). O logo fica no lugar dele,
 *  antes do texto daquele lugar (à direita: depois), como na tela. */
export function svgDaFaixa(f: Faixa, x0: number, x1: number, meio: number, cor = '#5a5a55'): string {
  const saida: string[] = [];
  const lado = ALTURA_LOGO_MM, vao = 2;
  const base = meio + TEXTO_FAIXA_MM * 0.35;
  const logo = f.logo && urlSegura(f.logo) ? f.logo : null;
  for (const l of LUGARES) {
    const trechos = f.partes[l];
    const comLogo = logo && l === f.logoLugar;
    if (!trechos.length && !comLogo) continue;
    const w = larguraDaParte(trechos);
    const grupo = (comLogo ? lado + (trechos.length ? vao : 0) : 0) + w;
    const inicio = l === 'esquerda' ? x0 : l === 'direita' ? x1 - grupo : (x0 + x1) / 2 - grupo / 2;
    let xTexto = inicio;
    if (comLogo) {
      const xl = l === 'direita' ? x1 - lado : inicio;
      saida.push(`<image x="${n(xl)}" y="${n(meio - lado / 2)}" width="${n(lado)}" height="${n(lado)}" preserveAspectRatio="xMidYMid meet" href="${logo}"/>`);
      if (l !== 'direita') xTexto = inicio + lado + vao;
    }
    if (!trechos.length) continue;
    const [ancora, x] = l === 'esquerda' ? ['start', xTexto] : l === 'direita' ? ['end', comLogo ? x1 - lado - vao : x1]
      : comLogo ? ['start', xTexto] : ['middle', (x0 + x1) / 2];
    saida.push(`<text x="${n(x as number)}" y="${n(base)}" text-anchor="${ancora}" xml:space="preserve" font-family="Segoe UI, sans-serif" font-size="${TEXTO_FAIXA_MM}" fill="${cor}">${tspans(trechos)}</text>`);
  }
  return saida.join('');
}

/** As duas faixas da página em SVG: o cabeçalho no meio da margem de cima, o rodapé no meio da de baixo. */
export function svgDasFaixas(fx: FaixasDaPagina, larguraMm: number, alturaMm: number, margemMm: number): string {
  const x0 = margemMm, x1 = larguraMm - margemMm;
  return svgDaFaixa(fx.cabecalho, x0, x1, margemMm / 2) + svgDaFaixa(fx.rodape, x0, x1, alturaMm - margemMm / 2);
}

// ---- editar o cabeçalho e o rodapé na própria página (a tela fica em Folha.svelte e EdicaoFaixa.svelte) ----

export type QualFaixa = 'cabecalho' | 'rodape';

/** Qual conjunto de partes a página usa: true é o da primeira página ("primeira página diferente" ligado). */
export function usaPrimeira(cr: CabecalhoRodape, pagina: number): boolean {
  return cr.primeira_diferente && pagina === 1;
}

/** As três partes de uma faixa, da primeira página ou das outras. */
export function partesDaFaixa(cr: CabecalhoRodape, faixa: QualFaixa, primeira: boolean): Partes {
  return { ...(primeira ? cr.primeira[faixa] : cr[faixa]) };
}

/** Troca as três partes de uma faixa (cada parte limpa como na Configurar página). */
export function comPartes(cr: CabecalhoRodape, faixa: QualFaixa, primeira: boolean, partes: Partes): CabecalhoRodape {
  const limpas = Object.fromEntries(LUGARES.map((l) => [l, limparParte(partes[l])])) as unknown as Partes;
  if (primeira) return { ...cr, primeira: { ...cr.primeira, [faixa]: limpas } };
  return { ...cr, [faixa]: limpas };
}

const VAZIAS: Partes = { esquerda: '', centro: '', direita: '' };

/** Nada a desenhar nesta faixa desta página (desligado, ou as três partes vazias e, no cabeçalho, sem logo). */
export function faixaVazia(cr: CabecalhoRodape, faixa: QualFaixa, pagina: number): boolean {
  if (!cr.ligado) return true;
  const p = partesDaFaixa(cr, faixa, usaPrimeira(cr, pagina));
  return LUGARES.every((l) => !p[l].trim()) && !(faixa === 'cabecalho' && cr.logo);
}

/** "Remover cabeçalho" e "Remover rodapé": as três partes ficam vazias (na primeira página ou nas outras, a que foi
 *  clicada). O logo, que é um só e fica no cabeçalho, sai junto quando nenhum cabeçalho mais o mostraria. O arquivo
 *  guarda as partes vazias (formato.py); nada muda no formato. */
export function removerFaixa(cr: CabecalhoRodape, faixa: QualFaixa, primeira: boolean): CabecalhoRodape {
  const novo = comPartes(cr, faixa, primeira, VAZIAS);
  if (faixa === 'cabecalho' && novo.logo) {
    const outra = partesDaFaixa(novo, 'cabecalho', !primeira);
    if (!novo.primeira_diferente || LUGARES.every((l) => !outra[l].trim())) novo.logo = null;
  }
  return novo;
}

/** Clique duplo com cabeçalho e rodapé desligados: liga, e a outra faixa começa vazia (só aparece o que se pôs). */
export function ligarParaEditar(cr: CabecalhoRodape, faixa: QualFaixa): CabecalhoRodape {
  if (cr.ligado) return cr;
  const outra: QualFaixa = faixa === 'cabecalho' ? 'rodape' : 'cabecalho';
  const novo = { ...comPartes(comPartes(cr, outra, false, VAZIAS), outra, true, VAZIAS), ligado: true };
  if (outra === 'cabecalho') novo.logo = null;
  return novo;
}

/** A dica da área vazia (só na tela; não sai no PDF nem na impressão). */
export function dicaDaFaixa(faixa: QualFaixa): string {
  return t(`faixa.dica_vazia.${faixa}`);
}

/** Os campos do botão "Inserir campo" da edição na página: [nome, rótulo, o que entra no texto]. O logo é à parte. */
export const CAMPOS_DA_EDICAO: [string, string, string][] = [
  ['titulo', t('faixa.titulo'), '{titulo}'], ['data', t('faixa.data'), '{data}'], ['pagina_de', t('faixa.pagina_3'), t('faixa.pagina_2')],
  ['autor', t('faixa.autor'), '{autor}'], ['arquivo', t('faixa.arquivo'), '{arquivo}'],
];

/** O menu do botão direito na faixa: [ação, rótulo, desligado]. */
export function menuDaFaixa(faixa: QualFaixa, vazia: boolean): [string, string, boolean][] {
  return [['editar', t('faixa.editar'), false], ['remover', t(`faixa.remover.${faixa}`), vazia], ['configurar', t('faixa.configurar_pagina'), false]];
}

/** Uma parte (marcação) -> HTML para editar no lugar. Os campos aparecem como estão escritos ({data}). */
export function htmlDaParte(marcacao: string): string {
  const trechos: Trecho[] = lerTexto(marcacao).flatMap((b) => b.trechos ?? (b.itens ?? []).flat());
  return textoParaHtml([{ tipo: 'p', trechos }]);
}

const CAMPO_ESCAPADO = new RegExp(`\\\\\\{(${CAMPOS.join('|')})\\\\\\}`, 'g');

/** O HTML editado -> a parte (uma linha, marcação). Só a formatação de trecho fica (negrito, itálico,
 *  sublinhado, cor, tamanho, fonte); título, lista e alinhamento não cabem numa parte. Um campo escrito ({data})
 *  continua campo; outra chave escrita fica escrita (`\{`). */
export function parteDoHtml(html: string): string {
  const blocos = htmlParaTexto(html);
  // uma parte é uma linha: blocos e itens que vieram (colados) se juntam com um espaço
  const trechos: Trecho[] = blocos.flatMap((b) => b.trechos ? [b.trechos] : b.itens ?? [])
    .flatMap((ts, k) => (k ? [{ texto: ' ' }, ...ts] : ts)).filter((t) => t.formula === undefined);
  const marcacao = escreverTexto([{ tipo: 'p', trechos }])
    .replace(CAMPO_ESCAPADO, '{$1}');
  return limparParte(marcacao);
}

/** O fim da edição de uma parte: se o que se vê não mudou, fica a marcação de antes (escrita igual ou não), e a
 *  folha não ganha uma entrada no Ctrl+Z à toa. */
export function parteEditada(original: string, html: string): string {
  const nova = parteDoHtml(html);
  return nova === parteDoHtml(htmlDaParte(original)) ? original : nova;
}

/** O fim da edição na página: o cabeçalho e rodapé novos, ou null quando nada muda (sem entrada no Ctrl+Z). `base` é
 *  o de quando a edição abriu (já ligado, se estava desligado: ligarParaEditar). Com tudo desligado e a faixa
 *  deixada vazia, nada se liga. O logo só conta no cabeçalho. */
export function fimDaEdicao(atual: CabecalhoRodape, base: CabecalhoRodape, faixa: QualFaixa, primeira: boolean,
  partes: Partes, logo: string | null, logoLugar: Lugar): CabecalhoRodape | null {
  let novo = comPartes(base, faixa, primeira, partes);
  if (faixa === 'cabecalho') novo = { ...novo, logo, logo_lugar: logoLugar };
  const p = partesDaFaixa(novo, faixa, primeira);
  const vazia = LUGARES.every((l) => !p[l].trim()) && !(faixa === 'cabecalho' && novo.logo);
  if (!atual.ligado && vazia) return null;
  return JSON.stringify(novo) === JSON.stringify(atual) ? null : novo;
}
