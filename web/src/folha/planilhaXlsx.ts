// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Planilha do Excel (.xlsx): os bytes viram a lista de abas e, de uma aba, o texto que lerTabela (tabelaDados.ts) lê, uma
// linha por linha da planilha e tabulação entre as colunas. O arquivo vem de estranho: nada vai para a rede, macro não é
// nem aberta, o XML com DOCTYPE é recusado (é por ali que entram as entidades), e o tamanho é contado enquanto o zip abre,
// sem acreditar no que ele declara. Os números saem com os algarismos do arquivo; só a sobra do ponto flutuante sai (encurtar). Sem
// biblioteca: o zip abre com o DecompressionStream, e o XML com um leitor pequeno, igual no navegador e no Node.
// Uso: const p = await abrirPlanilha(bytes); const t = await p.lerAba(0); se t.pergunta, chame de novo com a resposta;
// senão, lerTabela(t.texto, { ...t.escolhas, ... }). Testes em testes/planilha-xlsx.test.mjs.
import { t } from '../textos.ts';
import { contagem } from '../sintaxe.ts';
import { TabelaRecusada, examinar, MAX_BYTES, MAX_COLUNAS, MAX_LINHAS, type Decimal, type Escolhas, type Pergunta } from './tabelaDados.ts';

export interface Aba { nome: string; escondida: boolean }
export interface TabelaDaAba {
  /** Para lerTabela. null enquanto `pergunta` não tem resposta. A linha 7 daqui é a linha 7 da planilha. */
  texto: string | null;
  /** Vão junto para lerTabela: sem elas, a vírgula e o ponto teriam outra leitura. */
  escolhas: Pick<Escolhas, 'separador' | 'decimal'>;
  /** Números escritos como texto que têm duas leituras. A resposta volta em lerAba(indice, resposta). */
  pergunta: Pergunta | null;
  /** A letra, na planilha, da primeira coluna do texto (as vazias da esquerda não vêm). */
  primeiraColuna: string;
  /** Quantas linhas e colunas escondidas na planilha têm dados, tenham entrado ou não. */
  escondidas: { linhas: number; colunas: number };
  avisos: string[];
}
export interface Planilha {
  abas: Aba[]; avisos: string[];
  /** `semEscondidas` deixa de fora as linhas e colunas escondidas: o lugar delas fica vazio, e a linha e a letra das outras não mudam. */
  lerAba(indice: number, decimal?: Decimal, semEscondidas?: boolean): Promise<TabelaDaAba>;
}

/** O máximo de cada parte do arquivo depois de aberta: um .xlsx de 5 MB pode inchar até uns 5 GB. */
export const MAX_ABERTO = 40 * 1024 * 1024;
/** O máximo do texto da aba: um texto partilhado grande, citado em muitas células, incharia aqui. */
export const MAX_TEXTO = 20 * 1024 * 1024;
/** O máximo de células mescladas diferentes numa aba. */
export const MAX_MESCLAS = 20_000;

const estragado = (mensagem = t('planilha.estragado')) => new TabelaRecusada(mensagem);
const emMb = (n: number) => `${(n / 1024 / 1024).toFixed(1).replace('.', ',')} MB`;

// ---------- o zip ----------

interface Parte { nome: string; metodo: number; comSenha: boolean; soma: number; tamanho: number; cabecalho: number }

/** A lista do fim do zip. Os tamanhos que ela declara só servem para achar os bytes, e nunca para reservar memória. */
function lerZip(b: Uint8Array): Map<string, Parte> {
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength);
  let fim = b.length - 22;
  const limite = Math.max(0, b.length - 22 - 0xffff);
  while (fim >= limite && !(v.getUint32(fim, true) === 0x06054b50 && fim + 22 + v.getUint16(fim + 20, true) === b.length)) fim--;
  if (fim < limite) throw estragado();
  const quantas = v.getUint16(fim + 10, true);
  let i = v.getUint32(fim + 16, true);
  if (quantas === 0xffff || i === 0xffffffff) throw new TabelaRecusada(t('planilha.recusa.zip64'));
  const partes = new Map<string, Parte>();
  for (let k = 0; k < quantas; k++) {
    if (i + 46 > fim || v.getUint32(i, true) !== 0x02014b50) throw estragado();
    const n = v.getUint16(i + 28, true), proxima = i + 46 + n + v.getUint16(i + 30, true) + v.getUint16(i + 32, true);
    if (proxima > fim) throw estragado();
    const nome = new TextDecoder().decode(b.subarray(i + 46, i + 46 + n)).replace(/\\/g, '/').replace(/^\//, '').toLowerCase();
    if (partes.has(nome)) throw estragado(t('planilha.estragado.parte_repetida')); // cada programa leria uma
    partes.set(nome, { nome, metodo: v.getUint16(i + 10, true), comSenha: (v.getUint16(i + 8, true) & 1) === 1,
      soma: v.getUint32(i + 16, true), tamanho: v.getUint32(i + 20, true), cabecalho: v.getUint32(i + 42, true) });
    i = proxima;
  }
  return partes;
}

