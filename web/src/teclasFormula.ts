// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// o que as teclas da fórmula fazem, em regras puras (a tabela mora em menus.ts, ATALHOS_FORMULA; quem
// aplica no editor é MathField.svelte). Testes: testes/teclas-formula.test.mjs.
import { colagemNaFormula } from './colagem.ts';
import { atalhoDoEvento, atalhoDaFormula, type AtalhoFormula } from './menus.ts';
import nomes from './nomes.json' with { type: 'json' };
import FUNCOES from '../../idiomas/funcoes.json' with { type: 'json' };
import { t } from './textos.ts';

// ---- palavras que viram símbolo ----
// O editor traz mais de duzentas trocas próprias e as aplica até no meio da palavra: `autovalores` virava `autoval∨es`, `inversa` virava `∈versa`.
// Aqui ficam só as que o motor lê do mesmo jeito que a palavra escrita, e só no começo dela.

const LETRAS_GREGAS = ['alpha', 'beta', 'gamma', 'delta', 'epsilon', 'varepsilon', 'zeta', 'eta', 'theta', 'vartheta', 'iota', 'kappa', 'lambda', 'mu', 'nu', 'xi',
  'pi', 'rho', 'sigma', 'tau', 'upsilon', 'phi', 'varphi', 'chi', 'psi', 'omega', 'Gamma', 'Delta', 'Theta', 'Lambda', 'Xi', 'Pi', 'Sigma', 'Upsilon', 'Phi', 'Psi', 'Omega'];
const FUNCOES_DO_EDITOR = ['sin', 'cos', 'tan', 'cot', 'sec', 'csc', 'sinh', 'cosh', 'tanh', 'coth', 'arcsin', 'arccos', 'arctan', 'ln', 'exp'];
// `!=` fica como se escreve: em `5!=` é o fatorial e o pedido do resultado; o ≠ vem do menu ou de `<>`. `+-` também: `5+-3` é 5 + (−3), e o ± vem do menu
const SIMBOLOS: Record<string, string> = {
  '<=': '\\le', '>=': '\\ge', '<>': '\\ne', '->': '\\to', '%': '\\%', '$': '\\$', '∞': '\\infty', '≠': '\\ne', '≥': '\\ge', '≤': '\\le',
  '÷': '\\frac{#@}{#?}', '×': '\\times', '¬': '\\neg', 'Ω': '\\Omega', 'µ': '\\mu',
};
const PALAVRAS: Record<string, string> = {
  ...Object.fromEntries([...LETRAS_GREGAS, ...FUNCOES_DO_EDITOR].map((p) => [p, `\\${p}`])), sqrt: '\\sqrt{#?}', oo: '\\infty',
};
const SEM_LETRA_ANTES = 'nothing+digit+function+frac+surd+binop+relop+operator+punct+array+openfence+closefence+space+text';
/** A tabela que o editor usa no lugar da dele. */
export const TROCAS: Record<string, string | { after: string; value: string }> = {
  ...SIMBOLOS, ...Object.fromEntries(Object.entries(PALAVRAS).map(([p, value]) => [p, { after: SEM_LETRA_ANTES, value }])),
};
// com os nomes do idioma da tela: `number` não é ν seguido de mber
const CONHECIDOS = [...nomes.funcoes, ...nomes.constantes, ...nomes.palavras, ...(t.idioma === 'pt-BR' ? [] : Object.values(FUNCOES.funcoes as Record<string, any>).map((f) => f[t.idioma] as string))];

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
  if (!Object.hasOwn(PALAVRAS, antes) || !/\p{L}/u.test(letra)) return '';
  if (FUNCOES_DO_EDITOR.includes(antes) || CONHECIDOS.some((n) => n.startsWith(palavra))) return palavra; // `expoente` não é exp de oente
  return LETRAS_GREGAS.includes(antes) && antes.length <= 3 && /\p{Ll}/u.test(letra) ? palavra : '';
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
  return colado.replace(/\d+(?:(?:\\mathord)?\{,\}\d*)+/g, (t, onde: number) => {
    if (!t.includes(PONTO_DIGITADO)) return t;
    const claro = t.replaceAll(PONTO_DIGITADO, '.').replaceAll('{,}', ',');
    if (/^[1-9]\d{0,2}(?:\.\d{3})+,\d*$/.test(claro) || /^[1-9]\d{0,2}(?:\.\d{3}){2,}$/.test(claro)) return claro.replaceAll('.', '').replace(',', '{,}');
    if (/^\d+\.10$/.test(claro) && /^\s*\^/.test(colado.slice(onde + t.length))) return t; // 2.10^3 pode ser 2·10³: o motor mostra as duas leituras
    if (/^[1-9]\d{0,2}\.\d{3}$/.test(claro) || claro.replace(/\d/g, '').length > 1) return t;
    return t.replaceAll(PONTO_DIGITADO, '{,}');
  });
}

