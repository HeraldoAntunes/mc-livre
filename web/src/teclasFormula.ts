// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// o que as teclas da fórmula fazem, em regras puras (a tabela mora em menus.ts, ATALHOS_FORMULA; quem
// aplica no editor é MathField.svelte). Testes: testes/teclas-formula.test.mjs.
import { atalhoDoEvento, atalhoDaFormula, type AtalhoFormula } from './menus.ts';
import nomes from './nomes.json' with { type: 'json' };

// ---- palavras que viram símbolo ----
// O editor traz mais de duzentas trocas próprias e as aplica até no meio da palavra: `autovalores` virava `autoval∨es`, `inversa` virava `∈versa`.
// Aqui ficam só as que o motor lê do mesmo jeito que a palavra escrita, e só no começo dela.

const LETRAS_GREGAS = ['alpha', 'beta', 'gamma', 'delta', 'epsilon', 'varepsilon', 'zeta', 'eta', 'theta', 'vartheta', 'iota', 'kappa', 'lambda', 'mu', 'nu', 'xi',
  'pi', 'rho', 'sigma', 'tau', 'upsilon', 'phi', 'varphi', 'chi', 'psi', 'omega', 'Gamma', 'Delta', 'Theta', 'Lambda', 'Xi', 'Pi', 'Sigma', 'Upsilon', 'Phi', 'Psi', 'Omega'];
const FUNCOES_DO_EDITOR = ['sin', 'cos', 'tan', 'cot', 'sec', 'csc', 'sinh', 'cosh', 'tanh', 'coth', 'arcsin', 'arccos', 'arctan', 'ln', 'exp'];
// `!=` fica como se escreve: em `5!=` é o fatorial e o pedido do resultado; o ≠ vem do menu ou de `<>`. `+-` também: `5+-3` é 5 + (−3), e o ± vem do menu
const SIMBOLOS: Record<string, string> = {
  '<=': '\\le', '>=': '\\ge', '<>': '\\ne', '->': '\\to', '%': '\\%', '$': '\\$', '∞': '\\infty', '≠': '\\ne', '≥': '\\ge', '≤': '\\le',
  '÷': '\\div', '×': '\\times', '¬': '\\neg', 'Ω': '\\Omega', 'µ': '\\mu',
};
const PALAVRAS: Record<string, string> = {
  ...Object.fromEntries([...LETRAS_GREGAS, ...FUNCOES_DO_EDITOR].map((p) => [p, `\\${p}`])), sqrt: '\\sqrt{#?}', oo: '\\infty',
};
const SEM_LETRA_ANTES = 'nothing+digit+function+frac+surd+binop+relop+operator+punct+array+openfence+closefence+space+text';
/** A tabela que o editor usa no lugar da dele. */
export const TROCAS: Record<string, string | { after: string; value: string }> = {
  ...SIMBOLOS, ...Object.fromEntries(Object.entries(PALAVRAS).map(([p, value]) => [p, { after: SEM_LETRA_ANTES, value }])),
};
const CONHECIDOS = [...nomes.funcoes, ...nomes.constantes, ...nomes.palavras];

/** A palavra continuou depois de virar símbolo: as letras voltam? Sim quando ela ainda pode ser um nome do programa (`pi` + `s` de `piso`), e nas gregas
 *  curtas seguidas de minúscula (`mu` + `r` de `muro`). `DeltaT` continua ΔT. Devolve as letras, ou '' (fica o símbolo). */
