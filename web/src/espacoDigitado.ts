// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Algarismo, espaço, algarismo: digitado, não é milhar em lugar nenhum, nem multiplicação. O espaço sai da fração e do expoente, e 5/1 000 virava 5/1 vezes 000, que é 0, sem aviso.
// O motor lê o espaço de milhar do que se cola e do arquivo; por isso o que foi digitado vai para a folha com uma marca no lugar do espaço, que o motor recusa e o arquivo guarda como está: a linha
// continua recusada depois de salvar e reabrir. No editor aparece só o espaço. Tudo aqui é na forma neutra. Testes: testes/espaco-digitado.test.mjs.

/** O espaço digitado antes de um algarismo. Desenha o mesmo espaço. */
export const MARCA = '\\mathord{\\:}';
/** 1/2, seta, 500: o algarismo digitado colado numa fração, num expoente ou numa raiz já fechados, sem sinal. Não desenha nada. */
export const COLADO_NO_GRUPO = '\\mathord{}';
const ESPACOS = String.raw`(?:\\mathord\{\\:\}|\\[:,;! ]|~|\s)`;
const VISIVEL = String.raw`(?:\\mathord\{\\:\}|\\[:,; ]|~)`;
/** O espaço, e depois dele o número, direto ou no alto de uma fração: em 1 000/5, a barra pega só o 000. */
const ESPACO_E_NUMERO = new RegExp(String.raw`${ESPACOS}*${VISIVEL}${ESPACOS}*(?=(?:\\frac\s*\{?\s*)?(?:\{,\}|\\mathord\{,\})?\d)`, 'g');
// a palavra e a caixa de texto não são conta; a soma, a integral e a função levam o número delas depois do índice ou do expoente
const TEXTO = /\\text(?:tt|bf|it)?\{(?:[^{}\\]|\\[a-z]+\{\}|\\.|\{[^{}]*\})*\}/g;
const COM_CORPO = /(?:\\(?:sum|prod|int|iint|iiint|oint|lim|limits|nolimits|sin|cos|tan|cot|sec|csc|sinh|cosh|tanh|coth|arcsin|arccos|arctan|ln|log|exp|max|min)|\\(?:operatorname|mathrm)\{[^{}]*\}|(?<![A-Za-z\\])(?:sen|sin|cos|tg|tan|cotg|cot|sec|cossec|ln|log|lg|exp))\s*$/;

/** O começo do grupo {...} que fecha em `fim` (exclusive), ou -1. */
function abre(s: string, fim: number): number {
  let nivel = 0;
  for (let k = fim - 1; k >= 0; k--) { if (s[k] === '}' && s[k - 1] !== '\\') nivel++; else if (s[k] === '{' && s[k - 1] !== '\\' && --nivel === 0) return k; }
  return -1;
}

/** O que está logo antes de `fim` é um número, um expoente, uma fração ou uma raiz? Devolve onde ele começa, e se é um grupo já fechado; null se não é nada disso. */
function termoAntes(s: string, fim: number): { inicio: number; grupo: boolean } | null {
  let k = fim, elevado = false, expoente = false;
  for (;;) {
    if (!elevado && /(?<![\p{L}\\])[^\P{L}eE]$/u.test(s.slice(Math.max(0, k - 2), k))) return { inicio: k - 1, grupo: false }; // x 5: o motor leria x5, outro nome
    if (!/[\d}]/.test(s[k - 1] ?? '')) break;
    let comeco = s[k - 1] === '}' ? abre(s, k) : k - 1;
    if (comeco < 0) return null;
    const antes = s.slice(0, comeco).trimEnd(), dentro = s.slice(comeco, k);
    if (/[\^_]$/.test(antes)) { // o índice só com letras é parte do nome: v_max 5
      if (antes.endsWith('_') && !elevado && !/\d\}?$/.test(dentro)) return null;
      elevado = true; expoente ||= antes.endsWith('^'); k = antes.length - 1; while (/\s/.test(s[k - 1] ?? '')) k--;
      continue;
    }
    if (elevado || dentro === '{,}' || dentro[0] === '{' && /\\mathord$/.test(antes)) break;
    if (/\\sqrt(?:\[[^\]]*\])?$/.test(antes)) return { inicio: antes.lastIndexOf('\\sqrt'), grupo: true };
    if (/[\d}]$/.test(antes)) { // \frac{a}{b}, \frac12
      const cima = antes.endsWith('}') ? abre(antes, antes.length) : antes.length - 1, resto = antes.slice(0, Math.max(cima, 0)).trimEnd();
      if (cima >= 0 && resto.endsWith('\\frac')) return /^\{?\s*(?:\\mathrm\{d\}|d|\\partial)/.test(antes.slice(cima)) && /^\{\s*(?:\\mathrm\{d\}|d|\\partial)/.test(dentro) ? null : { inicio: resto.length - 5, grupo: true }; // d/dx leva o número que vem depois
    }
    if (dentro[0] === '{') return null;
    while (/[\d,.]/.test(s[comeco - 1] ?? '') || s.slice(comeco - 3, comeco) === '{,}' || s.slice(comeco - 11, comeco) === '\\mathord{,}') comeco -= s[comeco - 1] === '}' ? (s[comeco - 4] === 'd' ? 11 : 3) : 1;
    return { inicio: comeco, grupo: false };
  }
  return elevado && !COM_CORPO.test(s.slice(0, k)) ? { inicio: k, grupo: expoente } : null;
}

