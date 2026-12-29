// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A fórmula e o número no idioma da tela, com as funções que a folha aberta define. A folha, o arquivo, o motor e o agente
// ficam sempre na forma neutra; quem mostra ou recebe uma fórmula passa por aqui (as regras estão em sintaxe.ts). Em
// português, tudo volta como veio. Testes: testes/na-tela.test.mjs.
import { writable, get } from 'svelte/store';
import nomesDasFuncoes from '../../idiomas/funcoes.json' with { type: 'json' };
import { t, tPaleta } from './textos.ts';
import { latexParaTela, latexParaNeutro, linearParaTela, exemploParaTela, linearParaNeutro, graficoParaTela, graficoParaNeutro, numeroNaTela, milharDuvidoso, COLADO, semColado, type Usuario } from './sintaxe.ts';
import { PONTO_DIGITADO, semPontoDigitado, type CampoDeTeclas, type EscritaDoIdioma } from './teclasFormula.ts';
import { sinais, comoNoArquivo, comMilhar, resultadoComMilhar, semMilhar } from './notacao.ts';
import { doMotor } from './mensagens.ts';
import { cru, textoCru } from './folha/textoCru.ts';
import { doisNumeros } from './espacoDigitado.ts';

/** As funções que a folha aberta define, f(x) := ...: o nome delas não se traduz. */
export const funcoesDaFolha = writable<Usuario>(new Set());

/** Os nomes das funções definidas nas fórmulas (em LaTeX) de uma folha. */
export function funcoesDefinidas(formulas: readonly string[]): Set<string> {
  const nomes = new Set<string>();
  for (const f of formulas) {
    const m = /^\s*(?:\\operatorname\{([^{}]+)\}|\\mathrm\{([^{}]+)\}|\\(sin|cos|tan|cot|sec|csc|sinh|cosh|tanh|coth|ln|log|exp|arcsin|arccos|arctan|max|min)|([A-Za-z]+))\s*(?:\\left)?\([^:=]*?\)\s*:=/.exec(f);
    const nome = m && (m[1] ?? m[2] ?? m[3] ?? m[4]);
    if (nome) nomes.add(nome);
  }
  return nomes;
}

const usuario = () => get(funcoesDaFolha);
/** A tela já é a forma neutra: português com vírgula decimal. */
const NEUTRA = comoNoArquivo(t.idioma);
/** As palavras que o motor põe dentro de um resultado em LaTeX (condicoes.py, calculo.py, isolar.py): `1/b, se b > 0`. O texto da pessoa vem entre aspas. */
const PALAVRAS: Record<string, string> = { 'se ': t('resultado.palavra.se'), ' ou ': t('resultado.palavra.ou'), ' para ': t('resultado.palavra.para'), ' de ': t('resultado.palavra.de'),
  ' a ': t('resultado.palavra.ate'), ' inteiro': t('resultado.palavra.inteiro'), ' real': t('resultado.palavra.real') };
