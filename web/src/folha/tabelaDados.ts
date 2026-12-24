// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Tabela de dados: o arquivo CSV ou o que se copiou da planilha vira vetores ou uma matriz da folha. Tudo acontece
// aqui, na própria página: nada vai para a rede. Regra de ouro: número nenhum é adivinhado em silêncio. O que tem duas
// leituras (1.234 pode ser mil duzentos e trinta e quatro ou um inteiro e 234 milésimos) vira pergunta, o que não é
// número é recusado com a linha, e o que o programa decidiu sozinho aparece escrito. Os números seguem como texto, sem
// passar por ponto flutuante. Funções puras; testes em testes/tabela-dados.test.mjs.

export type Separador = ';' | ',' | '\t' | ' ';
export type Decimal = ',' | '.';
/** O que a pessoa escolheu no quadro. Sem a chave, o programa procura a resposta na própria tabela. */
export interface Escolhas {
  separador?: Separador | 'nenhum'; decimal?: Decimal; titulos?: boolean;
  /** A primeira e a última linha do arquivo que valem (contadas de 1), com a dos títulos. */
  de?: number; ate?: number;
  /** A letra atrás do número é unidade? As linhas de total do fim entram nos dados? */
  unidade?: boolean; total?: boolean;
}
export interface Celula {
  texto: string;
  /** O número no jeito do MC (vírgula decimal, sem ponto de milhar), ou null. */
  numero: string | null;
  /** Por que não é número (null se é). */
  motivo: string | null;
}
export interface Coluna { titulo: string; nome: string; unidade: string; usar: boolean; numeros: number }
export interface LinhaDeDados { linha: number; celulas: Celula[] }
export interface Pergunta { sobre: 'separador' | 'decimal' | 'titulos' | 'unidade' | 'total'; texto: string; opcoes: { valor: string; rotulo: string }[] }
export interface Leitura {
  separador: Separador | null; decimal: Decimal | null; titulos: boolean;
  colunas: Coluna[]; linhas: LinhaDeDados[];
  perguntas: Pergunta[];
  /** O que o programa entendeu e não é óbvio; aparece no quadro. */
  avisos: string[];
}

/** O arquivo ou o texto não serve. A mensagem diz a linha quando há uma. */
export class TabelaRecusada extends Error {
  constructor(mensagem: string) { super(mensagem); this.name = 'TabelaRecusada'; }
}

export const MAX_BYTES = 5 * 1024 * 1024;
export const MAX_LINHAS = 100_000; // do arquivo; quantas cabem na folha quem diz é a fórmula (MAX_FORMULA)
export const MAX_COLUNAS = 50;
/** O motor lê fórmulas de até 10.000 caracteres (linear.py); a coluna maior que isto é recusada antes. */
export const MAX_FORMULA = 9_500;

// ---------- os bytes ----------

const NAO_E_TEXTO = 'Este arquivo não é um CSV. ';

/** Os bytes do arquivo em texto: UTF-8, UTF-16 com marca ou, se não for UTF-8 válido, Windows-1252. */
export function decodificar(bytes: Uint8Array): { texto: string; codificacao: string } {
  if (bytes.length > MAX_BYTES) throw new TabelaRecusada(`O arquivo tem ${emMb(bytes.length)}; o limite é ${emMb(MAX_BYTES)}.`);
  if (!bytes.length) throw new TabelaRecusada('O arquivo está vazio.');
  const comeca = (...b: number[]) => b.every((v, i) => bytes[i] === v);
  if (comeca(0x50, 0x4b) || comeca(0xd0, 0xcf, 0x11, 0xe0)) {
    throw new TabelaRecusada(NAO_E_TEXTO + 'Parece uma pasta do Excel ou do LibreOffice. Abra na planilha e salve como CSV, ou copie as células e cole aqui.');
  }
  if (comeca(0xff, 0xfe)) return { texto: new TextDecoder('utf-16le').decode(bytes), codificacao: 'UTF-16' };
  if (comeca(0xfe, 0xff)) return { texto: new TextDecoder('utf-16be').decode(bytes), codificacao: 'UTF-16' };
  if (bytes.includes(0)) throw new TabelaRecusada(NAO_E_TEXTO + 'Ele tem dados que não são texto.');
  try {
    return { texto: new TextDecoder('utf-8', { fatal: true }).decode(bytes), codificacao: 'UTF-8' };
  } catch {
    return { texto: new TextDecoder('windows-1252').decode(bytes), codificacao: 'Windows-1252' };
  }
}

function emMb(n: number): string { return `${(n / 1024 / 1024).toFixed(1).replace('.', ',')} MB`; }

// ---------- as células ----------

interface Registro { linha: number; celulas: string[] }

/** Parte o texto em linhas e células. Entre aspas, o separador e a quebra de linha fazem parte da célula; "" é uma aspa. */
export function partir(texto: string, separador: Separador | null): Registro[] {
  const saida: Registro[] = [];
  let celulas: string[] = [], celula = '', linha = 1, inicio = 1, i = 0;
  const aparar = (t: string) => t.replace(/^[\s\u00a0\ufeff]+|[\s\u00a0]+$/g, '');
  const fecharCelula = () => { celulas.push(aparar(celula)); celula = ''; };
  const fecharLinha = () => {
    fecharCelula();
    saida.push({ linha: inicio, celulas });
    if (saida.length > MAX_LINHAS) throw new TabelaRecusada(`São mais de ${milhar(MAX_LINHAS)} linhas. Reduza a tabela na planilha.`);
    celulas = [];
    inicio = linha;
  };
  while (i < texto.length) {
    const c = texto[i];
    if (c === '"' && aparar(celula) === '') { // a aspa só vale no começo da célula
      const abriu = linha;
      let dentro = '';
      i++;
      for (;;) {
        if (i >= texto.length) throw new TabelaRecusada(`Linha ${abriu}: abre aspas e não fecha.`);
        if (texto[i] === '"') {
          if (texto[i + 1] !== '"') { i++; break; }
          i++;
        }
        if (texto[i] === '\n') linha++;
        dentro += texto[i++];
      }
      while (i < texto.length && (texto[i] === ' ' || texto[i] === '\u00a0')) i++;
      if (i < texto.length && texto[i] !== separador && texto[i] !== '\n' && texto[i] !== '\r') {
        throw new TabelaRecusada(`Linha ${linha}: há texto depois das aspas (${mostrar(texto.slice(i, i + 12).split(/[\r\n]/)[0])}).`);
      }
      celula = dentro;
      if (dentro.trim() === '') celula = '';
      if (i < texto.length && texto[i] === separador) { fecharCelula(); i++; if (i >= texto.length) fecharLinha(); }
      continue;
    }
    if (separador !== null && c === separador) { fecharCelula(); i++; continue; }
    if (c === '\r' || c === '\n') {
      if (c === '\r' && texto[i + 1] === '\n') i++;
      i++; linha++;
      fecharLinha();
      continue;
    }
    celula += c;
    i++;
  }
  if (celula !== '' || celulas.length) fecharLinha();
  return saida;
}

