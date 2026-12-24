// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// texto formatado. O arquivo guarda Markdown com atributos entre chaves (docs/FORMATO.md):
//   **negrito**  *itálico*  [texto]{sublinhado cor=#c00000 fonte=serif tamanho=14}
//   # Título  ## Subtítulo  ### Título 3  - item  1. item  e, no fim da linha, {alinhar=centro}
// A tela edita em HTML (contenteditable). As duas conversões são funções puras, com lista fechada do que entra: o
// resto do HTML colado some, e todo texto passa por esc(). Testes: testes/texto.test.mjs.
// fórmula em linha dentro do texto, `[LaTeX]{formula}` (o LaTeX com os escapes da marcação);
// a tela mostra a fórmula em 2D com o resultado, e o motor calcula na posição do texto (testes/formula-no-texto.test.mjs).

export interface Trecho { texto: string; negrito?: boolean; italico?: boolean; sublinhado?: boolean; cor?: string; fonte?: string; tamanho?: number;
  /** fórmula em linha (LaTeX do editor); o trecho não tem texto */
  formula?: string }
export type Alinhar = 'esquerda' | 'centro' | 'direita' | 'justificado';
export interface BlocoTexto { tipo: 'p' | 'h1' | 'h2' | 'h3' | 'ul' | 'ol'; alinhar?: Alinhar; trechos?: Trecho[]; itens?: Trecho[][] }

const FONTES = new Set(['serif', 'sans-serif', 'monospace', 'Times New Roman', 'Arial', 'Courier New', 'Segoe UI', 'Georgia', 'Verdana', 'Cambria', 'Calibri']);
const ALINHAR_CSS: Record<Alinhar, string> = { esquerda: 'left', centro: 'center', direita: 'right', justificado: 'justify' };
const CSS_ALINHAR: Record<string, Alinhar> = { left: 'esquerda', start: 'esquerda', center: 'centro', right: 'direita', end: 'direita', justify: 'justificado' };
const FONT_SIZE_TAG: Record<string, number> = { 1: 8, 2: 10, 3: 12, 4: 14, 5: 18, 6: 24, 7: 36 };

export function esc(t: string): string {
  return t.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]!));
}

// ---------- valores aceitos ----------

export function corValida(c: string | undefined): string | undefined {
  if (!c) return undefined;
  const s = c.trim().toLowerCase();
  if (/^#[0-9a-f]{6}$/.test(s)) return s;
  if (/^#[0-9a-f]{3}$/.test(s)) return '#' + [...s.slice(1)].map((x) => x + x).join('');
  const m = /^rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})/.exec(s);
  if (m) return '#' + m.slice(1, 4).map((x) => Math.min(255, Number(x)).toString(16).padStart(2, '0')).join('');
  return undefined;
}