const TABELA_CRC = Uint32Array.from({ length: 256 }, (_, n) => {
  for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1;
  return n;
});

/** Os bytes da parte, abertos aos pedaços: passou do limite, para na hora. A soma do zip acusa o byte trocado. */
async function abrirParte(b: Uint8Array, p: Parte): Promise<Uint8Array> {
  if (p.comSenha) throw new TabelaRecusada(t('planilha.recusa.senha'));
  if (p.metodo !== 0 && p.metodo !== 8) throw new TabelaRecusada(t('planilha.recusa.compressao'));
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength);
  if (p.cabecalho + 30 > b.length || v.getUint32(p.cabecalho, true) !== 0x04034b50) throw estragado();
  const inicio = p.cabecalho + 30 + v.getUint16(p.cabecalho + 26, true) + v.getUint16(p.cabecalho + 28, true);
  if (inicio + p.tamanho > b.length) throw estragado();
  const pedacos: Uint8Array[] = [];
  let total = 0, soma = 0xffffffff;
  const somar = (c: Uint8Array) => {
    total += c.length;
    if (total > MAX_ABERTO) throw new TabelaRecusada(t('planilha.recusa.cresce_demais', { limite: { numero: emMb(MAX_ABERTO) } }));
    for (let k = 0; k < c.length; k++) soma = TABELA_CRC[(soma ^ c[k]) & 0xff] ^ (soma >>> 8);
    pedacos.push(c);
  };
  const crus = b.slice(inicio, inicio + p.tamanho);
  if (p.metodo === 0) somar(crus);
  else {
    const leitor = new Blob([crus]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader();
    try {
      for (;;) {
        const { done, value } = await leitor.read();
        if (done) break;
        somar(value);
      }
    } catch (e) {
      leitor.cancel().catch(() => {});
      throw e instanceof TabelaRecusada ? e : estragado();
    }
  }
  if ((soma ^ 0xffffffff) >>> 0 !== p.soma) throw estragado();
  const saida = new Uint8Array(total);
  let i = 0;
  for (const c of pedacos) { saida.set(c, i); i += c.length; }
  return saida;
}

function emTexto(b: Uint8Array): string {
  const codigo = b[0] === 0xff && b[1] === 0xfe ? 'utf-16le' : b[0] === 0xfe && b[1] === 0xff ? 'utf-16be' : 'utf-8';
  try { return new TextDecoder(codigo, { fatal: true }).decode(b); } catch { throw estragado(); }
}

// ---------- o XML ----------

type Atributos = Record<string, string>;
interface Ouvinte {
  /** `pai`: o nome do elemento de fora ('' na raiz). Os nomes vêm sem o prefixo. */
  abre(nome: string, a: Atributos, pai: string): void;
  fecha?(nome: string, pai: string): void;
  texto?(t: string): void;
}

const ENTIDADES: Record<string, string> = { lt: '<', gt: '>', amp: '&', quot: '"', apos: "'" };
function semEntidades(cru: string): string {
  if (!cru.includes('&')) return cru;
  return cru.replace(/&([^;&]{0,12};?)/g, (_, dentro: string) => {
    const nome = dentro.endsWith(';') ? dentro.slice(0, -1) : '';
    if (Object.hasOwn(ENTIDADES, nome)) return ENTIDADES[nome];
    const m = /^#(?:x([0-9a-f]+)|(\d+))$/i.exec(nome), codigo = m ? parseInt(m[1] ?? m[2], m[1] ? 16 : 10) : -1;
    if (codigo < 1 || codigo > 0x10ffff) throw estragado(); // só as cinco do XML e as numéricas: nenhuma outra existe sem DOCTYPE
    return String.fromCodePoint(codigo);
  });
}
const semPrefixo = (n: string) => n.slice(n.indexOf(':') + 1);