/** 4 [N.m]: entre colchetes de unidade, depois de uma letra, o ponto é o vezes. O colchete de unidade vem depois de um número, de um nome ou de um parêntese; o de vetor, `[v.max; 3]`, não. */
export function dentroDaUnidade({ fora, dentro }: { fora: string; dentro: string }): boolean {
  const u = dentro.replace(/\\(?:mathrm|cdot|:|Omega|mu)(?![A-Za-z])/g, (x) => (x === '\\Omega' ? 'Ω' : ' '));
  return haTermo(fora) && /^[\sA-Za-zµμΩ°{}^\d/-]*[A-Za-zµμΩ][}\s]*(?:\^\{?-?\d\}?)?$/.test(u);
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
  if (/^[\p{L}\d]$/u.test(e.key)) return 'letra';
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

/** Colchete da unidade de um valor ou do resultado pedido. Vetores, índices e células têm a própria navegação. */
export function fimDaUnidade(campo: any): number | null {
  try {
    const m = campo?._mathfield?.model;
    if (!m?.selectionIsCollapsed || campo.mode === 'text') return null;
    const atual = m.at(m.position);
    // No fim do denominador o Tab nativo selecionaria a fração inteira. A próxima tecla a apagaria.
    if (atual?.type === 'leftright' && /^(?:\[|\\lbrack)$/.test(atual.leftDelim) &&
        atual.parent?.type === 'genfrac' && atual.parentBranch === 'below' && !atual.rightSibling &&
        !campo.value.includes('\\placeholder')) return m.offsetOf(atual.parent);
    for (let a = atual?.parent; a?.parent; a = a.parent) {
      if (a.type === 'array') return null;
      if (a.type !== 'leftright' || a.leftDelim === '(') continue;
      if (!/^(?:\[|\\lbrack)$/.test(a.leftDelim) || a.parentBranch === 'subscript') return null;
      const corpo = a.branch('body');
      if (!corpo?.length || corpo.some((x: any) => /^(?:[;,|∣]|\\mid)$/.test(x.value ?? ''))) return null;
      const antes = campo.getValue(0, m.offsetOf(corpo[0]) - 1, 'latex');
      const inicio = antes.replace(/(?:\s|\\[:;,! ])+$/, '');
      const destino = /(?<![=<>!])=$/.test(inicio) && !DEFINE_NO_FIM.test(inicio);
      if (!haTermo(antes) && !destino) return null;
      const fim = m.offsetOf(a);
      return fim > m.position ? fim : null;
    }
  } catch { /* se o modelo ainda não montou, deixa a tecla com o editor */ }
  return null;
}

/** O que a regra precisa do editor: os comandos do MathLive e o LaTeX antes e depois do cursor. */
export interface CampoDeTeclas {
  executeCommand(comando: unknown): unknown;
  antes(): string;
  depois(): string;
  /** O cursor está numa célula de matriz? (as teclas de linha e coluna só valem lá) */
  naMatriz?(): boolean;
  /** Quantos grupos (expoente, denominador, raiz) separam o cursor do parêntese ou do colchete aberto que o contém, com o tipo dele; null se não há nenhum. */
  abertoEmVolta?(): { delimitador: '(' | '[' | null; grupos: number; raiz?: number; indice?: boolean } | null; // `raiz`: os passos para sair da raiz mais próxima; `indice`: o colchete é o do índice, u[1], e o cursor está no fim dele
  /** Quantos grupos (expoente, denominador, raiz) o `=`, o `<`, o `>` e o `;` têm de deixar para trás até a linha da conta, ou até o parêntese que a contém; 0 num subscrito, onde `i=1` vale. */
  gruposAntesDoIgual?(semOMenos?: boolean): number;
  /** O cursor já passou por uma barra da mesma unidade? O caminho até o denominador dela (lugarDaSegundaBarra); null fora disso. */
  segundaBarra?(): LugarDaBarra | null;
  /** Seleciona só a fração imediatamente antes do cursor, se não há seleção. */
  selecionarFracaoAntes?(): void;
  /** Entre colchetes: o que vem antes deles, e o que já há dentro até o cursor. */
  noColchete?(): { fora: string; dentro: string } | null;
  /** O cursor está no fim de um expoente, de um índice, de um denominador ou de uma raiz, sem parêntese aberto ali dentro, e fora de colchetes? O espaço sai dali. */
  espacoSai?(): SaidaDoEspaco | null;
  /** Guarda o lugar do cursor, e volta a ele. */
  lugar?(): unknown;
  irPara?(lugar: unknown): void;
  /** Um ), ] ou | vai fechar: o que ficou preso num expoente ou embaixo de uma fração se anota agora (contaPresa.ts). */
  vaiFechar?(tecla: string): void;
  sairDaUnidade?(): boolean;
  /** O cursor vai para longe com Tab, Home ou End: o que ficou preso se anota antes. */
  vaiSair?(): void;
  /** Os espaços entre o cursor e o termo antes dele; 0 se antes há um sinal ou nada. `deNome`: só se o termo é uma letra. */
  espacosAntes?(deNome: boolean): number;
  /** O que há antes do cursor, para o acento circunflexo. */
  nomeAntes?(): AntesDoAcento;
  /** O cursor está no quadradinho vazio de um expoente ou de um índice? Em qual. */
  noVazio?(): 'superscript' | 'subscript' | null;
  /** Abre o expoente ou o índice do que está antes do cursor, com o quadradinho à vista, como o botão da paleta. */
  abrirLugar?(ramo: 'superscript' | 'subscript'): void;
  /** Tira o expoente ou o índice que ficou vazio. */
  apagarLugar?(): void;
  /** O cursor está num texto (\text)? O pedaço `antes()` do MathLive fecha a chave, então a regra pergunta ao editor. */
  noTexto?(): boolean;
  /** A raiz em que o cursor está já engoliu o ( de sqrt(? `marcar`: engoliu agora. */
  raizComParentese?(marcar: boolean): boolean;
  /** O que se colou, na forma neutra: 1 000 de fora continua sendo mil (espacoDigitado.ts). */
  colou?(neutro: string): void;
}
/** Para chegar ao fim do denominador: quantos expoentes sair e, com o cursor já depois da fração, se é preciso entrar nela. */
export interface LugarDaBarra { sair: number; entrar: boolean }
export interface EstadoDasTeclas {
  /** A tecla de antes foi o & da integral: && é o "e" de outra linguagem, e não duas integrais. */
  eComercial?: boolean;
  /** A tecla espaço levou o cursor para fora, e isso ainda espera a tecla seguinte (resolverSaida). Um item por espaço digitado. */
  saida?: PassoDaSaida[] | null;
  indice: boolean; // índice aberto pelo `.` ou pelo `_`
  /** O espaço que fechou o índice não foi escrito: em x_1 5, ele aparece se vier um algarismo. */
  fechouIndice?: boolean;
  /** c^a veio do acento, com uma letra só antes: se a próxima tecla for outra letra, era câmara, e o acento volta. */
  volta?: { letra: string; espacos: number; indice?: boolean } | null;
  /** A tecla de antes foi o ( que a raiz engoliu. */
  engoliu?: boolean;
  raizes?: number; // quantas raízes a palavra `sqrt(` abriu e nenhum `)` fechou ainda
}
/** O cursor mudou de lugar sem ser pela tecla (clique, colagem, paleta, Desfazer do menu): o que a tecla anterior deixou pendente não vale no lugar novo. */
export function esquecerPendencias(estado: EstadoDasTeclas): void {
  estado.eComercial = estado.fechouIndice = estado.engoliu = false;
  estado.saida = estado.volta = null;
}
export type TeclaDoEvento = { key: string; ctrlKey?: boolean; metaKey?: boolean; shiftKey?: boolean; altKey?: boolean };
/** 'tratada': a regra fez tudo (a tecla não segue); 'seguir': o editor faz o de sempre; 'lista': pedir a lista;
 *  'matriz': abrir o quadro de linhas e colunas (quem abre é o MathField). */
export type FimDaTecla = { tipo: 'tratada' } | { tipo: 'seguir' } | { tipo: 'lista'; modo: 'funcoes' | 'tudo' }
  | { tipo: 'matriz' };

// ---- a segunda barra da unidade ----

/** O que a regra lê de cada átomo do MathLive. */
export interface AtomoDoEditor {
  type?: string; value?: string; parent?: AtomoDoEditor | null; parentBranch?: unknown; leftDelim?: string; leftSibling?: AtomoDoEditor | null;
  branch?(nome: any): readonly AtomoDoEditor[] | undefined;
}
const escritos = (a: AtomoDoEditor, ramo: string) => (a.branch?.(ramo) ?? []).filter((x) => x.type !== 'first' && x.type !== 'space');

/** Na unidade, J/kg/K é J/(kg·K), da esquerda para a direita, como o motor lê: a segunda barra continua o denominador, e não abre fração dentro dele.
 *  Vale só entre colchetes. Matriz (com `;`, com `|` ou de números) e índice, v[i], seguem como sempre. `atomo`: o que está antes do cursor. */
export function lugarDaSegundaBarra(atomo: AtomoDoEditor | null | undefined): LugarDaBarra | null {
  let a = atomo, sair = 0;
  if (!a || a.type === 'first') return null; // grupo vazio, ou o começo dele
  for (; a.parent && a.parentBranch === 'superscript'; a = a.parent) sair++; // m/s^2/K
  const entrar = !sair && a.type === 'genfrac' && a.parentBranch !== 'below'; // saiu da fração com a seta
  const fracao: AtomoDoEditor | null | undefined = entrar ? a : a.parent;
  if (fracao?.type !== 'genfrac' || !entrar && a.parentBranch !== 'below') return null;
  const embaixo = escritos(fracao, 'below'), ultimo = entrar ? embaixo.at(-1) : a;
  if (!embaixo.length || embaixo.some((x) => x.type === 'placeholder') || ultimo?.type === 'mbin' || /^\d$/.test(embaixo[0].value ?? '')) return null;
  let colchete = fracao.parent;
  while (colchete && (colchete.type !== 'leftright' || colchete.leftDelim === '(')) {
    if (colchete.type === 'array') return null;
    colchete = colchete.parent;
  }
  if (!colchete || !/^(?:\[|\\lbrack)$/.test(colchete.leftDelim ?? '') || colchete.parentBranch === 'subscript') return null;
  if (escritos(colchete, 'body').some((x) => /^(?:[;,|∣]|\\mid)$/.test(x.value ?? ''))) return null;
  const antes = colchete.leftSibling; // logo depois de ( ou de ; o motor lê uma matriz
  return antes?.value === ';' || antes?.type === 'first' && colchete.parent?.type === 'leftright' ? null : { sair, entrar };
}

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

// ---- a tecla espaço ----

/** A tecla espaço sai do expoente, da fração, da raiz e do índice? DESLIGADA na 1.1: o espaço é só um espaço, e quem sai é a seta. Ligada, ela sai um nível por vez, e em 1 / d^2 + 1 o + ficava no
 *  denominador: 0,2 em vez de 1,25, sem aviso. Nada mais depende dela: só MathField.svelte a consulta, e as regras abaixo só valem num campo que diga `espacoSai`. */
export const ESPACO_SAI = false;

export type SaidaDoEspaco = 'fracao' | 'outro' | 'indice';
/** `lugar`: onde o cursor estava, para o editor voltar; null se o espaço não saiu de nada. `numero`: ali o último sinal era um algarismo. */
export interface PassoDaSaida { tipo: SaidaDoEspaco | null; lugar: unknown; indice: boolean; numero: boolean }
/** As teclas que confirmam a saída: o sinal, o que fecha um grupo e o que começa outro fator. Qualquer outra desfaz a saída e age lá dentro, como se o espaço não existisse: F / d ^ 2 eleva só o d. */
const CONFIRMA_A_SAIDA = /^[\p{L}+\-−*·⋅×/÷±=≠≡<>≤≥→:;)\]}|(&?√∞∠"]$/u;
const SO_MODIFICA = ['Shift', 'Control', 'Meta', 'Alt', 'AltGraph', 'CapsLock', 'Dead'];

/** A tecla que vem depois do espaço que saiu. Devolve true se ela já foi toda tratada aqui. */
function resolverSaida(campo: CampoDeTeclas, e: TeclaDoEvento, estado: EstadoDasTeclas): boolean {
  const passos = estado.saida, comAtalho = Boolean(e.ctrlKey || e.metaKey || e.altKey);
  if (!passos?.length || SO_MODIFICA.includes(e.key) || e.key === ' ' && !comAtalho) return false;
  const voltar = (p: PassoDaSaida) => {
    if (campo.irPara) campo.irPara(p.lugar); else campo.executeCommand('moveToPreviousChar');
    estado.indice = p.indice;
  };
  const doMenu = (e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && e.key.toLowerCase() === 'z';
  if (doMenu || e.key === 'Backspace' && !comAtalho) { // apaga o último espaço, e o cursor volta para onde estava antes dele
    const p = passos.pop()!;
    campo.executeCommand('deleteBackward');
    if (p.tipo) voltar(p);
    return true;
  }
  estado.saida = null;
  const primeiro = passos[0], casa = /^[\d.,]$/.test(e.key);
  if (comAtalho || e.key.length > 1 && e.key !== 'Delete') return false; // seta, Enter, Tab, Esc: o cursor fica onde está
  if (e.key === '[' && primeiro.tipo === 'outro' && primeiro.numero) return false; // 10^3 [Pa]: a unidade é da potência
  if (CONFIRMA_A_SAIDA.test(e.key)) return false;
  for (let k = passos.length - 1; k >= 0; k--) {
    campo.executeCommand('deleteBackward');
    if (k === 0 && primeiro.tipo === 'indice' && !casa) return false; // v_1 ^2 e v_1 [2]: o nome é v_1, e a tecla vale para ele
    if (passos[k].tipo) voltar(passos[k]);
  }
  // o algarismo leva o espaço junto, e a linha é recusada (espacoDigitado.ts); em 100 [km]/2 [h], a unidade também continua com o espaço dela
  if (casa || e.key === '[') for (let k = 0; k < passos.length; k++) campo.executeCommand(['insert', '\\:']);
  return false;
}

export function teclaNaFormula(campo: CampoDeTeclas, e: TeclaDoEvento, estado: EstadoDasTeclas): FimDaTecla {
  if (e.key === 'Tab' && !e.shiftKey && !e.altKey && !e.ctrlKey && !e.metaKey && campo.sairDaUnidade?.()) return { tipo: 'tratada' };
  if (resolverSaida(campo, e, estado)) return { tipo: 'tratada' };
  if (e.key.length === 1) {
    const segundo = e.key === '&' && estado.eComercial && !campo.noTexto?.();
    estado.eComercial = false;
    if (segundo) {
      campo.executeCommand('undo');
      campo.executeCommand(['insert', '\\&\\&']); // o motor recusa, e a mensagem mostra a conta com a palavra e
      return { tipo: 'tratada' };
    }
  } else if (e.key !== 'Shift') estado.eComercial = false;
  if (estado.volta && !['Shift', 'CapsLock', 'AltGraph', 'Dead'].includes(e.key)) {
    const { letra, espacos, indice } = estado.volta;
    estado.volta = null;
    if (/^\p{L}\p{M}*$/u.test(e.key) && !e.ctrlKey && !e.metaKey && !e.altKey && !campo.noTexto?.()) {
      campo.executeCommand('deleteBackward');
      campo.apagarLugar?.();
      for (let k = 0; k < espacos; k++) campo.executeCommand(['insert', '\\:']);
      if (indice) {
        if (campo.nomeAntes?.() !== 'indice') campo.executeCommand('moveToSubscript');
        campo.executeCommand(['insert', letra]);
        estado.indice = true;
      } else letraComAcento(campo, letra);
    }
  }
  if (e.key.length === 1 ? !['(', ' '].includes(e.key) : e.key !== 'Shift') estado.engoliu = false;
  if (estado.fechouIndice && e.key !== 'Shift') {
    estado.fechouIndice = false;
    if (/^\d$/.test(e.key) && !e.ctrlKey && !e.metaKey && !e.altKey && /\d\}?$/.test(campo.antes())) campo.executeCommand(['insert', '\\:']);
  }
  const semModo = !e.ctrlKey && !e.metaKey && !e.altKey, vazio = semModo ? campo.noVazio?.() ?? null : null;
  if (vazio) {
    // ^^2 é um expoente só: o ^ com o cursor num expoente ainda vazio não abre outro (no ABNT2, quem aperta duas vezes recebe dois)
    if (e.key === (vazio === 'superscript' ? '^' : '_') || e.key === ' ') return { tipo: 'tratada' }; // e o espaço de quem escreve ^ espaço 2
    if (['Backspace', 'Delete', '^', '_'].includes(e.key)) {
      campo.apagarLugar?.();
      estado.indice = false;
      if (e.key.length > 1) return { tipo: 'tratada' };
    }
  }
  if (estado.indice) {
    const t = teclaNoIndice(e);
    if (t === 'letra') { campo.executeCommand(['insert', e.key]); return { tipo: 'tratada' }; }
    if (t !== 'nada' || ['Escape', 'Enter', 'Tab'].includes(e.key) || e.key.startsWith('Arrow')) estado.indice = false;
    const lugar = t === 'sair' ? campo.lugar?.() ?? null : null;
    if (t === 'sair' || t === 'sair-e-seguir') campo.executeCommand('moveAfterParent');
    if (t === 'sair' && !campo.espacoSai) { estado.fechouIndice = true; return { tipo: 'tratada' }; }
    if (t === 'sair') { estado.saida = [{ tipo: 'indice', lugar, indice: true, numero: /\d\}*$/.test(campo.antes()) }]; return { tipo: 'seguir' }; }
  }
  // o espaço sai do expoente, do índice, da raiz e do denominador, um nível por vez, como a seta para a direita: x^2 +1 é x² + 1. O espaço também se escreve, e assim `x^2 e y>1` continua com o e lógico
  if (semModo && e.key === ' ' && !campo.noTexto?.()) {
    const de = campo.espacoSai?.() ?? null;
    if (de || estado.saida?.length) {
      (estado.saida ??= []).push({ tipo: de, lugar: de ? campo.lugar?.() ?? null : null, indice: false, numero: /\d\}*$/.test(campo.antes()) });
      if (de) campo.executeCommand('moveAfterParent');
      return { tipo: 'seguir' };
    }
  }
  // 1 / 2, x ^ 2, 3 ! e v _ 1: a barra, o expoente, o fatorial e o índice são do que está antes do espaço. Sem isto, 1 / 2 ficava com um 1 solto e uma fração sem o número de cima
  if (semModo && !vazio && ['/', '^', '_', '!', '%', '°', 'º'].includes(e.key) && !campo.noTexto?.()) {
    for (let k = campo.espacosAntes?.(e.key === '_') ?? 0; k > 0; k--) campo.executeCommand('deleteBackward');
  }
  // ² e ³ têm tecla no ABNT2 (AltGr). O editor abria o expoente e ficava dentro dele: em v²/2, a barra ia parar lá
  if (EXPOENTES[e.key] && !campo.noTexto?.()) {
    campo.executeCommand('moveToSuperscript');
    campo.executeCommand(['insert', EXPOENTES[e.key]]);
    campo.executeCommand('moveAfterParent');
    return { tipo: 'tratada' };
  }
  const solta = !e.ctrlKey && !e.metaKey && !e.altKey;
  if (solta && e.key === '^' && campo.abrirLugar && !campo.noTexto?.()) {
    campo.abrirLugar('superscript');
    return { tipo: 'tratada' };
  }
  // `sqrt(`: o parêntese é o da função, e o que ele fecha é a raiz: em `sqrt(2)+1`, o 1 fica fora
  if (solta && e.key === '(' && /\\sqrt(?:\[[^\]]*\])?\{(?:\\placeholder\{\}\}?)?$/.test(campo.antes()) && !(campo.raizComParentese?.(false) ?? estado.engoliu)) {
    campo.raizComParentese?.(true);
    estado.engoliu = true; // o próximo ( já é da conta: sqrt((1+3)*4)
    estado.raizes = (estado.raizes ?? 0) + 1;
    return { tipo: 'tratada' };
  }
  if (solta && (e.key === ')' || e.key === ']' || e.key === '|')) {
    campo.vaiFechar?.(e.key);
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
      // u[1]+u[2]: o ] do índice sai do colchete e do subscrito, e a conta continua na linha. Em v[w[1]], cada ] fecha um
      if (fecha && volta.indice) {
        campo.executeCommand('moveAfterParent');
        campo.executeCommand('moveAfterParent');
        return { tipo: 'tratada' };
      }
      // entre colchetes, a barra separa as linhas da matriz: `[1; 2 | 3; 4]`
      if (e.key === '|' && volta.delimitador === '[') {
        for (let k = 0; k < volta.grupos; k++) campo.executeCommand('moveAfterParent');
        campo.executeCommand(['insert', '\\mid ']);
        return { tipo: 'tratada' };
      }
    }
  }
  if (solta && e.key === '/' && !campo.noTexto?.()) {
    const lugar = campo.segundaBarra?.();
    if (lugar) {
      for (let k = 0; k < lugar.sair; k++) campo.executeCommand('moveAfterParent');
      if (lugar.entrar) campo.executeCommand('moveToPreviousChar');
      campo.executeCommand(['insert', '\\cdot ']);
      return { tipo: 'tratada' };
    }
    // O MathLive usa a seleção como numerador, mas não pega uma fração por conta própria.
    campo.selecionarFracaoAntes?.();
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
  if (solta && ['=', '<', '>', ';'].includes(e.key) && !campo.noTexto?.() && !/(?:[<>=-]|(?<!\\):|\\(?:lt|gt|le|ge|ne))\s*$/.test(campo.antes())) {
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
  if (a.tipo === 'inserir') {
    campo.executeCommand(['insert', a.latex, { selectionMode: 'placeholder' }]);
    estado.eComercial = e.key === '&';
  }
  else if (a.tipo === 'grega') {
    const nova = trocaGrega(campo.antes());
    if (nova !== null) { campo.executeCommand('deleteBackward'); campo.executeCommand(['insert', nova]); }
  } else if (a.tipo === 'ponto' || a.tipo === 'indice') {
    if (a.tipo === 'ponto' && dentroDaUnidade(campo.noColchete?.() ?? { fora: '', dentro: '' })) { campo.executeCommand(['insert', '\\cdot ']); return { tipo: 'tratada' }; }
    const o = acaoDoPonto(campo.antes());
    if (o === null) return { tipo: 'seguir' };
    if (o === 'faixa' && a.tipo === 'ponto') {
      campo.executeCommand('deleteBackward');
      campo.executeCommand(['insert', '\\ldots ']);
    } else if ((o === 'virgula' || o === 'faixa') && a.tipo === 'ponto') campo.executeCommand(['insert', PONTO_DIGITADO]);
    else { if (campo.abrirLugar) campo.abrirLugar('subscript'); else campo.executeCommand('moveToSubscript'); estado.indice = true; }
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

const EXPOENTES: Record<string, string> = { '¹': '1', '²': '2', '³': '3' };

/** Um caractere ou uma operação do editor. A colagem é um bloco, inclusive quando contém quebras. */
export type OperacaoFormula = string | { comando: string; naMatriz?: string } | { colar: string };
export type EntradaFormula = string | OperacaoFormula[];

// Uma instância pertence a uma entrada em edição de uma única região. Não é
// preciso redesenhar a folha a cada tecla enquanto o editor está recebendo foco.
export class FilaFormula {
  readonly passos: OperacaoFormula[];
  private resolver!: () => void;
  concluida = new Promise<void>(ok => { this.resolver = ok; });
  /** O editor já recebeu alguma tecla desta fila, e ela continua aberta porque o foco ainda não chegou. */
  entregou = false;
  /** O mesmo, no campo de letras: a entrega seguinte continua de onde o cursor ficou. */
  entregouNoTexto = false;
  /** Quem ficou com o foco quando a linha anterior acabou: a que nasce das teclas dela não o toma. */
  static focoDeOutro: unknown = null;
  readonly focoDeOutro = FilaFormula.focoDeOutro;

  constructor(inicio: EntradaFormula = '') { this.passos = [...inicio]; }
  /** Enquanto o foco não chega, Enter e Esc precisam decidir o destino antes do próximo evento. */
  entregarFim?: () => void;
  concluir() { this.entregarFim = undefined; this.resolver(); }
  /** Tira o que está guardado, para entregar ao editor. O que se digitar depois continua a entrar nesta mesma fila, na ordem. */
  tirar(): OperacaoFormula[] {
    this.entregou = true;
    const passos = this.passos.splice(0);
    this.resolver();
    this.concluida = new Promise<void>(ok => { this.resolver = ok; });
    return passos;
  }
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
  // O cursor pode entrar numa célula por uma seta que ainda está na fila.
  // Guardar o atalho da tabela e decidir no editor, depois da seta.
  if (e.shiftKey || e.altKey) {
    const acao = atalhoDoEventoNaFormula(e)?.acao;
    if (acao?.tipo === 'celula') {
      const fora = e.key === 'Delete' ? 'deleteForward' : e.key === 'Backspace' ? 'deleteBackward' : '';
      return { comando: fora, naMatriz: acao.comando };
    }
  }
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
  if (e.key === 'Tab') return { comando: e.shiftKey ? 'moveToPreviousGroup' : 'moveToNextGroup' }; // o que o editor faz com ela
  if (e.key === 'Enter') return '\n';
  if (e.key === 'Escape') return '\u001b';
  return [...e.key].length === 1 ? e.key : null;
}

/** `separador`: o que as teclas `,` e `;` escrevem onde a vírgula separa argumentos (naTela.ts); `neutro`: o texto colado, do idioma para a forma do arquivo. */
/** Antes do cursor (na forma neutra) há o que elevar: um número, um nome, um parêntese, um colchete ou uma unidade? */
export function haTermo(antes: string): boolean {
  const a = antes.replace(/(?:\s|\\[:;,! ])+$/, '');
  if (/\\operatorname\{(?:\\mathrm\{)?(?:e|ou|xor|and|or|n[ãa]o|not)\}+$/.test(a)) return false; // x > 2 e ângulo > 3
  if (!a || /\{[,;.:]\}$|\\mathord\{,\}$|\\placeholder\{[^{}]*\}$/.test(a)) return false;
  const comando = /\\([A-Za-z]+)$/.exec(a);
  return comando ? LETRAS_GREGAS.includes(comando[1]) || /^(?:infty|rbrack|rbrace|rparen|rvert|rangle|degree|prime|hbar|ell|imaginaryI|exponentialE|[A-Z][a-z]+)$/.test(comando[1])
    : /[\p{L}\p{N}}\])!°%'"²³¹]$|\\right[|.]$/u.test(a);
}
/** A letra sem o circunflexo: â é a. null, se não é letra com esse acento. */
export const semCircunflexo = (texto: string): string | null => /^(\p{L})\u0302$/u.exec(texto.normalize('NFD'))?.[1] ?? null;

/** O que há antes do cursor, para o circunflexo: 'palavra' (duas letras ou mais, como o dist de distância), 'letra' (uma só) ou 'termo' (número, x_1, R2, parêntese, unidade) ou 'indice' (dentro de um índice só com letras: em V_max^a eleva o nome, e em F_distância é o acento). */
export type AntesDoAcento = 'palavra' | 'letra' | 'termo' | 'indice';
export function classeDoNome(antes: string): AntesDoAcento {
  const m = /(\\|[_.])?([\p{L}\p{N}]+)$/u.exec(antes.normalize('NFC').replace(/(?:\s|\\[:;,! ])+$/, ''));
  if (!m || m[1]) return 'termo';
  const nome = m[2].replace(/^\p{N}+/u, ''); // em 2c, o 2 multiplica
  return !nome || /\p{N}$/u.test(nome) ? 'termo' : nome.length === 1 ? 'letra' : 'palavra';
}
/** O acento circunflexo do teclado brasileiro espera a letra seguinte, e 2^a chegava como 2â: outro nome, sem aviso. Com um número, uma letra sozinha, um parêntese, um colchete ou uma unidade antes do
 *  cursor (`antes`, na forma neutra), ele é o expoente, e a letra vai dentro; depois de duas letras, é o acento da palavra: distância. Devolve a letra sem o acento; null: é a letra acentuada mesmo.
 *  Os outros acentos não mudam. */
export function letraDoExpoente(texto: string, antes: string, classe: AntesDoAcento = classeDoNome(antes)): string | null {
  const letra = semCircunflexo(texto);
  return letra && classe !== 'palavra' && haTermo(antes) ? letra : null;
}

const COM_ACENTO = /^(?![\x00-\x7fµΩμ])\p{L}\p{M}*$/u;
/** á, ç, ó: a letra como ela é. O editor procura a tecla que a escreve em outro país, e o ó, que lá é Alt+O, virava ∅: código virava c∅digo. Depois de sec, a letra acentuada diz que era palavra: secância. */
function letraComAcento(campo: CampoDeTeclas, letra: string) {
  const comando = /\\([A-Za-z]+)$/.exec(campo.antes())?.[1], letras = comando ? letrasDeVolta(comando + letra) : '';
  if (letras) { campo.executeCommand('deleteBackward'); for (const c of comando!) campo.executeCommand(['insert', c]); }
  campo.executeCommand(['typedText', letra]);
}

export interface EscritaDoIdioma { separador: string; neutro(texto: string): string }
const VAI_LONGE = /^moveTo(?:Next|Previous)Group$|^moveToMathfield/; // Tab, Home e End
export function digitarNaFormula(campo: CampoDeTeclas, entrada: EntradaFormula, estado: EstadoDasTeclas, escrita?: EscritaDoIdioma): FimDaTecla | undefined {
  let ultima: FimDaTecla | undefined;
  for (const passo of entrada) {
    const antes = typeof passo === 'string' && semCircunflexo(passo) && !campo.noTexto?.() ? campo.antes() : null, classe = antes === null ? 'termo' : campo.nomeAntes?.() ?? classeDoNome(antes);
    const elevada = antes === null ? null : letraDoExpoente(passo as string, antes, classe);
    if (elevada) {
      const espacos = classe === 'letra' ? campo.espacosAntes?.(true) ?? 0 : 0;
      ultima = digitarNaFormula(campo, ['^', elevada], estado, escrita);
      if (classe === 'letra' || classe === 'indice') estado.volta = { letra: passo as string, espacos, indice: classe === 'indice' };
      continue;
    }
    if (typeof passo === 'string') {
      const separa = !!escrita && (passo === ',' || passo === ';') && !campo.noTexto?.();
      const fim = ultima = teclaNaFormula(campo, { key: separa ? ';' : passo }, estado);
      if (separa && fim.tipo === 'seguir') { campo.executeCommand(['typedText', passo === ';' ? ';' : escrita!.separador, { simulateKeystroke: true }]); continue; } // o `;` continua à vista: max(1,5;2) tem duas leituras
      // como a tecla de verdade: a `/` monta a fração e o `^` sobe, também em quem digita antes de o editor abrir
      if (fim.tipo === 'seguir') { if (COM_ACENTO.test(passo)) letraComAcento(campo, passo); else campo.executeCommand(['typedText', passo, { simulateKeystroke: true }]); }
    } else {
      estado.indice = false;
      if ('comando' in passo) {
        const comando = passo.naMatriz && campo.naMatriz?.() ? passo.naMatriz : passo.comando;
        if (comando === 'moveToNextGroup' && campo.sairDaUnidade?.()) continue;
        if (VAI_LONGE.test(comando) || passo.naMatriz && comando === passo.naMatriz) campo.vaiSair?.();
        if (comando) campo.executeCommand(comando);
      }
      else {
        const colado = colagemNaFormula(escrita ? escrita.neutro(passo.colar) : passo.colar, !campo.antes().trim() && !campo.depois().trim(), /^$|(?:=|\\coloneq)$/.test(campo.antes().trim()));
        campo.colou?.(colado);
        campo.executeCommand(['insert', colado, { insertionMode: 'replaceSelection', selectionMode: 'after', format: 'latex' }]);
      }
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
