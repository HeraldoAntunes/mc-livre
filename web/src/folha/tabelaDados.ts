// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Tabela de dados: o arquivo CSV ou o que se copiou da planilha vira vetores ou uma matriz da folha. Tudo acontece
// aqui, na própria página: nada vai para a rede. Regra de ouro: número nenhum é adivinhado em silêncio. O que tem duas
// leituras (1.234 pode ser mil duzentos e trinta e quatro ou um inteiro e 234 milésimos) vira pergunta, o que não é
// número é recusado com a linha, e o que o programa decidiu sozinho aparece escrito. Os números seguem como texto, sem
// passar por ponto flutuante. Funções puras; testes em testes/tabela-dados.test.mjs.
import { t } from '../textos.ts';
import { comoSeDigita } from '../unidade.ts';
import { contagem } from '../sintaxe.ts';

export type Separador = ';' | ',' | '\t' | ' ';
export type Decimal = ',' | '.';
/** O que a pessoa escolheu no quadro. Sem a chave, o programa procura a resposta na própria tabela. */
export interface Escolhas {
  separador?: Separador | 'nenhum'; decimal?: Decimal; titulos?: boolean;
  /** A primeira e a última linha do arquivo que valem (contadas de 1), com a dos títulos. */
  de?: number; ate?: number;
  /** A letra atrás do número é unidade? As linhas de total do fim entram nos dados? */
  unidade?: boolean; total?: boolean;
  /** O C ou o F de "T (C)" é grau? O S de "t (S)" é segundo? */
  grau?: boolean; segundo?: boolean;
}
export interface Celula {
  texto: string;
  /** O número no jeito do MC (vírgula decimal, sem ponto de milhar), ou null. */
  numero: string | null;
  /** Por que não é número (null se é). */
  motivo: string | null;
  /** Não é número, mas traz um: porcentagem, número com texto, "3,5 mil". */
  quase?: true;
}
export interface Coluna { titulo: string; nome: string; unidade: string; usar: boolean; numeros: number }
export interface LinhaDeDados { linha: number; celulas: Celula[] }
export interface Pergunta { sobre: 'separador' | 'decimal' | 'titulos' | 'unidade' | 'total' | 'grau' | 'segundo'; texto: string; opcoes: { valor: string; rotulo: string }[] }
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

/** Os bytes do arquivo em texto: UTF-8, UTF-16 com marca ou, se não for UTF-8 válido, Windows-1252. */
export function decodificar(bytes: Uint8Array): { texto: string; codificacao: string } {
  if (bytes.length > MAX_BYTES) throw new TabelaRecusada(t('dados.arquivo_limite', { n: { numero: emMb(bytes.length) }, MAX_BYTES: { numero: emMb(MAX_BYTES) } }));
  if (!bytes.length) throw new TabelaRecusada(t('dados.arquivo_vazio'));
  const comeca = (...b: number[]) => b.every((v, i) => bytes[i] === v);
  if (comeca(0x50, 0x4b) || comeca(0xd0, 0xcf, 0x11, 0xe0)) {
    throw new TabelaRecusada(t('dados.recusa.e_planilha'));
  }
  if (comeca(0xff, 0xfe)) return { texto: new TextDecoder('utf-16le').decode(bytes), codificacao: 'UTF-16' };
  if (comeca(0xfe, 0xff)) return { texto: new TextDecoder('utf-16be').decode(bytes), codificacao: 'UTF-16' };
  if (bytes.includes(0)) throw new TabelaRecusada(t('dados.recusa.nao_e_texto'));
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
  const aparar = (t: string) => t.trim();
  const fecharCelula = () => { celulas.push(aparar(celula)); celula = ''; };
  const fecharLinha = () => {
    fecharCelula();
    saida.push({ linha: inicio, celulas });
    if (saida.length > MAX_LINHAS) throw new TabelaRecusada(t('dados.linhas_reduza_tabela_planilha', { MAX_LINHAS: milhar(MAX_LINHAS) }));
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
        if (i >= texto.length) throw new TabelaRecusada(t('dados.linha_abre_aspas_fecha', { abriu }));
        if (texto[i] === '"') {
          if (texto[i + 1] !== '"') { i++; break; }
          i++;
        }
        if (texto[i] === '\n') linha++;
        dentro += texto[i++];
      }
      while (i < texto.length && (texto[i] === ' ' || texto[i] === '\u00a0')) i++;
      if (i < texto.length && texto[i] !== separador && texto[i] !== '\n' && texto[i] !== '\r') {
        throw new TabelaRecusada(t('dados.linha_ha_texto_depois_aspas', { linha, n: mostrar(texto.slice(i, i + 12).split(/[\r\n]/)[0]) }));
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

function milhar(n: number): string { return contagem(n, t.idioma); }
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
  motivo: string | null; quase?: true;
}

/** Acima disto a célula é texto, e não número nem número com unidade: as expressões abaixo custam o quadrado do tamanho, e um texto comprido travava a tela. */
const LONGA = 200;
/** O máximo de letras numa célula, o mesmo do Excel. */
export const MAX_CELULA = 32_767;
const MAX_EXPOENTE = 999;
const NEGATIVO = /^[\u2212\u2013]/; // o menos e o traço de alguns programas
const FORMA = /^([+-]?)([\d.,]*\d[\d.,]*)([eE][+-]?\d+)?$/;
const MESES = 'jan|fev|feb|mar|abr|apr|mai|may|jun|jul|ago|aug|set|sep|out|oct|nov|dez|dec';
const DATAS = [/^\d{1,2}h\d{2}(min)?$/i, /^\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}(\D.*)?$/, /^\d{1,2}:\d{2}(:\d{2}([.,]\d+)?)?( ?[ap]m)?$/i,
  new RegExp(`^(\\d{1,2}[-/ ])?(de )?(${MESES})[a-zç]*\\.?([-/ ](de )?\\d{2,4})?$`, 'i'), /^\d{1,2}\/\d{1,4}$/];

const pareceData = (t: string): boolean => t.length <= LONGA && DATAS.some((d) => d.test(t));
const COM_ESPACO = /^[+-]?[1-9]\d{0,2}(?:[ \u00a0\u202f]\d{3})+(?:[.,]\d+)?$/; // 12 500 e 1 234 567,89: o espaço separa o milhar
function semSinal(t: string): string {
  const n = t.replace(NEGATIVO, '-').replace(/([eE])[\u2212\u2013](?=\d+$)/, '$1-');
  return COM_ESPACO.test(n) ? n.replace(/[ \u00a0\u202f]/g, '') : n;
}

/** Palavras que multiplicam o número: tirar uma delas mudaria o valor. */
const MULTIPLICA = /\d\s*(mil|milh(?:ão|ões)|bi|bilh(?:ão|ões)|tri|trilh(?:ão|ões))(?!\p{L})/iu;
const potenciaDe = (palavra: string) => (/^mil$/i.test(palavra) ? '03' : /^m/i.test(palavra) ? '06' : /^b/i.test(palavra) ? '09' : '12');
/** O motivo e a saída quando a célula traz uma dessas palavras (null se não traz). */
function mudaOValor(celula: string): string | null {
  const palavra = celula.length > LONGA ? undefined : MULTIPLICA.exec(celula)?.[1];
  return palavra ? t('dados.nao_so_numero_muda_valor', { t: mostrar(celula), palavra, palavra2: potenciaDe(palavra) }) : null;
}

