// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O texto colado numa fórmula. O editor lê o que se cola como LaTeX: em `200*10% + 5` o % é comentário e o resto some, e em `10^23` só o 2 sobe. Aqui o
// texto comum é lido com a precedência da escrita linear do motor (motor/mc_motor/linear.py) e vira o LaTeX da mesma conta. LaTeX de verdade, e o que se
// copia de outra fórmula do programa, seguem pelo editor. O que deixa dúvida (12 50, 2 1/2, duas linhas, 1/2x) entra de um jeito que o motor recusa com
// mensagem, e nunca como outro número; o que parece célula de planilha, data ou x no lugar de × vai como veio, e o motor diz o que é (linear.py,
// recusar_colado). Chave sem comando de LaTeX é parêntese. Funções puras; testes em testes/colagem.test.mjs, contra o leitor do motor.
import NOMES from './nomes.json' with { type: 'json' };
import { barraDaUnidade } from './unidade.ts';
import { cru } from './folha/textoCru.ts';
import { PONTO_DIGITADO } from './teclasFormula.ts';

const SOBRE: Record<string, string> = { '⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4', '⁵': '5', '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9', '⁻': '-', '⁺': '+' };
const SOB: Record<string, string> = Object.fromEntries([...'₀₁₂₃₄₅₆₇₈₉'].map((c, i) => [c, String(i)]));
const FRACOES: Record<string, string> = { '½': '1/2', '¼': '1/4', '¾': '3/4', '⅓': '1/3', '⅔': '2/3', '⅛': '1/8', '⅜': '3/8', '⅝': '5/8', '⅞': '7/8' };
const GREGAS: Record<string, string> = { α: 'alpha', β: 'beta', γ: 'gamma', δ: 'delta', ε: 'varepsilon', ζ: 'zeta', η: 'eta', θ: 'theta', κ: 'kappa', λ: 'lambda', μ: 'mu', ν: 'nu', ξ: 'xi', π: 'pi',
  ρ: 'rho', σ: 'sigma', τ: 'tau', φ: 'varphi', χ: 'chi', ψ: 'psi', ω: 'omega', Γ: 'Gamma', Δ: 'Delta', Θ: 'Theta', Λ: 'Lambda', Ξ: 'Xi', Π: 'Pi', Σ: 'Sigma', Φ: 'Phi', Ψ: 'Psi', Ω: 'Omega' };
const LOGICOS = new Set(['e', 'ou', 'xor', 'and', 'or']);

/** Os sinais que o PDF, o livro e o editor de texto trocam, na escrita do programa. Só o que não muda a conta. */
export function sinaisDeTexto(texto: string): string {
  return texto.replace(/[\u200b\u200c\u200d\u2060\ufeff\u00ad]/g, '').replace(/[\u00a0\u2000-\u200a\u202f\u205f\u3000\t]/g, ' ')
    .replace(/[\u2010-\u2015\u2212\ufe63\uff0d]/g, '-').replace(/[·∙⋅•∗]/g, '*').replace(/[÷∕⁄]/g, '/').replace(/[“”„″]/g, '"').replace(/µ/g, 'μ').replace(/\u2126/g, 'Ω')
    .replace(/(\d)\s*º/g, '$1°').replace(/º(?=[CF])/g, '°').replace(/≤/g, '<=').replace(/≥/g, '>=').replace(/≠/g, '<>').replace(/≡/g, '==').replace(/→/g, '->').replace(/…/g, '..').replace(/∓/g, '±')
    // 2½ e 1 500½ são um número só; em 12 50½ e 1,5½ não se sabe qual, e o ½ fica como está: ninguém o lê, e a linha recusa
    .replace(/(\d[\d., ]*?)? ?([½¼¾⅓⅔⅛⅜⅝⅞])/g, (t, n, f) => (!n ? `(${FRACOES[f]})` : /^(\d+|[1-9]\d{0,2}( \d{3})+)$/.test(n) ? `(${n}+${FRACOES[f]})` : t))
    .replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+/g, (t) => { const n = [...t].map((c) => SOBRE[c]).join(''); return /^\d+$/.test(n) ? `^${n}` : `^(${n})`; })
    .replace(/(\p{L})([₀-₉]+)/gu, (_t, l, n) => `${l}_${[...n].map((c) => SOB[c as string]).join('')}`);
}

