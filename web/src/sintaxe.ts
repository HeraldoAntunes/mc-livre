// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A fórmula no idioma da tela. O arquivo, o motor e o agente usam sempre a forma neutra (vírgula decimal, ";" entre
// argumentos, nome oficial da função); só a tela mostra e recebe a do idioma. A conversão acontece aqui e em nenhum outro
// lugar: `...ParaTela` na hora de mostrar, `...ParaNeutro` na hora de guardar. Há duas escritas: o LaTeX do editor e o
// texto linear (as linhas do gráfico e os campos). O português não passa por conversão nenhuma.
//
// Não se toca em texto entre aspas, em unidade (só no número do expoente) nem em subscrito de nome (v_{max}). Só se troca
// nome de função logo antes do parêntese. A função que a folha define vence a pronta de mesmo nome, como no motor; uma
// variável com nome de função não esconde a função (soma := soma(v) vale). Funções puras; testes em testes/sintaxe.test.mjs.
import IDIOMAS from '../../idiomas/idiomas.json' with { type: 'json' };
import FUNCOES from '../../idiomas/funcoes.json' with { type: 'json' };
import { sinais, comoNoArquivo, contagemEmGrupos } from './notacao.ts';
import GRAFICO from '../../idiomas/grafico.json' with { type: 'json' };

export type Idioma = keyof typeof IDIOMAS.idiomas;
/** Os nomes das FUNÇÕES que a folha define, f(x) := ..., e não os das variáveis. */
export type Usuario = ReadonlySet<string>;
type Escrita = 'latex' | 'linear';
type Sentido = 'tela' | 'neutro';

const NINGUEM: Usuario = new Set();
/** As funções que o LaTeX tem como comando próprio (motor/mc_motor/escrita.py, COMANDOS); as outras vão em \operatorname. */
const COMANDOS = new Set(['sin', 'cos', 'tan', 'cot', 'sec', 'csc', 'sinh', 'cosh', 'tanh', 'coth', 'ln', 'log', 'exp', 'arcsin', 'arccos', 'arctan', 'max', 'min']);
/** Comandos que são um valor (uma letra grega, ∞, o grau); os outros ligam valores ou abrem alguma coisa. */
const VALOR = /^(?:alpha|beta|gamma|delta|(?:var)?epsilon|zeta|eta|(?:var)?theta|iota|kappa|lambda|mu|nu|xi|pi|rho|sigma|tau|upsilon|(?:var)?phi|chi|psi|omega|Gamma|Delta|Theta|Lambda|Xi|Pi|Sigma|Phi|Psi|Omega|hbar|infty|degree|%)$/;
/** Comandos que não mudam o que havia antes: espaço e tamanho de parêntese. */
const NEUTRO = /^(?:[,:;! ]|quad|qquad|thinspace|medspace|thickspace|left|right|bigl|bigr|Bigl|Bigr)$/;

interface Regras {
  decimal: string; argumento: string;
  /** nome neutro (o oficial ou um apelido em português) -> nome na tela. */
  mostrar: Map<string, string>;
  /** nome na tela -> nome oficial. */
  guardar: Map<string, string>;
  logicoMostrar: Map<string, string>; logicoGuardar: Map<string, string>;
}
interface Contexto { r: Regras; para: Sentido; usuario: Usuario; nivel?: number }
const prontas = new Map<Idioma, Regras | null>();

/** As trocas de um idioma, ou null quando a tela já é a forma neutra (o português). */
function regras(idioma: Idioma): Regras | null {
  const ja = prontas.get(idioma);
  if (ja !== undefined) return ja;
  let r: Regras | null = null;
  if (!comoNoArquivo(idioma)) {
    const { decimal, argumento } = sinais(idioma), nomes = idioma !== IDIOMAS.padrao; // português com ponto decimal: só os sinais mudam
    r = { decimal, argumento, mostrar: new Map(), guardar: new Map(), logicoMostrar: new Map(), logicoGuardar: new Map() };
    if (nomes) for (const [oficial, f] of Object.entries(FUNCOES.funcoes) as [string, Record<string, any>][]) {
      const nome: string = f[idioma];
      for (const n of [oficial, ...f.apelidos_em_portugues]) if (n !== nome) r.mostrar.set(n, nome);
      if (nome !== oficial) r.guardar.set(nome, oficial);
    }
    if (nomes) for (const [oficial, l] of Object.entries(FUNCOES.logicos) as [string, Record<string, string>][]) {
      if (l[idioma] === oficial) continue;
      r.logicoMostrar.set(oficial, l[idioma]); r.logicoGuardar.set(l[idioma], oficial);
    }
  }
  prontas.set(idioma, r);
  return r;
}