export function letrasDeVolta(palavra: string, naUnidade = false): string {
  if (naUnidade) { // kΩ e µF se escrevem kOmega e muF
    const m = /^(da|[pnmkMGTcdhu]|mu)Omega$/.exec(palavra);
    if (m) return `${m[1] === 'mu' ? '\\mu ' : m[1]}\\Omega`;
  }
  if (Object.hasOwn(PALAVRAS, palavra)) return '';
  for (let k = 1; k < palavra.length - 1; k++) if (Object.hasOwn(PALAVRAS, palavra.slice(k))) return palavra; // cossec não é cos sec
  const antes = palavra.slice(0, -1), letra = palavra.slice(-1);
  if (!Object.hasOwn(PALAVRAS, antes) || !/[A-Za-z]/.test(letra)) return '';
  if (FUNCOES_DO_EDITOR.includes(antes) || CONHECIDOS.some((n) => n.startsWith(palavra))) return palavra; // `expoente` não é exp de oente
  return LETRAS_GREGAS.includes(antes) && antes.length <= 3 && /[a-z]/.test(letra) ? palavra : '';
}

/** `cos theta`: o editor não aplica a tabela dele depois do espaço (`\:`). `antes` é o que está escrito, ainda sem a última letra. */
export function simboloDepoisDoEspaco(palavra: string, antes: string): string {
  return Object.hasOwn(PALAVRAS, palavra) && antes.trimEnd().endsWith(`\\:${palavra.slice(0, -1)}`) ? PALAVRAS[palavra] : '';
}

/** Letra latina -> grega, pela correspondência de costume das fontes de símbolos (a→α, g→γ, q→θ, w→ω...). Letras
 *  sem grega própria (j, o, v e as maiúsculas iguais às latinas) ficam como estão. */
export const LATINA_PARA_GREGA: Record<string, string> = {
  a: '\\alpha', b: '\\beta', g: '\\gamma', d: '\\delta', e: '\\varepsilon', z: '\\zeta', h: '\\eta', q: '\\theta',
  i: '\\iota', k: '\\kappa', l: '\\lambda', m: '\\mu', n: '\\nu', x: '\\xi', p: '\\pi', r: '\\rho', s: '\\sigma',
  t: '\\tau', u: '\\upsilon', f: '\\varphi', c: '\\chi', y: '\\psi', w: '\\omega',
  G: '\\Gamma', D: '\\Delta', Q: '\\Theta', L: '\\Lambda', X: '\\Xi', P: '\\Pi', S: '\\Sigma', U: '\\Upsilon',
  F: '\\Phi', Y: '\\Psi', W: '\\Omega',
};
const GREGA_PARA_LATINA: Record<string, string> = Object.fromEntries(
  Object.entries(LATINA_PARA_GREGA).map(([l, g]) => [g, l]));
// outras grafias que o editor pode escrever para a mesma letra
GREGA_PARA_LATINA['\\epsilon'] = 'e';
GREGA_PARA_LATINA['\\phi'] = 'f';
GREGA_PARA_LATINA['\\vartheta'] = 'q';

/** O cursor está dentro de um `_{...` (índice) ou `\\mathrm{...` (unidade) ainda aberto? */
function dentroDe(antes: string, abre: string): boolean {
  const k = antes.lastIndexOf(abre);
  if (k < 0) return false;
  let nivel = 0;
  for (const c of antes.slice(k + abre.length - 1)) {
    if (c === '{') nivel++;
    else if (c === '}') nivel--;
  }
  return nivel > 0;
}

/** Ctrl+G: o que entra no lugar do símbolo antes do cursor (um átomo só: o editor apaga com um passo para trás).
 *  Letra latina vira grega; grega volta a latina; o resto (algarismo, comando, fim de chave) não muda: null. */
export function trocaGrega(antes: string): string | null {
  const cmd = /\\([A-Za-z]+)\s*$/.exec(antes);
  if (cmd) return GREGA_PARA_LATINA[`\\${cmd[1]}`] ?? null;
  const letra = /([A-Za-z])$/.exec(antes);
  return letra ? LATINA_PARA_GREGA[letra[1]] ?? null : null;
}

/** A vírgula que entrou no lugar de um ponto. Desenha igual, e lembra que a pessoa digitou o ponto: 1.000 pode ser mil. */
export const PONTO_DIGITADO = '\\mathord{,}';