export function fonteValida(f: string | undefined): string | undefined {
  if (!f) return undefined;
  const primeira = f.split(',')[0].trim().replace(/^['"]|['"]$/g, '');
  return FONTES.has(primeira) ? primeira : undefined;
}

export function tamanhoValido(t: number | undefined): number | undefined {
  if (t === undefined || !isFinite(t)) return undefined;
  return Math.min(72, Math.max(6, Math.round(t)));
}

// ---------- marcação -> árvore ----------

function atributos(texto: string): Record<string, string> {
  const saida: Record<string, string> = {};
  for (const m of texto.matchAll(/([a-z_]+)(?:=("(?:[^"\\]|\\.)*"|[^\s}]+))?/g)) saida[m[1]] = (m[2] ?? '').replace(/^"|"$/g, '');
  return saida;
}

/** Um `*` (ou `**`) sem par vale como caractere. Há outro adiante, fora de
 *  escape? Para o simples, o `**` não conta. */
function temPar(s: string, de: number, dupla: boolean): boolean {
  for (let j = de; j < s.length; j++) {
    if (s[j] === '\\') { j++; continue; }
    if (s.startsWith('**', j)) { if (dupla) return true; j++; continue; }
    if (s[j] === '*' && !dupla) return true;
  }
  return false;
}

function lerTrechos(s: string, base: Trecho = { texto: '' }): Trecho[] {
  const saida: Trecho[] = [];
  let estilo: Trecho = { ...base, texto: '' };
  let atual = '';
  const fechar = () => { if (atual) saida.push({ ...estilo, texto: atual }); atual = ''; };
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (c === '\\' && i + 1 < s.length) { atual += s[++i]; continue; }
    if (s.startsWith('**', i)) {
      if (estilo.negrito || temPar(s, i + 2, true)) { fechar(); estilo = { ...estilo, negrito: !estilo.negrito }; }
      else atual += '**'; // sem par: são dois asteriscos escritos
      i++;
      continue;
    }
    if (c === '*') {
      if (estilo.italico || temPar(s, i + 1, false)) { fechar(); estilo = { ...estilo, italico: !estilo.italico }; }
      else atual += '*'; // sem par: o asterisco escrito (não some no PDF)
      continue;
    }
    if (c === '[') {
      let nivel = 1, j = i + 1;
      for (; j < s.length && nivel; j++) {
        if (s[j] === '\\') { j++; continue; }
        if (s[j] === '[') nivel++;
        else if (s[j] === ']') nivel--;
      }
      const fimAttr = s[j] === '{' ? s.indexOf('}', j) : -1;
      if (nivel === 0 && fimAttr > 0) {
        fechar();
        const a = atributos(s.slice(j + 1, fimAttr));
        if ('formula' in a) { // fórmula em linha; o de dentro é LaTeX, só com os escapes da marcação
          saida.push({ texto: '', formula: latexSeguro(s.slice(i + 1, j - 1).replace(/\\(.)/g, '$1')) });
          i = fimAttr;
          continue;
        }
        const dentro: Trecho = { ...estilo, texto: '' };
        if ('sublinhado' in a) dentro.sublinhado = true;
        if (corValida(a.cor)) dentro.cor = corValida(a.cor);
        if (fonteValida(a.fonte)) dentro.fonte = fonteValida(a.fonte);
        if (a.tamanho && tamanhoValido(Number(a.tamanho.replace(',', '.')))) dentro.tamanho = tamanhoValido(Number(a.tamanho.replace(',', '.')));
        saida.push(...lerTrechos(s.slice(i + 1, j - 1), dentro));
        i = fimAttr;
        continue;
      }
    }
    atual += c;
  }
  fechar();
  return juntar(saida.map(limpar));
}

function limpar(t: Trecho): Trecho {
  if (t.formula !== undefined) return { texto: '', formula: t.formula };
  const r: Trecho = { texto: t.texto };
  if (t.negrito) r.negrito = true;
  if (t.italico) r.italico = true;
  if (t.sublinhado) r.sublinhado = true;
  if (t.cor) r.cor = t.cor;
  if (t.fonte) r.fonte = t.fonte;
  if (t.tamanho) r.tamanho = t.tamanho;
  return r;
}

function mesmoEstilo(a: Trecho, b: Trecho): boolean {
  if (a.formula !== undefined || b.formula !== undefined) return false;
  return !!a.negrito === !!b.negrito && !!a.italico === !!b.italico && !!a.sublinhado === !!b.sublinhado &&
    a.cor === b.cor && a.fonte === b.fonte && a.tamanho === b.tamanho;
}

function juntar(ts: Trecho[]): Trecho[] {
  const saida: Trecho[] = [];
  for (const t of ts) {
    if (!t.texto && t.formula === undefined) continue;
    const ult = saida[saida.length - 1];
    if (ult && mesmoEstilo(ult, t)) ult.texto += t.texto;
    else saida.push({ ...t });
  }
  return saida;
}

export function lerTexto(marcacao: string): BlocoTexto[] {
  const blocos: BlocoTexto[] = [];
  for (const linhaBruta of marcacao.replace(/\r\n/g, '\n').split('\n')) {
    let linha = linhaBruta;
    let alinhar: Alinhar | undefined;
    const m = /\s*\{alinhar=(esquerda|centro|direita|justificado)\}\s*$/.exec(linha);
    if (m) { alinhar = m[1] as Alinhar; linha = linha.slice(0, m.index); }
    let tipo: BlocoTexto['tipo'] = 'p';
    let corpo = linha;
    if (linha.startsWith('### ')) { tipo = 'h3'; corpo = linha.slice(4); }
    else if (linha.startsWith('## ')) { tipo = 'h2'; corpo = linha.slice(3); }
    else if (linha.startsWith('# ')) { tipo = 'h1'; corpo = linha.slice(2); }
    else if (/^- /.test(linha)) { tipo = 'ul'; corpo = linha.slice(2); }
    else if (/^\d+\. /.test(linha)) { tipo = 'ol'; corpo = linha.replace(/^\d+\. /, ''); }
    const trechos = lerTrechos(corpo);
    const ult = blocos[blocos.length - 1];
    if ((tipo === 'ul' || tipo === 'ol') && ult?.tipo === tipo && ult.alinhar === alinhar) { ult.itens!.push(trechos); continue; }
    const b: BlocoTexto = tipo === 'ul' || tipo === 'ol' ? { tipo, itens: [trechos] } : { tipo, trechos };
    if (alinhar && alinhar !== 'esquerda') b.alinhar = alinhar;
    blocos.push(b);
  }
  return blocos;
}

// ---------- árvore -> marcação (canônica) ----------

function escMarcacao(t: string): string {
  return t.replace(/([\\*[\]{}])/g, '\\$1');
}

function spanMarcacao(t: Trecho): string {
  const s = escMarcacao(t.texto);
  const a: string[] = [];
  if (t.sublinhado) a.push('sublinhado');
  if (t.cor) a.push(`cor=${t.cor}`);
  if (t.fonte) a.push(`fonte=${/\s/.test(t.fonte) ? `"${t.fonte}"` : t.fonte}`);
  if (t.tamanho) a.push(`tamanho=${t.tamanho}`);
  return a.length ? `[${s}]{${a.join(' ')}}` : s;
}

/** Negrito e itálico como chaves que só mudam quando o estilo muda: **negrito *e itálico* juntos**. */
function trechosMarcacao(ts: Trecho[]): string {
  let negrito = false, italico = false, saida = '';
  for (const t of ts) {
    if (t.formula !== undefined) { saida += `[${escMarcacao(t.formula)}]{formula}`; continue; }
    if (!!t.negrito !== negrito) { saida += '**'; negrito = !negrito; }
    if (!!t.italico !== italico) { saida += '*'; italico = !italico; }
    saida += spanMarcacao(t);
  }
  if (italico) saida += '*';
  if (negrito) saida += '**';
  return saida;
}

export function escreverTexto(blocos: BlocoTexto[]): string {
  const linhas: string[] = [];
  for (const b of blocos) {
    const sufixo = b.alinhar && b.alinhar !== 'esquerda' ? ` {alinhar=${b.alinhar}}` : '';
    if (b.tipo === 'ul' || b.tipo === 'ol') {
      b.itens!.forEach((it, k) => linhas.push(`${b.tipo === 'ul' ? '-' : `${k + 1}.`} ${trechosMarcacao(it)}${sufixo}`));
    } else {
      const corpo = trechosMarcacao(b.trechos!);
      linhas.push(`${b.tipo === 'h1' ? '# ' : b.tipo === 'h2' ? '## ' : b.tipo === 'h3' ? '### ' : ''}${corpo}${sufixo}`);
    }
  }
  return linhas.join('\n');
}

// ---------- árvore -> HTML (para a tela) ----------

/** a fórmula em linha na tela, fora da edição do texto (contenteditable=false); o LaTeX vai no data-latex. */
export function formulaHtml(latex: string): string {
  return `<span class="formula-em-linha" contenteditable="false" data-latex="${esc(latex)}" title="Clique para editar a fórmula">`
    + `<math-field read-only tabindex="-1">${esc(latex)}</math-field></span>`;
}

function trechoHtml(t: Trecho): string {
  if (t.formula !== undefined) return formulaHtml(t.formula);
  let s = esc(t.texto);
  const css: string[] = [];
  if (t.sublinhado) css.push('text-decoration: underline');
  if (t.cor) css.push(`color: ${t.cor}`);
  if (t.fonte) css.push(`font-family: ${/\s/.test(t.fonte) ? `'${t.fonte}'` : t.fonte}`);
  if (t.tamanho) css.push(`font-size: ${t.tamanho}pt`);
  if (css.length) s = `<span style="${css.join('; ')}">${s}</span>`;
  if (t.italico) s = `<i>${s}</i>`;
  if (t.negrito) s = `<b>${s}</b>`;
  return s;
}

export function textoParaHtml(blocos: BlocoTexto[]): string {
  return blocos.map((b) => {
    const estilo = b.alinhar && b.alinhar !== 'esquerda' ? ` style="text-align: ${ALINHAR_CSS[b.alinhar]}"` : '';
    if (b.tipo === 'ul' || b.tipo === 'ol') return `<${b.tipo}${estilo}>${b.itens!.map((it) => `<li>${it.map(trechoHtml).join('') || '<br>'}</li>`).join('')}</${b.tipo}>`;
    const tag = b.tipo === 'p' ? 'div' : b.tipo;
    return `<${tag}${estilo}>${b.trechos!.map(trechoHtml).join('') || '<br>'}</${tag}>`;
  }).join('');
}

// ---------- HTML (do contenteditable ou colado) -> árvore ----------

interface No { tag: string; attrs: Record<string, string>; filhos: (No | string)[] }

const ENTIDADES: Record<string, string> = { amp: '&', lt: '<', gt: '>', quot: '"', '#39': "'", apos: "'", nbsp: ' ' };

function desesc(t: string): string {
  return t.replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (m, e) => {
    if (e[0] === '#') { const n = e[1] === 'x' || e[1] === 'X' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10); return isFinite(n) && n > 0 && n < 0x110000 ? String.fromCodePoint(n) : ''; }
    return ENTIDADES[e.toLowerCase()] ?? m;
  });
}

const VAZIOS = new Set(['br', 'img', 'hr', 'meta', 'link', 'input', 'wbr']);
const DESCARTAR = new Set(['script', 'style', 'head', 'title', 'template', 'iframe', 'object', 'svg', 'math', 'xml']);

/** HTML -> árvore simples. Não executa nada; só lê tags, atributos e texto. */
export function analisarHtml(html: string): No {
  const raiz: No = { tag: '#raiz', attrs: {}, filhos: [] };
  const pilha: No[] = [raiz];
  const re = /<!--[\s\S]*?-->|<\/?([a-zA-Z][a-zA-Z0-9-]*)((?:\s+[^\s=>/]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+))?)*)\s*\/?>|([^<]+)/g;
  let pular = 0;
  for (const m of html.matchAll(re)) {
    if (m[0].startsWith('<!--')) continue;
    if (m[3] !== undefined) { if (!pular) pilha[pilha.length - 1].filhos.push(desesc(m[3])); continue; }
    const tag = m[1].toLowerCase();
    const fecha = m[0].startsWith('</');
    if (DESCARTAR.has(tag)) { pular += fecha ? -1 : (m[0].endsWith('/>') ? 0 : 1); pular = Math.max(0, pular); continue; }
    if (pular) continue;
    if (fecha) {
      const k = pilha.map((n) => n.tag).lastIndexOf(tag);
      if (k > 0) pilha.length = k;
      continue;
    }
    const attrs: Record<string, string> = {};
    for (const a of (m[2] ?? '').matchAll(/([^\s=>/]+)(?:\s*=\s*("[^"]*"|'[^']*'|[^\s>]+))?/g)) attrs[a[1].toLowerCase()] = desesc((a[2] ?? '').replace(/^["']|["']$/g, ''));
    const no: No = { tag, attrs, filhos: [] };
    pilha[pilha.length - 1].filhos.push(no);
    if (!VAZIOS.has(tag) && !m[0].endsWith('/>')) pilha.push(no);
  }
  return raiz;
}