/** É LaTeX (tem comando)? Então quem lê é o editor. */
function ehLatex(texto: string): boolean { return texto.includes('\\'); }
/** Sem comando, a chave é a da escola, {[(2+3)*4]+1}*2, ou a do expoente e do índice: x^{10}, V_{out}. */
function semChaves(t: string): string { return t.replace(/\{,\}/g, ',').replace(/_\{([\p{L}\p{N}]+)\}/gu, '_$1').replace(/\{/g, '(').replace(/\}/g, ')'); }

const CELULAS = '⇥'; // no lugar da tabulação, e das colunas do PDF: dois valores sem sinal entre eles
function marcarCelulas(t: string): string {
  return t.replace(/([\p{L}\p{N})\]}%!°½¼¾²³]) *\t\s*(?=[\p{L}\p{N}({[√"+\-−–½¼¾])/gu, `$1 ${CELULAS} `).replace(/(\d)[ \u00a0]{2,}(?=\d)/g, `$1 ${CELULAS} `);
}
/** O que virava conta e não é: 25/12/2031, 6,02 x 10^23 e 2.10^3 (2 vezes 10³, ou 2,10³). As mesmas regras de linear.py. */
const NAO_E_CONTA = [/(?<![\p{L}\p{N}.,/^])(?:0?[1-9]|[12]\d|3[01])\/(?:0?[1-9]|[12]\d|3[01])\/(?:19|20)\d\d(?![\p{L}\p{N}.,/^])/u,
  /(?<![\p{L}\p{N}.,])\d[\d.,]*(?:\s*[xX]\s*10\s*\^|\s+[xX]\s+\d)/u, /(?<![\p{L}\p{N}.,])0*[1-9]\d*\.10\s*\^/u];

/** O expoente que o PDF perdeu: 3,0·10⁸ chega 3,0·108, 200·10⁹, 200·109, e 4π·10⁻⁷, 4π·10-7. O coeficiente é qualquer número, com ou sem π, e o 10 vem com um ou dois algarismos colados: de 101 a
 *  109 e de 1010 a 1099; 100 e 1000 não entram. O asterisco é de quem digita: com ele, só o coeficiente com vírgula e de 1 a menos de 10. 2*10-5 e 3*105 são contas comuns, e valem. O espaço dos dois
 *  lados, 9,8·10 - 5, também é subtração. A mesma regra está em linear.py. */
const EXPOENTE_PERDIDO = /(?<![\p{L}\p{N}_.,^])(?:(?:\d[\d.,]*(?:\s*[·∙⋅•∗×]?\s*π)?|π)\s*[·∙⋅•∗×]|[1-9][.,]\d+\s*\*)\s*10(?:[1-9]\d?|\s?[-\u2010-\u2015\u2212\ufe63\uff0d]\d{1,2})(?![\d.,^!%°²³¹⁰⁴-⁹⁻])/gu;
/** O número logo depois do ², do ⁻³ ou do ₂: em 10² 500, 10³,5 e x₂5 não se sabe se ele é outro fator. O texto entre aspas não conta. */
const DEPOIS_DO_ELEVADO = /"[^"]*"|[⁰¹²³⁴-⁹]\s*[.,]?\d|[₀-₉]\d/g;
/** O negativo da planilha: um número só, com duas casas, entre parênteses, no começo, e sem vezes, divisão, potência ou unidade depois: (0,10)*x é escrita comum. */
const NEGATIVO_CONTABIL = /^\(\s*\d[\d. ]*,\d\d\s*\)(?=\s*(?:$|[-+;=⇥]))/;

/** O maior texto que vira fórmula, o mesmo do motor (linear.py). */
const MAX_COLADO = 10_000;
const FUNCOES: ReadonlySet<string> = new Set(NOMES.funcoes);
const ELEVADOS = [...Object.keys(SOBRE), ...Object.keys(SOB)].join('');
/** Um número com o milhar separado por espaço, em que o segundo grupo também pode ser outro número: 16 500 sim, 16 000 não. */
const duasLeituras = (n: string) => /^\d+ [1-9]/.test(n);

interface Peca { tipo: 'num' | 'nome' | 'unid' | 'texto' | 'op' | 'fim'; texto: string; espaco: boolean }
class NaoSei extends Error {}

const NUMERO = /(?:[1-9]\d{0,2}(?: \d{3})+(?![\d])|\d+(?:\.\d+)*)(?:,\d+)?(?:[eE][+-]?\d+)?(?![\d])/y;
const NOME = /\p{L}[\p{L}\p{N}]*(?:_[\p{L}\p{N}]+)?/uy;
const SINAIS = ['->', '..', ':=', '==', '<=', '>=', '<>', '±', '<', '>', '+', '-', '*', '/', '^', '(', ')', ';', '=', '!', '°', '%', '×', '∠', '|', '∞', '√', '_[', '[', ']', ','];

function pecas(t: string): Peca[] {
  const saida: Peca[] = [], abertos: string[] = [];
  for (let i = 0; ;) {
    const antes = i;
    while (t[i] === ' ') i++;
    const espaco = i > antes;
    if (i >= t.length) { saida.push({ tipo: 'fim', texto: '', espaco }); return saida; }
    const casa = (r: RegExp) => { r.lastIndex = i; return r.exec(t)?.[0]; };
    const por = (tipo: Peca['tipo'], texto: string, tamanho = texto.length) => { saida.push({ tipo, texto, espaco }); i += tamanho; };
    if (t[i] === '"') {
      const fim = t.indexOf('"', i + 1);
      if (fim < 0) throw new NaoSei();
      por('texto', t.slice(i + 1, fim), fim + 1 - i);
      continue;
    }
    const n = casa(NUMERO);
    if (n) { por('num', n); continue; }
    if (t[i] === '[' && saida.at(-1)?.texto !== '_[') {
      let nivel = 0, fim = i;
      for (; fim < t.length; fim++) { if (t[fim] === '[') nivel++; else if (t[fim] === ']' && --nivel === 0) break; }
      if (fim >= t.length) throw new NaoSei();
      const dentro = t.slice(i + 1, fim);
      if (!/[;|[]/.test(dentro)) { por('unid', dentro, fim + 1 - i); continue; }
    }
    const nome = casa(NOME);
    if (nome) { por('nome', nome); continue; }
    const s = SINAIS.find((x) => t.startsWith(x, i));
    if (!s || s === ',') throw new NaoSei();
    if (s === '[' || s === '_[') abertos.push(s); else if (s === ']' && !abertos.pop()) throw new NaoSei();
    por('op', s);
  }
}

const letra = (n: string) => (Object.hasOwn(GREGAS, n) ? `\\${GREGAS[n]} ` : n);
/** V_out é V com o índice out, e θ é a letra do editor. */
function nomeLatex(nome: string): string {
  const [base, sub] = nome.split('_');
  return [...base].map(letra).join('').replace(/ $/, sub ? '' : ' ') + (sub ? `_{${[...sub].map(letra).join('').trim()}}` : '');
}
function numeroLatex(n: string): string {
  const m = /^([\d ]+(?:\.\d+)*)(,\d+)?([eE].*)?$/.exec(n)!;
  const ponto = m[3] && /^\d+\.\d+$/.test(m[1]) ? '{,}' : PONTO_DIGITADO; // com a potência, 1.234E+05, o ponto só pode ser decimal
  return m[1].replaceAll(' ', '').replaceAll('.', ponto) + (m[2] ?? '').replace(',', '{,}') + (m[3] ?? '');
}
/** A unidade: o motor a lê como texto; aqui só os expoentes ganham as chaves. */
function unidadeLatex(u: string): string {
  const t = barraDaUnidade(u.trim().replace(/\^\(([^()]*)\)/g, '^{$1}')).replace(/\^(-?\d+(?:,\d+)?)/g, '^{$1}').replace(/(\d),(\d)/g, '$1{,}$2').replace(/ *\* */g, '\\cdot ').replace(/ *\/ */g, '/').replace(/ +/g, '\\:').replace(/%/g, '\\%');
  return `\\left\\lbrack ${[...t].map(letra).join('')}\\right\\rbrack `;
}

const COMANDO: Record<string, string> = { '*': '\\cdot ', '×': '\\times ', '±': '\\pm ', '∠': '\\angle ', '<=': '\\le ', '>=': '\\ge ', '<>': '\\ne ', '==': '\\equiv ', '->': '\\to ', '..': '\\ldots ', ':=': ':=' };

/** A conta colada em LaTeX. Lança NaoSei quando a escrita não se lê ou tem duas leituras. */
class Leitor {
  private i = 0;
  private p: Peca[];
  constructor(p: Peca[]) { this.p = p; }
  private ver(): Peca { return this.p[this.i]; }
  private eh(...s: string[]): boolean { return this.ver().tipo === 'op' && s.includes(this.ver().texto); }
  private comeca(): boolean { return ['num', 'nome', 'unid', 'texto'].includes(this.ver().tipo) || this.eh('(', '[', '√', '∞'); }

  tudo(): string {
    const t = this.lista(['']);
    if (this.ver().tipo !== 'fim') throw new NaoSei();
    return t;
  }

  /** Termos e sinais até um dos `fins`. */
  private lista(fins: string[]): string {
    let saida = '', valor = false, numero = false;
    for (;;) {
      const s = this.ver();
      if (s.tipo === 'fim' || (s.tipo === 'op' && fins.includes(s.texto))) return saida;
      if (valor && s.tipo === 'nome' && LOGICOS.has(s.texto) && s.espaco && this.p[this.i + 1].espaco) {
        this.i++; saida += `\\:\\operatorname{${s.texto}}\\:`; valor = false; continue;
      }
      if (s.tipo === 'nome' && ['não', 'not'].includes(s.texto) && !(this.p[this.i + 1].texto === '(' && !this.p[this.i + 1].espaco)) { this.i++; saida += '\\operatorname{não}\\:'; continue; }
      if (this.comeca()) {
        const antes = this.p[this.i - 1], funcao = antes?.tipo === 'nome' && FUNCOES.has(antes.texto); // cos 2x: o motor recusa e ensina cos(2x)
        const { latex, composto } = this.termo();
        if (valor) saida += s.espaco ? '\\:' : ''; // 2x e 2 x: sem sinal, como na digitação; quem decide é o motor
        // 1/2x e x^2y têm duas leituras; 2 1/2, também. 2x^2 e 2x/3, não
        if (valor && (this.anteriorComposto || (s.tipo === 'num' && (composto || !numero) && !funcao && !/\\rbrack(?: |\\:)*$/.test(saida)))) throw new NaoSei();
        this.anteriorComposto = composto;
        numero = !composto && s.tipo === 'num' && !/[%°!]|\\rbrack/.test(latex); // 3% 500, 90° 500 e x_2 500: falta o sinal
        saida += latex; valor = true; continue;
      }
      if (this.eh(';')) { this.i++; saida += ';'; valor = false; continue; }
      if (this.eh('+', '-', '±', '*', '×', '∠', '<', '>', '<=', '>=', '<>', '==', '=', ':=', '->', '..')) {
        this.i++; saida += COMANDO[s.texto] ?? s.texto; valor = false; continue;
      }
      throw new NaoSei();
    }
  }
  private anteriorComposto = false;

  /** Um fator com as divisões dele: a/b/c é (a/b)/c. `composto`: acabou em fração ou potência, e um vizinho sem sinal deixaria dúvida. */
  private termo(): { latex: string; composto: boolean } {
    let numeros = this.ver().tipo === 'num'; // 3/4 [in]: a unidade é da fração inteira. Em 10 [kN]/2 [m²], é do 2
    let { latex, composto } = this.potencia();
    if (this.p[this.i - 1].tipo === 'unid') numeros = false;
    while (this.eh('/')) {
      this.i++;
      const sinal = this.sinais();
      if (!this.comeca()) throw new NaoSei();
      const baixo = this.ver();
      // 1/2 500 pode ser meio vezes 500; 1 000/2 500 e 100/2 500, não
      if (baixo.tipo === 'num' && /^\d\d?$/.test(latex) && /^\d\d? /.test(baixo.texto) && duasLeituras(baixo.texto)) throw new NaoSei();
      numeros &&= baixo.tipo === 'num';
      latex = `\\frac{${semParenteses(latex)}}{${sinal ? sinal + this.potencia(numeros).latex : semParenteses(this.potencia(numeros).latex)}}`;
      composto = true;
      if (numeros && this.ver().tipo === 'unid') { latex += unidadeLatex(this.ver().texto); this.i++; numeros = false; }
    }
    return { latex, composto };
  }

  private sinais(): string { let s = ''; while (this.eh('+', '-')) { s += this.ver().texto; this.i++; } return s; }

  /** `semUnidade`: a unidade que vem depois não é daqui. Em 10³ [N], ela é da potência, e não do expoente. */
  private potencia(semUnidade = false): { latex: string; composto: boolean } {
    const base = this.valor(semUnidade);
    if (!this.eh('^')) return { latex: base, composto: false };
    this.i++;
    const sinal = this.sinais();
    if (!this.comeca() || (this.ver().tipo === 'num' && this.ver().texto.includes(' '))) throw new NaoSei(); // o expoente não leva milhar: 10^2 500 seria 10^2500
    const e = this.potencia(true).latex;
    let latex = `${base}^{${sinal ? sinal + e : semParenteses(e)}}`;
    if (!semUnidade && this.ver().tipo === 'unid') { latex += unidadeLatex(this.ver().texto); this.i++; }
    return { latex, composto: true };
  }

  private valor(semUnidade = false): string {
    const s = this.ver();
    this.i++;
    let t: string;
    if (s.tipo === 'num') t = numeroLatex(s.texto);
    else if (s.tipo === 'texto') return `\\text{"${s.texto}"}`;
    else if (s.tipo === 'unid') t = unidadeLatex(s.texto);
    else if (s.tipo === 'nome') {
      t = nomeLatex(s.texto);
      if (this.eh('(') && !this.ver().espaco) {
        const dentro = this.entre('(', ')');
        t = ['sqrt', 'raiz'].includes(s.texto) && !dentro.includes(';') ? `\\sqrt{${dentro}}` : `${t}\\left(${dentro}\\right)`;
      }
    } else if (s.texto === '∞') return '\\infty ';
    else if (s.texto === '(') { this.i--; t = `\\left(${this.entre('(', ')')}\\right)`; }
    else if (s.texto === '[') {
      this.i--;
      t = `\\left\\lbrack ${this.entre('[', ']').replaceAll('|', '\\mid ')}\\right\\rbrack `;
    } else if (s.texto === '√') { // √(16) e √16; em √2x não se sabe onde a raiz acaba
      if (this.eh('(')) t = `\\sqrt{${this.entre('(', ')')}}`;
      else if (['num', 'nome'].includes(this.ver().tipo) && !this.ver().espaco) {
        if (this.ver().tipo === 'num' && duasLeituras(this.ver().texto)) throw new NaoSei(); // √16 500
        const dentro = this.ver().tipo === 'num' ? numeroLatex(this.ver().texto) : nomeLatex(this.ver().texto);
        this.i++;
        if (this.comeca() || this.eh('^', '!', '°', '%', '_[')) throw new NaoSei();
        return `\\sqrt{${dentro}}`;
      } else throw new NaoSei();
    } else throw new NaoSei();
    for (;;) {
      if (this.eh('!', '°')) { t += this.ver().texto; this.i++; }
      else if (this.eh('%')) { t += '\\%'; this.i++; }
      else if (this.ver().tipo === 'unid' && !semUnidade) { t += unidadeLatex(this.ver().texto); this.i++; }
      else if (this.eh('_[')) { t = `${t.trimEnd()}_{\\left\\lbrack ${this.entre('_[', ']')}\\right\\rbrack }`; }
      else return t;
    }
  }

  private entre(abre: string, fecha: string): string {
    if (!this.eh(abre)) throw new NaoSei();
    this.i++;
    const guardado = this.anteriorComposto;
    let t = '';
    for (;;) {
      this.anteriorComposto = false;
      t += this.lista([fecha, '|']);
      if (this.eh('|') && abre === '[') { t += '|'; this.i++; continue; }
      break;
    }
    if (!this.eh(fecha)) throw new NaoSei();
    this.i++;
    this.anteriorComposto = guardado;
    return t;
  }
}

/** O par de parênteses de fora sai: em (a+b)/c quem agrupa é a fração. */
function semParenteses(t: string): string {
  if (!t.startsWith('\\left(') || !t.endsWith('\\right)')) return t;
  let nivel = 0;
  for (const m of t.matchAll(/\\(left|right)(?![a-z])/g)) {
    nivel += m[1] === 'left' ? 1 : -1;
    if (nivel === 0) return m.index === t.length - 7 ? t.slice(6, -7) : t;
  }
  return t;
}

/** O que entra no editor no lugar do texto colado. `sozinho`: o campo está vazio, e o que não se lê vira o campo de letras, com a mensagem do motor.
 *  `comeco`: antes do cursor não há conta, só o nome e o := ou nada. */
export function colagemNaFormula(colado: string, sozinho = false, comeco = sozinho): string {
  let t = colado.trim();
  const m = /^(\$\$?)([\s\S]*)\1$/.exec(t);
  if (m) t = m[2].trim();
  if (t.length > MAX_COLADO) return cru(t); // o motor recusa pelo tamanho; ler um texto assim travaria a tela
  if (ehLatex(t)) return t.replace(/(?<!\\)%/g, '\\%');
  const linhas = t.split(/\s*[\r\n]+\s*/).filter(Boolean);
  // o sinal de vezes do expoente perdido fica como veio: é por ele que o motor diz as duas leituras
  let perdido = false;
  const bruto = semChaves(marcarCelulas(linhas.join(' ')).replace(/\u00a0/g, ' ')).replace(EXPOENTE_PERDIDO, (m) => { perdido = true; return m.replace(/[·∙⋅•∗]/g, '\ue000'); });
  const elevado = [...bruto.matchAll(DEPOIS_DO_ELEVADO)].some((m) => m[0][0] !== '"');
  const guardar = (s: string) => (elevado ? s.replace(/[⁰¹²³⁴-⁹⁻⁺₀-₉]/g, (c) => String.fromCharCode(0xe100 + ELEVADOS.indexOf(c))) : s);
  const texto = sinaisDeTexto(guardar(bruto)).replaceAll('\ue000', '·').replace(/[\ue100-\ue11f]/g, (c) => ELEVADOS[c.charCodeAt(0) - 0xe100]).trim();
  try {
    if (perdido || elevado || linhas.length > 1 || (comeco && NEGATIVO_CONTABIL.test(texto)) || NAO_E_CONTA.some((r) => r.test(texto.replace(/"[^"]*"/g, '""')))) throw new NaoSei();
    const latex = new Leitor(pecas(texto)).tudo().trim();
    // ½ sozinho, colado depois do 3 que já estava lá: sem parênteses, o motor vê 3 1/2 e pergunta; com eles, multiplicava
    return /^\s*[½¼¾⅓⅔⅛⅜⅝⅞]/.test(t) ? latex.replace(/^\\left\((\\frac\{\d\}\{\d\})\\right\)/, '$1') : latex;
  } catch (e) {
    if (!(e instanceof NaoSei)) throw e;
    return sozinho || !/^[\d., ]+$/.test(texto) ? cru(texto) : texto.replace(/ +/g, '\\:').replaceAll(',', '{,}');
  }
}