/** O que sai do editor, na notação brasileira. O milhar claro (1.234,56 e 1.234.567) perde o ponto, e o ponto que só pode ser decimal vira vírgula. Fica a marca
 *  no que o motor recusa: 1.000, com as duas leituras, e as misturas como 1,234.56. */
export function semPontoDigitado(latex: string): string {
  const colado = latex.includes('\\text') ? latex : latex.replace(/(?<![\w.])(\d+(?:\.\d+)+)/g, (t) => t.replaceAll('.', PONTO_DIGITADO)); // 2.5 colado de outro lugar
  return colado.replace(/\d+(?:(?:\\mathord)?\{,\}\d*)+/g, (t) => {
    if (!t.includes(PONTO_DIGITADO)) return t;
    const claro = t.replaceAll(PONTO_DIGITADO, '.').replaceAll('{,}', ',');
    if (/^[1-9]\d{0,2}(?:\.\d{3})+,\d*$/.test(claro) || /^[1-9]\d{0,2}(?:\.\d{3}){2,}$/.test(claro)) return claro.replaceAll('.', '').replace(',', '{,}');
    if (/^[1-9]\d{0,2}\.\d{3}$/.test(claro) || claro.replace(/\d/g, '').length > 1) return t;
    return t.replaceAll(PONTO_DIGITADO, '{,}');
  });
}

export type AcaoDoPonto = 'subscrito' | 'virgula' | 'faixa' | null;

/** o `.` depois de uma letra ou de um nome vira índice (v.max = v_{max}); depois de um algarismo, vira a vírgula
 * decimal (12.5 = 12,5). o `.` logo depois dessa vírgula é a faixa (`0..10` vira `0\ldots 10`):
 *  a vírgula sai e entra o `…`. Em outro lugar (depois de operador, dentro de um índice), o editor segue como sempre. */
export function acaoDoPonto(antes: string): AcaoDoPonto {
  if (dentroDe(antes, '_{') || dentroDe(antes, '\\mathrm{') || dentroDe(antes, '\\text{')) return null;
  if (/\d\s*(?:\\mathord)?\{,\}\s*$/.test(antes)) return 'faixa';
  if (/_\d$/.test(antes)) return null; // R_1 seguido de ponto: o índice já fechou num algarismo
  if (/\d$/.test(antes)) return 'virgula';
  const cmd = /\\([A-Za-z]+)\s*$/.exec(antes);
  if (cmd) return GREGA_PARA_LATINA[`\\${cmd[1]}`] ? 'subscrito' : null;
  return /[A-Za-zΩμµ]$/.test(antes) ? 'subscrito' : null;
}

/** A linha da tabela para uma tecla do evento, ou undefined (a tecla segue para o editor). */
export function atalhoDoEventoNaFormula(e: Parameters<typeof atalhoDoEvento>[0]): AtalhoFormula | undefined {
  if (e.key === 'Dead' || e.key === 'Process') return undefined;
  return atalhoDaFormula(atalhoDoEvento(e));
}

/** depois de `v.`: letras e algarismos entram no índice um a um (sem os atalhos do editor, que trocariam `max`
 *  por `\max` e o nome deixaria de ser o mesmo de `v_{max}`). Que tecla faz o quê enquanto o índice está aberto:
 *  'letra' entra no índice; 'sair' fecha o índice e some (espaço); 'sair-e-seguir' fecha o índice e a tecla vale fora
 *  dele (operadores, `:`, `=`); 'nada' deixa o índice como está (setas, Tab, teclas com Ctrl). */
export type NoIndice = 'letra' | 'sair' | 'sair-e-seguir' | 'nada';
export function teclaNoIndice(e: { key: string; ctrlKey?: boolean; metaKey?: boolean; altKey?: boolean }): NoIndice {
  if (e.ctrlKey || e.metaKey || e.altKey || e.key.length !== 1) return 'nada';
  if (/^[A-Za-z0-9]$/.test(e.key)) return 'letra';
  return e.key === ' ' ? 'sair' : 'sair-e-seguir';
}