/** O nome trocado, ou o mesmo. Não se troca o nome de uma função da folha, nem por um que seja o de uma função da folha: a conta passaria a ser
 *  outra. Nesse caso fica o nome escrito, que o motor lê como a pronta (mean) ou recusa (trace), e nunca calcula errado. */
function trocarNome(nome: string, c: Contexto): string {
  if (c.usuario.has(nome)) return nome;
  const novo = (c.para === 'tela' ? c.r.mostrar : c.r.guardar).get(nome);
  return novo === undefined || c.usuario.has(novo) ? nome : novo;
}
const logico = (palavra: string, c: Contexto) => (c.para === 'tela' ? c.r.logicoMostrar : c.r.logicoGuardar).get(palavra);

/** O número na escrita do destino. No LaTeX neutro a vírgula vai entre chaves, `4{,}7`; numa unidade, não: o motor lê
 *  m^{0,5}. O milhar com ponto, 1.234,56, que o neutro aceita, sai sem separador. */
function trocarNumero(t: string, c: Contexto, virgula: string): string {
  const { decimal } = c.r;
  if (decimal === ',') return t;
  if (c.para === 'neutro') return t.replace('.', virgula);
  const limpo = t.replace(/\\mathord\{,\}/g, '.').replace(/\{,\}/g, ',');
  const semMilhar = /^[1-9]\d{0,2}(?:(?:\.\d{3})+,\d+|(?:\.\d{3}){2,})$/.test(limpo) ? limpo.replace(/\./g, '') : limpo;
  return semMilhar.replace(/,/g, decimal);
}

/** Onde fecha a chave aberta em `i` (a posição depois dela). A chave escapada, \{, não conta. */
function fimDaChave(t: string, i: number): number {
  for (let j = i, nivel = 0; j < t.length; j++) {
    if (t[j] === '\\') { j++; continue; }
    if (t[j] === '{') nivel++; else if (t[j] === '}' && --nivel === 0) return j + 1;
  }
  return t.length;
}
/** Onde acaba o texto que começa em `i`: "..." (com \" dentro) ou \text{...}. `i` se não há texto ali. */
function fimDoTexto(t: string, i: number): number {
  if (t[i] === '"') {
    for (let j = i + 1; j < t.length; j++) { if (t[j] === '\\') j++; else if (t[j] === '"') return j + 1; }
    return t.length;
  }
  const m = t[i] === '\\' ? /^\\text\s*\{/.exec(t.slice(i, i + 12)) : null;
  return m ? fimDaChave(t, i + m[0].length - 1) : i;
}
/** O texto com o que está entre aspas trocado por espaços: os sinais de dentro não contam. */
function semTextos(t: string): string {
  let saida = '';
  for (let i = 0; i < t.length;) { const f = fimDoTexto(t, i); if (f > i) { saida += ' '.repeat(f - i); i = f; } else saida += t[i++]; }
  return saida;
}

const ABRE = /\\left\s*(?:\[|\\lbrack(?![a-zA-Z]))|\\lbrack(?![a-zA-Z])|\[/y;
const FECHA = /\\right\s*(?:\]|\\rbrack(?![a-zA-Z]))|\\rbrack(?![a-zA-Z])|\]/y;
/** O colchete aberto em `i`: [onde começa o de dentro, onde ele acaba, onde fica o que vem depois], ou null. */
function colchete(t: string, i: number): [number, number, number] | null {
  ABRE.lastIndex = i;
  const a = ABRE.exec(t);
  if (!a) return null;
  const inicio = i + a[0].length;
  for (let j = inicio, nivel = 1; j < t.length;) {
    const texto = fimDoTexto(t, j);
    if (texto > j) { j = texto; continue; }
    FECHA.lastIndex = ABRE.lastIndex = j;
    const f = FECHA.exec(t);
    if (f) { if (--nivel === 0) return [inicio, j, j + f[0].length]; j += f[0].length; continue; }
    const b = ABRE.exec(t);
    if (b) { nivel++; j += b[0].length; } else j += t[j] === '\\' ? 2 : 1;
  }
  return null;
}

/** O que está entre colchetes é matriz escrita à mão ou unidade? A unidade não tem separador nem texto. Na forma neutra a vírgula entre algarismos é
 *  a decimal do expoente; onde a vírgula separa, [1,5] é uma matriz de dois elementos. */
function ehMatriz(dentro: string, c: Contexto): boolean {
  const t = semTextos(dentro).replace(/\\[,;:! ]/g, '').replace(/(?:\\mathord)?\{,\}/g, '');
  if (/[;|]|\\(?:mid|vert)(?![a-zA-Z])/.test(t) || t.trim() === '' && dentro.trim() !== '') return true;
  return (c.para === 'neutro' && c.r.argumento === ',' ? t : t.replace(/\d,\d/g, '')).includes(',');
}

/** Numa unidade só muda o número do expoente, m^0,5. */
function unidade(t: string, c: Contexto): string {
  if (c.r.decimal === ',') return t;
  return t.replace(c.para === 'tela' ? /\d+(?:(?:\\mathord)?\{,\}|,)\d+/g : /\d+\.\d+/g, (n) => trocarNumero(n, c, ','));
}

/** A função que esta fórmula define, f(x) := ..., ou null. Os parâmetros e as variáveis não escondem função nenhuma. */
function definida(t: string, escrita: Escrita): string | null {
  const limpo = semTextos(t), k = limpo.search(/:=|\\coloneqq?(?![a-zA-Z])/);
  if (k < 0) return null;
  const esquerda = limpo.slice(0, k).trim();
  if (escrita === 'linear') return /^(\p{L}[\p{L}\p{N}_{}]*)\s*\([^()]*\)$/u.exec(esquerda)?.[1] ?? null;
  const m = /^(?:\\operatorname\s*\{\s*(\p{L}[\p{L}\p{N}]*)\s*\}|\\([a-zA-Z]+)|(\p{L}+))\s*(?:\\left\s*)?\((?:(?!\\right|\)).)*(?:\\right\s*)?\)$/su.exec(esquerda);
  return m ? m[1] ?? m[2] ?? m[3] : null;
}