function percorrer(xml: string, o: Ouvinte): void {
  const ABERTURA = /<([^\s<>\/=!?]+)\s*/y, ATRIBUTO = /([^\s<>\/=]+)\s*=\s*(?:"([^"<]*)"|'([^'<]*)')\s*/y;
  const pilha: string[] = [];
  const topo = (k = 1) => semPrefixo(pilha[pilha.length - k] ?? '');
  const ate = (marca: string, de: number) => { const f = xml.indexOf(marca, de); if (f < 0) throw estragado(); return f; };
  let i = xml.charCodeAt(0) === 0xfeff ? 1 : 0, teveRaiz = false;
  while (i < xml.length) {
    let j = xml.indexOf('<', i);
    if (j < 0) j = xml.length;
    if (j > i) {
      if (pilha.length) o.texto?.(semEntidades(xml.slice(i, j)));
      else if (xml.slice(i, j).trim()) throw estragado();
      i = j;
      continue;
    }
    if (xml[i + 1] === '?') { i = ate('?>', i) + 2; continue; }
    if (xml.startsWith('<!--', i)) { i = ate('-->', i + 4) + 3; continue; }
    if (xml.startsWith('<![CDATA[', i) && pilha.length) { const f = ate(']]>', i); o.texto?.(xml.slice(i + 9, f)); i = f + 3; continue; }
    if (xml[i + 1] === '!') throw new TabelaRecusada(t('planilha.recusa.doctype'));
    if (xml[i + 1] === '/') {
      const f = ate('>', i), nome = xml.slice(i + 2, f).trim();
      if (pilha.pop() !== nome) throw estragado();
      o.fecha?.(semPrefixo(nome), topo());
      i = f + 1;
      continue;
    }
    ABERTURA.lastIndex = i;
    const m = ABERTURA.exec(xml);
    if (!m || (!pilha.length && teveRaiz)) throw estragado();
    teveRaiz = true;
    i = ABERTURA.lastIndex;
    const a: Atributos = Object.create(null);
    for (;;) {
      ATRIBUTO.lastIndex = i;
      const x = ATRIBUTO.exec(xml);
      if (!x) break;
      if (!x[1].startsWith('xmlns')) a[semPrefixo(x[1])] = semEntidades(x[2] ?? x[3]);
      i = ATRIBUTO.lastIndex;
    }
    const nome = semPrefixo(m[1]), pai = topo();
    if (xml[i] === '>') { o.abre(nome, a, pai); pilha.push(m[1]); i++; }
    else if (xml.startsWith('/>', i)) { o.abre(nome, a, pai); o.fecha?.(nome, pai); i += 2; }
    else throw estragado();
  }
  if (pilha.length || !teveRaiz) throw estragado();
}

/** O texto de uma célula ou de um texto partilhado, com ou sem pedaços formatados. O expoente formatado vira ^: sem isto, 10³ seria lido como 103. */
function juntadorDeTexto() {
  let texto = '', dentro = false, elevado = false;
  return {
    abre(nome: string, a: Atributos, pai: string) {
      if (nome === 'r') elevado = false;
      else if (nome === 'vertAlign') elevado = a.val === 'superscript';
      else if (nome === 't' && (pai === 'si' || pai === 'is' || pai === 'r')) { dentro = true; if (elevado) texto += '^'; } // o de rPh é a pronúncia, em japonês
    },
    texto(pedaco: string) { if (dentro) texto += pedaco; },
    fecha(nome: string) { if (nome === 't') dentro = false; },
    tirar(): string {
      const inteiro = texto.replace(/_x([0-9a-f]{4})_/gi, (_, h) => String.fromCharCode(parseInt(h, 16)));
      texto = ''; dentro = elevado = false;
      return inteiro;
    },
  };
}

// ---------- o livro ----------

interface Relacao { tipo: string; alvo: string; fora: boolean }

/** O caminho de `alvo` visto de `parte`: relativo à pasta dela, ou a partir da raiz se começa com barra. */
function caminho(parte: string, alvo: string): string {
  const passos = alvo.startsWith('/') ? [] : parte.split('/').slice(0, -1);
  for (const p of alvo.split('/')) { if (p === '..') passos.pop(); else if (p && p !== '.') passos.push(p); }
  return passos.join('/').toLowerCase();
}

type Formato = 'numero' | 'data' | 'porcento';
/** O que o formato diz do número: 0,5 com formato de data é meio-dia, e com % é 50%. Os códigos sem texto são os que o Excel tem de fábrica. */
function lerFormato(id: number, codigo: string | undefined): Formato {
  if (codigo === undefined) return (id >= 14 && id <= 22) || (id >= 27 && id <= 36) || (id >= 45 && id <= 47) || (id >= 50 && id <= 58) ? 'data' : id === 9 || id === 10 ? 'porcento' : 'numero';
  const limpo = codigo.replace(/"[^"]*"|\\.|_.|\*./g, '');
  const semColchetes = limpo.replace(/\[(?!(?:h+|m+|s+)\])[^[\]]*\]/gi, ''); // [Red] e [$-416] saem; [hh] é hora. Sem o [ dentro: com milhares deles, cada um relia o texto até o fim
  if (/^(general|geral|standard)$/i.test(semColchetes.trim())) return 'numero';
  return /[dmyhs]/i.test(semColchetes) ? 'data' : semColchetes.includes('%') ? 'porcento' : 'numero';
}
/** A unidade que só aparece por causa do formato (0,00" kN"): ela não está na célula, e sumiria sem ninguém ver. Dinheiro não conta. */
function letrasDoFormato(codigo: string | undefined): string {
  const letras = [...(codigo ?? '').split(';')[0].matchAll(/"([^"]*)"/g)].map((m) => m[1]).join('').trim();
  return /\p{L}/u.test(letras) && !/[$€£]/.test(letras) ? letras : '';
}