function estiloDe(no: No, base: Trecho): Trecho {
  const t: Trecho = { ...base };
  if (no.tag === 'b' || no.tag === 'strong') t.negrito = true;
  if (no.tag === 'i' || no.tag === 'em') t.italico = true;
  if (no.tag === 'u') t.sublinhado = true;
  if (no.tag === 'font') {
    if (corValida(no.attrs.color)) t.cor = corValida(no.attrs.color);
    if (fonteValida(no.attrs.face)) t.fonte = fonteValida(no.attrs.face);
    if (FONT_SIZE_TAG[no.attrs.size]) t.tamanho = FONT_SIZE_TAG[no.attrs.size];
  }
  for (const decl of (no.attrs.style ?? '').split(';')) {
    const [p, ...v] = decl.split(':');
    const prop = (p ?? '').trim().toLowerCase(), valor = v.join(':').trim();
    if (prop === 'font-weight' && (valor === 'bold' || Number(valor) >= 600)) t.negrito = true;
    if (prop === 'font-weight' && (valor === 'normal' || Number(valor) < 600)) t.negrito = false;
    if (prop === 'font-style' && valor === 'italic') t.italico = true;
    if (prop.startsWith('text-decoration') && valor.includes('underline')) t.sublinhado = true;
    if (prop === 'color' && corValida(valor)) t.cor = corValida(valor);
    if (prop === 'font-family' && fonteValida(valor)) t.fonte = fonteValida(valor);
    if (prop === 'font-size') {
      const n = parseFloat(valor);
      const pt = valor.endsWith('px') ? n * 0.75 : valor.endsWith('pt') ? n : NaN;
      if (tamanhoValido(pt)) t.tamanho = tamanhoValido(pt);
    }
  }
  return t;
}

