// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O sobrescrito e o subscrito do Word e do navegador. No texto puro da área de transferência eles somem, e 2*10³ colado virava 2*103. O HTML que vem junto diz onde eles estavam; aqui ele é lido
// letra por letra, como texto: nada dele é montado na página, executado ou carregado. Funções puras. Testes: testes/elevados-do-html.test.mjs.

const ENTIDADES: Record<string, string> = { nbsp: ' ', amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", minus: '−', times: '×', middot: '·', sdot: '⋅', divide: '÷', deg: '°', micro: 'µ', plusmn: '±', le: '≤', ge: '≥', ne: '≠', radic: '√', pi: 'π', ndash: '–', mdash: '—', frac12: '½', frac14: '¼', frac34: '¾', sup1: '¹', sup2: '²', sup3: '³' };
type Altura = '' | 'sup' | 'sub';
const MAXIMO = 2_000_000; // a página inteira copiada; mais que isso, vale só o texto puro

/** As letras do trecho copiado, cada uma com a altura dela, sem os espaços. null: não há sobrescrito nem subscrito. */
function letras(html: string): { letra: string; altura: Altura }[] | null {
  const dentro = /<!--\s*StartFragment\s*-->([\s\S]*?)<!--\s*EndFragment\s*-->/i.exec(html)?.[1] ?? html, saida: { letra: string; altura: Altura }[] = [];
  const pilha: { nome: string; altura: Altura }[] = [], agora = (): Altura => pilha.at(-1)?.altura ?? '';
  let achou = false, calado = '';
  for (const [tudo, fecha, nome, atributos, solto] of dentro.matchAll(/<!--[\s\S]*?-->|<(\/?)([a-zA-Z][\w:-]*)((?:"[^"]*"|'[^']*'|[^'">])*)>|<![^>]*>|([^<]+|<)/g)) {
    if (nome) {
      const n = nome.toLowerCase();
      if (calado) { if (fecha && n === calado) calado = ''; continue; }
      if (!fecha && /^(?:style|script|head|title|xml)$/.test(n)) { if (!/\/\s*$/.test(atributos)) calado = n; continue; }
      if (/^(?:br|img|hr|meta|link|input|col|wbr)$/.test(n) || /\/\s*$/.test(atributos)) continue;
      if (fecha) { const k = pilha.map((p) => p.nome).lastIndexOf(n); if (k >= 0) pilha.length = k; continue; }
      const estilo = /vertical-align\s*:\s*(super|sub|baseline)/i.exec(atributos)?.[1].toLowerCase();
      pilha.push({ nome: n, altura: n === 'sup' ? 'sup' : n === 'sub' ? 'sub' : estilo === 'super' ? 'sup' : estilo === 'sub' ? 'sub' : estilo === 'baseline' && n === 'span' && !/^(?:sup|sub)$/.test(pilha.at(-1)?.nome ?? '') ? '' : agora() });
    } else if (solto && !calado && tudo) {
      const texto = solto.replace(/&(?:#(\d+)|#x([\da-f]+)|([a-z]\w*));/gi, (e, d, h, n) => { try { return d ? String.fromCodePoint(+d) : h ? String.fromCodePoint(parseInt(h, 16)) : ENTIDADES[n] ?? e; } catch { return e; } });
      for (const letra of texto.replace(/[\s\u00a0\u200b\ufeff]+/g, '')) { const altura = agora(); achou ||= altura !== ''; saida.push({ letra, altura }); }
    }
  }
  return achou ? saida : null;
}

/** O texto a colar, com ^ e _ onde o HTML tinha sobrescrito e subscrito. null: não tinha, e vale o texto puro. O que não se traduz com certeza sai com a marca à vista, `30<sup>o</sup>`, que o programa
 *  recusa como texto, e nunca como outro número. */
export function comElevados(html: string, puro: string): string | null {
  if (html.length > MAXIMO || !/<su[pb]\b|vertical-align\s*:\s*su/i.test(html)) return null;
  const lidas = letras(html);
  if (!lidas) return null;
  const mostrado = lidas.map((l) => l.letra).join(''), semEspaco = puro.replace(/[\s\u00a0\u200b\ufeff]+/g, '');
  // o texto puro diz onde ficam os espaços; se ele não é o mesmo do HTML, não se sabe o que foi copiado
  const certo = mostrado === semEspaco, partes: { texto: string; altura: Altura }[] = [];
  const por = (texto: string, altura: Altura) => { const u = partes.at(-1); if (u?.altura === altura) u.texto += texto; else partes.push({ texto, altura }); };
  if (certo) { let k = 0; for (const c of puro) { if (/[\s\u00a0\u200b\ufeff]/.test(c)) por(c, k > 0 && lidas[k]?.altura === lidas[k - 1].altura ? lidas[k - 1].altura : ''); else por(c, lidas[k++].altura); } }
  else for (const l of lidas) por(l.letra, l.altura);
  // x² com índice: o índice vai primeiro
  for (let k = 0; k + 1 < partes.length; k++) if (partes[k].altura === 'sup' && partes[k + 1].altura === 'sub') [partes[k], partes[k + 1]] = [partes[k + 1], partes[k]];
  let duvida = !certo, saida = '';
  for (const [k, { texto, altura }] of partes.entries()) {
    if (!altura) { saida += texto; continue; }
    const dele = texto.trim(), depois = partes[k + 1]?.altura === '' ? partes[k + 1].texto : '';
    const antes = saida.at(-1) ?? '';
    if (altura === 'sub') { if (!/^[\p{L}\p{N}]+$/u.test(dele) || !/\p{L}$/u.test(antes) || /^[\p{L}\p{N}]/u.test(depois)) duvida = true; saida += `_${dele}`; continue; }
    // 30 com um o no alto é grau ou ordinal; 10³ 500 não diz se o 500 é outro fator
    if (!dele || !/[\p{L}\p{N})\]!]/u.test(antes) || /^[oaºª]s?$/i.test(dele) && /\d$/.test(antes) || /[=:<>;]/.test(dele) || /^\s*[.,]?\d/.test(depois)) duvida = true;
    saida += /^\d+$/.test(dele) && !/^[\p{L}\p{N}]/u.test(depois) ? `^${dele}` : `^(${dele})`;
  }
  return duvida ? partes.map(({ texto, altura }) => (altura ? `<${altura}>${texto}</${altura}>` : texto)).join('') : saida;
}

/** O texto da área de transferência, para uma fórmula. */
export function textoParaFormula(dados: DataTransfer | null | undefined): string {
  const puro = dados?.getData('text/plain') ?? '';
  return comElevados(dados?.getData('text/html') ?? '', puro) ?? puro;
}