/** Bytes de "texto" em UTF-16, como os nomes de dentro dos arquivos antigos do Office. */
function temNome(b: Uint8Array, texto: string): boolean {
  const alvo = [...texto].flatMap((c) => [c.charCodeAt(0), 0]);
  for (let i = b.indexOf(alvo[0]); i >= 0; i = b.indexOf(alvo[0], i + 1)) if (alvo.every((x, k) => b[i + k] === x)) return true;
  return false;
}

export async function abrirPlanilha(bytes: Uint8Array): Promise<Planilha> {
  if (bytes.length > MAX_BYTES) throw new TabelaRecusada(t('dados.arquivo_limite', { n: { numero: emMb(bytes.length) }, MAX_BYTES: { numero: emMb(MAX_BYTES) } }));
  if (!bytes.length) throw new TabelaRecusada(t('dados.arquivo_vazio'));
  const comeca = (...b: number[]) => b.every((x, i) => bytes[i] === x);
  if (comeca(0xd0, 0xcf, 0x11, 0xe0)) {
    if (temNome(bytes, 'EncryptedPackage')) throw new TabelaRecusada(t('planilha.recusa.senha'));
    throw new TabelaRecusada(t('planilha.recusa.xls'));
  }
  if (!comeca(0x50, 0x4b)) throw new TabelaRecusada(t('planilha.recusa.outro_formato'));
  const partes = lerZip(bytes);
  if (partes.has('xl/workbook.bin')) throw new TabelaRecusada(t('planilha.recusa.xlsb'));
  if (partes.has('mimetype') && partes.has('content.xml')) throw new TabelaRecusada(t('planilha.recusa.ods'));

  const xmlDe = async (nome: string): Promise<string> => {
    const p = partes.get(nome);
    if (!p) throw estragado(t('planilha.estragado.falta', { parte: nome }));
    return emTexto(await abrirParte(bytes, p));
  };
  const relacoesDe = async (parte: string): Promise<Map<string, Relacao>> => {
    const k = parte.lastIndexOf('/') + 1, nome = `${parte.slice(0, k)}_rels/${parte.slice(k)}.rels`, saida = new Map<string, Relacao>();
    if (partes.has(nome)) percorrer(await xmlDe(nome), { abre(e, a) {
      if (e !== 'Relationship') return;
      const fora = a.TargetMode === 'External';
      saida.set(a.Id, { tipo: (a.Type ?? '').split('/').pop()!, alvo: fora ? '' : caminho(parte, a.Target ?? ''), fora });
    } });
    return saida;
  };

  const livro = [...(await relacoesDe('')).values()].find((r) => r.tipo === 'officeDocument' && !r.fora)?.alvo ?? 'xl/workbook.xml';
  if (!partes.has(livro)) throw new TabelaRecusada(t('planilha.recusa.sem_livro'));
  const folhas: { nome: string; escondida: boolean; id: string }[] = [];
  let raiz = '';
  percorrer(await xmlDe(livro), { abre(e, a, pai) {
    if (!pai) raiz = e;
    if (e === 'sheet' && pai === 'sheets') folhas.push({ nome: a.name ?? '', escondida: a.state === 'hidden' || a.state === 'veryHidden', id: a.id ?? '' });
  } });
  if (raiz !== 'workbook') throw new TabelaRecusada(t('planilha.recusa.outro_do_office'));
  const relacoes = await relacoesDe(livro);
  // a aba que só tem gráfico, caixa de diálogo ou macro antiga não tem tabela
  const comCelulas = folhas.filter((f) => (relacoes.get(f.id)?.tipo ?? 'worksheet') === 'worksheet');
  if (!comCelulas.length) throw new TabelaRecusada(t('planilha.recusa.sem_abas'));

  const deTipo = (tipo: string) => [...relacoes.values()].find((r) => r.tipo === tipo && !r.fora && partes.has(r.alvo))?.alvo;
  let textos: Promise<string[]> | undefined, estilos: Promise<{ formato: Formato; letras: string }[]> | undefined;
  const lerTextos = async (): Promise<string[]> => {
    const nome = deTipo('sharedStrings'), saida: string[] = [];
    if (!nome) return saida;
    const j = juntadorDeTexto();
    percorrer(await xmlDe(nome), { abre: j.abre, texto: j.texto, fecha(e) { j.fecha(e); if (e === 'si') saida.push(j.tirar()); } });
    return saida;
  };
  const lerEstilos = async () => {
    const nome = deTipo('styles'), codigos = new Map<number, string>(), ids: number[] = [];
    if (nome) percorrer(await xmlDe(nome), { abre(e, a, pai) {
      if (e === 'numFmt' && pai === 'numFmts') codigos.set(Number(a.numFmtId), a.formatCode ?? '');
      else if (e === 'xf' && pai === 'cellXfs') ids.push(Number(a.numFmtId ?? 0));
    } });
    const vistos = new Map<number, { formato: Formato; letras: string }>(); // milhares de células usam os mesmos poucos formatos
    return ids.map((id) => {
      if (!vistos.has(id)) vistos.set(id, { formato: lerFormato(id, codigos.get(id)), letras: letrasDoFormato(codigos.get(id)) });
      return vistos.get(id)!;
    });
  };

  return {
    abas: comCelulas.map(({ nome, escondida }) => ({ nome, escondida })),
    avisos: [...partes.keys()].some((n) => n.endsWith('vbaproject.bin')) ? [t('planilha.aviso.macros')] : [],
    async lerAba(indice, decimal, semEscondidas = false) {
      const f = comCelulas[indice];
      if (!f) throw new TabelaRecusada(t('planilha.recusa.aba_nao_existe'));
      const r = relacoes.get(f.id);
      if (!r || r.fora) throw estragado(t('planilha.estragado.aba', { aba: f.nome }));
      return montar(lerCelulas(await xmlDe(r.alvo), await (textos ??= lerTextos()), await (estilos ??= lerEstilos()), semEscondidas), f.nome, decimal, semEscondidas);
    },
  };
}