/** a integral entra como `∫ corpo dx`, e o `dx` fica depois do corpo. Quem digita `=` (ou `:`) logo antes do
 *  `dx` quer a conta toda: o cursor pula o `\,dx` antes. Devolve quantos passos pular (0 quando não há `dx` logo
 *  depois do cursor). */
export function passosAteDepoisDoDx(depois: string): number {
  return /^\s*\\,\s*(?:\\mathrm\{d\}|d)\s*(?:[A-Za-z]|\\[A-Za-z]+)/.test(depois) ? 3 : 0;
}

// ---- uma tecla da fórmula, num lugar só ----
// O mesmo caminho vale para a tecla de verdade (MathField.svelte, no keydown) e para as teclas guardadas pela folha
// antes de a fórmula abrir (digitação rápida no ponto de inserção): antes, estas entravam cruas e `R.1:4.7`
// virava `.R.1:=47`.

/** O que a regra precisa do editor: os comandos do MathLive e o LaTeX antes e depois do cursor. */
export interface CampoDeTeclas {
  executeCommand(comando: unknown): unknown;
  antes(): string;
  depois(): string;
  /** O cursor está numa célula de matriz? (as teclas de linha e coluna só valem lá) */
  naMatriz?(): boolean;
  /** Quantos grupos (expoente, denominador, raiz) separam o cursor do parêntese ou do colchete aberto que o contém, com o tipo dele; null se não há nenhum. */
  abertoEmVolta?(): { delimitador: '(' | '[' | null; grupos: number; raiz?: number } | null; // `raiz`: os passos para sair da raiz mais próxima
  /** Quantos grupos (expoente, denominador, raiz) o `=`, o `<`, o `>` e o `;` têm de deixar para trás até a linha da conta, ou até o parêntese que a contém; 0 num subscrito, onde `i=1` vale. */
  gruposAntesDoIgual?(semOMenos?: boolean): number;
  /** O cursor está num texto (\text)? O pedaço `antes()` do MathLive fecha a chave, então a regra pergunta ao editor. */
  noTexto?(): boolean;
}
export interface EstadoDasTeclas {
  indice: boolean; // índice aberto pelo `.` ou pelo `_`
  raizes?: number; // quantas raízes a palavra `sqrt(` abriu e nenhum `)` fechou ainda
}
export type TeclaDoEvento = { key: string; ctrlKey?: boolean; metaKey?: boolean; shiftKey?: boolean; altKey?: boolean };
/** 'tratada': a regra fez tudo (a tecla não segue); 'seguir': o editor faz o de sempre; 'lista': pedir a lista;
 *  'matriz': abrir o quadro de linhas e colunas (quem abre é o MathField). */
export type FimDaTecla = { tipo: 'tratada' } | { tipo: 'seguir' } | { tipo: 'lista'; modo: 'funcoes' | 'tudo' }
  | { tipo: 'matriz' };

// ----, etapa 5: matriz, índice com colchete, →, aspas e faixa ----

export const MAX_LADO_MATRIZ = 10;
/** O que a folha guarda para a fórmula que ainda vai abrir quando o pedido é o quadro da matriz (menu ou paleta sem
 *  fórmula em edição): ao abrir, o editor mostra o quadro em vez de inserir. */
export const PEDIR_MATRIZ = '\u0000matriz';

/** Ctrl+M: a matriz vazia de `linhas` × `colunas` (de 1 a 10), no `bmatrix` que o motor lê (FORMATO 3.3). */
export function latexDaMatriz(linhas: number, colunas: number): string {
  const lado = (n: number) => Math.min(MAX_LADO_MATRIZ, Math.max(1, Math.round(Number(n)) || 1));
  const l = lado(linhas), c = lado(colunas);
  const linha = Array(c).fill('#?').join('&');
  return `\\begin{bmatrix}${Array(l).fill(linha).join('\\\\')}\\end{bmatrix}`;
}