function milhar(n: number): string { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.'); }
/** Um pedaço do que está na célula, para as mensagens. */
function mostrar(t: string): string {
  const limpo = t.replace(/\s+/g, ' ');
  return `"${limpo.length > 24 ? limpo.slice(0, 24) + '…' : limpo}"`;
}

// ---------- o número ----------

type Sinal = Decimal | null;
interface Exame {
  /** Tem cara de número (com a vírgula, com o ponto ou com os dois). */
  numero: boolean;
  /** O decimal que esta escrita prova; null se não prova nenhum. */
  prova: Sinal;
  /** Um sinal só, com três algarismos depois: pode ser milhar ou decimal. */
  dubio: boolean;
  motivo: string | null;
}

const MAX_EXPOENTE = 999;
const NEGATIVO = /^[\u2212\u2013]/; // o menos e o traço de alguns programas
const FORMA = /^([+-]?)([\d.,]*\d[\d.,]*)([eE][+-]?\d+)?$/;
const MESES = 'jan|fev|feb|mar|abr|apr|mai|may|jun|jul|ago|aug|set|sep|out|oct|nov|dez|dec';
const DATAS = [/^\d{1,2}h\d{2}(min)?$/i, /^\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}(\D.*)?$/, /^\d{1,2}:\d{2}(:\d{2}([.,]\d+)?)?( ?[ap]m)?$/i,
  new RegExp(`^(\\d{1,2}[-/ ])?(de )?(${MESES})[a-zç]*\\.?([-/ ](de )?\\d{2,4})?$`, 'i'), /^\d{1,2}\/\d{1,4}$/];

const COM_ESPACO = /^[+-]?[1-9]\d{0,2}(?:[ \u00a0\u202f]\d{3})+(?:[.,]\d+)?$/; // 12 500 e 1 234 567,89: o espaço separa o milhar
function semSinal(t: string): string {
  const n = t.replace(NEGATIVO, '-').replace(/([eE])[\u2212\u2013](?=\d+$)/, '$1-');
  return COM_ESPACO.test(n) ? n.replace(/[ \u00a0\u202f]/g, '') : n;
}

/** Palavras que multiplicam o número: tirar uma delas mudaria o valor. */
const MULTIPLICA = /\d\s*(mil|milh(?:ão|ões)|bi|bilh(?:ão|ões)|tri|trilh(?:ão|ões))(?!\p{L})/iu;
const potenciaDe = (palavra: string) => (/^mil$/i.test(palavra) ? '03' : /^m/i.test(palavra) ? '06' : /^b/i.test(palavra) ? '09' : '12');
/** O motivo e a saída quando a célula traz uma dessas palavras (null se não traz). */
function mudaOValor(t: string): string | null {
  const palavra = MULTIPLICA.exec(t)?.[1];
  return palavra ? `${mostrar(t)} não é só número: "${palavra}" muda o valor, e o programa não faz essa conta; escreva 3,5E+${potenciaDe(palavra)} no lugar de 3,5 ${palavra}` : null;
}

export function examinar(bruto: string): Exame {
  const nao = (motivo: string): Exame => ({ numero: false, prova: null, dubio: false, motivo });
  const t = semSinal(bruto);
  if (t === '') return nao('célula vazia');
  if (DATAS.some((d) => d.test(t))) return nao(`${mostrar(bruto)} parece data ou hora`);
  const m = FORMA.exec(t);
  if (!m) {
    if (/^#/.test(t)) return nao(`${mostrar(bruto)} é um erro ou uma coluna estreita da planilha`);
    if (/%$/.test(t)) return nao(`${mostrar(bruto)} está em porcentagem; mude o formato na planilha para número`);
    if (/^[+-]?\d[\d.,]*[\s\u00a0\u202f]+[\d.,]/.test(t)) return nao(`${mostrar(bruto)} tem espaço no meio do número`);
    const palavra = mudaOValor(t);
    if (palavra) return nao(palavra);
    if (/\d/.test(t)) return nao(`${mostrar(bruto)} mistura número e texto; deixe só o número na célula e, se houver unidade, escreva-a no título, como em Carga (kN)`);
    return nao(`${mostrar(bruto)} é texto`);
  }
  if (m[3] && Math.abs(Number(m[3].slice(1))) > MAX_EXPOENTE) return nao(`${mostrar(bruto)} tem expoente grande demais`);
  const corpo = m[2];
  const ok = (prova: Sinal, dubio = false): Exame => ({ numero: true, prova, dubio, motivo: null });
  const errado = () => nao(`${mostrar(bruto)} tem pontos e vírgulas fora do lugar`);
  const p = corpo.split('.').length - 1, v = corpo.split(',').length - 1;
  if (!p && !v) return ok(null);
  if (p && v) {
    const dec: Decimal = corpo.lastIndexOf(',') > corpo.lastIndexOf('.') ? ',' : '.';
    return milharCerto(corpo, dec) ? ok(dec) : errado();
  }
  const s: Decimal = p ? '.' : ',', outro: Decimal = p ? ',' : '.';
  if (p + v > 1) return milharCerto(corpo, outro) ? ok(outro) : errado();
  const [antes, depois] = corpo.split(s);
  // com expoente ninguém escreve milhar; "0,123" e "1234,567" também não são milhar
  return depois.length === 3 && /^[1-9]\d{0,2}$/.test(antes) && !m[3] ? ok(null, true) : ok(s);
}

/** Com `dec` de decimal, o outro sinal separa grupos de três algarismos? */
function milharCerto(corpo: string, dec: Decimal): boolean {
  const mil = dec === ',' ? '\\.' : ',', d = dec === ',' ? ',' : '\\.';
  return new RegExp(`^(\\d{1,3}(${mil}\\d{3})+|\\d+)(${d}\\d*)?$|^${d}\\d+$`).test(corpo);
}

/** O número escrito no jeito do MC (vírgula decimal, sem milhar), ou o motivo de não ser. */
export function converter(bruto: string, dec: Decimal | null): Celula {
  const e = examinar(bruto);
  if (!e.numero) return { texto: bruto, numero: null, motivo: e.motivo };
  const m = FORMA.exec(semSinal(bruto))!;
  const d = dec ?? ',';
  if (!milharCerto(m[2], d) || (m[3] && m[2].includes(d === ',' ? '.' : ','))) {
    return { texto: bruto, numero: null, motivo: `${mostrar(bruto)} não é número com ${NOME_DO_DECIMAL[d]}` };
  }
  let [inteiro, casas = ''] = m[2].split(d === ',' ? '.' : ',').join('').split(d);
  inteiro = inteiro.replace(/^0+(?=\d)/, '') || '0';
  const expoente = m[3] ? 'e' + m[3].slice(1).replace('+', '') : '';
  return { texto: bruto, numero: (m[1] === '-' ? '-' : '') + inteiro + (casas ? ',' + casas : '') + expoente, motivo: null };
}

const NOME_DO_DECIMAL: Record<Decimal, string> = { ',': 'vírgula decimal', '.': 'ponto decimal' };

// ---------- a tabela ----------

const NOME_DO_SEPARADOR: Record<Separador, string> = { ';': 'ponto e vírgula', ',': 'vírgula', '\t': 'tabulação', ' ': 'espaço' };

/** O separador que aparece fora das aspas na maior parte das linhas, na ordem tabulação, ponto e vírgula, vírgula. */
function acharSeparador(texto: string): Separador | null {
  const linhas = texto.replace(/"([^"]|"")*"/g, 'x').split(/\r\n|\r|\n/).filter((l) => l.trim()).slice(0, 300);
  for (const s of ['\t', ';', ','] as Separador[]) {
    if (linhas.filter((l) => l.includes(s)).length * 2 > linhas.length) return s;
  }
  return null;
}