// ---------- a aba ----------

interface Guardada { texto: string; numero: boolean }
interface Faixa { de: number; ate: number }
interface Mescla { linha: Faixa; coluna: Faixa; ref: string }
interface Conteudo {
  linhas: Map<number, Map<number, Guardada>>;
  /** As escondidas que têm dados. */
  linhasEscondidas: Set<number>; colunasEscondidas: Set<number>; mesclas: Mescla[];
  datas: string[]; formulas: string[]; semValor: string[]; porcentos: string[]; compridos: { onde: string; texto: string }[];
  encurtados: { onde: string; curto: string; guardado: string }[];
  letras: { onde: string; texto: string }[];
}

const NUMERO = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/;
const MAX_LINHA_EXCEL = 1_048_576, MAX_COLUNA_EXCEL = 16_384;

/** O Excel escreve o número de 64 bits com 17 algarismos: 0,29 vira 0.28999999999999998. Aqui volta a escrita mais curta que dá o mesmo número.
 *  Só mexe quando o texto é a escrita de um número de 64 bits, de 16 ou 17 algarismos: com mais, ou com outros, o arquivo diz algo que o
 *  curto perderia. Inteiro não muda. null: fica como está. */
export function encurtar(cru: string): string | null {
  const v = Number(cru), algarismos = (n: string) => n.replace(/[eE].*$|\D/g, '').replace(/^0+|0+$/g, '');
  if (comprimento(cru) < 16 || !Number.isFinite(v) || Number.isInteger(v) || algarismos(v.toPrecision(17)) !== algarismos(cru)) return null;
  const curto = String(v);
  return comprimento(curto) < comprimento(cru) && Object.is(Number(curto), v) ? curto : null;
}
/** Quantos algarismos o número tem, sem os zeros da frente e sem o expoente. */
function comprimento(n: string): number { return n.replace(/[eE].*$|\D/g, '').replace(/^0+/, '').length; }

function letraDa(coluna: number): string {
  let letras = '';
  for (let n = coluna; n > 0; n = Math.floor((n - 1) / 26)) letras = String.fromCharCode(65 + (n - 1) % 26) + letras;
  return letras;
}
function lerEndereco(ref: string): { linha: number; coluna: number } {
  const m = /^\$?([A-Z]{1,3})\$?(\d{1,7})$/i.exec(ref);
  const coluna = m ? [...m[1].toUpperCase()].reduce((n, c) => n * 26 + c.charCodeAt(0) - 64, 0) : 0, linha = m ? Number(m[2]) : 0;
  if (linha < 1 || linha > MAX_LINHA_EXCEL || coluna < 1 || coluna > MAX_COLUNA_EXCEL) throw estragado();
  return { linha, coluna };
}
const sim = (v: string | undefined) => v === '1' || v === 'true';