function alinharDe(no: No): Alinhar | undefined {
  const m = /text-align\s*:\s*([a-z]+)/i.exec(no.attrs.style ?? '');
  const v = (m?.[1] ?? no.attrs.align ?? '').toLowerCase();
  return CSS_ALINHAR[v];
}

const BLOCOS = new Set(['div', 'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'ul', 'ol', 'blockquote', 'pre', 'section', 'article']);

export function htmlParaTexto(html: string): BlocoTexto[] {
  const blocos: BlocoTexto[] = [];
  let atual: { tipo: BlocoTexto['tipo']; alinhar?: Alinhar; trechos: Trecho[]; lista?: 'ul' | 'ol' } | null = null;
  const fechar = () => {
    if (!atual) return;
    const trechos = juntar(atual.trechos.map(limpar));
    if (atual.lista) {
      const ult = blocos[blocos.length - 1];
      if (ult?.tipo === atual.lista && ult.alinhar === atual.alinhar) ult.itens!.push(trechos);
      else blocos.push({ tipo: atual.lista, ...(atual.alinhar ? { alinhar: atual.alinhar } : {}), itens: [trechos] });
    } else if (trechos.length || atual.tipo !== 'p' || blocos.length) {
      blocos.push({ tipo: atual.tipo, ...(atual.alinhar ? { alinhar: atual.alinhar } : {}), trechos });
    }
    atual = null;
  };
  const abrir = (tipo: BlocoTexto['tipo'], alinhar?: Alinhar, lista?: 'ul' | 'ol') => { fechar(); atual = { tipo, alinhar, trechos: [], lista }; };
  const andar = (no: No | string, estilo: Trecho, lista?: 'ul' | 'ol', alinharPai?: Alinhar) => {
    if (typeof no === 'string') {
      const t = no.replace(/[\r\n\t]+/g, ' ');
      if (!t) return;
      if (!atual) abrir('p', alinharPai);
      atual!.trechos.push({ ...estilo, texto: t });
      return;
    }
    if (no.tag === 'span' && no.attrs['data-latex'] !== undefined) { // a fórmula em linha, sem olhar o de dentro
      if (!atual) abrir('p', alinharPai);
      atual!.trechos.push({ texto: '', formula: latexSeguro(no.attrs['data-latex']) });
      return;
    }
    if (no.tag === 'br') { if (atual && !atual.lista) fechar(); else if (!atual) blocos.push({ tipo: 'p', trechos: [] }); return; }
    const alinhar = alinharDe(no) ?? alinharPai;
    if (no.tag === 'ul' || no.tag === 'ol') { fechar(); for (const f of no.filhos) andar(f, estilo, no.tag, alinhar); fechar(); return; }
    if (BLOCOS.has(no.tag)) {
      const tipo = no.tag === 'h1' ? 'h1' : no.tag === 'h2' ? 'h2' : /^h[3-6]$/.test(no.tag) ? 'h3' : 'p';
      if (no.tag === 'li') abrir(lista === 'ol' ? 'ol' : 'ul', alinhar, lista ?? 'ul');
      else abrir(tipo, alinhar);
      for (const f of no.filhos) andar(f, estiloDe(no, estilo), lista, alinhar);
      fechar();
      return;
    }
    const novo = estiloDe(no, estilo);
    for (const f of no.filhos) andar(f, novo, lista, alinharPai);
  };
  for (const f of analisarHtml(html).filhos) andar(f, { texto: '' });
  fechar();
  // tira linhas vazias do fim
  while (blocos.length && blocos[blocos.length - 1].tipo === 'p' && !blocos[blocos.length - 1].trechos!.length) blocos.pop();
  return blocos;
}

// ---------- fórmula em linha ----------

/** O LaTeX da fórmula em linha, só com o que uma fórmula usa: sem comandos de endereço, de HTML ou de estilo (o que
 *  vem colado de fora passa por aqui), e com tamanho limitado. */
export const MAX_FORMULA_EM_LINHA = 2000;
export function latexSeguro(latex: string): string {
  return String(latex ?? '').replace(/[\r\n]+/g, ' ')
    .replace(/\\(?:href|url|html[A-Za-z]*|class|cssId|style|includegraphics|data)\b/g, '').slice(0, MAX_FORMULA_EM_LINHA);
}

/** As fórmulas em linha do texto, na ordem em que aparecem (a ordem do id: idDaFormulaNoTexto). */
export function formulasDoTexto(marcacao: string): string[] {
  const saida: string[] = [];
  for (const b of lerTexto(marcacao)) for (const t of [...(b.trechos ?? []), ...(b.itens ?? []).flat()]) if (t.formula !== undefined) saida.push(t.formula);
  return saida;
}

/** O id da fórmula em linha número `k` (1, 2...) do texto `id`, no pedido ao motor e nos resultados. O motor usa o
 *  mesmo (motor/mc_motor/texto_formulas.py). */
export function idDaFormulaNoTexto(id: string, k: number): string {
  return `${id}~f${k}`;
}

/** O deslocamento em x (mm) da fórmula `k` no pedido: todas ficam na posição do texto, em ordem, antes de qualquer
 *  região que comece à direita dele. */
export const PASSO_DA_FORMULA_NO_TEXTO = 0.001;