/** O texto recusado, `\\texttt{3,0·108}`, não é LaTeX: a vírgula dele é a do texto, e não {,}. Cada caixa muda de escrita como texto, e o resto da fórmula, como fórmula. */
function comCaixas(latex: string, formula: (x: string) => string, texto: (x: string) => string): string {
  if (!latex.includes('\\texttt{')) return formula(latex);
  const caixas: string[] = [], junto = latex.replace(/(\\texttt\{(?:[^{}]|\\[{}]|\{\})*)\}\s*(?:\{\}\s*)?\\texttt\{/g, '$1'); // o editor parte a caixa em várias
  const furado = junto.replace(/\\texttt\{(?:[^{}\\]|\\[{}]|\\text[a-z]+\{\}|\\.)*\}/g, (c) => { const t = textoCru(c); if (t === null) return c; caixas.push(cru(texto(t))); return String.fromCharCode(0xe200 + caixas.length - 1); });
  return formula(furado).replace(/[\ue200-\ue2ff]/g, (c) => caixas[c.charCodeAt(0) - 0xe200] ?? c);
}
export function formulaNaTela(latex: string, u: Usuario = usuario()): string {
  if (NEUTRA) return latex;
  if (latex === '{,}') return comPonto() ? '.' : latex; // a tecla da vírgula decimal, na paleta
  return comCaixas(latex, (x) => latexParaTela(x.replace(/\\text\{( ?[a-z]+ ?)\}/g, (tudo, p: string) => (Object.hasOwn(PALAVRAS, p) ? `\\text{${PALAVRAS[p]}}` : tudo)), t.idioma, u), (x) => linearParaTela(x, t.idioma, u));
}
export const formulaNeutra = (latex: string, u: Usuario = usuario()): string => (NEUTRA ? latexParaNeutro(latex, t.idioma, u) : comCaixas(latex, (x) => latexParaNeutro(x, t.idioma, u), (x) => linearParaNeutro(x, t.idioma, u)));
/** O que o programa calculou, com o milhar da notação escolhida. Só serve para mostrar: o que se copia sai por `paraCopiar`. */
export const resultadoNaTela = (latex: string, u: Usuario = usuario()): string => resultadoComMilhar(formulaNaTela(latex, u), t.idioma);
export const paraCopiar = (latex: string): string => semMilhar(latex, t.idioma);
/** Um número calculado, escrito com vírgula ("1234,5"): 1.234,5. */
export const calculadoEscrito = (texto: string): string => comMilhar(numeroNaTela(texto, t.idioma), t.idioma);
/** A leitura que o editor faz sozinho ao abrir uma fórmula: o que ela já era não ganha dúvida nova. */
export const semDuvidaNova = (novo: string, antes: string): string => (antes.includes(COLADO) ? novo : semColado(novo));
export const linearNaTela = (texto: string): string => linearParaTela(texto, t.idioma, usuario());
export const exemploNaTela = (texto: string): string => exemploParaTela(texto, t.idioma, usuario());
export const linearNeutro = (texto: string): string => linearParaNeutro(texto, t.idioma, usuario());
export const graficoNaTela = (texto: string): string => graficoParaTela(texto, t.idioma, usuario());
export const graficoNeutro = (texto: string): string => graficoParaNeutro(texto, t.idioma, usuario());
/** Um número já escrito com vírgula ("2,50"), com o separador do idioma. */
export const numeroEscrito = (texto: string): string => numeroNaTela(texto, t.idioma);

/** O idioma escreve 1.5 e separa os argumentos com vírgula? */
/** Em que escrita a tela está: duas telas com a mesma assinatura colam uma na outra sem conversão. */
export const ASSINATURA = `${t.idioma} ${sinais(t.idioma).decimal}`;
export const comPonto = (): boolean => sinais(t.idioma).decimal === '.';

/** O que saiu do editor, com o ponto digitado resolvido. Onde o ponto é o decimal, 2.675 é o que está escrito, e não há o que resolver. */
export const semPonto = (latex: string): string => (comPonto() ? latex : semPontoDigitado(latex));

/** O editor como as regras das teclas o veem: elas leem e escrevem a forma neutra, e o editor mostra a do idioma. Assim as
 *  regras são as mesmas em qualquer língua. Em português, é o próprio editor. */
export function editorNoIdioma(campo: CampoDeTeclas): CampoDeTeclas {
  if (NEUTRA) return campo;
  const neutro = (x: string) => {
    if (!comPonto()) return formulaNeutra(x);
    const aberto = /\d\.$/.test(x); // `2.`, ainda sem as casas: para as regras, é a vírgula que entrou no lugar do ponto
    return formulaNeutra(aberto ? x.slice(0, -1) : x) + (aberto ? PONTO_DIGITADO : '');
  };
  return { ...campo,
    antes: () => neutro(campo.antes()),
    depois: () => formulaNeutra(campo.depois()),
    executeCommand: (comando: any) => {
      if (Array.isArray(comando) && comando[0] === 'insert' && typeof comando[1] === 'string') {
        const novo = comando[1] === PONTO_DIGITADO ? (comPonto() ? '.' : PONTO_DIGITADO) : formulaNaTela(comColadas(comando[1]));
        coladas = [];
        return campo.executeCommand(['insert', novo, ...comando.slice(2)] as any);
      }
      return campo.executeCommand(comando);
    } };
}

/** A tecla como as regras a leem: onde a vírgula separa argumentos, ela é o `;` da forma neutra. */
export function teclaNeutra<E extends { key: string; ctrlKey?: boolean; metaKey?: boolean; altKey?: boolean }>(e: E): string {
  return comPonto() && e.key === ',' && !e.ctrlKey && !e.metaKey && !e.altKey ? ';' : e.key;
}
/** Para digitarNaFormula: em idioma com ponto decimal, `,` e `;` separam (há quem digite `;` por costume), e o texto colado é lido como se escreve ali. */
export const escritaDoIdioma = (): EscritaDoIdioma | undefined => (comPonto() ? { separador: ',', neutro: textoColado } : undefined);
/** O texto colado, na forma neutra. LaTeX e texto de mais de uma linha seguem como vieram: a colagem decide. */
// 2,500·103: o milhar com vírgula, antes de um 10 com algarismos colados. A vírgula ali não separa nada, e o coeficiente vai inteiro para a mensagem do expoente perdido
const MILHAR_E_DEZ = /(?<![\d.,\p{L}])\d{1,3}(?:,\d{3})+(?=(?:\.\d+)?\s*[·∙⋅•∗×]\s*10(?:[1-9]|\s?[-\u2010-\u2015\u2212]\d))/gu;
let coladas: string[] = []; // os grupos 1,000 do texto colado, para o LaTeX que a colagem monta em seguida
function textoColado(texto: string): string { coladas = []; texto = texto.replace(MILHAR_E_DEZ, (n) => n.replaceAll(',', '')); return /\\[a-zA-Z]/.test(texto) ? formulaNeutra(texto) : linearNeutro(texto).replace(/\d+(?:\{;\}\d+)+/g, (g) => { coladas.push(g); return g.replaceAll(COLADO, ';'); }); }
/** A colagem já montou a fração, e a barra parte o grupo: 4,115/2,263 fica 4;\\frac{115}{2};263. O sinal de dúvida vai para onde está a vírgula. */
const comColadas = (latex: string): string => coladas.reduce((x, g) => x.replace(new RegExp(`(?<!\\d)${g.split(COLADO).join('\\}?\\s*;\\s*(?:\\\\frac\\{)?')}(?!\\d)`, 'g'), (m) => m.replace(/\s*;\s*/g, COLADO)), latex);

const FUNCOES = nomesDasFuncoes.funcoes as Record<string, Record<string, any>>;
/** Um item da lista do autocompletar com o nome da função no idioma da tela; o `inserir` continua neutro. */
export function sugestaoNaTela<I extends { nome: string; tipo: string; titulo: string; uso?: string; busca: string[] }>(item: I): I {
  if (item.tipo === 'unidade' && item.nome === 'ano') return { ...item, titulo: tPaleta('unidades.ano.dica') };
  if (NEUTRA || item.tipo !== 'funcao') return item;
  const nome = (FUNCOES[item.nome] ?? (nomesDasFuncoes.logicos as Record<string, Record<string, string>>)[item.nome])?.[t.idioma] as string | undefined, uso = item.uso && doMotor(item.uso);
  const com = { ...item, ...(item.uso ? { uso: uso !== item.uso ? uso : exemploParaTela(item.uso, t.idioma, usuario()) } : {}) };
  return nome ? { ...com, nome, titulo: item.titulo === item.nome ? nome : linearNaTela(item.titulo), busca: [...new Set([nome, ...item.busca])] } : { ...com, titulo: linearNaTela(item.titulo) };
}

/** A fórmula usa o nome de uma função pronta (trace) cujo nome no arquivo (traço) a folha já deu a outra: o motor recusa, e a tela diz por quê. */
export function nomeOcupado(latex: string): string | null {
  if (t.idioma === 'pt-BR') return null;
  for (const daFolha of usuario()) {
    const nome = FUNCOES[daFolha]?.[t.idioma] as string | undefined;
    if (nome && nome !== daFolha && new RegExp(`(?:operatorname\\{${nome}\\}|(?<![A-Za-z])${nome})\\s*(?:\\\\left)?\\(`).test(latex)) return t('formula.nome_ocupado', { nome, daFolha });
  }
  return null;
}

/** Uma linha do gráfico num campo do painel: o valor como a tela o escreve, e de volta. */
export function valorNaTela(chave: string, valor: string | null | undefined): string {
  return valor ? graficoNaTela(`${chave}: ${valor}`).replace(/^[^:]*:\s*/, '') : valor ?? '';
}
export function valorNeutro(chave: string, valor: string): string { return valor ? graficoNeutro(`${chave}: ${valor}`).replace(/^[^:]*:\s*/, '') : valor; }

/** Um número que a pessoa digita num campo comum, na escrita do arquivo e de volta: 1.5 e 1,5 trocam de sinal. */
export const trocarSinais = (texto: string): string => (comPonto() ? texto.replace(/[.,]/g, (c) => (c === '.' ? ',' : '.')) : texto);

/** O que o editor manda para a folha: quem lê o valor dele por fora leva também a marca do espaço digitado (espacoDigitado.ts). */
export const valorDoEditor = (mf: any): string => mf.valorParaFolha?.() ?? formulaNeutra(semPonto(String(mf.value)));

/** 5/1 000 digitado: o espaço não separa milhar nem multiplica. A linha diz o que escrever. */
export function avisoDoEspaco(latex: string): string | null {
  const n = doisNumeros(latex);
  if (!n) return null;
  const [a, b] = [n.a ?? '', n.b].map((x) => numeroNaTela(x, t.idioma)), vezes = /^0\d|^\d{4}/.test(n.b) ? null : `${a}*${b}`;
  if (n.junto) return t(vezes ? 'formula.espaco_milhar_ou_vezes' : 'formula.espaco_milhar', { junto: numeroNaTela(n.junto, t.idioma), vezes: vezes ?? '' });
  return t(n.colado ? 'formula.sem_sinal' : 'formula.espaco_sem_sinal', { b, vezes: `${a}*${b}` });
}

export interface AvisoDaVirgula { recusa: boolean; texto: string }
/** Onde a vírgula separa, `1,000` é recusado, com as duas saídas: sozinho, ou colado dentro de função e de matriz (sintaxe.ts, COLADO). O `;` do arquivo aparece como vírgula e espaço, e não tem dúvida.
 *  `latex` na forma neutra. */
export function avisoDaVirgula(latex: string): AvisoDaVirgula | null {
  const espaco = /=|\\to(?![a-z])/.test(latex) ? avisoDoEspaco(latex) : null; // sem o =, a linha é só escrita
  if (espaco) return { recusa: true, texto: espaco };
  if (!comPonto()) return null;
  // 1,000 colado dentro de função ou de matriz: um número com milhar ou dois valores
  const colado = /(?<!\d)(\d{1,3}(?:\{;\}\d{3})+)((?:\{,\}|,)\d+)?/.exec(latex);
  if (colado) {
    if (/n[uú]mero\}?\s*(?:\\left)?\(\s*(?:\\text\s*\{\s*(?:''|``|["“”])|")\s*[-+−]?$/.test(latex.slice(0, colado.index))) return { recusa: true, texto: t('formula.milhar_duvidoso', { escrito: colado[1].replaceAll(COLADO, ','), inteiro: colado[1].replaceAll(COLADO, ''), decimal: colado[1].replace(COLADO, '.').replaceAll(COLADO, '') }) };
    const partes = colado[1].split(COLADO), casas = colado[2] ? `.${colado[2].replace(/\D/g, '')}` : '';
    return { recusa: true, texto: t('formula.milhar_colado', { escrito: partes.join(',') + casas, inteiro: partes.join('') + casas, separados: partes.join(', ') + casas }) };
  }
  const partido = /(?<!\d)(\d{1,3})\}?\{;\}(?:\\frac\{)?(\d{3})(?!\d)/.exec(latex); // com a barra no meio: max(4,115/2, 3)
  if (partido) return { recusa: true, texto: t('formula.milhar_colado', { escrito: `${partido[1]},${partido[2]}`, inteiro: partido[1] + partido[2], separados: `${partido[1]}, ${partido[2]}` }) };
  // max(1,5;2): com o `;` separando, a vírgula entre inteiros pode ser a decimal (sintaxe.ts, virgulaDeCasa)
  const decimal = /(?<!\d)(\d+)\}?\{;\}(?:\\frac\s*\{?)?(\d+)/.exec(latex);
  if (decimal) return { recusa: true, texto: t('formula.milhar_colado', { escrito: `${decimal[1]},${decimal[2]}`, inteiro: `${decimal[1]}.${decimal[2]}`, separados: `${decimal[1]}, ${decimal[2]}` }) };
  // number("1,200"): dentro das aspas o motor lê a vírgula como decimal em qualquer língua
  const texto = /\\?(?:operatorname\{numero\}|(?<![A-Za-z])numero)\s*(?:\\left)?\(\s*\\text\s*\{\s*(?:''|``|["“”])\s*[-+]?([1-9]\d{0,2}),(\d{3})(?!\d)/.exec(latex);
  if (texto) return { recusa: false, texto: t('formula.milhar_duvidoso', { escrito: `${texto[1]},${texto[2]}`, inteiro: texto[1] + texto[2], decimal: `${texto[1]}.${texto[2]}` }) };
  // number(t) ou number(concat(...)): o texto só se conhece ao calcular; a nota diz como ele será lido
  const calculado = /\\?(?:operatorname\{n[uú]mero\}|(?<![A-Za-z])n[uú]mero)\s*(?:\\left)?\((?!\s*\\text\s*\{[^{}]*\}\s*(?:\\right)?\))/.test(latex) ? { recusa: false, texto: t('formula.texto_com_virgula') } : null;
  if (!/[;&[]\s*\d{3}|\d\{,\}\d{3};\d/.test(latex)) return calculado;
  const m = milharDuvidoso(formulaNaTela(latex), t.idioma);
  if (m) return { recusa: true, texto: m.decimal ? t('formula.milhar_duvidoso', { escrito: m.escrito, inteiro: m.inteiro, decimal: m.decimal }) : t('formula.milhar_duvidoso_inteiro', { escrito: m.escrito, inteiro: m.inteiro }) };
  // 1.234,5, o milhar com ponto de outros países: fora de função e de matriz, a vírgula não separa nada
  const europeu = /^[^()[\]&]*?(?<![\d,.{}\w])(\d{1,3})\{,\}(\d{3});(\d+)(?![\d,.{])/.exec(latex.replace(/\\text\{[^{}]*\}/g, ''));
  if (europeu && !/\\(?:lbrack|begin)/.test(europeu[0])) return { recusa: true, texto: t('formula.milhar_duvidoso_inteiro', { escrito: `${europeu[1]}.${europeu[2]},${europeu[3]}`, inteiro: `${europeu[1]}${europeu[2]}.${europeu[3]}` }) };
  return calculado;
}

/** Linhas do gráfico sem número da pessoa, ou em que o motor recusa todo número de três algarismos (malha até 80, elevação até 90). */
const SEM_NUMERO = /^(titulo|nome|rotulo_[xyz]|escala_[xyz]|unidade_[xyz]|variavel(_[yt])?|cor|traco|marcador|grade|mesma_escala|malha|vista)$/;
/** A mesma nota nas linhas do gráfico, `texto` na forma do arquivo. Uma recusa vem antes de uma nota. */
export function avisoDaVirgulaNoGrafico(texto: string): AvisoDaVirgula | null {
  if (!comPonto()) return null;
  let nota: AvisoDaVirgula | null = null;
  for (const linha of texto.split('\n')) {
    const m = /^\s*([a-z0-9_]+)\s*:\s*(.*?)\s*$/.exec(linha);
    if (!m || SEM_NUMERO.test(m[1])) continue;
    // a conta em texto, como o editor de fórmulas a escreveria na forma neutra
    const conta = m[2].replace(/"([^"]*)"|;\s+|(\d),(?=\d)/g, (tudo, aspas, casa) => (aspas !== undefined ? `\\text{"${aspas}"}` : casa ? `${casa}{,}` : ';'));
    // num ponto, numa lista de pontos e numa curva (x; y), a vírgula separa como entre argumentos, e o desenho não mostra os números lidos
    const r = avisoDaVirgula(/^(pontos?|curva3d)$/.test(m[1]) || conta.startsWith('(') ? `\\operatorname{p}\\left(${conta}\\right)` : conta);
    if (r?.recusa) return r;
    nota ??= r;
  }
  return nota;
}

/** A nota da vírgula de uma região. `lido`: a leitura do texto que o motor não lia e a pessoa corrigiu (folha/textoCru.ts). */
export function avisoDaVirgulaNaRegiao(tipo: string, conteudo: string, lido?: { de: string; latex: string } | null): AvisoDaVirgula | null {
  if (tipo === 'grafico') return avisoDaVirgulaNoGrafico(conteudo);
  if (tipo !== 'formula') return null;
  if (/\\texttt\{.*<\/su[pb]>/s.test(conteudo)) return { recusa: true, texto: t('formula.elevado_duvidoso') }; // elevadosDoHtml.ts
  if (lido?.de === conteudo) return avisoDaVirgula(lido.latex);
  return /^\s*\\texttt/.test(conteudo) ? null : avisoDaVirgula(conteudo); // o texto que o motor não lê fica sem número, com o motivo dele
}