function lerCelulas(xml: string, textos: string[], estilos: { formato: Formato; letras: string }[], semEscondidas: boolean): Conteudo {
  const vistas = new Set<string>(); // a mesma mescla repetida conta uma vez
  const c: Conteudo = { linhas: new Map(), linhasEscondidas: new Set(), colunasEscondidas: new Set(), mesclas: [], datas: [], formulas: [], semValor: [],
    porcentos: [], compridos: [], encurtados: [], letras: [] };
  const colunaEscondida = new Uint8Array(MAX_COLUNA_EXCEL + 1);
  let linhaEscondida = false;
  const j = juntadorDeTexto();
  let raiz = '', linha = 0, coluna = 0, tipo = 'n', estilo = 0, valor = '', noValor = false, temValor = false, temFormula = false;
  let atual = new Map<number, Guardada>();

  const guardar = () => {
    const onde = letraDa(coluna) + linha, { formato, letras } = estilos[estilo] ?? { formato: 'numero', letras: '' };
    const escondida = linhaEscondida || colunaEscondida[coluna] === 1, fora = escondida && semEscondidas;
    if (temFormula && !fora) (temValor || tipo === 'inlineStr' ? c.formulas : c.semValor).push(onde);
    let texto = '', numero = false;
    const cru = valor.trim();
    if (tipo === 'inlineStr') texto = j.tirar();
    else if (!temValor) return;
    else if (tipo === 's') {
      if (!/^\d+$/.test(cru) || Number(cru) >= textos.length) throw estragado(t('planilha.estragado.celula', { celula: onde }));
      texto = textos[Number(cru)];
    } else if (tipo === 'str') texto = valor.replace(/_x([0-9a-f]{4})_/gi, (_, h) => String.fromCharCode(parseInt(h, 16)));
    else if (tipo === 'e') texto = cru;
    else if (tipo === 'b') texto = cru === '1' || cru === 'true' ? t('planilha.verdadeiro') : t('planilha.falso');
    else if (tipo === 'd' || (tipo === 'n' && formato === 'data' && cru !== '')) { if (!fora) c.datas.push(onde); return; }
    else if (tipo === 'n') {
      texto = cru;
      numero = NUMERO.test(cru); // NaN e INF, que alguns programas escrevem, seguem como texto, e lerTabela diz que não são número
      if (numero && !fora) {
        texto = encurtar(cru) ?? cru;
        if (texto !== cru) c.encurtados.push({ onde, curto: texto.replace('.', ','), guardado: cru.replace('.', ',') });
        else if (comprimento(cru) > 15) c.compridos.push({ onde, texto: cru.replace('.', ',') });
        if (formato === 'porcento') c.porcentos.push(onde);
        if (letras) c.letras.push({ onde, texto: letras });
      }
    } else throw estragado(t('planilha.estragado.celula', { celula: onde }));
    // a célula é uma linha do texto: a quebra e a tabulação de dentro dela viram espaço
    texto = texto.replace(/[\t\r\n\v\f]+/g, ' ').trim();
    if (!texto) return;
    if (linhaEscondida) c.linhasEscondidas.add(linha);
    if (colunaEscondida[coluna]) c.colunasEscondidas.add(coluna);
    if (fora) return;
    if (linha > MAX_LINHAS) throw new TabelaRecusada(t('planilha.recusa.linha_longe', { limite: contagem(MAX_LINHAS, t.idioma), celula: onde }));
    if (atual.has(coluna)) throw estragado(t('planilha.estragado.celula_repetida', { celula: onde }));
    atual.set(coluna, { texto, numero });
  };

  percorrer(xml, {
    abre(e, a, pai) {
      if (!pai) raiz = e;
      if (e === 'row' && pai === 'sheetData') {
        linha = a.r === undefined ? linha + 1 : /^\d{1,7}$/.test(a.r) ? Number(a.r) : 0;
        if (linha < 1 || linha > MAX_LINHA_EXCEL) throw estragado();
        coluna = 0;
        atual = c.linhas.get(linha) ?? new Map();
        linhaEscondida = sim(a.hidden) || (a.ht !== undefined && Number(a.ht) === 0);
      } else if (e === 'c' && pai === 'row') {
        if (a.r === undefined) coluna++;
        else {
          const onde = lerEndereco(a.r);
          if (onde.linha !== linha) throw estragado(t('planilha.estragado.celula', { celula: a.r }));
          coluna = onde.coluna;
        }
        tipo = a.t ?? 'n'; estilo = Number(a.s ?? 0); valor = ''; temValor = temFormula = false;
      } else if (pai === 'c' && e === 'v') { noValor = temValor = true; } else if (pai === 'c' && e === 'f') temFormula = true;
      else if (e === 'col' && pai === 'cols') {
        if (sim(a.hidden) || (a.width !== undefined && Number(a.width) === 0)) colunaEscondida.fill(1, Number(a.min), Number(a.max) + 1); // cols vem antes das linhas
      } else if (e === 'mergeCell' && pai === 'mergeCells') {
        const [p, q = p] = (a.ref ?? '').split(':'), x = lerEndereco(p), y = lerEndereco(q);
        if (vistas.has(a.ref)) return;
        vistas.add(a.ref);
        if (vistas.size > MAX_MESCLAS) throw new TabelaRecusada(t('planilha.recusa.mesclas_demais', { limite: String(MAX_MESCLAS) }));
        c.mesclas.push({ linha: { de: x.linha, ate: y.linha }, coluna: { de: x.coluna, ate: y.coluna }, ref: a.ref });
      } else j.abre(e, a, pai);
    },
    texto(pedaco) { if (noValor) valor += pedaco; else j.texto(pedaco); },
    fecha(e, pai) {
      if (e === 'v') noValor = false;
      else if (e === 'c' && pai === 'row') { guardar(); j.tirar(); } else if (e === 'row' && pai === 'sheetData') { if (atual.size) c.linhas.set(linha, atual); } else j.fecha(e);
    },
  });
  if (raiz !== 'worksheet') throw estragado();
  return c;
}