const MOEDA = /^([+\-\u2212]?)\s*(R\$|US\$|U\$|\$|€|£)\s*|\s*(R\$|€|£|USD|BRL|EUR)$/g;

/** A linha inteira é um número só, em alguma das duas escritas, com ou sem moeda? 1,234.50; 1.234,50; 1,5; -R$ 1.234,50; 1 234,50. */
function umNumeroSo(linha: string): boolean { return examinar(linha.replace(MOEDA, '$1').trim().replace(/(\d)[\s\u00a0\u202f'’](?=\d{3})/g, '$1')).numero; }

const NUMERO_E_TEXTO = /^[+\-\u2212\u2013]?\s*([\d.,]*\d)(?:[ \u00a0\u202f]\d{3})*(?:,\d+)?\s*(?:(?:±|\+\/?-)\s*[\d.,]*\d.*|[^\d\s.,;ªº][^,;\t]*)$/u;
/** A linha é um número com alguma coisa em volta (3,5 mil; 1,5 ± 0,1; <0,5; R$ 1,5 mil)? Data e ordinal não são. */
function numeroComTexto(linha: string): boolean {
  const t = linha.replace(MOEDA, '$1').trim(), semMarca = t.replace(/^[<>≤≥≈~±=('’]+\s*/, '');
  if ([t, t.slice(t.indexOf(',') + 1)].some((x) => DATAS.some((d) => d.test(x)))) return false; // 1,2026-12-22: número e data, em duas colunas
  const m = NUMERO_E_TEXTO.exec(semMarca); // 7.6,47.7 V não é um número só: são duas colunas
  return (!!m && examinar(m[1]).numero) || (semMarca !== t && examinar(semMarca).numero);
}
/** Uma célula só, com número: sozinho, com moeda, com unidade ou com texto. */
function temUmNumero(linha: string): boolean { return umNumeroSo(linha) || numeroComTexto(linha); }

/** O título sem o que está entre aspas ou entre parênteses, par por par: em "Tempo (s),Distância (m)" a vírgula fica, em "Carga (kN, máx)" ela sai. */
function semParenteses(titulo: string): string {
  let t = titulo.replace(/"(?:[^"]|"")*"/g, 'x'), antes = '';
  while (t !== antes) { antes = t; t = t.replace(/\([^()]*\)|\[[^[\]]*\]/g, ''); }
  return t;
}

/** A vírgula separa colunas ou é do número? `dubia`: em toda linha com vírgula ela pode ser de um número só, e as duas leituras servem. `uma`: há um título de
 *  uma coluna por cima, e ele decide. Sem isto, 1,234.50 virava duas colunas, 1 e 234,50, e 1,5 mil virava 1, sem ninguém avisar. */
function virgulaDe(texto: string): 'colunas' | 'dubia' | 'uma' {
  const linhas = texto.split(/\r\n|\r|\n/).map((l) => l.trim()).filter(Boolean);
  const semVirgula = linhas.length > 1 && !semParenteses(linhas[0]).includes(',') && !temUmNumero(linhas[0]);
  const comVirgula = (semVirgula ? linhas.slice(1) : linhas).filter((l) => l.includes(','));
  if (comVirgula.length && comVirgula.every(temUmNumero)) return semVirgula ? 'uma' : 'dubia';
  // título com vírgula: "t,V" e "Tempo (s), Tensão (V)" são duas colunas; "Carga, em kN" pode ser uma só, com a vírgula do número embaixo
  const partes = semParenteses(linhas[0]).split(','), dados = linhas.slice(1).filter((l) => l.includes(','));
  if (partes.length < 2 || !dados.length || !dados.every(temUmNumero) || (linhas[0].match(/\([^()]*\)|\[[^[\]]*\]/g)?.length ?? 0) > 1) return 'colunas';
  const solta = partes.slice(1).some((x) => /^\s+\S/.test(x) || /^(em|de|do|da|no|na|com|por)\s/i.test(x)) && !dados.some((l) => /,\s/.test(l));
  return solta || dados.every((l) => numeroComTexto(l) && /%$|\d\s+\D/.test(l)) ? 'dubia' : 'colunas';
}

// ---------- o espaço entre as colunas ----------

const PEDACO = /(?:\([^()]*\)|\[[^[\]]*\]|\S)+(?:\s+(?:\([^()]*\)|\[[^[\]]*\]))*/g; // "Tempo (s)" é um pedaço só
const pedacos = (l: string): string[] => l.match(PEDACO) ?? [];

/** Toda linha é feita da mesma quantidade de números separados por espaço? `milhar`: as linhas também servem como um número só (1 100 pode ser mil e cem ou 1 e 100).
 *  null quando não é o caso, ou quando algo na tabela diz que o espaço é do número: o espaço fixo da planilha, um grupo 050, ou o título de uma coluna. */
function colunasPorEspaco(texto: string): { linha: string; milhar: boolean } | null {
  const linhas = texto.split(/\r\n|\r|\n/).map((l) => l.trim()).filter(Boolean);
  const numeros = (l: string) => { const p = l.split(/ +/); return p.length > 1 && p.every((c) => examinar(c).numero && !/[.,]$/.test(c)) ? p.length : 0; };
  const comTitulo = linhas.length > 1 && !numeros(linhas[0]) && !temUmNumero(linhas[0]) && !examinar(linhas[0]).numero;
  const dados = comTitulo ? linhas.slice(1) : linhas, n = numeros(dados[0] ?? '');
  if (!n || !dados.every((l) => numeros(l) === n)) return null;
  const milhar = dados.every((l) => COM_ESPACO.test(l));
  if (milhar && (dados.some((l) => / 0\d\d/.test(l)) || (comTitulo ? pedacos(linhas[0]).length !== n || /^[^([]*\s[^([]*[([][^([]*$/.test(linhas[0]) : dados.length < 2))) return null;
  return { linha: dados[0], milhar };
}
/** Troca o espaço entre as colunas por tabulação. O título com outra quantidade de pedaços fica inteiro na primeira coluna. */
function abrirEspacos(texto: string): string {
  const linhas = texto.split(/\r\n|\r|\n/).map(pedacos), n = maisComum(linhas.filter((p) => p.length).map((p) => p.length));
  const primeira = linhas.findIndex((p) => p.length);
  return linhas.map((p, k) => (k === primeira && p.length !== n && !p.some((c) => examinar(c).numero) ? p.join(' ') : p.join('\t'))).join('\n');
}

/** As duas leituras, com um número da própria tabela: "Uma coluna: 1234,50" e "2 colunas: 1 e 234,50". */
function leiturasDaVirgula(linha: string): { valor: string; rotulo: string }[] {
  const limpa = linha.replace(MOEDA, '$1').trim(), inteiro = converter(limpa, examinar(limpa).prova).numero;
  const partes = linha.split(',').map((c) => c.trim()), lidas = partes.map((c) => converter(c, examinar(c).prova).numero ?? c);
  return [{ valor: 'nenhum', rotulo: `Uma coluna: ${examinar(limpa).dubio ? linha : inteiro ?? linha}` },
    { valor: ',', rotulo: `${partes.length} colunas: ${lidas.slice(0, -1).join(', ')} e ${lidas[lidas.length - 1]}` }];
}

// o expoente que sobra (E+03) não é unidade: sem a trava, a leitura recuava e 1,50E+03 virava 1,50 com a unidade "E+03"
const COM_UNIDADE = /^([+\-\u2212\u2013]?\s*[\d.,]*\d(?:[ \u00a0\u202f]\d{3})*(?:[.,]\d+)?(?:[eE][+\-\u2212\u2013]?\d+)?)\s*(?![eE][+\-\u2212\u2013]?\d)(\[[^\]]+\]|%|[°˚µμΩ\p{L}][^\s,;]*)$/u;
const DINHEIRO = /[$€£]|^(BRL|USD|EUR)$/;
/** A unidade como a folha escreve: m² é m^2, kN·m é kN*m, e o º de ordinal em ºC é o grau. O micro tem dois sinais iguais na tela, e fica um só. */
function escreverUnidade(u: string): string { return u.trim().replace(/[º˚](?=[CF]$)/, '°').replace(/µ/g, 'μ').replace(/\u2126/g, 'Ω').replace(/²/g, '^2').replace(/³/g, '^3').replace(/·/g, '*'); }

/** Número com unidade que o programa conhece, em qualquer escrita que COM_UNIDADE lê: 25 ºC com o º do teclado, 1 500 ºC, 1 225.95 kg. Na primeira linha é valor, e não título. */
function valorComUnidade(celula: string, unidades: ReadonlySet<string>): boolean {
  const u = escreverUnidade(COM_UNIDADE.exec(celula)?.[2] ?? '').replace(/^\[|\]$/g, '');
  return !!u && (unidades.size ? unidadeConhecida(u, unidades) : /^°[CF]$/.test(u));
}

/** Uma coluna só, com a mesma unidade ou o % atrás de cada número: 1,5% ou 1,5 V. A vírgula é do número, e a unidade vai para a coluna. Antes, 1,5% virava 1 e 5%.
 *  Com unidades diferentes, recusa: uma coluna tem uma unidade. O que não é unidade (3,5 mil, 2 dúzias) também é recusado, e nunca apagado. null: não é o caso. */
function colunaComUnidade(texto: string, escolhas: Escolhas, unidades: ReadonlySet<string>): { texto: string; unidade: string; pergunta: Pergunta | null } | null {
  const linhas = texto.split(/\r\n|\r|\n/);
  const cheias = linhas.map((l, k) => ({ l: l.trim(), k })).filter((x) => x.l && x.k + 1 >= (escolhas.de ?? 1) && x.k < (escolhas.ate ?? Infinity));
  const comTitulo = cheias.length > 1 && (escolhas.titulos === true
    || (!temUmNumero(cheias[0].l) && !valorComUnidade(cheias[0].l, unidades) && !(escolhas.separador === 'nenhum' ? /[;\t]/ : /[,;\t]/).test(cheias[0].l)));
  const dados = comTitulo ? cheias.slice(1) : cheias;
  if (!dados.length || !dados.every((x) => numeroComTexto(x.l) || COM_UNIDADE.test(x.l)) || dados.some((x) => DATAS.some((d) => d.test(x.l)))) return null;
  // com tabulação no meio são duas colunas: só a unidade conhecida se junta ao número, e o resto é outra coluna; na frente, a primeira está vazia
  if (dados.some((x) => /^\s*\t/.test(linhas[x.k]))) return null;
  const duas = dados.some((x) => x.l.includes('\t'));
  for (const x of duas ? [] : dados) {
    const palavra = mudaOValor(x.l);
    if (palavra) throw new TabelaRecusada(`Linha ${x.k + 1}: ${palavra}.`);
  }
  const partes = dados.map((x) => COM_UNIDADE.exec(x.l));
  if (partes.some((p) => !p)) return null;
  const lidas = partes.map((p) => escreverUnidade(p![2].replace(/^\[|\]$/g, '')));
  const estranha = lidas.findIndex((u) => DINHEIRO.test(u) || (unidades.size > 0 && !unidadeConhecida(u, unidades)));
  if (duas && (estranha >= 0 || lidas.some((u) => u !== lidas[0]))) return null;
  if (estranha >= 0) {
    throw new TabelaRecusada(`Linha ${dados[estranha].k + 1}: em ${mostrar(dados[estranha].l)}, o programa não conhece "${lidas[estranha]}" como unidade. `
      + 'Deixe só o número nas células; se for uma medida, escreva no título uma unidade conhecida, como em Carga (kN).');
  }
  const outra = lidas.findIndex((u) => u !== lidas[0]);
  if (outra > 0) throw new TabelaRecusada(`Linha ${dados[outra].k + 1}: a unidade é ${lidas[outra]}, e na linha ${dados[0].k + 1} é ${lidas[0]}. Deixe uma unidade só na coluna.`);
  // uma letra só pode ser a turma ou o sexo (7 A, 15 F): sem o título ou os colchetes que confirmem, é pergunta. Número com casas ou potência na mesma célula
  // (1,5 V) não é turma, e um basta para a coluna toda
  const comCasas = !duas && partes.some((p) => /[.,]\d|\d[eE]/.test(p![1]));
  let pergunta: Pergunta | null = null;
  if (/^[A-Za-z]$/.test(lidas[0]) && !comCasas && !partes.every((p) => p![2].startsWith('[')) && !(comTitulo && nomeDoTitulo(cheias[0].l, 0, 1, new Set()).unidade === lidas[0])) {
    if (escolhas.unidade === false) return null;
    if (escolhas.unidade === undefined) {
      pergunta = { sobre: 'unidade', texto: `Em ${mostrar(dados[0].l)}, ${lidas[0]} é unidade?`,
        opcoes: [{ valor: 'sim', rotulo: 'É unidade' }, { valor: 'nao', rotulo: duas ? 'Não, é outra coluna' : 'Não' }] };
    }
  }
  dados.forEach((x, j) => { linhas[x.k] = partes[j]![1]; });
  return { texto: linhas.join('\n'), unidade: lidas[0], pergunta };
}

/** O título "Carga (kN, máx),Tempo" partido pela vírgula de dentro do parêntese volta a ter as colunas dos dados. */
function juntarParenteses(r: Registro, colunas: number): Registro {
  if (r.celulas.length <= colunas) return r;
  const juntas: string[] = [];
  let abertos = 0;
  for (const c of r.celulas) {
    if (abertos > 0) juntas[juntas.length - 1] += ', ' + c; else juntas.push(c);
    abertos += (c.match(/[([]/g)?.length ?? 0) - (c.match(/[)\]]/g)?.length ?? 0);
  }
  return juntas.length === colunas ? { ...r, celulas: juntas } : r;
}

const TOTAL = /^(sub-?total|total|soma|m[ée]dia)(?!\p{L})/iu;

/** Lê a tabela. Nunca devolve um número de leitura duvidosa sem uma pergunta em `perguntas`, nem tira da célula um texto que não entendeu.
 *  `unidades`: os nomes do catálogo do motor; vazio, ele ainda não chegou, e a unidade segue como está escrita. */
export function lerTabela(entrada: string, escolhas: Escolhas = {}, usadas: (boolean | undefined)[] = [], unidades: ReadonlySet<string> = new Set()): Leitura {
  let texto = entrada.replace(/^\ufeff/, '');
  const perguntas: Pergunta[] = [], avisos: string[] = [];
  let puladas = 0;
  let sepDoArquivo: Separador | null = null;
  const marca = /^sep=(.)\r?\n/i.exec(texto); // a linha que algumas planilhas põem no começo
  if (marca && [';', ',', '\t'].includes(marca[1])) { sepDoArquivo = marca[1] as Separador; texto = texto.slice(marca[0].length); puladas = 1; }
  if (!texto.trim()) throw new TabelaRecusada('Não há dados para ler.');

  const comUnidade = !sepDoArquivo && (escolhas.separador ?? 'nenhum') === 'nenhum' ? colunaComUnidade(texto, escolhas, unidades) : null;
  if (comUnidade) {
    texto = comUnidade.texto;
    if (comUnidade.pergunta) perguntas.push(comUnidade.pergunta);
    else avisos.push(`A unidade ${comUnidade.unidade} saiu das células e foi para a coluna.`);
  }
  let separador: Separador | null;
  if (comUnidade) separador = null;
  else if (escolhas.separador !== undefined) separador = escolhas.separador === 'nenhum' ? null : escolhas.separador;
  else {
    separador = sepDoArquivo ?? acharSeparador(texto);
    const trecho = texto.split(/\r\n|\r|\n/).slice((escolhas.de ?? 1) - 1, escolhas.ate).join('\n'); // só as linhas escolhidas dizem de quem é a vírgula
    const lida = separador === ',' && !sepDoArquivo ? virgulaDe(trecho) : 'colunas';
    const espaco = !sepDoArquivo && (separador === null || separador === ',') ? colunasPorEspaco(trecho) : null;
    if (lida === 'uma') separador = null;
    if (lida === 'dubia') {
      const linha = trecho.split('\n').map((l) => l.trim()).find((l) => l.includes(',') && temUmNumero(l))!;
      perguntas.push({ sobre: 'separador', texto: `Em ${mostrar(linha)}, a vírgula é do número ou separa colunas?`, opcoes: leiturasDaVirgula(linha) });
    }
    if (espaco) {
      const { linha, milhar } = espaco, ps = linha.split(/ +/), so = converter(linha, examinar(linha).prova).numero;
      const opcao = { valor: ' ', rotulo: `${ps.length} colunas: ${ps.slice(0, -1).join('; ')} e ${ps[ps.length - 1]}` };
      if (lida === 'dubia') perguntas[perguntas.length - 1].opcoes.push({ ...opcao, rotulo: opcao.rotulo + ', pelo espaço' });
      else {
        separador = null;
        perguntas.push({ sobre: 'separador', texto: `Em ${mostrar(linha)}, o espaço é do número ou separa colunas?`,
          opcoes: milhar ? [{ valor: 'nenhum', rotulo: `Uma coluna: ${so ?? linha}` }, opcao] : [opcao, { valor: 'nenhum', rotulo: `Uma coluna: ${linha}` }] });
      }
    }
  }
  let registros = partir(separador === ' ' ? abrirEspacos(texto) : texto, separador === ' ' ? '\t' : separador).map((r) => ({ ...r, linha: r.linha + puladas }));
  if (escolhas.de !== undefined) registros = registros.filter((r) => r.linha >= escolhas.de!);
  if (escolhas.ate !== undefined) registros = registros.filter((r) => r.linha <= escolhas.ate!);
  const cheia = (r: Registro) => r.celulas.some((c) => c !== '');
  while (registros.length && !cheia(registros[registros.length - 1])) registros.pop();
  while (registros.length && !cheia(registros[0])) registros.shift();
  if (!registros.length) throw new TabelaRecusada('Não há dados nas linhas escolhidas.');
  const vazias = registros.filter((r) => !cheia(r)).map((r) => r.linha);
  if (vazias.length) avisos.push(`${plural(vazias.length, 'linha em branco', 'linhas em branco')} fora da conta: ${listar(vazias)}.`);
  registros = registros.filter(cheia);
  if (separador === ',' && registros.length > 1) registros[0] = juntarParenteses(registros[0], Math.max(...registros.slice(1).map((r) => r.celulas.length)));

  // colunas vazias do fim (a planilha costuma sobrar com elas) não contam
  const largura = (r: Registro) => { let n = r.celulas.length; while (n > 0 && r.celulas[n - 1] === '') n--; return n; };
  const n = Math.max(...registros.map(largura));
  if (n > MAX_COLUNAS) throw new TabelaRecusada(`São ${n} colunas; o limite é ${MAX_COLUNAS}. Copie só as colunas que vai usar.`);
  const comum = maisComum(registros.map(largura));
  // a planilha completa a linha com separadores; uma linha mais larga que as outras é sinal de vírgula ou aspas fora do lugar
  const esperada = Math.max(maisComum(registros.map((r) => r.celulas.length)), largura(registros[0]));
  const primeiraMaior = registros.find((r) => largura(r) > esperada);
  if (primeiraMaior && registros.length > 2) {
    throw new TabelaRecusada(`Linha ${primeiraMaior.linha}: tem ${plural(largura(primeiraMaior), 'célula', 'células')}, e as outras têm ${comum}. `
      + (separador === ',' ? 'Se os números usam vírgula decimal, salve o CSV com ponto e vírgula entre as colunas.' : 'Confira essa linha na planilha.'));
  }
  if (largura(registros[0]) < comum && separador === ',' && registros[0].celulas.some((c) => c && !examinar(c).numero)) {
    throw new TabelaRecusada(`Linha ${registros[1]?.linha ?? registros[0].linha}: tem ${plural(comum, 'célula', 'células')}, e o título tem ${largura(registros[0])}. `
      + 'Se os números usam vírgula decimal, salve o CSV com ponto e vírgula entre as colunas.');
  }

  // título: a primeira linha com texto. Metade texto, metade número, a pessoa diz.
  const primeira = registros[0].celulas.slice(0, n);
  const ditas = primeira.filter((c) => c !== '');
  const comTexto = ditas.filter((c) => !examinar(c).numero).length;
  // quem respondeu que o A de "7 A" é outra coluna já disse que a linha tem dados
  const jaSaoDados = escolhas.unidade === false && comTexto < ditas.length;
  let titulos = escolhas.titulos ?? (comTexto > 0 && !jaSaoDados);
  if (escolhas.titulos === undefined && comTexto > 0 && comTexto < ditas.length && !jaSaoDados) {
    perguntas.push({ sobre: 'titulos', texto: `A linha ${registros[0].linha} (${ditas.slice(0, 4).join('; ')}) é o título das colunas ou já são dados?`,
      opcoes: [{ valor: 'sim', rotulo: 'É o título' }, { valor: 'nao', rotulo: 'São dados' }] });
  } else if (escolhas.titulos === undefined && comTexto > 0 && !jaSaoDados) {
    // "1,5 V" na primeira linha tem cara de dado, e como título sumiria da conta; "7 dias", ou "5%" ao lado de "Dose", costuma ser título, e basta dizer
    const deDado = ditas.filter((c) => temUmNumero(c)), escrita = `A linha ${registros[0].linha} (${ditas.slice(0, 4).join('; ')})`;
    const unidadeDe = (c: string) => escreverUnidade(COM_UNIDADE.exec(c)?.[2] ?? ''), deTexto = deDado.length < ditas.length;
    const forte = (c: string) => MULTIPLICA.test(c) || umNumeroSo(c) || DINHEIRO.test(c) || (!deTexto && (/\d[.,]\d|\d[eE][+-]?\d|%$/.test(c)
      || (n === 1 && (!unidades.size || !unidadeDe(c) || unidadeConhecida(unidadeDe(c), unidades)))));
    if (deDado.some(forte)) {
      perguntas.push({ sobre: 'titulos', texto: `${escrita} é o título das colunas ou já são dados?`,
        opcoes: [{ valor: 'sim', rotulo: 'É o título' }, { valor: 'nao', rotulo: 'São dados' }] });
    } else if (deDado.length || ditas.some((c) => valorComUnidade(c, unidades))) avisos.push(`${escrita} foi lida como título, e não como dados.`);
  } else if (escolhas.titulos === undefined && n > 1 && !primeira[0] && registros.length > 1 && registros.slice(1).every((r) => r.celulas[0] && !examinar(r.celulas[0]).numero)) {
    // o canto vazio, com anos ao lado e nomes embaixo: tabela de dupla entrada
    perguntas.push({ sobre: 'titulos', texto: `A linha ${registros[0].linha} (${ditas.slice(0, 4).join('; ')}) é o título das colunas ou já são dados?`,
      opcoes: [{ valor: 'sim', rotulo: 'É o título' }, { valor: 'nao', rotulo: 'São dados' }] });
  }
  let dados = titulos ? registros.slice(1) : registros;
  if (!dados.length) throw new TabelaRecusada('A tabela só tem a linha do título.');

  // Total, Soma ou Média no fim somaria duas vezes o que está em cima: a pessoa diz se entra
  let fim = dados.length;
  while (n > 1 && fim > 1 && dados[fim - 1].celulas.some((c) => TOTAL.test(c)) && dados[fim - 1].celulas.some((c) => examinar(c).numero)) fim--;
  if (fim < dados.length) {
    const fora = dados.slice(fim), quais = fora.map((r) => `linha ${r.linha}, ${r.celulas.find((c) => TOTAL.test(c))}`).join('; ');
    if (escolhas.total === undefined) {
      perguntas.push({ sobre: 'total', texto: `O fim da tabela (${quais}) entra nos dados?`, opcoes: [{ valor: 'nao', rotulo: 'Não, fica de fora' }, { valor: 'sim', rotulo: 'Entra' }] });
    } else if (!escolhas.total) { dados = dados.slice(0, fim); avisos.push(`Fora dos dados: ${quais}.`); }
  }

  // o decimal sai do que está escrito nas colunas em uso, nunca do costume
  const numeros = Array.from({ length: n }, (_, k) => dados.filter((r) => examinar(r.celulas[k] ?? '').numero).length);
  const emUso = numeros.map((q, k) => usadas[k] ?? q > 0);
  const provas: Partial<Record<Decimal, { linha: number; texto: string }>> = {};
  const dubios: { linha: number; texto: string }[] = [];
  for (const r of dados) {
    r.celulas.forEach((c, k) => {
      if (!emUso[k]) return;
      const e = examinar(c);
      if (e.prova) provas[e.prova] ??= { linha: r.linha, texto: c };
      if (e.dubio) dubios.push({ linha: r.linha, texto: c });
    });
  }
  let decimal: Decimal | null = escolhas.decimal ?? null;
  const opcoes = (exemplo: string) => {
    const lido = (d: Decimal) => converter(exemplo, d).numero ?? '?';
    return [{ valor: ',', rotulo: `Vírgula decimal: ${exemplo} é ${lido(',')}` }, { valor: '.', rotulo: `Ponto decimal: ${exemplo} é ${lido('.')}` }];
  };
  if (!decimal) {
    const v = provas[','], p = provas['.'];
    if (v && p) {
      perguntas.push({ sobre: 'decimal', texto: `A linha ${v.linha} usa vírgula decimal (${v.texto}) e a linha ${p.linha} usa ponto (${p.texto}). Qual vale? A outra será recusada.`,
        opcoes: [{ valor: ',', rotulo: 'Vírgula decimal' }, { valor: '.', rotulo: 'Ponto decimal' }] });
    } else if (v || p) {
      decimal = v ? ',' : '.';
      // o número que fica como estava escrito (12,000 com vírgula decimal) não precisa de explicação
      if (dubios.length && converter(dubios[0].texto, decimal).numero !== dubios[0].texto) {
        const d = dubios[0], prova = (v ?? p)!;
        avisos.push(`${d.texto} (linha ${d.linha}) foi lido como ${converter(d.texto, decimal).numero}, porque ${prova.texto} (linha ${prova.linha}) usa ${NOME_DO_DECIMAL[decimal]}.`);
      }
    } else if (dubios.length) {
      const d = dubios[0];
      perguntas.push({ sobre: 'decimal', texto: `${d.texto} (linha ${d.linha}) tem duas leituras, e nada na tabela diz qual é a certa. Qual vale?`, opcoes: opcoes(d.texto) });
    }
  }
  const comMilhar = !decimal ? 0 : dados.reduce((s, r) => s + r.celulas.filter((c, k) => emUso[k] && examinar(c).numero
    && c.includes(decimal === ',' ? '.' : ',')).length, 0);
  if (comMilhar) avisos.push(`${plural(comMilhar, 'número com separador de milhar', 'números com separador de milhar')} (${decimal === ',' ? 'ponto' : 'vírgula'}), que saiu na leitura.`);

  const linhas = dados.map((r) => ({ linha: r.linha, celulas: Array.from({ length: n }, (_, k) => converter(r.celulas[k] ?? '', decimal)) }));
  const nomes = new Set<string>();
  const colunas = numeros.map((q, k) => {
    const titulo = titulos ? (registros[0].celulas[k] ?? '').replace(/\s+/g, ' ') : '';
    const { nome, unidade: escrita, sobrou } = nomeDoTitulo(titulo, k, n, nomes);
    nomes.add(nome);
    const unidade = unidades.size && !unidadeConhecida(escrita, unidades) ? '' : escrita;
    if (emUso[k] && !unidade && !comUnidade && (escrita || sobrou)) {
      avisos.push(`${mostrar(sobrou)}, do título, não é unidade que o programa conheça: a coluna entra sem unidade.`);
    }
    if (comUnidade && unidade && unidade !== comUnidade.unidade) throw new TabelaRecusada(`O título diz ${unidade}, e as células dizem ${comUnidade.unidade}. Deixe uma unidade só.`);
    return { titulo, nome, unidade: unidade || (comUnidade?.unidade ?? ''), usar: emUso[k], numeros: q };
  });
  colunas.forEach((c, k) => {
    // antes da resposta sobre o separador, as colunas ainda não são essas
    if (c.usar || usadas[k] !== undefined || perguntas.some((p) => p.sobre === 'separador')) return;
    const mista = linhas.find((l) => /porcentagem|mistura|muda o valor/.test(l.celulas[k].motivo ?? ''));
    if (mista) avisos.push(`A coluna ${k + 1}${c.titulo ? ` (${c.titulo})` : ''} ficou de fora. Linha ${mista.linha}: ${mista.celulas[k].motivo}.`);
    else if (linhas.some((l) => l.celulas[k].texto)) avisos.push(`A coluna ${k + 1}${c.titulo ? ` (${c.titulo})` : ''} não tem número e ficou de fora.`);
  });
  return { separador, decimal, titulos, colunas, linhas, perguntas, avisos };
}

export function nomeDoSeparador(s: Separador | null): string { return s === null ? 'nenhum (uma coluna)' : NOME_DO_SEPARADOR[s]; }
function plural(n: number, um: string, varios: string): string { return `${milhar(n)} ${n === 1 ? um : varios}`; }
function listar(ns: number[]): string { return ns.slice(0, 8).join(', ') + (ns.length > 8 ? `, e mais ${ns.length - 8}` : ''); }
function maisComum(ns: number[]): number {
  const vezes = new Map<number, number>();
  for (const n of ns) vezes.set(n, (vezes.get(n) ?? 0) + 1);
  return [...vezes].sort((a, b) => b[1] - a[1] || b[0] - a[0])[0][0];
}

// ---------- nomes e unidades ----------

const NOME = /^\p{L}[\p{L}\p{N}]*(_[\p{L}\p{N}]+)?$/u;
/** Nomes que já querem dizer outra coisa numa fórmula: a coluna com um deles pediria outro nome. */
const RESERVADOS = new Set(['e', 'i', 'j', 'π', 'pi', 'ou', 'xor', 'não', 'and', 'or', 'not']);

/** O problema do nome (null se serve). `funcoes`: os nomes das funções prontas. */
export function problemaDoNome(nome: string, funcoes: ReadonlySet<string> = new Set()): string | null {
  if (!nome) return 'falta o nome';
  if (!NOME.test(nome)) return `${mostrar(nome)} não serve de nome: comece com letra e use só letras, números e um _ para o índice`;
  if (RESERVADOS.has(nome) || funcoes.has(nome)) return `${mostrar(nome)} já tem outro sentido nas fórmulas; escolha outro nome`;
  return null;
}

const UNIDADE = /^[\p{L}°%µμΩ][\p{L}°%µμΩ\d*·/^()\- ]*$|^1\/[\p{L}\d^]+$/u;

/** O nome e a unidade tirados do título da coluna: "Tempo (s)", "V_out [mV]" e "T / K". O título inteiro vira a legenda. `sobrou`: o que estava no lugar da unidade. */
function nomeDoTitulo(titulo: string, k: number, n: number, ja: Set<string>): { nome: string; unidade: string; sobrou: string } {
  const m = /^(.*?)\s*(?:\(([^()]*(?:\([^()]*\)[^()]*)*)\)|\[([^\]]*)\]|\s\/\s(.+))\s*$/.exec(titulo);
  const sobrou = (m?.[2] ?? m?.[3] ?? m?.[4] ?? '').trim(), u = escreverUnidade(sobrou);
  const unidade = UNIDADE.test(u) ? u : '';
  const base = (m ? m[1] : titulo).trim();
  const palavras = base.split(/[^\p{L}\p{N}_]+/u).filter(Boolean);
  let nome = NOME.test(base) ? base : palavras.find((p) => NOME.test(p) && p.length > 0) ?? '';
  if (!nome || problemaDoNome(nome)) nome = k === 0 ? 'x' : n === 2 ? 'y' : `y_${k}`;
  const raiz = nome.split('_')[0];
  for (let q = 2; ja.has(nome); q++) nome = `${raiz}_${q}`;
  return { nome, unidade, sobrou };
}

// ---------- a fórmula ----------

const GREGAS: Record<string, string> = { α: 'alpha', β: 'beta', γ: 'gamma', δ: 'delta', ε: 'varepsilon', ζ: 'zeta', η: 'eta', θ: 'theta', κ: 'kappa',
  λ: 'lambda', μ: 'mu', µ: 'mu', ν: 'nu', ξ: 'xi', ρ: 'rho', σ: 'sigma', τ: 'tau', φ: 'varphi', χ: 'chi', ψ: 'psi', ω: 'omega',
  Γ: 'Gamma', Δ: 'Delta', Θ: 'Theta', Λ: 'Lambda', Σ: 'Sigma', Φ: 'Phi', Ψ: 'Psi', Ω: 'Omega' };

/** O nome em LaTeX, como o motor o escreve (`V_out` vira `V_{out}`, `θ` vira `\theta`). */
export function nomeLatex(nome: string): string {
  const grega = (t: string) => (Object.hasOwn(GREGAS, t) ? `\\${GREGAS[t]}` : t);
  const [base, sub] = nome.split('_');
  return grega(base) + (sub ? `_{${grega(sub)}}` : '');
}

export function unidadeLatex(u: string): string {
  return u ? `\\left\\lbrack \\mathrm{${u.replace(/%/g, '\\%').replace(/\*/g, '\\cdot ')}}\\right\\rbrack ` : '';
}

/** O litro também se escreve com l, e o ohm por extenso: o motor aceita, e o catálogo dele só mostra uma escrita. */
const MESMA_UNIDADE: [RegExp, string][] = [[/ohm$/, 'Ω'], [/l$/, 'L']];
const PREFIXOS = ['da', ...'YZEPTGMkhdcmµμnpfazy'];
/** Todas as partes da unidade são conhecidas? (`conhecidas`: os nomes do catálogo do motor, sem prefixo) */
export function unidadeConhecida(u: string, conhecidas: ReadonlySet<string>): boolean {
  const partes = u.replace(/µ/g, 'μ').replace(/\u2126/g, 'Ω').split(/[\s*·/^()\d-]+/).filter(Boolean);
  const vale = (p: string) => conhecidas.has(p) || PREFIXOS.some((x) => p.startsWith(x) && conhecidas.has(p.slice(x.length)));
  return partes.length > 0 && partes.every((p) => vale(p) || MESMA_UNIDADE.some(([de, para]) => de.test(p) && conhecidas.has(para) && (p.replace(de, '') === '' || PREFIXOS.includes(p.replace(de, '')))));
}

/** A unidade da matriz: a das colunas em uso, se é a mesma. Diferentes, nenhuma entra, e o quadro diz (sem isto, 5% na matriz virava 5). */
export function unidadeParaMatriz(colunas: { usar: boolean; unidade: string }[]): { unidade: string; aviso: string | null } {
  const vistas = [...new Set(colunas.filter((c) => c.usar).map((c) => c.unidade))];
  if (vistas.length < 2) return { unidade: vistas[0] ?? '', aviso: null };
  return { unidade: '', aviso: `As colunas têm unidades diferentes (${vistas.map((u) => u || 'sem unidade').join(', ')}), e a matriz tem uma só: as delas não entram. Com um vetor por coluna, cada uma leva a sua.` };
}

export interface Problema { linha: number; coluna: number; texto: string }
export interface OpcoesDeSaida {
  como: 'vetores' | 'matriz'; colunas: { usar: boolean; nome: string; unidade: string }[];
  nomeDaMatriz?: string; unidadeDaMatriz?: string;
  /** Tira a linha inteira quando uma das células em uso não é número (o par de dados não se desfaz). */
  pularRuins?: boolean; funcoes?: ReadonlySet<string>;
}
export interface FormulaDeDados {
  nome: string; latex: string; legenda: string; linhas: number; colunas: number;
  /** Do vetor: o que o ajuste de curva usa (ajusteNaFolha.ts). */
  unidade: string; titulo: string; valores: string[];
}
export interface Saida {
  formulas: FormulaDeDados[];
  /** As células em uso que não são número. Com `pularRuins`, as linhas delas saíram e estão em `puladas`. */
  problemas: Problema[]; puladas: number[];
  /** O que impede de inserir (null: pode). */
  recusa: string | null;
}

/** As fórmulas que entram na folha. Se algo impede, `recusa` diz o quê e onde, e nenhuma fórmula sai. */
export function montarSaida(l: Leitura, op: OpcoesDeSaida): Saida {
  const usadas = op.colunas.map((c, k) => (c.usar ? k : -1)).filter((k) => k >= 0);
  const problemas: Problema[] = [];
  for (const r of l.linhas) for (const k of usadas) if (r.celulas[k].motivo) problemas.push({ linha: r.linha, coluna: k, texto: r.celulas[k].motivo! });
  const ruins = new Set(problemas.map((p) => p.linha));
  const boas = op.pularRuins ? l.linhas.filter((r) => !ruins.has(r.linha)) : l.linhas;
  const puladas = op.pularRuins ? [...ruins] : [];
  const parar = (recusa: string): Saida => ({ formulas: [], problemas, puladas, recusa });
  if (l.perguntas.length) return parar('Responda à pergunta sobre a tabela.');
  if (!usadas.length) return parar('Escolha ao menos uma coluna.');
  if (problemas.length && !op.pularRuins) {
    const [p] = problemas;
    return parar(`Linha ${p.linha}, coluna ${p.coluna + 1}: ${p.texto}.` + (problemas.length > 1 ? ` E mais ${plural(problemas.length - 1, 'célula', 'células')}.` : ''));
  }
  if (!boas.length) return parar('Nenhuma linha tem número em todas as colunas escolhidas.');
  const formulas: FormulaDeDados[] = [];
  const escrever = (nome: string, unidade: string, colunas: number[], legenda: string): string | null => {
    const texto = boas.map((r) => colunas.map((k) => r.celulas[k].numero).join('; ')).join(' | ');
    if (texto.length > MAX_FORMULA) {
      const cabem = Math.floor(boas.length * MAX_FORMULA / texto.length);
      return `${nome}: ${plural(boas.length, 'linha não cabe', 'linhas não cabem')} numa fórmula. Escolha um trecho de até ${milhar(Math.max(1, Math.floor(cabem / 10) * 10))} linhas, ou reduza a tabela na planilha.`;
    }
    const corpo = boas.map((r) => colunas.map((k) => r.celulas[k].numero!.replace(',', '{,}')).join('&')).join('\\\\');
    formulas.push({ nome, latex: `${nomeLatex(nome)}:=\\begin{bmatrix}${corpo}\\end{bmatrix}${unidadeLatex(unidade)}`, legenda, linhas: boas.length, colunas: colunas.length,
      unidade, titulo: colunas.length === 1 ? l.colunas[colunas[0]].titulo : '', valores: boas.flatMap((r) => colunas.map((k) => r.celulas[k].numero!)) });
    return null;
  };
  if (op.como === 'matriz') {
    const nome = op.nomeDaMatriz ?? 'M';
    const ruim = problemaDoNome(nome, op.funcoes);
    if (ruim) return parar(`Nome da matriz: ${ruim}.`);
    const grande = escrever(nome, op.unidadeDaMatriz ?? '', usadas, '');
    return grande ? parar(grande) : { formulas, problemas, puladas, recusa: null };
  }
  const vistos = new Set<string>();
  for (const k of usadas) {
    const { nome, unidade } = op.colunas[k];
    const ruim = problemaDoNome(nome, op.funcoes) ?? (vistos.has(nome) ? `${mostrar(nome)} está em duas colunas` : null);
    if (ruim) return parar(`Coluna ${k + 1}: ${ruim}.`);
    vistos.add(nome);
    const titulo = l.colunas[k].titulo;
    const repete = titulo.replace(/[\s()[\]/]/g, '') === nome + unidade.trim(); // "Tempo (s)" já está dito em Tempo := […] [s]
    const grande = escrever(nome, unidade.trim(), [k], repete ? '' : titulo);
    if (grande) return parar(grande);
  }
  return { formulas, problemas, puladas, recusa: null };
}

/** O texto da área de transferência tem cara de tabela? (duas células ou duas linhas, com algum número) */
export function pareceTabela(texto: string): boolean {
  if (texto.length > MAX_BYTES || !/\d/.test(texto)) return false;
  const linhas = texto.split(/\r\n|\r|\n/).filter((l) => l.trim());
  if (texto.includes('\t')) return linhas.some((l) => l.split('\t').some((c) => examinar(c.trim()).numero));
  return linhas.length >= 2 && linhas.filter((l) => l.split(';').some((c) => examinar(c.trim()).numero)).length * 2 >= linhas.length;
}