export function examinar(bruto: string): Exame {
  const nao = (motivo: string): Exame => ({ numero: false, prova: null, dubio: false, motivo });
  const quase = (motivo: string): Exame => ({ ...nao(motivo), quase: true }); // há um número ali, com alguma coisa junto
  const longa = bruto.length > LONGA, limpo = longa ? bruto.trim() : semSinal(bruto);
  if (limpo === '') return nao(t('dados.celula_vazia'));
  if (longa) return nao(t('dados.texto', { bruto: mostrar(bruto) }));
  if (pareceData(limpo)) return nao(t('dados.parece_data_hora', { bruto: mostrar(bruto) }));
  const m = FORMA.exec(limpo);
  if (!m) {
    if (/^#/.test(limpo)) return nao(t('dados.erro_coluna_estreita_planilha', { bruto: mostrar(bruto) }));
    if (/%$/.test(limpo)) return quase(t('dados.porcentagem_mude_formato_planilha_numero', { bruto: mostrar(bruto) }));
    if (/^[+-]?\d[\d.,]*[\s\u00a0\u202f]+[\d.,]/.test(limpo)) return nao(t('dados.espaco_meio_numero', { bruto: mostrar(bruto) }));
    const palavra = mudaOValor(limpo);
    if (palavra) return quase(palavra);
    if (/\d/.test(limpo)) return quase(t('dados.mistura_numero_texto_deixe_so', { bruto: mostrar(bruto) }));
    return nao(t('dados.texto', { bruto: mostrar(bruto) }));
  }
  if (m[3] && Math.abs(Number(m[3].slice(1))) > MAX_EXPOENTE) return nao(t('dados.expoente_grande_demais', { bruto: mostrar(bruto) }));
  const corpo = m[2];
  const ok = (prova: Sinal, dubio = false): Exame => ({ numero: true, prova, dubio, motivo: null });
  const errado = () => nao(t('dados.pontos_virgulas_fora_lugar', { bruto: mostrar(bruto) }));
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
  if (!e.numero) return { texto: bruto, numero: null, motivo: e.motivo, ...(e.quase ? { quase: true } : {}) };
  const m = FORMA.exec(semSinal(bruto))!;
  const d = dec ?? ',';
  if (!milharCerto(m[2], d) || (m[3] && m[2].includes(d === ',' ? '.' : ','))) {
    return { texto: bruto, numero: null, motivo: t(d === ',' ? 'dados.celula.nao_e_virgula' : 'dados.celula.nao_e_ponto', { texto: mostrar(bruto) }) };
  }
  let [inteiro, casas = ''] = m[2].split(d === ',' ? '.' : ',').join('').split(d);
  inteiro = inteiro.replace(/^0+(?=\d)/, '') || '0';
  const expoente = m[3] ? 'e' + m[3].slice(1).replace('+', '') : '';
  return { texto: bruto, numero: (m[1] === '-' ? '-' : '') + inteiro + (casas ? ',' + casas : '') + expoente, motivo: null };
}

// ---------- a tabela ----------

const NOME_DO_SEPARADOR: Record<Separador, string> = { ';': t('dados.ponto_virgula'), ',': t('dados.virgula'), '\t': t('dados.tabulacao'), ' ': t('dados.espaco') };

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
function umNumeroSo(linha: string): boolean { return linha.length <= LONGA && examinar(linha.replace(MOEDA, '$1').trim().replace(/(\d)[\s\u00a0\u202f'’](?=\d{3})/g, '$1')).numero; }

const NUMERO_E_TEXTO = /^[+\-\u2212\u2013]?\s*([\d.,]*\d)(?:[ \u00a0\u202f]\d{3})*(?:,\d+)?\s*(?:(?:±|\+\/?-)\s*[\d.,]*\d.*|[^\d\s.,;ªº][^,;\t]*)$/u;
/** A linha é um número com alguma coisa em volta (3,5 mil; 1,5 ± 0,1; <0,5; R$ 1,5 mil)? Data e ordinal não são. */
function numeroComTexto(linha: string): boolean {
  if (linha.length > LONGA) return false;
  const t = linha.replace(MOEDA, '$1').trim(), semMarca = t.replace(/^[<>≤≥≈~±=('’]+\s*/, '');
  if ([t, t.slice(t.indexOf(',') + 1)].some((x) => pareceData(x))) return false; // 1,2026-12-22: número e data, em duas colunas
  const m = NUMERO_E_TEXTO.exec(semMarca); // 7.6,47.7 V não é um número só: são duas colunas
  return (!!m && examinar(m[1]).numero) || (semMarca !== t && examinar(semMarca).numero);
}
/** Um número com erro de digitação: 14, 5; 12.,5; 12..5; 14,5.; 1.5.2. Só algarismos e sinais, e nenhuma leitura serve. */
function numeroMalDigitado(linha: string): boolean { const t = linha.trim(); return t.length <= LONGA && /^[+\-\u2212]?[\d.,\s]*\d[\d.,\s]*$/.test(t) && !examinar(t).numero && !t.split(/\s+/).every((p) => examinar(p).numero && !/^[.,]|[.,]$/.test(p)); }
/** Sem o espaço ou o sinal que sobrou, a linha é um número só? Então a vírgula de 14, 5 pode ser a do número. */
function umNumeroSemODeslize(linha: string): boolean { return numeroMalDigitado(linha) && umNumeroSo(linha.replace(/\s+/g, '').replace(/[.,]+(?=[.,])/g, '').replace(/[.,]$/, '')); }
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
  // 12,5; 13,5 e 14, 5: um deslize numa linha não prova que são duas colunas
  if (!semVirgula && comVirgula.some(temUmNumero) && comVirgula.every((l) => temUmNumero(l) || umNumeroSemODeslize(l))) return 'dubia';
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
  return [{ valor: 'nenhum', rotulo: t('dados.coluna', { linha: examinar(limpa).dubio ? linha : inteiro ?? linha }) },
    { valor: ',', rotulo: t('dados.leitura.colunas', { n: partes.length, lista: lidas.slice(0, -1).join(', '), ultima: lidas[lidas.length - 1] }) }];
}

// o expoente que sobra (E+03) não é unidade: sem a trava, a leitura recuava e 1,50E+03 virava 1,50 com a unidade "E+03"
const COM_UNIDADE = /^([+\-\u2212\u2013]?\s*[\d.,]*\d(?:[ \u00a0\u202f]\d{3})*(?:[.,]\d+)?(?:[eE][+\-\u2212\u2013]?\d+)?)\s*(?![eE][+\-\u2212\u2013]?\d)(\[[^\]]+\]|%|[°˚µμΩ\p{L}][^\s,;]*)$/u;
const comUnidadeDe = (celula: string): RegExpExecArray | null => (celula.length > LONGA ? null : COM_UNIDADE.exec(celula));
const DINHEIRO = /[$€£]|^(BRL|USD|EUR)$/;
/** A unidade como a folha escreve: m² é m^2, m·s⁻¹ é m*s^-1, kN·m é kN*m, e o º de ordinal em ºC é o grau. O micro tem dois sinais iguais na tela, e fica um só. O m2 do título é m^2; o A2 sozinho pode ser o nome da amostra, e não muda. */
function escreverUnidade(u: string): string {
  const limpa = u.trim().replace(/([\p{L}°])([⁻−]?)([⁰¹²³⁴-⁹]+)/gu, (_, l, menos, n) => `${l}^${menos && '-'}${[...n].map((x) => '⁰¹²³⁴⁵⁶⁷⁸⁹'.indexOf(x)).join('')}`).replace(/\^−(?=\d)/g, '^-').replace(/[º˚](?=[CF]$)/, '°').replace(/µ/g, 'μ').replace(/\u2126/g, 'Ω').replace(/²/g, '^2').replace(/³/g, '^3').replace(/[·⋅]/g, '*');
  const elevada = /[/*]/.test(limpa) ? limpa.replace(/(\p{L})([2-4])(?![\p{L}\d^])/gu, '$1^$2') : limpa.replace(/^((?:[kdcmμn]?m|in|ft|s))([2-4])$/, '$1^$2');
  return comoSeDigita(elevada);
}

/** Número com unidade que o programa conhece, em qualquer escrita que COM_UNIDADE lê: 25 ºC com o º do teclado, 1 500 ºC, 1 225.95 kg. Na primeira linha é valor, e não título. */
function valorComUnidade(celula: string, unidades: ReadonlySet<string>): boolean {
  const u = escreverUnidade(comUnidadeDe(celula)?.[2] ?? '').replace(/^\[|\]$/g, '');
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
  if (!dados.length || !dados.every((x) => numeroComTexto(x.l) || !!comUnidadeDe(x.l)) || dados.some((x) => pareceData(x.l))) return null;
  // com tabulação no meio são duas colunas: só a unidade conhecida se junta ao número, e o resto é outra coluna; na frente, a primeira está vazia
  if (dados.some((x) => /^\s*\t/.test(linhas[x.k]))) return null;
  const duas = dados.some((x) => x.l.includes('\t'));
  for (const x of duas ? [] : dados) {
    const palavra = mudaOValor(x.l);
    if (palavra) throw new TabelaRecusada(t('dados.linha', { k: x.k + 1, palavra }));
  }
  const partes = dados.map((x) => comUnidadeDe(x.l));
  if (partes.some((p) => !p)) return null;
  const lidas = partes.map((p) => escreverUnidade(p![2].replace(/^\[|\]$/g, '')));
  const estranha = lidas.findIndex((u) => DINHEIRO.test(u) || (unidades.size > 0 && !unidadeConhecida(u, unidades)));
  if (duas && (estranha >= 0 || lidas.some((u) => u !== lidas[0]))) return null;
  if (estranha >= 0) {
    throw new TabelaRecusada(t('dados.linha_programa_conhece_como_unidade', { k: dados[estranha].k + 1, l: mostrar(dados[estranha].l), estranha: lidas[estranha] }));
  }
  const outra = lidas.findIndex((u) => u !== lidas[0]);
  if (outra > 0) throw new TabelaRecusada(t('dados.linha_unidade_linha_deixe_unidade', { k: dados[outra].k + 1, outra: lidas[outra], k2: dados[0].k + 1, lidas: lidas[0] }));
  // uma letra só pode ser a turma ou o sexo (7 A, 15 F): sem o título ou os colchetes que confirmem, é pergunta. Número com casas ou potência na mesma célula
  // (1,5 V) não é turma, e um basta para a coluna toda
  const comCasas = !duas && partes.some((p) => /[.,]\d|\d[eE]/.test(p![1]));
  let pergunta: Pergunta | null = null;
  const turma = !duas && dados.every((x) => TURMA.test(x.l)) && !(comTitulo && (nomeDoTitulo(cheias[0].l, 0, 1, new Set()).unidade === lidas[0] || /^temp/i.test(cheias[0].l)));
  if ((turma || /^[A-Za-z]$/.test(lidas[0])) && !comCasas && !partes.every((p) => p![2].startsWith('[')) && !(comTitulo && nomeDoTitulo(cheias[0].l, 0, 1, new Set()).unidade === lidas[0])) {
    if (escolhas.unidade === false) return null;
    if (escolhas.unidade === undefined) {
      pergunta = { sobre: 'unidade', texto: t('dados.unidade_2', { l: mostrar(dados[0].l), lidas: lidas[0] }),
        opcoes: [{ valor: 'sim', rotulo: t('dados.unidade_3') }, { valor: 'nao', rotulo: duas ? t('dados.nao_outra_coluna') : t('dados.nao_2') }] };
    }
  }
  dados.forEach((x, j) => { linhas[x.k] = partes[j]![1]; });
  return { texto: linhas.join('\n'), unidade: lidas[0], pergunta };
}

/** A turma, a série ou a posição: 1ºC, 2ºB, 3ªA, com o º de ordinal grudado num algarismo só. Pode ser temperatura (5ºC), então é pergunta. */
const TURMA = /^[1-9][ºª][A-Z]$/;

/** Várias colunas, e numa delas cada célula traz o número com a mesma unidade (25 ºC, 30 ºC): a unidade sai das células e vai para a coluna. Só com unidade que o
 *  programa conhece. O que deixa dúvida (7 A, que pode ser a turma; 1ºC; duas unidades) fica como está escrito, e a coluna fica de fora com aviso. */
function unidadesNasCelulas(registros: Registro[], n: number, unidades: ReadonlySet<string>): (string | null)[] {
  return Array.from({ length: n }, (_, k) => {
    const daColuna = registros.map((r) => r.celulas[k] ?? '');
    const lida = (c: string): string | null => {
      const m = pareceData(c) || MULTIPLICA.test(c) ? null : comUnidadeDe(c);
      return m && m[2] !== '%' && valorComUnidade(c, unidades) ? escreverUnidade(m[2].replace(/^\[|\]$/g, '')) : null;
    };
    const comTitulo = daColuna[0] !== '' && lida(daColuna[0]) === null;
    const cheias = (comTitulo ? daColuna.slice(1) : daColuna).filter((c) => c !== ''), u = cheias.length ? lida(cheias[0]) : null;
    if (!u || !cheias.every((c) => lida(c) === u) || cheias.every((c) => TURMA.test(c))) return null;
    const doTitulo = comTitulo ? nomeDoTitulo(daColuna[0], k, n, new Set()).unidade : '';
    if (/^[A-Za-z]$/.test(u) && doTitulo !== u && !cheias.some((c) => /[.,]\d|\d[eE]/.test(comUnidadeDe(c)![1]))) return null;
    if (doTitulo && doTitulo !== u && (!unidades.size || unidadeConhecida(doTitulo, unidades))) {
      throw new TabelaRecusada(t('dados.titulo_diz_celulas_dizem_deixe', { unidade: doTitulo, unidade2: u }));
    }
    for (const r of comTitulo ? registros.slice(1) : registros) if (r.celulas[k]) r.celulas[k] = comUnidadeDe(r.celulas[k])![1].trim();
    return u;
  });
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

/** A primeira linha é toda de números, mas pode ser o título: os anos (2020, 2021), ou inteiros (a dose, o número do ensaio) em cima de números com casas. */
function numerosDeTitulo(primeira: string[], abaixo: string[][]): boolean {
  if (!abaixo.length || !primeira.every((c) => /^\d+$/.test(c)) || new Set(primeira).size < primeira.length) return false;
  const ano = (c: string) => /^(19|20)\d\d$/.test(c), coluna = (k: number) => abaixo.map((r) => r[k] ?? '').filter(Boolean);
  const comCasas = primeira.every((_, k) => coluna(k).every((c) => /\d[.,]\d/.test(c)));
  if (primeira.every(ano)) return primeira.length > 1 ? primeira.some((_, k) => !coluna(k).every(ano)) : comCasas;
  if (primeira.length < 2 || abaixo.length < 2 || !comCasas) return false;
  // 0 e 100 em cima de 0,5 e 98,2 são o começo da medida; 0, 5, 10 e 15, em passos iguais, são doses
  const passo = Number(primeira[1]) - Number(primeira[0]);
  return !primeira.includes('0') || (primeira.length > 2 && primeira.every((c, k) => !k || Number(c) - Number(primeira[k - 1]) === passo));
}

/** Antes de qualquer leitura, a célula acima do limite do Excel. O separador ainda não se sabe: conta-se entre dois quaisquer. */
function recusarCelulaComprida(texto: string, puladas: number): void {
  let linha = 1 + puladas, desde = 0;
  for (let i = 0; i <= texto.length; i++) {
    const c = texto[i];
    if (i < texto.length && c !== '\n' && c !== '\t' && c !== ';' && c !== ',') continue;
    if (i - desde > MAX_CELULA) throw new TabelaRecusada(t('dados.celula_comprida', { linha, limite: String(MAX_CELULA) }));
    desde = i + 1;
    if (c === '\n') linha++;
  }
}

/** O nome da linha de total, de média ou de desvio, nas línguas da tela, sem acento nem maiúscula. Só faz perguntar. */
const TOTAL = new RegExp('^(?:(?:grand |sub[- ]?)?tota(?:ls?|is|les)|somas?|somatori[oa]|sum|sumas?|sumatoria|medi(?:a|as|ana)|valor(?:es)? medios?|mean|median|average|avg|promedios?|std\\.? ?dev|stdev|standard deviation|desvio[- ]padrao'
  + '|desviacion(?:es)?(?: (?:estandar|tipica))?|desvios?|deviation|std\\.? deviation|varianc(?:ia|e)|varianza|coef(?:f?iciente?|\\.)? (?:de |of )?varia(?:cao|cion|tion)|(?:maxim|minim)(?:[oa]s?|um)|resultados?|results?|acumulad[oa]s?|cumulative|accumulated|saldos?|balances?|erros?|errors?|incertezas?|uncertaint(?:y|ies)|incertidumbres?|amplitudes?|rango|ranges?'
  + '|сумма|итого|всего|среднее|медиана|(?:стандартное |среднеквадратич\\p{L}+ )?отклонение|дисперсия|максимум|минимум|коэффициент вариации|результат|остаток|накопленн\\p{L}+|погрешность|неопределенность|ошибка|размах)(?!\\p{L})|(?<!\\p{L})total$'
  // as abreviações, só quando são a célula inteira: Max é o nome de alguém em Max Silva
  + '|^(?:σ|ς|tot|med|dp|desv|desv\\.? ?(?:pad|est|tip)|sd|s\\.d|std|n|cv|var|max|min|ско|макс|мин)\\.?(?: ?\\(?%\\)?)?$'
  + '|^(?:合计|总计|小计|总和|平均|均值|标准差|标准偏差|中位数|方差|变异系数|最大|最小|误差|不确定度|极差|结果|累计|余额)', 'u');
/** Com artigo, "A média" ou "Os totais do lote", só quando a palavra é o rótulo inteiro ou é de alguma coisa: La Media Luna é um lugar. Σx e ΣF são soma; σy, em minúscula, é a tensão de escoamento. */
const COM_ARTIGO = /^(?:as?|os?|the|el|la|los|las) ([^\s]+)(?: (?:de|da|do|das|dos|del|of)(?= ).*)?$/, SOMA_DE = /^\s*Σ\s?\p{L}{1,2}\s*$/u;
const ehTotal = (c: string): boolean => {
  if (c.length > LONGA) return false;
  const t = c.normalize('NFD'), limpo = t.replace(/[\u0300-\u036f]/g, '').toLowerCase().trim(), artigo = COM_ARTIGO.exec(limpo);
  return SOMA_DE.test(c) || /^\s*[xX][\u0304\u0305]\s*$/.test(t) || TOTAL.test(artigo ? artigo[1] : limpo);
};

function semVirgulaNoFim(texto: string): string {
  const linhas = texto.split(/\r\n|\r|\n/), cheias = linhas.filter((l) => l.trim());
  const medida = (l: string) => /^\s*[-+\u2212]?\d+,\d+\s*,\s*$/.test(l), soTitulo = (l: string) => /^[^,;\t]*,?\s*$/.test(l) && !temUmNumero(l);
  if (!cheias.length || !cheias.slice(1).every(medida) || !(medida(cheias[0]) || (cheias.length > 1 && soTitulo(cheias[0])))) return texto;
  return linhas.map((l) => l.replace(/,\s*$/, '')).join('\n');
}

/** Lê a tabela. Nunca devolve um número de leitura duvidosa sem uma pergunta em `perguntas`, nem tira da célula um texto que não entendeu.
 *  `unidades`: os nomes do catálogo do motor; vazio, ele ainda não chegou, e a unidade segue como está escrita. */
export function lerTabela(entrada: string, escolhas: Escolhas = {}, usadas: (boolean | undefined)[] = [], unidades: ReadonlySet<string> = new Set()): Leitura {
  let texto = entrada.replace(/^\ufeff/, '');
  const perguntas: Pergunta[] = [], avisos: string[] = [];
  let puladas = 0;
  let sepDoArquivo: Separador | null = null;
  const marca = /^sep=(.)\r?\n/i.exec(texto); // a linha que algumas planilhas põem no começo
  if (marca && [';', ',', '\t'].includes(marca[1])) { sepDoArquivo = marca[1] as Separador; texto = texto.slice(marca[0].length); puladas = 1; }
  if (!texto.trim()) throw new TabelaRecusada(t('dados.nao_ha_dados_ler'));
  recusarCelulaComprida(texto, puladas);
  // 1,5, em toda linha: a vírgula do fim não diz que a do meio separa colunas. Sem ela, vale a pergunta de sempre; quem escolhe a vírgula como separador lê o texto como veio
  if (!sepDoArquivo && escolhas.separador !== ',') texto = semVirgulaNoFim(texto);

  const comUnidade = !sepDoArquivo && (escolhas.separador ?? 'nenhum') === 'nenhum' ? colunaComUnidade(texto, escolhas, unidades) : null;
  if (comUnidade) {
    texto = comUnidade.texto;
    if (comUnidade.pergunta) perguntas.push(comUnidade.pergunta);
    else avisos.push(t('dados.unidade_saiu_celulas_coluna', { unidade: comUnidade.unidade }));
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
      perguntas.push({ sobre: 'separador', texto: t('dados.virgula_numero_separa_colunas', { linha: mostrar(linha) }), opcoes: leiturasDaVirgula(linha) });
    }
    if (espaco) {
      const { linha, milhar } = espaco, ps = linha.split(/ +/), so = converter(linha, examinar(linha).prova).numero;
      const campos = { n: ps.length, lista: ps.slice(0, -1).join('; '), ultima: ps[ps.length - 1] }, opcao = { valor: ' ', rotulo: t('dados.leitura.colunas', campos) };
      if (lida === 'dubia') perguntas[perguntas.length - 1].opcoes.push({ ...opcao, rotulo: t('dados.leitura.colunas_pelo_espaco', campos) });
      else {
        separador = null;
        perguntas.push({ sobre: 'separador', texto: t('dados.espaco_numero_separa_colunas', { linha: mostrar(linha) }),
          opcoes: milhar ? [{ valor: 'nenhum', rotulo: t('dados.coluna', { linha: so ?? linha }) }, opcao] : [opcao, { valor: 'nenhum', rotulo: t('dados.coluna', { linha }) }] });
      }
    }
  }
  let registros = partir(separador === ' ' ? abrirEspacos(texto) : texto, separador === ' ' ? '\t' : separador).map((r) => ({ ...r, linha: r.linha + puladas }));
  if (escolhas.de !== undefined) registros = registros.filter((r) => r.linha >= escolhas.de!);
  if (escolhas.ate !== undefined) registros = registros.filter((r) => r.linha <= escolhas.ate!);
  const cheia = (r: Registro) => r.celulas.some((c) => c !== '');
  while (registros.length && !cheia(registros[registros.length - 1])) registros.pop();
  while (registros.length && !cheia(registros[0])) registros.shift();
  if (!registros.length) throw new TabelaRecusada(t('dados.nao_ha_dados_linhas_escolhidas'));
  const vazias = registros.filter((r) => !cheia(r)).map((r) => r.linha);
  if (vazias.length) avisos.push(t('dados.fora_da_conta', { n: milhar(vazias.length), lista: listar(vazias) }, vazias.length));
  registros = registros.filter(cheia);
  if (separador === ',' && registros.length > 1) registros[0] = juntarParenteses(registros[0], Math.max(...registros.slice(1).map((r) => r.celulas.length)));

  // colunas vazias do fim (a planilha costuma sobrar com elas) não contam
  const largura = (r: Registro) => { let n = r.celulas.length; while (n > 0 && r.celulas[n - 1] === '') n--; return n; };
  const n = Math.max(...registros.map(largura));
  if (n > MAX_COLUNAS) throw new TabelaRecusada(t('dados.colunas_limite_copie_so_colunas', { n, MAX_COLUNAS }));
  const comum = maisComum(registros.map(largura));
  // a planilha completa a linha com separadores; uma linha mais larga que as outras é sinal de vírgula ou aspas fora do lugar
  const esperada = Math.max(maisComum(registros.map((r) => r.celulas.length)), largura(registros[0]));
  const primeiraMaior = registros.find((r) => largura(r) > esperada);
  if (primeiraMaior && registros.length > 2) {
    throw new TabelaRecusada(t(separador === ',' ? 'dados.recusa.celulas_a_mais_virgula' : 'dados.recusa.celulas_a_mais',
      { linha: primeiraMaior.linha, n: milhar(largura(primeiraMaior)), comum }, largura(primeiraMaior)));
  }
  if (largura(registros[0]) < comum && separador === ',' && registros[0].celulas.some((c) => c && !examinar(c).numero)) {
    throw new TabelaRecusada(t('dados.recusa.titulo_a_menos', { linha: registros[1]?.linha ?? registros[0].linha, n: milhar(comum), titulo: largura(registros[0]) }, comum));
  }

  // a unidade escrita em cada célula, coluna por coluna (com uma coluna só, colunaComUnidade já tratou)
  registros = registros.map((r) => ({ ...r, celulas: [...r.celulas] }));
  const daCelula = comUnidade || n < 2 || perguntas.some((p) => p.sobre === 'separador') ? [] : unidadesNasCelulas(registros, n, unidades);
  daCelula.forEach((u, k) => { if (u) avisos.push(t('dados.unidade_saiu_celulas_desta_coluna', { unidade: u, k: k + 1 })); });

  // título: a primeira linha com texto. Metade texto, metade número, a pessoa diz.
  const primeira = registros[0].celulas.slice(0, n);
  const ditas = primeira.filter((c) => c !== '');
  const comTexto = ditas.filter((c) => !examinar(c).numero).length;
  // quem respondeu que o A de "7 A" é outra coluna já disse que a linha tem dados
  const jaSaoDados = escolhas.unidade === false && comTexto < ditas.length;
  let titulos = escolhas.titulos ?? (comTexto > 0 && !jaSaoDados);
  if (escolhas.titulos === undefined && comTexto > 0 && comTexto < ditas.length && !jaSaoDados) {
    perguntas.push({ sobre: 'titulos', texto: t('dados.linha_titulo_colunas_dados', { linha: registros[0].linha, slice: ditas.slice(0, 4).join('; ') }),
      opcoes: [{ valor: 'sim', rotulo: t('dados.titulo') }, { valor: 'nao', rotulo: t('dados.dados') }] });
  } else if (escolhas.titulos === undefined && comTexto > 0 && !jaSaoDados) {
    // "1,5 V" na primeira linha tem cara de dado, e como título sumiria da conta; "7 dias", ou "5%" ao lado de "Dose", costuma ser título, e basta dizer
    const deDado = ditas.filter((c) => temUmNumero(c)), escrita = t('dados.linha_com_celulas', { linha: registros[0].linha, celulas: ditas.slice(0, 4).join('; ') });
    const unidadeDe = (c: string) => escreverUnidade(comUnidadeDe(c)?.[2] ?? ''), deTexto = deDado.length < ditas.length;
    const forte = (c: string) => MULTIPLICA.test(c) || umNumeroSo(c) || DINHEIRO.test(c) || (!deTexto && (/\d[.,]\d|\d[eE][+-]?\d|%$/.test(c)
      || (n === 1 && (!unidades.size || !unidadeDe(c) || unidadeConhecida(unidadeDe(c), unidades)))));
    // 12..5 ou 1.5.2 em cima de números é um valor com erro de digitação: como título, ele sumia da conta sem aviso
    const deslize = registros.length > 1 && ditas.some(numeroMalDigitado);
    if (deslize || deDado.some(forte)) {
      perguntas.push({ sobre: 'titulos', texto: t('dados.titulo_colunas_dados', { escrita }),
        opcoes: [{ valor: 'sim', rotulo: t('dados.titulo') }, { valor: 'nao', rotulo: t('dados.dados') }] });
    } else if (deDado.length || ditas.some((c) => valorComUnidade(c, unidades))) avisos.push(t('dados.lida_como_titulo_como_dados', { escrita }));
  } else if (escolhas.titulos === undefined && n > 1 && !primeira[0] && registros.length > 1 && registros.slice(1).every((r) => r.celulas[0] && !examinar(r.celulas[0]).numero)) {
    // o canto vazio, com anos ao lado e nomes embaixo: tabela de dupla entrada
    perguntas.push({ sobre: 'titulos', texto: t('dados.linha_titulo_colunas_dados', { linha: registros[0].linha, slice: ditas.slice(0, 4).join('; ') }),
      opcoes: [{ valor: 'sim', rotulo: t('dados.titulo') }, { valor: 'nao', rotulo: t('dados.dados') }] });
  }
  if (escolhas.titulos === undefined && !comTexto && !perguntas.some((p) => p.sobre === 'separador') && numerosDeTitulo(primeira, registros.slice(1).map((r) => r.celulas))) {
    perguntas.push({ sobre: 'titulos', texto: t('dados.linha_titulo_colunas_dados', { linha: registros[0].linha, slice: ditas.slice(0, 4).join('; ') }),
      opcoes: [{ valor: 'sim', rotulo: t('dados.titulo') }, { valor: 'nao', rotulo: t('dados.dados') }] });
  }
  let dados = titulos ? registros.slice(1) : registros;
  if (!dados.length) throw new TabelaRecusada(t('dados.tabela_so_linha_titulo'));

  // Total, Soma ou Média no fim somaria duas vezes o que está em cima: a pessoa diz se entra
  let fim = dados.length;
  while (n > 1 && fim > 1 && dados[fim - 1].celulas.some((c) => ehTotal(c)) && dados[fim - 1].celulas.some((c) => examinar(c).numero)) fim--;
  if (fim < dados.length) {
    const fora = dados.slice(fim), quais = fora.map((r) => t('dados.linha_2', { linha: r.linha, c: r.celulas.find((c) => ehTotal(c)) })).join('; ');
    if (escolhas.total === undefined) {
      perguntas.push({ sobre: 'total', texto: t('dados.fim_tabela_entra_dados', { quais }), opcoes: [{ valor: 'nao', rotulo: t('dados.nao_fica_fora') }, { valor: 'sim', rotulo: t('dados.entra') }] });
    } else if (!escolhas.total) { dados = dados.slice(0, fim); avisos.push(t('dados.fora_dados', { quais })); }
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
    return [{ valor: ',', rotulo: t('dados.virgula_decimal', { exemplo, lido: { numero: lido(',') } }) }, { valor: '.', rotulo: t('dados.ponto_decimal', { exemplo, lido: { numero: lido('.') } }) }];
  };
  if (!decimal) {
    const v = provas[','], p = provas['.'];
    if (v && p) {
      perguntas.push({ sobre: 'decimal', texto: t('dados.linha_usa_virgula_decimal_linha', { linha: v.linha, texto: v.texto, linha2: p.linha, texto2: p.texto }),
        opcoes: [{ valor: ',', rotulo: t('dados.virgula_decimal_2') }, { valor: '.', rotulo: t('dados.ponto_decimal_2') }] });
    } else if (v || p) {
      decimal = v ? ',' : '.';
      // o número que fica como estava escrito (12,000 com vírgula decimal) não precisa de explicação
      if (dubios.length && converter(dubios[0].texto, decimal).numero !== dubios[0].texto) {
        const d = dubios[0], prova = (v ?? p)!;
        avisos.push(t(decimal === ',' ? 'dados.aviso.lido_como_virgula' : 'dados.aviso.lido_como_ponto',
          { texto: d.texto, linha: d.linha, numero: String(converter(d.texto, decimal).numero), texto2: prova.texto, linha2: prova.linha }));
      }
    } else if (dubios.length) {
      const d = dubios[0];
      perguntas.push({ sobre: 'decimal', texto: t('dados.linha_duas_leituras_nada_tabela', { texto: d.texto, linha: d.linha }), opcoes: opcoes(d.texto) });
    }
  }
  const comMilhar = !decimal ? 0 : dados.reduce((s, r) => s + r.celulas.filter((c, k) => emUso[k] && examinar(c).numero
    && c.includes(decimal === ',' ? '.' : ',')).length, 0);
  if (comMilhar) avisos.push(t(decimal === ',' ? 'dados.aviso.milhar_ponto' : 'dados.aviso.milhar_virgula', { n: milhar(comMilhar) }, comMilhar));

  const linhas = dados.map((r) => ({ linha: r.linha, celulas: Array.from({ length: n }, (_, k) => converter(r.celulas[k] ?? '', decimal)) }));
  const nomes = new Set<string>();
  const colunas = numeros.map((q, k) => {
    const inteiro = titulos ? (registros[0].celulas[k] ?? '').replace(/\s+/g, ' ') : '', titulo = inteiro.length > LONGA ? inteiro.slice(0, LONGA) : inteiro;
    const { nome, unidade: doTitulo, sobrou } = nomeDoTitulo(titulo, k, n, nomes), fator = emUso[k] && titulo.length <= LONGA ? FATOR.exec(titulo)?.[0].trim() : undefined;
    // com um fator no título, 1,5 [A] seria mil vezes a corrente: a pessoa diz a unidade
    const escrita = fator ? '' : doTitulo;
    if (fator) avisos.push(t('dados.fator_no_titulo', { k: k + 1, titulo: mostrar(titulo), fator }));
    const solta = emUso[k] && !fator && !doTitulo && !sobrou ? unidadeSolta(titulo, unidades) : null;
    if (solta) avisos.push(t('dados.unidade_no_titulo', { k: k + 1, titulo: mostrar(titulo), unidade: solta }));
    nomes.add(nome);
    let unidade = unidades.size && !unidadeConhecida(escrita, unidades) ? '' : escrita;
    // T (C) é coulomb para o motor, e t (S), siemens: com esse nome na coluna, a pessoa diz
    const base = titulo.replace(/\s*[([/].*$/, '');
    if (emUso[k] && /^[CF]$/.test(unidade) && /^(t|θ|temp)/iu.test(base) && !/^(tempo|time|tens)/i.test(base)) {
      if (escolhas.grau) unidade = `°${unidade}`;
      else if (escolhas.grau === undefined && !perguntas.some((p) => p.sobre === 'grau')) {
        perguntas.push({ sobre: 'grau', texto: t('dados.grau_ou_coulomb', { titulo: mostrar(titulo), unidade }),
          opcoes: [{ valor: 'sim', rotulo: t('dados.grau_ou_coulomb.sim', { unidade }) }, { valor: 'nao', rotulo: t(unidade === 'C' ? 'dados.grau_ou_coulomb.nao_coulomb' : 'dados.grau_ou_coulomb.nao_farad') }] });
      }
    }
    if (emUso[k] && unidade === 'S' && /^(t\d*|t_.*|tempo|time)$/i.test(base)) {
      if (escolhas.segundo) unidade = 's';
      else if (escolhas.segundo === undefined && !perguntas.some((p) => p.sobre === 'segundo')) {
        perguntas.push({ sobre: 'segundo', texto: t('dados.segundo_ou_siemens', { titulo: mostrar(titulo) }), opcoes: [{ valor: 'sim', rotulo: t('dados.segundo_ou_siemens.sim') }, { valor: 'nao', rotulo: t('dados.segundo_ou_siemens.nao') }] });
      }
    }
    if (emUso[k] && !unidade && !fator && !comUnidade && !daCelula[k] && (escrita || sobrou)) {
      avisos.push(t('dados.nao_titulo_unidade_programa_conheca', { sobrou: mostrar(sobrou) }));
    }
    if (comUnidade && unidade && unidade !== comUnidade.unidade) throw new TabelaRecusada(t('dados.titulo_diz_celulas_dizem_deixe', { unidade, unidade2: comUnidade.unidade }));
    return { titulo, nome, unidade: unidade || (comUnidade?.unidade ?? daCelula[k] ?? ''), usar: emUso[k], numeros: q };
  });
  colunas.forEach((c, k) => {
    // antes da resposta sobre o separador, as colunas ainda não são essas
    if (c.usar || usadas[k] !== undefined || perguntas.some((p) => p.sobre === 'separador')) return;
    const mista = linhas.find((l) => l.celulas[k].quase);
    if (mista) avisos.push(t(c.titulo ? 'dados.aviso.coluna_fora_titulo' : 'dados.aviso.coluna_fora', { k: k + 1, titulo: c.titulo, linha: mista.linha, motivo: mista.celulas[k].motivo! }));
    else if (linhas.some((l) => l.celulas[k].texto)) avisos.push(t(c.titulo ? 'dados.aviso.coluna_sem_numero_titulo' : 'dados.aviso.coluna_sem_numero', { k: k + 1, titulo: c.titulo }));
  });
  return { separador, decimal, titulos, colunas, linhas, perguntas, avisos };
}

export function nomeDoSeparador(s: Separador | null): string { return s === null ? t('dados.separador.nenhum') : NOME_DO_SEPARADOR[s]; }
function listar(ns: number[]): string {
  const lista = ns.slice(0, 8).join(', ');
  return ns.length > 8 ? t('dados.lista_e_mais', { lista, n: ns.length - 8 }) : lista;
}
function maisComum(ns: number[]): number {
  const vezes = new Map<number, number>();
  for (const n of ns) vezes.set(n, (vezes.get(n) ?? 0) + 1);
  return [...vezes].sort((a, b) => b[1] - a[1] || b[0] - a[0])[0][0];
}

// ---------- nomes e unidades ----------

// O leitor de fórmulas aceita letras e algarismos decimais. Expoentes como ³ ficam na legenda e na unidade.
const NOME = /^\p{L}[\p{L}\p{Nd}]*(_[\p{L}\p{Nd}]+)?$/u;
/** Nomes que já querem dizer outra coisa numa fórmula: a coluna com um deles pediria outro nome. */
const RESERVADOS = new Set(['e', 'i', 'j', 'π', 'pi', 'ou', 'xor', 'não', 'and', 'or', 'not']);

/** O problema do nome (null se serve). `funcoes`: os nomes das funções prontas. */
export function problemaDoNome(nome: string, funcoes: ReadonlySet<string> = new Set()): string | null {
  if (!nome) return t('dados.falta_nome');
  if (!NOME.test(nome)) return t('dados.nao_serve_nome_comece_letra', { nome: mostrar(nome) });
  if (RESERVADOS.has(nome) || funcoes.has(nome)) return t('dados.outro_sentido_formulas_escolha_outro', { nome: mostrar(nome) });
  return null;
}

const UNIDADE = /^[\p{L}°%µμΩ][\p{L}°%µμΩ\d*·/^()\- ]*$|^1\/[\p{L}\d^]+$/u;

/** O fator escrito no título: x10^-3, ×10³, 10⁻³, x1000, E-3. */
const FATOR = /[x×*·]\s*10+(?!\d)(?:\s*(?:\^|\*\*)?\s*[({]?[-+\u2212\u2013]?\d+|[⁻⁺]?[⁰¹²³⁴-⁹]+)?|(?<![\d.,])10\s*(?:(?:\^|\*\*)\s*[({]?[-+\u2212\u2013]?\d+|[⁻⁺]?[⁰¹²³⁴-⁹]+)|(?<![\p{L}\d])[eE][-+\u2212\u2013]\d+/u;
/** A unidade que o título pode ter fora do lugar de costume: "V/mV", "Carga, kN", "Carga em kN". Só a que o programa conhece. */
function unidadeSolta(titulo: string, unidades: ReadonlySet<string>): string | null {
  const u = escreverUnidade(/^[^\s/]+\/(\S+)$|(?:,|\s)\s*em\s+(\S+)$|,\s*(\S+)$/iu.exec(titulo)?.slice(1).find(Boolean) ?? '');
  if (!u || !unidades.size || !UNIDADE.test(u) || !unidadeConhecida(u, unidades)) return null;
  // A mesma normalização do título explícito Q [m³/ano] deve preceder a consulta ao catálogo.
  const taxa = escreverUnidade(titulo);
  if (!taxa.includes('/') || !unidadeConhecida(taxa, unidades)) return u;
  // Letra isolada e unidade simples podem indicar nome/unidade (T/K, V/mV).
  // Preserve a leitura anterior desses títulos ambíguos, inclusive t/s.
  const ambiguo = /^\p{L}\/\p{L}+$/u.test(taxa) && !/^(ano|d|h|s|min|L|m)$/.test(u);
  // Na notação nome/unidade, V costuma designar o volume e A a área.
  const grandeza = /^V\/\p{L}*m\^3$|^A\/\p{L}*m\^2$/u.test(taxa);
  return ambiguo || grandeza ? u : taxa;
}

/** O nome e a unidade tirados do título da coluna: "Tempo (s)", "V_out [mV]", "T / K", "T/°C" e "d (mm) média". O título inteiro vira a legenda. `sobrou`: o que estava no lugar da unidade. */
function nomeDoTitulo(titulo: string, k: number, n: number, ja: Set<string>): { nome: string; unidade: string; sobrou: string } {
  const m = /^(.*?)\s*(?:\(([^()]*(?:\([^()]*\)[^()]*)*)\)|\[([^\]]*)\]|\s\/\s(.+)|\/(°[CF]))\s*$/.exec(titulo.replace(/[º˚](?=[CF]$)/, '°')) ?? /^([^([]*?)\s*(?:\(([^()]*)\)|\[([^\]]*)\])\s+[^()[\]]+$/.exec(titulo);
  const sobrou = (m?.[2] ?? m?.[3] ?? m?.[4] ?? m?.[5] ?? '').trim(), u = escreverUnidade(sobrou);
  const unidade = UNIDADE.test(u) ? u : '';
  // x₁₂ e CO₂ conservam o índice sem alterar o título usado na legenda.
  const base = (m ? m[1] : titulo).trim().replace(/([\p{L}\p{Nd}])([₀-₉]+)/gu,
    (_, letra, indice) => letra + '_' + [...indice].map(d => '₀₁₂₃₄₅₆₇₈₉'.indexOf(d)).join(''));
  const palavras = base.split(/[^\p{L}\p{Nd}_]+/u).filter(Boolean);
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
  return u ? `\\left\\lbrack \\mathrm{${u.replace(/%/g, '\\%').replace(/\^(-\d+)/g, '^{$1}').replace(/\*/g, '\\cdot ')}}\\right\\rbrack ` : '';
}

/** O litro também se escreve com l, e o ohm por extenso: o motor aceita, e o catálogo dele só mostra uma escrita. */
const MESMA_UNIDADE: [RegExp, string][] = [[/ohm$/, 'Ω'], [/l$/, 'L']];
const PREFIXOS = ['da', ...'YZEPTGMkhdcmµμnpfazy'];
/** Todas as partes da unidade são conhecidas? (`conhecidas`: os nomes do catálogo do motor, sem prefixo) */
export function unidadeConhecida(u: string, conhecidas: ReadonlySet<string>): boolean {
  const partes = u.replace(/µ/g, 'μ').replace(/\u2126/g, 'Ω').split(/[\s*·/^()\d-]+/).filter(Boolean);
  const vale = (p: string) => conhecidas.has(p) || PREFIXOS.some((x) => p.startsWith(x) && p.slice(x.length) !== 'ano' && conhecidas.has(p.slice(x.length)));
  if (/\p{L}-\d/u.test(u)) return false; // s-1: o expoente leva ^
  if (/[*·/]\s*\d|^\d(?!\s*\/)|^1\d/u.test(u)) return false; // kg/m^3*2: número não é unidade; 1/K, sim
  if (u.split(/[\s*·/^()-]+/).some((p) => /\p{L}\d/u.test(p) && !conhecidas.has(p))) return false; // A2: o motor não lê
  return partes.length > 0 && partes.every((p) => vale(p) || MESMA_UNIDADE.some(([de, para]) => de.test(p) && conhecidas.has(para) && (p.replace(de, '') === '' || PREFIXOS.includes(p.replace(de, '')))));
}

/** A unidade da matriz: a das colunas em uso, se é a mesma. Diferentes, nenhuma entra, e o quadro diz (sem isto, 5% na matriz virava 5). */
export function unidadeParaMatriz(colunas: { usar: boolean; unidade: string }[]): { unidade: string; aviso: string | null } {
  const vistas = [...new Set(colunas.filter((c) => c.usar).map((c) => c.unidade))];
  if (vistas.length < 2) return { unidade: vistas[0] ?? '', aviso: null };
  return { unidade: '', aviso: t('dados.colunas_unidades_diferentes_matriz_so', { unidade: vistas.map((u) => u || t('dados.sem_unidade')).join(', ') }) };
}

export interface Problema { linha: number; coluna: number; texto: string }
export interface OpcoesDeSaida {
  como: 'vetores' | 'matriz'; colunas: { usar: boolean; nome: string; unidade: string }[];
  nomeDaMatriz?: string; unidadeDaMatriz?: string;
  /** Tira a linha inteira quando uma das células em uso não é número (o par de dados não se desfaz). */
  pularRuins?: boolean; funcoes?: ReadonlySet<string>;
  /** As do catálogo do motor: a que ele não conhece é recusada aqui, e não depois de inserida. */
  unidades?: ReadonlySet<string>;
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
  if (l.perguntas.length) return parar(t('dados.responda_pergunta_sobre_tabela'));
  if (!usadas.length) return parar(t('dados.escolha_menos_coluna'));
  if (problemas.length && !op.pularRuins) {
    const [p] = problemas;
    const campos = { linha: p.linha, coluna: p.coluna + 1, motivo: p.texto }, mais = problemas.length - 1;
    return parar(mais ? t('dados.problema_e_mais', { ...campos, n: milhar(mais) }, mais) : t('dados.problema', campos));
  }
  if (!boas.length) return parar(t('dados.nenhuma_linha_numero_todas_colunas'));
  const formulas: FormulaDeDados[] = [];
  const escrever = (nome: string, dada: string, colunas: number[], legenda: string): string | null => {
    const unidade = escreverUnidade(dada); // também a que a pessoa escreveu no quadro
    const texto = boas.map((r) => colunas.map((k) => r.celulas[k].numero).join('; ')).join(' | ');
    if (texto.length > MAX_FORMULA) {
      const cabem = Math.floor(boas.length * MAX_FORMULA / texto.length);
      return t('dados.nao_cabe', { nome, n: milhar(boas.length), cabem: milhar(Math.max(1, Math.floor(cabem / 10) * 10)) }, boas.length);
    }
    const corpo = boas.map((r) => colunas.map((k) => r.celulas[k].numero!.replace(',', '{,}')).join('&')).join('\\\\');
    formulas.push({ nome, latex: `${nomeLatex(nome)}:=\\begin{bmatrix}${corpo}\\end{bmatrix}${unidadeLatex(unidade)}`, legenda, linhas: boas.length, colunas: colunas.length,
      unidade, titulo: colunas.length === 1 ? l.colunas[colunas[0]].titulo : '', valores: boas.flatMap((r) => colunas.map((k) => r.celulas[k].numero!)) });
    return null;
  };
  const estranha = (dada: string) => { const u = escreverUnidade(dada); return !!u && u !== '%' && !!op.unidades?.size && !unidadeConhecida(u, op.unidades); };
  if (op.como === 'matriz') {
    if (estranha(op.unidadeDaMatriz ?? '')) return parar(t('dados.unidade_desconhecida', { k: 1, unidade: mostrar(op.unidadeDaMatriz!) }));
    const nome = op.nomeDaMatriz ?? 'M';
    const ruim = problemaDoNome(nome, op.funcoes);
    if (ruim) return parar(t('dados.nome_matriz', { ruim }));
    const grande = escrever(nome, op.unidadeDaMatriz ?? '', usadas, '');
    return grande ? parar(grande) : { formulas, problemas, puladas, recusa: null };
  }
  const vistos = new Set<string>();
  for (const k of usadas) {
    const { nome, unidade } = op.colunas[k];
    const ruim = problemaDoNome(nome, op.funcoes) ?? (vistos.has(nome) ? t('dados.duas_colunas', { nome: mostrar(nome) }) : null);
    if (ruim) return parar(t('dados.coluna_2', { k: k + 1, ruim }));
    vistos.add(nome);
    if (estranha(unidade)) return parar(t('dados.unidade_desconhecida', { k: k + 1, unidade: mostrar(unidade.trim()) }));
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