const listar = (c: string[]) => (c.length > 6 ? t('planilha.lista_e_mais', { lista: c.slice(0, 6).join(', '), n: contagem(c.length - 6, t.idioma) }, c.length - 6) : c.join(', '));

/** Só a primeira célula da mescla aparece na planilha. Alguns programas guardam o que ficou por baixo das outras: isso sai. */
function tirarCobertas(c: Conteudo): string[] {
  const linhas = [...c.linhas.keys()].sort((a, b) => a - b), mesclas = [...c.mesclas].sort((a, b) => a.linha.de - b.linha.de);
  const donas = new Set(mesclas.map((m) => letraDa(m.coluna.de) + m.linha.de)), cobertaAte: number[] = [], fora: string[] = [];
  // só as colunas que têm célula: a mescla A1:XFD1 não custa 16 mil passos
  let menor = Infinity, maior = 0;
  for (const l of c.linhas.values()) for (const q of l.keys()) { menor = Math.min(menor, q); maior = Math.max(maior, q); }
  let k = 0;
  for (const linha of linhas) {
    for (; k < mesclas.length && mesclas[k].linha.de <= linha; k++) {
      const { coluna, linha: { ate } } = mesclas[k];
      for (let q = Math.max(coluna.de, menor); q <= Math.min(coluna.ate, maior); q++) cobertaAte[q] = Math.max(cobertaAte[q] ?? 0, ate);
    }
    const celulas = c.linhas.get(linha)!;
    for (const q of [...celulas.keys()]) {
      const onde = letraDa(q) + linha;
      if ((cobertaAte[q] ?? 0) >= linha && !donas.has(onde)) { celulas.delete(q); fora.push(onde); }
    }
    if (!celulas.size) c.linhas.delete(linha);
  }
  return fora;
}