interface Achado { de: number; ate: number; inicio: number; marcado: boolean; colado: boolean; texto: string }
function achados(latex: string): Achado[] {
  if (!/[\d}\]\p{L}]\s*(?:\\mathord\{\\?:?\})?(?:\\[:,; ]|~|\d)/u.test(latex)) return [];
  const s = latex.replace(TEXTO, (x) => 'T'.repeat(x.length)), saida: Achado[] = [];
  const por = (de: number, ate: number, marcado: boolean, colado: boolean) => {
    const t = termoAntes(s, de);
    if (!t || colado && !t.grupo) return;
    // 1 1/2: a mensagem do motor mostra as duas leituras do número misto, e é melhor que a do milhar
    const misto = colado ? null : /^\\frac\s*(?:\{(\d{1,2})\}|(\d))\s*(?:\{(\d+)\}|(\d))/.exec(s.slice(ate));
    if (misto && !t.grupo && /^\d+$/.test(s.slice(t.inicio, de)) && +(misto[1] ?? misto[2]) < +(misto[3] ?? misto[4])) return;
    saida.push({ de, ate, inicio: t.inicio, marcado, colado, texto: s.slice(t.inicio, de) + (colado ? '' : ' ') + /^(?:\\frac\s*\{?\s*)?(?:\{,\}|\\mathord\{,\})?\d+/.exec(s.slice(ate))![0] });
  };
  for (const m of s.matchAll(ESPACO_E_NUMERO)) por(m.index, m.index + m[0].length, m[0].includes(MARCA), false);
  for (const m of s.matchAll(/(?<=[\d}])(\\mathord\{\})?(?=\d)/g)) if (m[1] || !/\d{3}$/.test(s.slice(Math.max(0, m.index - 3), m.index))) por(m.index, m.index + m[0].length, !!m[1], true);
  return saida.sort((a, b) => a.de - b.de);
}

export const semMarca = (latex: string): string => latex.replaceAll(MARCA, '\\:').replaceAll(COLADO_NO_GRUPO, '');
/** O que já estava na linha, ou veio colado, com algarismo, espaço, algarismo: esse não muda de leitura. */
export const doArquivo = (latex: string): string[] => achados(latex).filter((a) => !a.marcado).map((a) => a.texto);
/** Põe a marca no espaço digitado entre dois algarismos, e a tira de onde ela não serve mais (alguém pôs o * ou apagou o número). `antigos`: doArquivo da linha antes da tecla. */
export function marcarEspaco(latex: string, antigos: readonly string[] = []): string {
  let limpo = semMarca(latex);
  const sobram = [...antigos];
  for (const a of achados(limpo).filter((x) => { const k = sobram.indexOf(x.texto); if (k >= 0) sobram.splice(k, 1); return k < 0; }).reverse()) limpo = limpo.slice(0, a.de) + (a.colado ? COLADO_NO_GRUPO : MARCA) + limpo.slice(a.ate);
  return limpo;
}

export interface DoisNumeros { colado: boolean; junto: string | null; a: string | null; b: string }
/** Os dois números do primeiro espaço marcado, com a vírgula do arquivo; `a` é null se antes há uma fração, um expoente ou uma raiz. `junto` só quando parece milhar: 1 000 é 1000, e 1 234 567,89 é 1234567,89. */
export function doisNumeros(latex: string): DoisNumeros | null {
  const achado = achados(latex).find((x) => x.marcado);
  if (!achado) return null;
  const s = latex.replace(/\\frac\s*(\d)/g, '\\frac{$1}').replace(/(\\frac\{[^{}]*\})\s*(\d)/g, '$1{$2}').replaceAll('\\mathord{,}', ',').replaceAll('{,}', ','), aqui = achado.colado ? COLADO_NO_GRUPO : MARCA, marca = s.indexOf(aqui); // os índices mudam
  const antes = /(\d+(?:,\d+)?)\}?\s*$/.exec(s.slice(0, marca)), ultimo = antes?.[1] ?? '';
  const depois = /^(?:\\frac\s*\{?\s*)?(,?\d+)((?:\\mathord\{\\:\}\d{3}(?!\d))*)(,\d+)?/.exec(s.slice(marca + aqui.length).trimStart());
  if (!depois) return null;
  const grupos = depois[2].replaceAll(MARCA, ''), b = depois[1] + grupos + (depois[3] ?? '');
  return { colado: achado.colado, junto: !achado.colado && /^[1-9]\d{0,2}$/.test(ultimo) && /^\d{3}$/.test(depois[1]) ? ultimo + b : null, a: /^\d/.test(achado.texto) ? ultimo : null, b };
}