/** O índice da tecla `[`: subscrito com os colchetes dentro, como o motor lê (`v_{\left\lbrack i\right\rbrack}`). */
export const LATEX_INDICE = '\\left\\lbrack #?\\right\\rbrack ';
/** O texto da tecla `"`: `\text{""}`, com o cursor entre as aspas. */
export const LATEX_TEXTO = '\\text{""}';

/** A `[` abre o índice? Só logo depois de uma letra, de um nome ou de uma grega (fora de unidade e de texto). Depois
 *  de algarismo, de operador ou de outro fechamento, o `[` é o de sempre (unidade, matriz escrita à mão). */
export function colcheteAbreIndice(antes: string): boolean {
  return acaoDoPonto(antes) === 'subscrito';
}

/** Falta para a 1.0: a `[` logo depois de um nome com subscrito (`R_2`, `V_{max}`) também é índice. O subscrito do
 *  nome já está fechado; o índice entra como um segundo subscrito só com o colchete (`R_2_{\left\lbrack i\right\rbrack}`),
 *  que o motor lê como índice de `R_2`. Subscrito que já é índice (`v_{[2]}`) não ganha outro. */
export function colcheteDepoisDeSubscrito(antes: string): boolean {
  if (dentroDe(antes, '_{') || dentroDe(antes, '\\mathrm{') || dentroDe(antes, '\\text{')) return false;
  const t = antes.trimEnd();
  let conteudo: string, base: string;
  if (t.endsWith('}')) { // _{...}, com chaves dentro (V_{\mathrm{max}})
    let nivel = 0, k = t.length - 1;
    for (; k >= 0; k--) { if (t[k] === '}') nivel++; else if (t[k] === '{' && --nivel === 0) break; }
    if (k < 0) return false;
    const m = /_\s*$/.exec(t.slice(0, k));
    if (!m) return false;
    conteudo = t.slice(k + 1, -1);
    base = t.slice(0, k - m[0].length);
  } else {
    const m = /_([A-Za-z0-9])$/.exec(t);
    if (!m) return false;
    conteudo = m[1];
    base = t.slice(0, -2);
  }
  if (!/(?:[A-Za-zΩμµ]|\\[A-Za-z]+)\s*$/.test(base)) return false; // o subscrito é de um nome
  return !/^\s*(?:\\left|\\lbrack|\[)/.test(conteudo); // e ainda não é um índice
}

/** O cursor está dentro de um `\text{...}` (texto entre aspas)? */
export function dentroDoTexto(antes: string): boolean {
  return dentroDe(antes, '\\text{');
}

/** Termina em `:=`? O espaço do editor é `\\:`, e em `x\\:=` os dois-pontos são dele. */
const DEFINE_NO_FIM = /(?<!\\):=\s*$/;

/** Ctrl+.: o que fazer no fim da fórmula. Termina em `\to`: nada; termina no `=` da pergunta: troca o `=` pela
 *  seta; senão, a seta entra no fim (também numa definição: `f := expr →`). */
export function setaNoFim(latexInteiro: string): 'nada' | 'trocar' | 'pôr' {
  const t = latexInteiro.trim();
  if (/\\(to|rightarrow|longrightarrow)\s*$/.test(t) || t.endsWith('→')) return 'nada';
  return !DEFINE_NO_FIM.test(t) && /=\s*$/.test(t) ? 'trocar' : 'pôr';
}

export function teclaNaFormula(campo: CampoDeTeclas, e: TeclaDoEvento, estado: EstadoDasTeclas): FimDaTecla {
  if (estado.indice) {
    const t = teclaNoIndice(e);
    if (t === 'letra') { campo.executeCommand(['insert', e.key]); return { tipo: 'tratada' }; }
    if (t !== 'nada' || ['Escape', 'Enter', 'Tab'].includes(e.key) || e.key.startsWith('Arrow')) estado.indice = false;
    if (t === 'sair' || t === 'sair-e-seguir') campo.executeCommand('moveAfterParent');
    if (t === 'sair') return { tipo: 'tratada' };
  }
  const solta = !e.ctrlKey && !e.metaKey && !e.altKey;
  // `sqrt(`: o parêntese é o da função, e o que ele fecha é a raiz: em `sqrt(2)+1`, o 1 fica fora
  if (solta && e.key === '(' && /\\sqrt(?:\[[^\]]*\])?\{(?:\\placeholder\{\}\}?)?$/.test(campo.antes())) {
    estado.raizes = (estado.raizes ?? 0) + 1;
    return { tipo: 'tratada' };
  }
  if (solta && (e.key === ')' || e.key === ']' || e.key === '|')) {
    const volta = campo.abertoEmVolta?.();
    if (e.key === ')' && volta?.raiz && estado.raizes && (volta.delimitador === null || volta.raiz <= volta.grupos)) {
      estado.raizes--;
      for (let k = 0; k < volta.raiz; k++) campo.executeCommand('moveAfterParent');
      return { tipo: 'tratada' };
    }
    if (volta) {
      const fecha = volta.delimitador === '(' && e.key === ')' || volta.delimitador === '[' && e.key === ']';
      // em `(a/b)` e `[m/s^2]`, fechar também sai do denominador e do expoente
      if (fecha) for (let k = 0; k < volta.grupos; k++) campo.executeCommand('moveAfterParent');
      // entre colchetes, a barra separa as linhas da matriz: `[1; 2 | 3; 4]`
      if (e.key === '|' && volta.delimitador === '[') {
        for (let k = 0; k < volta.grupos; k++) campo.executeCommand('moveAfterParent');
        campo.executeCommand(['insert', '\\mid ']);
        return { tipo: 'tratada' };
      }
    }
  }
  // `x > 2 e y < 1`: depois de uma comparação completa, a palavra entre espaços é o conectivo, e não o número de Euler
  if (solta && e.key === ' ') {
    const palavra = /(?:[<>=]|\\(?:le|ge|ne|lt|gt|leq|geq|neq)(?![a-z]))[^;]*[A-Za-z0-9)}\]]\s*\\:\s*(e|ou|xor|and|or)$/.exec(campo.antes())?.[1];
    if (palavra) {
      for (let k = 0; k < palavra.length; k++) campo.executeCommand('deleteBackward');
      campo.executeCommand(['insert', `\\operatorname{${palavra}}\\:`]);
      return { tipo: 'tratada' };
    }
  }
  // `2^3=`, `a/b=`, `se(x^2<4; ...`: não há conta com `=`, `<`, `>` ou `;` no expoente, no denominador nem na raiz, e a tecla sai deles. O segundo sinal de `<=`, `==` e `->` fica com o primeiro
  if (solta && ['=', '<', '>', ';'].includes(e.key) && !campo.noTexto?.() && !/(?:[<>=!-]|(?<!\\):|\\(?:lt|gt|le|ge|ne))\s*$/.test(campo.antes())) {
    const grupos = campo.gruposAntesDoIgual?.() ?? 0;
    for (let k = 0; k < grupos; k++) campo.executeCommand('moveAfterParent');
    if (grupos) estado.raizes = 0;
  }
  // `3/4->`: o - já entrou no denominador; ele sai de lá junto com o > e vira a seta
  if (solta && e.key === '>' && !campo.noTexto?.() && /-\s*$/.test(campo.antes())) {
    const grupos = campo.gruposAntesDoIgual?.(true) ?? 0;
    if (grupos) {
      campo.executeCommand('deleteBackward');
      for (let k = 0; k < grupos; k++) campo.executeCommand('moveAfterParent');
      campo.executeCommand(['insert', '\\to ']);
      estado.raizes = 0;
      return { tipo: 'tratada' };
    }
  }
  // quem escreve `:=` inteiro: os dois-pontos já puseram o `:=`
  if (solta && e.key === '=' && DEFINE_NO_FIM.test(campo.antes())) return { tipo: 'tratada' };
  // `=` ou `:` logo antes do `dx` da integral valem para a conta toda (o cursor pula o `dx`)
  if (solta && (e.key === '=' || e.key === ':')) {
    for (let k = passosAteDepoisDoDx(campo.depois()); k > 0; k--) campo.executeCommand('moveToNextChar');
  }
  const at = atalhoDoEventoNaFormula(e);
  if (!at) return { tipo: 'seguir' };
  const a = at.acao;
  if (a.tipo === 'inserir') campo.executeCommand(['insert', a.latex, { selectionMode: 'placeholder' }]);
  else if (a.tipo === 'grega') {
    const nova = trocaGrega(campo.antes());
    if (nova !== null) { campo.executeCommand('deleteBackward'); campo.executeCommand(['insert', nova]); }
  } else if (a.tipo === 'ponto' || a.tipo === 'indice') {
    const o = acaoDoPonto(campo.antes());
    if (o === null) return { tipo: 'seguir' };
    if (o === 'faixa' && a.tipo === 'ponto') {
      campo.executeCommand('deleteBackward');
      campo.executeCommand(['insert', '\\ldots ']);
    } else if ((o === 'virgula' || o === 'faixa') && a.tipo === 'ponto') campo.executeCommand(['insert', PONTO_DIGITADO]);
    else { campo.executeCommand('moveToSubscript'); estado.indice = true; }
  } else if (a.tipo === 'lista') return { tipo: 'lista', modo: a.modo };
  else if (a.tipo === 'matriz') return { tipo: 'matriz' };
  else if (a.tipo === 'celula') {
    if (!campo.naMatriz?.()) return { tipo: 'seguir' };
    campo.executeCommand(a.comando);
  } else if (a.tipo === 'colchete') {
    const antes = campo.antes();
    if (colcheteAbreIndice(antes)) {
      campo.executeCommand('moveToSubscript');
      campo.executeCommand(['insert', LATEX_INDICE, { selectionMode: 'placeholder' }]);
    } else if (colcheteDepoisDeSubscrito(antes)) {
      campo.executeCommand(['insert', `_{${LATEX_INDICE.trim()}}`, { selectionMode: 'placeholder' }]);
    } else return { tipo: 'seguir' };
  } else if (a.tipo === 'seta') {
    campo.executeCommand('moveToMathfieldEnd');
    const o = setaNoFim(campo.antes());
    if (o === 'trocar') campo.executeCommand('deleteBackward');
    if (o !== 'nada') campo.executeCommand(['insert', '\\to ']);
  } else if (a.tipo === 'aspas') {
    if (campo.noTexto ? campo.noTexto() : dentroDoTexto(campo.antes())) {
      // dentro do texto: as aspas de fechar já estão lá; a tecla passa por elas e sai do texto
      // (o MathLive grava a aspa do texto como a do TeX, `''`, e repete o \text{ no pedaço depois do cursor)
      if (!/^\s*(?:\\text\s*\{)?\s*(?:"|'')/.test(campo.depois())) return { tipo: 'seguir' };
      campo.executeCommand('moveToNextChar');
      campo.executeCommand(['switchMode', 'math']);
    } else {
      campo.executeCommand(['insert', LATEX_TEXTO]);
      campo.executeCommand('moveToPreviousChar');
    }
  }
  return { tipo: 'tratada' };
}

/** Um caractere ou uma operação do editor. A colagem é um bloco, inclusive quando contém quebras. */
export type OperacaoFormula = string | { comando: string } | { colar: string };
export type EntradaFormula = string | OperacaoFormula[];

// Uma instância pertence a uma entrada em edição de uma única região. Não é
// preciso redesenhar a folha a cada tecla enquanto o editor está recebendo foco.
export class FilaFormula {
  readonly passos: OperacaoFormula[];
  private resolver!: () => void;
  readonly concluida = new Promise<void>(ok => { this.resolver = ok; });

  constructor(inicio: EntradaFormula = '') { this.passos = [...inicio]; }
  concluir() { this.resolver(); }
}

const navegacao: Record<string, [string, string]> = {
  ArrowLeft: ['moveToPreviousChar', 'extendSelectionBackward'],
  ArrowRight: ['moveToNextChar', 'extendSelectionForward'],
  ArrowUp: ['moveUp', 'extendSelectionUpward'],
  ArrowDown: ['moveDown', 'extendSelectionDownward'],
  Home: ['moveToMathfieldStart', 'extendToMathFieldStart'],
  End: ['moveToMathfieldEnd', 'extendToMathFieldEnd'],
};

/** A captura ocorre apenas durante a transição de foco. Depois disso vale o próprio MathLive. */
export function operacaoNaEntrada(e: TeclaDoEvento, temEdicao = false): OperacaoFormula | null {
  if (e.altKey) return null;
  const ctrl = e.ctrlKey || e.metaKey;
  if (e.key === 'Backspace') return { comando: ctrl ? 'deletePreviousWord' : 'deleteBackward' };
  if (e.key === 'Delete') return { comando: ctrl ? 'deleteNextWord' : 'deleteForward' };
  if (ctrl) {
    const letra = e.key.toLowerCase();
    if (temEdicao && letra === 'z') return { comando: e.shiftKey ? 'redo' : 'undo' };
    if (temEdicao && letra === 'y') return { comando: 'redo' };
    if (letra === 'a') return { comando: 'selectAll' };
    if (e.key === 'ArrowLeft') return { comando: e.shiftKey ? 'extendToPreviousWord' : 'moveToPreviousWord' };
    if (e.key === 'ArrowRight') return { comando: e.shiftKey ? 'extendToNextWord' : 'moveToNextWord' };
    return null;
  }
  if (Object.hasOwn(navegacao, e.key)) return { comando: navegacao[e.key][e.shiftKey ? 1 : 0] };
  if (e.key === 'Enter') return '\n';
  if (e.key === 'Escape') return '\u001b';
  return [...e.key].length === 1 ? e.key : null;
}

export function digitarNaFormula(campo: CampoDeTeclas, entrada: EntradaFormula, estado: EstadoDasTeclas): FimDaTecla | undefined {
  let ultima: FimDaTecla | undefined;
  for (const passo of entrada) {
    if (typeof passo === 'string') {
      const fim = ultima = teclaNaFormula(campo, { key: passo }, estado);
      // como a tecla de verdade: a `/` monta a fração e o `^` sobe, também em quem digita antes de o editor abrir
      if (fim.tipo === 'seguir') campo.executeCommand(['typedText', passo, { simulateKeystroke: true }]);
    } else {
      estado.indice = false;
      if ('comando' in passo) campo.executeCommand(passo.comando);
      else campo.executeCommand(['insert', passo.colar, { insertionMode: 'replaceSelection', selectionMode: 'after' }]);
    }
  }
  return ultima;
}

export const MATRIZ_NA_FILA = '\u0002';

/** Enter, Esc e o quadro de matriz mudam o destino das próximas operações. */
export function partirFila(fila: EntradaFormula) {
  const m = fila.indexOf(MATRIZ_NA_FILA);
  const enter = fila.indexOf('\n'), esc = fila.indexOf('\u001b');
  const corte = enter < 0 ? esc : esc < 0 ? enter : Math.min(esc, enter);
  if (m >= 0 && (corte < 0 || m < corte)) return { agora: fila.slice(0, m), matriz: true, resto: null };
  if (corte < 0) return { agora: fila, matriz: false, resto: null };
  const resto = typeof fila === 'string'
    ? fila.slice(corte).split(MATRIZ_NA_FILA).join('')
    : fila.slice(corte).filter(x => x !== MATRIZ_NA_FILA);
  return { agora: fila.slice(0, corte), matriz: false, resto };
}