function montar(c: Conteudo, nome: string, resposta: Decimal | undefined, semEscondidas: boolean): TabelaDaAba {
  // antes de olhar as mesclas, para uma aba larga demais não custar tempo
  const colunasDe = () => { let de = Infinity, ate = 0; for (const l of c.linhas.values()) for (const q of l.keys()) { de = Math.min(de, q); ate = Math.max(ate, q); } return { de, ate }; };
  const conferir = ({ de, ate }: Faixa) => {
    if (ate - de + 1 > MAX_COLUNAS) throw new TabelaRecusada(t('planilha.recusa.colunas_demais', { aba: nome, colunas: ate - de + 1, de: letraDa(de), ate: letraDa(ate), limite: MAX_COLUNAS }));
  };
  conferir(colunasDe());
  const cobertas = c.mesclas.length ? tirarCobertas(c) : [];
  if (!c.linhas.size) {
    throw new TabelaRecusada(c.semValor.length ? t('planilha.recusa.formulas_sem_resultado', { aba: nome }) : c.datas.length ? t('planilha.recusa.so_datas', { aba: nome })
      : semEscondidas && c.linhasEscondidas.size + c.colunasEscondidas.size ? t('planilha.recusa.so_escondidas', { aba: nome }) : t('planilha.recusa.aba_vazia', { aba: nome }));
  }
  const { de, ate } = colunasDe();
  const avisos: string[] = [];
  const n = (lista: unknown[]) => contagem(lista.length, t.idioma);
  if (c.datas.length) avisos.push(t('planilha.aviso.datas', { n: n(c.datas), lista: listar(c.datas) }, c.datas.length));
  if (c.formulas.length) avisos.push(t('planilha.aviso.formulas', { n: n(c.formulas), lista: listar(c.formulas) }, c.formulas.length));
  if (c.semValor.length) avisos.push(t('planilha.aviso.formulas_sem_resultado', { n: n(c.semValor), lista: listar(c.semValor) }, c.semValor.length));
  if (c.mesclas.length) avisos.push(t('planilha.aviso.mescladas', { lista: listar(c.mesclas.map((m) => m.ref)) }));
  if (cobertas.length) avisos.push(t('planilha.aviso.cobertas', { lista: listar(cobertas) }));
  const linhas = [...c.linhas.keys()].sort((a, b) => a - b);
  const escL = [...c.linhasEscondidas].sort((a, b) => a - b).map(String), escC = [...c.colunasEscondidas].sort((a, b) => a - b).map(letraDa);
  if (escL.length) avisos.push(t(semEscondidas ? 'planilha.aviso.linhas_escondidas_fora' : 'planilha.aviso.linhas_escondidas', { n: n(escL), lista: listar(escL) }, escL.length));
  if (escC.length) avisos.push(t(semEscondidas ? 'planilha.aviso.colunas_escondidas_fora' : 'planilha.aviso.colunas_escondidas', { n: n(escC), lista: listar(escC) }, escC.length));
  if (c.porcentos.length) avisos.push(t('planilha.aviso.porcentos', { n: n(c.porcentos), lista: listar(c.porcentos), exemplo: { numero: '0,05' } }, c.porcentos.length));
  const letras = new Map<string, string[]>(); // "kN" e as células dele; do quarto texto em diante, um aviso só
  for (const l of c.letras) letras.set(l.texto, [...(letras.get(l.texto) ?? []), l.onde]);
  const tipos = [...letras].map(([texto, onde]) => [[texto], onde]), resto = tipos.splice(tipos.length > 4 ? 3 : 4);
  if (resto.length) tipos.push([resto.flatMap((x) => x[0]), resto.flatMap((x) => x[1])]);
  for (const [textos, onde] of tipos) avisos.push(t('planilha.aviso.letras_do_formato', { letras: listar(textos), celula: listar(onde) }));
  if (c.encurtados.length) {
    const [x] = c.encurtados;
    avisos.push(t('planilha.aviso.encurtados', { n: n(c.encurtados), celula: x.onde, curto: { numero: x.curto }, guardado: { numero: x.guardado } }, c.encurtados.length));
  }
  if (c.compridos.length) avisos.push(t('planilha.aviso.compridos', { n: n(c.compridos), celula: c.compridos[0].onde, valor: { numero: c.compridos[0].texto } }, c.compridos.length));

  // O decimal. O número de verdade é sempre claro, e sai com o decimal dos números que alguém escreveu como texto. Se nenhum
  // número de verdade tem casas, nada aqui decide por esses textos: lerTabela pergunta, como faz com o que se cola.
  let comCasas = false, dubio: string | null = null;
  const provas: Partial<Record<Decimal, string>> = {};
  for (const l of linhas) for (const [q, x] of c.linhas.get(l)!) {
    if (x.numero) { comCasas ||= x.texto.includes('.'); continue; }
    const e = examinar(x.texto);
    if (e.prova) provas[e.prova] ??= `${x.texto} (${letraDa(q)}${l})`;
    if (e.dubio) dubio ??= `${x.texto} (${letraDa(q)}${l})`;
  }
  let decimal = resposta;
  let pergunta: Pergunta | null = null;
  if (comCasas && !decimal) {
    if ((provas[','] && provas['.']) || (dubio && !provas[','] && !provas['.'])) {
      pergunta = { sobre: 'decimal', texto: provas[','] && provas['.'] ? t('planilha.pergunta.virgula_e_ponto', { virgula: provas[','], ponto: provas['.'] })
        : t('planilha.pergunta.duas_leituras', { numero: dubio! }),
        opcoes: [{ valor: ',', rotulo: t('dados.virgula_decimal_2') }, { valor: '.', rotulo: t('dados.ponto_decimal_2') }] };
    } else decimal = provas['.'] ? '.' : ',';
  }
  const escolhas = { separador: ate > de ? '\t' as const : 'nenhum' as const, ...(decimal ? { decimal } : {}) };
  const saida = { escolhas, pergunta, primeiraColuna: letraDa(de), escondidas: { linhas: escL.length, colunas: escC.length }, avisos };
  if (pergunta) return { ...saida, texto: null };

  const partes: string[] = [];
  let tamanho = 0;
  for (let l = 1; l <= linhas[linhas.length - 1]; l++) {
    const celulas = c.linhas.get(l), escritas: string[] = [];
    for (let q = de; q <= ate; q++) {
      const x = celulas?.get(q);
      // a aspa do começo e a marca sep= querem dizer outra coisa para lerTabela: entre aspas, são só texto
      const escrita = !x ? '' : x.numero ? (decimal === '.' ? x.texto : x.texto.replace('.', ',')) : /^"|^\ufeff?sep=/i.test(x.texto) ? `"${x.texto.replace(/"/g, '""')}"` : x.texto;
      tamanho += escrita.length + 1;
      escritas.push(escrita);
    }
    if (tamanho > MAX_TEXTO) throw new TabelaRecusada(t('planilha.recusa.texto_demais', { aba: nome }));
    partes.push(escritas.join('\t'));
  }
  return { ...saida, texto: partes.join('\n') };
}