function escreverNome(nome: string, seguinte: string): string {
  if (!COMANDOS.has(nome)) return `\\operatorname{${nome}}`;
  return `\\${nome}${/^\p{L}/u.test(seguinte) ? ' ' : ''}`;
}

const PALAVRA = /\\operatorname\s*\{\s*(?:\\mathrm\s*\{\s*(\p{L}[\p{L}\p{N}]*)\s*\}\s*|(\p{L}[\p{L}\p{N}]*)\s*)\}/uy;
const TEXTO_SIMPLES = /\\text\s*\{\s*(\p{L}+)\s*\}/uy;
const LETRAS = /\p{L}{2,}(?=\s*(?:\\left\s*)?\()/uy;
const COMANDO = /\\(?:[a-zA-Z]+|.)/sy;
const NUM_NEUTRO = /\d+(?:(?:(?:\\mathord)?\{,\}|,|\.(?!\.))\d+)*/y;
const NUM_PONTO = /\d+(?:\.\d+)?/y;
/** O nome é de função quando o parêntese vem logo depois. Sem ele, é uma variável: para o motor, media^2(x) é media² vezes x. */
const CHAMADA = /^\s*(?:\\left\s*)?\(/;
const RETO = /^\\(?:mathrm|mathit)\s*\{/;
/** 1,234.50 fora de função, colchete e parêntese: com a vírgula de três em três e o ponto depois, há uma leitura só, e o milhar sai. O espelho de 1.234,50, que o português sempre leu. Numa
 *  lista, max(1,234.50, 2) também podem ser três valores, e a dúvida fica. 1,234 sozinho, 1,23.4, o expoente, o índice e a faixa 1,234.5..2000 não entram aqui. */
const MILHAR_CLARO = /[1-9]\d{0,2}(?:,\d{3})+\.\d+(?![\d.,]|\s*(?:…|\\(?:ldots|dots|cdots|dotsc)(?![a-zA-Z])))/y;
function milharClaro(t: string, i: number, nivel: number, c: Contexto): string | null {
  if (nivel || c.para !== 'neutro' || c.r.argumento !== ',' || /[\d.,\p{L}_^{]/u.test(t[i - 1] ?? '')) return null;
  MILHAR_CLARO.lastIndex = i;
  return MILHAR_CLARO.exec(t)?.[0] ?? null;
}
const numero = (c: Contexto) => (c.para === 'tela' || c.r.decimal === ',' ? NUM_NEUTRO : NUM_PONTO);

/** Onde a vírgula separa argumentos, 1,000 e 999,999 dentro de função ou de matriz têm duas leituras: um número com milhar, ou dois valores. Colado assim, o separador vai para a forma
 *  neutra como {;}, que o motor não lê, e a tela diz por quê (avisoDaVirgula). O `;` do arquivo, que não tem dúvida, aparece com um espaço: max(1, 200). */
export const COLADO = '{;}';
// a barra parte o grupo sem tirar a dúvida: 4,115/2,263 fica 4,\frac{115}{2},263
const EMBAIXO = String.raw`\\frac(?:\{[^{}]*\}|\d)(?:\{[1-9]\d{0,2}\}|[1-9])`;
const DUVIDA_ANTES = new RegExp(String.raw`(?:(?<![\d.,}])[1-9]\d{0,2}|${EMBAIXO})$`), DUVIDA_NO_MEIO = new RegExp(String.raw`(?:(?<![\d.,}])[1-9]\d{0,2}|[,}]\d{3}|${EMBAIXO})$`), DUVIDA_DEPOIS = /^(?:\\frac\s*\{)?\d{3}(?!\d)/;
const deixaDuvida = (antes: string, depois: string, c: Contexto) => c.r.argumento === ',' && DUVIDA_DEPOIS.test(depois) && (c.para === 'neutro' ? DUVIDA_NO_MEIO : DUVIDA_ANTES).test(antes);

/** max(1,5;2), onde o ponto é o decimal: quem usa o `;` para separar pode ter escrito 1,5 com a vírgula de casa, e a conta saía com três valores. Numa lista (função, colchete, matriz) com
 *  um `;` digitado, a vírgula colada entre dois inteiros tem duas leituras, e vai para a forma neutra como COLADO. 1, 5 com espaço, 1.5 e a lista só de vírgulas não têm dúvida. */
const INTEIRO_ANTES = /(?:(?<![\d.,}\p{L}_^])\d+|\\frac\s*(?:\{[^{}]*\}|\d)(?:\{\d+\}|\d))$/u, INTEIRO_DEPOIS = /^(?:\\frac\s*(?:\{\d+\}|\d)|\d+(?![\d.,]))/;
const LISTA = /\\(?:lbrack|rbrack)(?![a-zA-Z])|\\.|\{;\}|[()[\]{}]/gs;
/** Na lista em que está a posição `i`, há um pedaço que passa em `serve`? O que está dentro de outro parêntese ou colchete é de outra lista. */
function naLista(t: string, i: number, serve: (t: string, j: number) => boolean): boolean {
  const limpo = semTextos(t); let inicio = 0;
  const pilha: number[] = []; let fim = limpo.length;
  LISTA.lastIndex = 0;
  for (let m = LISTA.exec(limpo); m; m = LISTA.exec(limpo)) {
    const abre = /^(?:[([{]|\\lbrack)$/.test(m[0]), fecha = /^(?:[)\]}]|\\rbrack)$/.test(m[0]);
    if (abre) { if (m.index < i) pilha.push(m.index + m[0].length); else { const f = fechaDe(limpo, m.index); LISTA.lastIndex = Math.max(f, m.index + 1); } }
    else if (fecha) { if (m.index < i) pilha.pop(); else { fim = m.index; break; } }
  }
  inicio = pilha.at(-1) ?? 0;
  for (let j = inicio, n = 0; j < fim; j++) {
    if (limpo.startsWith(COLADO, j)) { if (n === 0 && serve(limpo, j)) return true; j += 2; continue; }
    if (limpo[j] === '\\') { const c = /^\\(?:lbrack|rbrack)(?![a-zA-Z])/.exec(limpo.slice(j)); if (c) { n += c[0] === '\\lbrack' ? 1 : -1; j += c[0].length - 1; } else j++; continue; }
    if ('([{'.includes(limpo[j])) n++; else if (')]}'.includes(limpo[j])) n--;
    else if (n === 0 && serve(limpo, j)) return true;
  }
  return false;
}
function fechaDe(t: string, i: number): number {
  for (let j = i, n = 0; j < t.length; j++) {
    if (t.startsWith(COLADO, j)) { j += 2; continue; }
    if (t[j] === '\\') { const c = /^\\(?:lbrack|rbrack)(?![a-zA-Z])/.exec(t.slice(j)); if (c) { n += c[0] === '\\lbrack' ? 1 : -1; j += c[0].length - 1; if (!n) return j + 1; } else j++; continue; }
    if ('([{'.includes(t[j])) n++; else if (')]}'.includes(t[j]) && --n === 0) return j + 1;
  }
  return t.length;
}
const inteiros = (t: string, j: number, sinal: string): boolean => INTEIRO_ANTES.test(t.slice(0, j)) && INTEIRO_DEPOIS.test(t.slice(j + sinal.length));
/** Da tela para a forma neutra: a vírgula em `i` pode ser a decimal? */
const virgulaDeCasa = (t: string, i: number, c: Contexto): boolean => c.r.argumento === ',' && inteiros(t, i, ',') && naLista(t, i, (x, j) => x[j] === ';');
/** Da forma neutra para a tela: nessa lista o `;` aparece como `;`, para a dúvida continuar à vista e voltar igual. */
const listaComDuvida = (t: string, i: number, c: Contexto): boolean => c.r.argumento === ',' && t.includes(COLADO) && naLista(t, i, (x, j) => x.startsWith(COLADO, j) && inteiros(x, j, COLADO) && !DUVIDA_DEPOIS.test(x.slice(j + 3)));

/** number("1,000"): dentro das aspas o motor lê a vírgula como decimal, e quem escreve 1.5 quis dizer mil. O texto que não vai direto para number() é da pessoa e não muda. */
const PARA_NUMERO = /(?<![A-Za-z])n[uú]mero\}?\s*(?:\\left)?\($/, TEXTO_COM_MILHAR = /^((?:\\text\s*\{\s*(?:''|``|["“”])|")\s*[-+−]?)([1-9]\d{0,2}(?:,\d{3})+)(?!\d)/;
function textoDeNumero(texto: string, antes: string, c: Contexto): string {
  if (c.r.argumento !== ',') return texto;
  if (c.para === 'tela') return texto.replaceAll(COLADO, ',');
  return PARA_NUMERO.test(antes) ? texto.replace(TEXTO_COM_MILHAR, (_t, a: string, n: string) => a + n.replaceAll(',', COLADO)) : texto;
}
/** Os sinais de dúvida que a leitura pôs, de volta ao que a folha guardava: abrir uma folha nunca muda uma conta. */
export const semColado = (t: string): string => t.replace(/\\text\s*\{[^{}]*(?:\{;\}[^{}]*)*\}|"[^"]*"/g, (x) => x.replaceAll(COLADO, ',')).replaceAll(COLADO, ';');

function latex(t: string, c: Contexto): string {
  let nivel = c.nivel ?? 0; // dentro de quantos parênteses e colchetes
  let saida = '', i = 0, comLimites = false;
  let valor = false; // o que veio antes é um valor? Só aí o \operatorname{e} é o "e" lógico; no lugar de um valor, é o número de Euler
  let comando = ''; // o comando logo antes, para saber se as letras seguintes continuam um nome (\Delta mean) ou se | fecha
  const ler = (re: RegExp) => { re.lastIndex = i; return re.exec(t); };
  const por = (texto: string, fim: number, ehValor: boolean) => { saida += texto; i = fim; valor = ehValor; comando = ''; comLimites = false; };
  while (i < t.length) {
    const s = t[i];
    let m: RegExpExecArray | null;
    if (s === '\\') {
      if ((m = ler(TEXTO_SIMPLES)) || (m = ler(PALAVRA))) { // \operatorname{se}, \operatorname{e}; \text{e} é o mesmo "e"
        const palavra = m[1] ?? m[2], fim = i + m[0].length, l = logico(palavra, c);
        if (l && (valor || palavra === 'não' || c.para === 'neutro')) { por(`\\operatorname{${l}}`, fim, false); continue; }
        if (palavra === 'xor' && valor) { por(m[0], fim, false); continue; }
        const novo = m[0].startsWith('\\text') || !CHAMADA.test(t.slice(fim)) ? palavra : trocarNome(palavra, c);
        por(novo === palavra ? m[0] : escreverNome(novo, t.slice(fim)), fim, true); continue;
      }
      const texto = fimDoTexto(t, i);
      if (texto > i) { por(textoDeNumero(t.slice(i, texto), saida, c), texto, true); continue; }
      if ((m = RETO.exec(t.slice(i, i + 14)))) { const fim = fimDaChave(t, i + m[0].length - 1); por(t.slice(i, fim), fim, true); continue; }
    }
    const q = s === '[' || s === '\\' ? colchete(t, i) : null;
    if (q && comando !== 'sqrt') {
      const dentro = t.slice(q[0], q[1]);
      por(t.slice(i, q[0]) + (ehMatriz(dentro, c) ? latex(dentro, { ...c, nivel: nivel + 1 }) : unidade(dentro, c)) + t.slice(q[1], q[2]), q[2], true); continue;
    }
    if (s === '\\' && (m = ler(COMANDO))) {
      const nome = m[0].slice(1), fim = i + m[0].length, novo = COMANDOS.has(nome) ? trocarNome(nome, c) : nome;
      saida += novo === nome ? m[0] : escreverNome(novo, t.slice(fim));
      i = fim; comando = nome; comLimites = /^(sum|prod|int|lim)$/.test(nome);
      if (!NEUTRO.test(nome)) valor = VALOR.test(nome);
      continue;
    }
    // embaixo da barra da derivada num ponto, \right|_{x=1,234}, é conta, e não o fim de um nome
    if (s === '_' && !comLimites && !/\\right\s*\|\s*$/.test(t.slice(0, i)) && (m = /^_\s*\{/.exec(t.slice(i, i + 6)))) { // o subscrito é parte do nome; o índice, v_{[2]}, é conta
      const inicio = i + m[0].length, fecha = fimDaChave(t, inicio - 1), aberta = t[fecha - 1] !== '}' || fecha <= inicio;
      const dentro = t.slice(inicio, aberta ? fecha : fecha - 1), v = dentro.search(/\S/), p = v < 0 ? null : colchete(dentro, v);
      por(m[0] + (p ? dentro.slice(0, p[0]) + latex(dentro.slice(p[0], p[1]), c) + dentro.slice(p[1]) : dentro) + (aberta ? '' : '}'), fecha, true); continue;
    }
    if ((m = ler(LETRAS)) && !/[\p{L}.]$/u.test(t.slice(0, i)) && !(VALOR.test(comando) && comando !== '%')) { // o nome digitado letra a letra, logo antes do parêntese
      const novo = trocarNome(m[0], c), fim = i + m[0].length;
      por(novo === m[0] ? novo : escreverNome(novo, t.slice(fim)), fim, true); continue;
    }
    const claro = milharClaro(t, i, nivel, c);
    if (claro) { por(trocarNumero(claro.replaceAll(',', ''), c, '{,}'), i + claro.length, true); continue; }
    if ((m = ler(numero(c)))) { por(trocarNumero(m[0], c, '{,}'), i + m[0].length, true); continue; }
    if (/\s/.test(s)) { saida += s; i++; continue; }
    if (/\p{L}/u.test(s)) { por(s, i + 1, true); continue; }
    if (c.para === 'tela' && c.r.argumento === ',' && t.startsWith(COLADO, i)) { por(',', i + COLADO.length, false); continue; }
    if (nivel > 0 && s === (c.para === 'tela' ? ';' : ',')) {
      const depois = t.slice(i + 1), espaco = c.para === 'neutro' ? /^(?:\\:|\\ )(?=(?:\\frac\s*\{)?\d{3}(?!\d))/.exec(depois)?.[0].length ?? 0 : 0;
      if (c.para === 'tela' ? listaComDuvida(t, i, c) : virgulaDeCasa(t, i, c)) { por(c.para === 'tela' ? ';' : COLADO, i + 1, false); continue; }
      if (deixaDuvida(saida, depois, c)) { por(c.para === 'tela' ? ',\\:' : COLADO, i + 1, false); continue; }
      if (espaco && c.r.argumento === ',' && DUVIDA_NO_MEIO.test(saida)) { por(';', i + 1 + espaco, false); continue; }
    }
    if (s === '(') nivel++; else if (s === ')' && nivel > 0) nivel--;
    const limites = comLimites && /[_^{}]/.test(s); // \sum_{i=1}: o que vem embaixo e em cima do Σ é conta
    const fechou = /[)\]}!°%.']/.test(s) || s === '|' && comando === 'right';
    por(separador(s, c), i + 1, fechou); comLimites = limites;
  }
  return saida;
}

function separador(s: string, c: Contexto): string {
  if (c.para === 'tela') return s === ';' ? c.r.argumento : s;
  return s === c.r.argumento ? ';' : s; // o ; digitado por costume continua valendo
}

const NOME_LINEAR = /\p{L}[\p{L}\p{N}]*(?:_(?:\{[^{}]*\}|[\p{L}\p{N}]+))?/uy;
function linear(t: string, c: Contexto): string {
  let nivel = c.nivel ?? 0;
  let saida = '', i = 0, valor = false;
  while (i < t.length) {
    const s = t[i], texto = s === '"' ? fimDoTexto(t, i) : i;
    if (texto > i) { saida += textoDeNumero(t.slice(i, texto), saida, c); i = texto; valor = true; continue; }
    const q = s === '[' ? colchete(t, i) : null;
    if (q) {
      const dentro = t.slice(q[0], q[1]);
      saida += '[' + (t[i - 1] === '_' || ehMatriz(dentro, c) ? linear(dentro, { ...c, nivel: nivel + 1 }) : unidade(dentro, c)) + ']';
      i = q[2]; valor = true; continue;
    }
    NOME_LINEAR.lastIndex = i;
    const n = NOME_LINEAR.exec(t);
    if (n) {
      const nome = n[0], fim = i + nome.length, l = logico(nome, c);
      // depois de um valor, com espaço dos dois lados, é o "e" lógico; no lugar de um valor, o número de Euler (linear.py)
      if (l && (nome === 'não' || c.para === 'neutro' || valor && /\s$/.test(t.slice(0, i)) && /^\s/.test(t.slice(fim)))) {
        const antes = c.para === 'neutro' && valor && !/\s$/.test(saida) ? ' ' : '', depois = c.para === 'neutro' && !/^\s/.test(t.slice(fim)) && nome !== 'not' ? ' ' : '';
        saida += antes + l + depois; valor = false;
      } else {
        const subscrito = /[\p{L}\p{N}]\.$/u.test(t.slice(0, i)); // v.mean é o nome v_mean
        saida += /^\s*\(/.test(t.slice(fim)) && !subscrito ? trocarNome(nome, c) : nome;
        valor = !(nome === 'xor' && valor);
      }
      i = fim; continue;
    }
    const claro = milharClaro(t, i, nivel, c);
    if (claro) { saida += trocarNumero(claro.replaceAll(',', ''), c, ','); i += claro.length; valor = true; continue; }
    const re = numero(c);
    re.lastIndex = i;
    const m = re.exec(t);
    if (m) { saida += trocarNumero(m[0], c, ','); i += m[0].length; valor = true; continue; }
    if (c.para === 'tela' && c.r.argumento === ',' && t.startsWith(COLADO, i)) { saida += ','; i += COLADO.length; valor = false; continue; }
    if (nivel > 0 && s === (c.para === 'tela' ? ';' : ',') && (c.para === 'tela' ? listaComDuvida(t, i, c) : virgulaDeCasa(t, i, c))) { saida += c.para === 'tela' ? ';' : COLADO; i++; valor = false; continue; }
    if (nivel > 0 && s === (c.para === 'tela' ? ';' : ',') && deixaDuvida(saida, t.slice(i + 1), c)) { saida += c.para === 'tela' ? ', ' : COLADO; i++; valor = false; continue; }
    if (s === '(') nivel++; else if (s === ')' && nivel > 0) nivel--;
    const novo = separador(s, c); // 1;100 vira 1, 100: colada, a vírgula se lê como milhar quando a linha volta
    saida += novo !== s && !/^(?:\s|$)/.test(t[i + 1] ?? '') ? novo + ' ' : novo;
    if (!/\s/.test(s)) valor = /[)\]}!°%]/.test(s);
    i++;
  }
  return saida;
}

/** A pontuação larga do teclado chinês, fora das aspas: o motor só conhece a comum. */
const LARGA: Record<string, string> = { '，': ',', '；': ';', '：': ':', '（': '(', '）': ')', '【': '[', '】': ']', '！': '!', '＝': '=', '＋': '+', '－': '-', '＊': '*', '／': '/', '＜': '<', '＞': '>', '．': '.', '｜': '|' };
function estreitar(t: string): string {
  const aspas = t.replace(/[“”]/g, '"');
  let saida = '';
  for (let i = 0; i < aspas.length;) { const f = fimDoTexto(aspas, i); if (f > i) { saida += aspas.slice(i, f); i = f; } else { saida += LARGA[aspas[i]] ?? aspas[i]; i++; } }
  return saida;
}

function converter(bruto: string, idioma: Idioma, para: Sentido, escrita: Escrita, usuario: Usuario, nivel = 0): string {
  const r = regras(idioma);
  if (!r || !bruto) return bruto;
  const t = para === 'neutro' && idioma === 'zh' ? estreitar(bruto) : bruto, sua = definida(t, escrita);
  const c: Contexto = { r, para, nivel, usuario: sua && !usuario.has(sua) ? new Set([...usuario, sua]) : usuario };
  return escrita === 'latex' ? latex(t, c) : linear(t, c);
}

/** O LaTeX neutro (do modelo, do motor) como a tela o mostra. `usuario`: as funções que a folha define. */
export function latexParaTela(t: string, idioma: Idioma, usuario: Usuario = NINGUEM): string { return converter(t, idioma, 'tela', 'latex', usuario); }
/** O LaTeX que saiu do editor, na forma neutra. */
export function latexParaNeutro(t: string, idioma: Idioma, usuario: Usuario = NINGUEM): string { return converter(t, idioma, 'neutro', 'latex', usuario); }
export function linearParaTela(t: string, idioma: Idioma, usuario: Usuario = NINGUEM): string { return converter(t, idioma, 'tela', 'linear', usuario); }
export function linearParaNeutro(t: string, idioma: Idioma, usuario: Usuario = NINGUEM): string { return converter(t, idioma, 'neutro', 'linear', usuario); }

/** Um exemplo do catálogo: a fórmula, e também o texto que ela dá, texto(2,5 [m]; 2) = "2,50 m". */
export function exemploParaTela(t: string, idioma: Idioma, usuario: Usuario = NINGUEM): string {
  return linearParaTela(t, idioma, usuario).replace(/(?<== ")-?\d+,\d+/g, (n) => numeroNaTela(n, idioma));
}

/** Um número pronto do motor ou da tela ("2,50", "1,23e4"), com o separador do idioma. Não serve para contagem com milhar ("12.000"): use contagem. */
export function numeroNaTela(t: string, idioma: Idioma): string {
  const d = sinais(idioma).decimal;
  return d === ',' ? t : t.replace(/(\d),(?=\d)/g, `$1${d}`);
}
/** Uma contagem numa frase, com o milhar do idioma: 12.000 em português, 12,000 em inglês. Nunca dentro de uma fórmula. */
export function contagem(n: number, idioma: Idioma): string { return contagemEmGrupos(n, idioma); }

export interface MilharDuvidoso { escrito: string; inteiro: string; decimal: string | null }
/** 1,000 sozinho, num idioma em que a vírgula separa argumentos: pode ser mil ou um, e a tela recusa mostrando as duas saídas. Dentro de função ou de colchete a
 *  vírgula separa, e também logo antes da faixa (0,100..1000). Vale para uma fórmula, em LaTeX ou em texto linear; nas linhas do gráfico, só
 *  para as que levam uma conta só (from, to, x_min), e não para point, points, mesh e view. */
export function milharDuvidoso(t: string, idioma: Idioma): MilharDuvidoso | null {
  if (sinais(idioma).argumento !== ',') return null;
  const limpo = semTextos(idioma === 'zh' ? estreitar(t) : t).replace(/\\[,;:! ]/g, '  ');
  let nivel = 0;
  for (let i = 0; i < limpo.length; i++) {
    const c = limpo[i];
    if ('([{'.includes(c) || limpo.startsWith('\\lbrack', i)) nivel++;
    else if (')]}'.includes(c) || limpo.startsWith('\\rbrack', i)) nivel--;
    else if (/\d/.test(c) && !/[\d.,\p{L}_]/u.test(limpo[i - 1] ?? '')) {
      const m = /^\d+(?:,\d+)*(?:\.\d+)?/.exec(limpo.slice(i))![0];
      const faixa = /^\s*(?:\.\.|…|\\(?:ldots|dots|cdots|dotsc)(?![a-zA-Z]))/.test(limpo.slice(i + m.length));
      if (nivel === 0 && !faixa && /^[1-9]\d{0,2}(?:,\d{3})+(?:\.\d+)?$/.test(m)) {
        const grupos = m.split(',');
        return { escrito: m, inteiro: grupos.join(''), decimal: grupos.length === 2 && !m.includes('.') ? grupos.join('.') : null };
      }
      i += m.length - 1;
    }
  }
  return null;
}

// ---------- as linhas do gráfico ----------

const CHAVES = GRAFICO.chaves as Record<string, Record<string, string>>;
const VALORES = GRAFICO.valores as Record<string, Record<string, Record<string, string>>>;
/** Linhas cujo valor é um texto da pessoa: só a palavra antes dos dois-pontos muda. */
const SEM_CONTA = /^(titulo|nome|rotulo_[xyz]|escala_[xyz]|variavel|variavel_[yt])$/;
/** Sem diferença de maiúscula nem do ё russo, que pouca gente digita. */
const simples = (p: string) => p.toLowerCase().replace(/ё/g, 'е');
function achar(tabela: Record<string, Record<string, string>>, palavra: string, idioma: Idioma): string | undefined {
  const p = simples(palavra);
  return Object.keys(tabela).find((k) => k === p) ?? Object.keys(tabela).find((k) => simples(tabela[k][idioma]) === p);
}

function grafico(bruto: string, idioma: Idioma, para: Sentido, usuario: Usuario): string {
  const r = regras(idioma);
  if (!r) return bruto;
  return bruto.split('\n').map((linha) => {
    const m = /^(\s*)([^\s:：]+)(\s*[:：]\s*)(.*)$/su.exec(linha), chave = m && achar(CHAVES, m[2], idioma);
    if (!m || !chave) return linha;
    const nome = para === 'tela' ? CHAVES[chave][idioma] : chave, valores = VALORES[chave], escrito = m[4].trim();
    const palavra = valores && achar(valores, escrito === 'não' ? 'nao' : escrito, idioma);
    const valor = palavra ? (para === 'tela' ? valores[palavra][idioma] : palavra)
      : /^unidade_/.test(chave) ? unidade(m[4], { r, para, usuario })
      : SEM_CONTA.test(chave) || valores ? m[4] : converter(m[4], idioma, para, 'linear', usuario, /^pontos?$/.test(chave) ? 1 : 0); // em point: 1,200 a vírgula separa x de y, como entre argumentos
    return m[1] + nome + m[3].replace('：', ': ') + valor;
  }).join('\n');
}
/** O texto do gráfico como a tela mostra: as palavras das linhas e as contas no idioma. */
export function graficoParaTela(t: string, idioma: Idioma, usuario: Usuario = NINGUEM): string { return grafico(t, idioma, 'tela', usuario); }
/** O que foi digitado, como o arquivo guarda. As palavras do arquivo também valem em qualquer idioma. */
export function graficoParaNeutro(t: string, idioma: Idioma, usuario: Usuario = NINGUEM): string { return grafico(t, idioma, 'neutro', usuario); }
