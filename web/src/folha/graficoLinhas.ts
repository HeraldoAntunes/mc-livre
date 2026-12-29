// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// o painel do gráfico muda as linhas `chave: valor` da região (o mesmo texto que o arquivo guarda e que o
// motor lê, motor/mc_motor/grafico.py). Quem prefere escrever as linhas continua escrevendo; o painel só troca,
// põe ou tira linhas. Funções puras; testes em testes/grafico-linhas.test.mjs.
import { t } from '../textos.ts';

// `nome` (a legenda) mora no mesmo bloco, logo abaixo da curva ou do ponto
export const CHAVES_ESTILO = ['cor', 'traco', 'espessura', 'marcador', 'nome'] as const;
export type CampoEstilo = (typeof CHAVES_ESTILO)[number];
// o índice conta os traços na ordem do texto (curva, polar e `pontos: vx; vy`), como o motor
export type Alvo = number | 'pontos'; // índice do traço (0, 1, ...) ou os pontos soltos
// a superfície z(x; y) e a curva 3D (x(t); y(t); z(t)), que não se misturam com os traços 2D (o motor explica)
export type TipoTraco = 'funcao' | 'parametrica' | 'polar' | 'vetores' | 'superficie' | 'curva3d';
export const TIPOS_TRACO: { tipo: TipoTraco; nome: string }[] = [
  { tipo: 'funcao', nome: t('grafico.tipo.funcao') }, { tipo: 'parametrica', nome: t('grafico.tipo.parametrico') },
  { tipo: 'polar', nome: t('grafico.tipo.polar') }, { tipo: 'vetores', nome: t('grafico.tipo.pontos_vetores') },
  { tipo: 'superficie', nome: t('grafico.tipo.superficie') }, { tipo: 'curva3d', nome: t('grafico.tipo.curva_3') },
];
export const TIPOS_3D: readonly TipoTraco[] = ['superficie', 'curva3d'];

function partir(linha: string): [string, string] | null {
  const i = linha.indexOf(':');
  return i < 0 ? null : [linha.slice(0, i).trim(), linha.slice(i + 1).trim()];
}

const ehEstilo = (chave: string) => (CHAVES_ESTILO as readonly string[]).includes(chave);

/** Parte no `;` que não está dentro de parênteses, colchetes ou chaves (a mesma regra do motor, grafico.py). */
export function partirNoTopo(valor: string): string[] {
  const partes: string[] = [];
  let nivel = 0, atual = '';
  for (const c of valor) {
    if ('([{'.includes(c)) nivel++;
    else if (')]}'.includes(c)) nivel--;
    if (c === ';' && nivel === 0) { partes.push(atual); atual = ''; } else atual += c;
  }
  partes.push(atual);
  return partes;
}

/** `(x(t); y(t))`: o parêntese de fora envolve tudo e tem um `;` no topo; senão null (curva y(x)). */
export function parParametrico(valor: string): [string, string] | null {
  const v = valor.trim();
  if (!(v.startsWith('(') && v.endsWith(')'))) return null;
  let nivel = 0;
  for (let k = 0; k < v.length; k++) {
    if ('([{'.includes(v[k])) nivel++;
    else if (')]}'.includes(v[k])) { nivel--; if (nivel === 0 && k !== v.length - 1) return null; }
  }
  const partes = partirNoTopo(v.slice(1, -1));
  return partes.length === 2 ? [partes[0].trim(), partes[1].trim()] : null;
}

/** `(x(t); y(t); z(t))`, com dois `;` no topo; senão null (a mesma regra do motor, trio_parametrico). */
export function trioParametrico(valor: string): [string, string, string] | null {
  const v = valor.trim();
  if (!(v.startsWith('(') && v.endsWith(')'))) return null;
  let nivel = 0;
  for (let k = 0; k < v.length; k++) {
    if ('([{'.includes(v[k])) nivel++;
    else if (')]}'.includes(v[k])) { nivel--; if (nivel === 0 && k !== v.length - 1) return null; }
  }
  const partes = partirNoTopo(v.slice(1, -1));
  return partes.length === 3 ? [partes[0].trim(), partes[1].trim(), partes[2].trim()] : null;
}

/** O tipo de traço de uma linha (`curva`, `polar` ou `pontos` com `;`), ou null se a linha não é traço. */
export function tipoDaLinha(chave: string, valor: string): TipoTraco | null {
  if (chave === 'curva') return parParametrico(valor) ? 'parametrica' : 'funcao';
  if (chave === 'polar') return 'polar';
  if (chave === 'superficie') return 'superficie';
  if (chave === 'curva3d') return 'curva3d';
  if (chave === 'pontos' && partirNoTopo(valor).length > 1) return 'vetores';
  return null;
}

/** Os dois eixos usam a mesma escala? A chave escrita manda; sem ela, sim com traço polar ou com curva
 *  paramétrica (o mesmo critério do motor, em grafico.py). */
export function mesmaEscalaLigada(texto: string): boolean {
  const escrita = lerChave(texto, 'mesma_escala');
  if (escrita === 'sim' || escrita === 'nao') return escrita === 'sim';
  return texto.split('\n').some((l) => {
    const p = partir(l), tipo = p && tipoDaLinha(p[0], p[1]);
    return tipo === 'polar' || tipo === 'parametrica';
  });
}

/** o gráfico é 3D (tem uma linha de superfície ou de curva 3D)? */
export function eh3D(texto: string): boolean {
  return texto.split('\n').some((l) => { const p = partir(l); return !!p && (p[0] === 'superficie' || p[0] === 'curva3d'); });
}

// ---- falta 1.0: a variável de cada traço ----

const TIPOS_COM_VARIAVEL: readonly TipoTraco[] = ['funcao', 'parametrica', 'polar', 'curva3d'];
const DO_TRACO = ['variavel', 'de', 'ate'];

/** As linhas que são a variável só de um traço (o `de` e o `ate` logo abaixo dela): número da linha -> índice do
 *  traço. A mesma regra do motor (grafico.py, _variavel_local): só quando o gráfico tem duas linhas `variavel:` ou
 *  mais; a que vem logo abaixo de uma curva, de um polar ou de uma curva 3D (no meio do estilo dela) é só dela. */
export function linhasDosTracos(texto: string): Map<number, number> {
  const linhas = texto.split('\n');
  const saida = new Map<number, number>();
  if (linhas.filter((l) => partir(l)?.[0] === 'variavel').length < 2) return saida;
  let bloco: number | null = null, tipo: TipoTraco | null = null, temVariavel = false, tracos = 0;
  linhas.forEach((l, k) => {
    if (!l.trim()) return;
    const p = partir(l);
    if (!p) return;
    const [chave, valor] = p;
    if (bloco !== null && tipo && TIPOS_COM_VARIAVEL.includes(tipo)) {
      if (chave === 'variavel' || ((chave === 'de' || chave === 'ate') && temVariavel)) {
        saida.set(k, bloco);
        if (chave === 'variavel') temVariavel = true;
        return;
      }
    }
    const t = tipoDaLinha(chave, valor);
    if (t) { bloco = tracos++; tipo = t; temVariavel = false; } else if (!ehEstilo(chave)) bloco = null;
  });
  return saida;
}

/** O valor de uma chave do gráfico todo (titulo, x_min, grade...), ou undefined. A variavel, o de e o ate só de um
 *  traço não contam. */
export function lerChave(texto: string, chave: string): string | undefined {
  const locais = DO_TRACO.includes(chave) ? linhasDosTracos(texto) : new Map();
  const linhas = texto.split('\n');
  for (let k = 0; k < linhas.length; k++) {
    const p = partir(linhas[k]);
    if (p && p[0] === chave && !locais.has(k)) return p[1];
  }
  return undefined;
}

/** Troca (ou põe no fim, ou tira, com valor vazio) a linha de uma chave do gráfico todo. */
export function porChave(texto: string, chave: string, valor: string | null): string {
  const linhas = texto.split('\n');
  const limpo = (valor ?? '').replace(/[\r\n]/g, ' ').trim();
  const locais = DO_TRACO.includes(chave) ? linhasDosTracos(texto) : new Map();
  const i = linhas.findIndex((l, k) => partir(l)?.[0] === chave && !locais.has(k));
  if (!limpo) return i < 0 ? texto : linhas.filter((_, k) => k !== i).join('\n');
  if (i >= 0) { linhas[i] = `${chave}: ${limpo}`; return linhas.join('\n'); }
  const fim = linhas.length && linhas[linhas.length - 1].trim() === '' ? linhas.length - 1 : linhas.length;
  linhas.splice(fim, 0, `${chave}: ${limpo}`);
  return linhas.join('\n');
}

export interface Curva {
  alvo: Alvo; nome: string; tipo: TipoTraco | 'pontos'; estilo: Partial<Record<CampoEstilo, string>>;
  variavel?: string; // falta 1.0: a variável só deste traço (linha logo abaixo dele)
}

/** Os traços (os pontos soltos, se houver), cada um com o tipo e o estilo escrito logo abaixo dele. */
export function curvasDo(texto: string): Curva[] {
  const saida: Curva[] = [];
  let atual: Curva | null = null;
  let tracos = 0;
  const locais = linhasDosTracos(texto);
  const linhas = texto.split('\n');
  for (let k = 0; k < linhas.length; k++) {
    const p = partir(linhas[k]);
    if (!p) continue;
    const [chave, valor] = p;
    if (locais.has(k)) {
      if (chave === 'variavel') { const c = saida.find((x) => x.alvo === locais.get(k)); if (c) c.variavel = valor; }
      continue;
    }
    const tipo = tipoDaLinha(chave, valor);
    if (tipo) { atual = { alvo: tracos++, nome: valor, tipo, estilo: {} }; saida.push(atual); }
    else if (chave === 'ponto') {
      atual = saida.find((c) => c.alvo === 'pontos') ?? null;
      if (!atual) { atual = { alvo: 'pontos', nome: 'pontos', tipo: 'pontos', estilo: {} }; saida.push(atual); }
    } else if (ehEstilo(chave) && atual) atual.estilo[chave as CampoEstilo] = valor;
  }
  return saida;
}

/** A linha do traço pedido (ou a última linha de ponto), ou −1. */
function linhaDoAlvo(linhas: string[], alvo: Alvo): number {
  let dono = -1, tracos = 0;
  linhas.forEach((l, k) => {
    const p = partir(l);
    if (!p) return;
    if (alvo === 'pontos' ? p[0] === 'ponto' : tipoDaLinha(p[0], p[1]) && tracos++ === alvo) dono = k;
  });
  return dono;
}

/** Troca, põe ou tira (valor vazio) um campo de estilo de um traço ou dos pontos, no bloco logo abaixo dele. */
export function porEstilo(texto: string, alvo: Alvo, campo: CampoEstilo, valor: string | null): string {
  const linhas = texto.split('\n');
  const dono = linhaDoAlvo(linhas, alvo);
  if (dono < 0) return texto;
  let fim = dono + 1; // o bloco de estilo logo abaixo (com a variável só do traço, se houver)
  const locais = linhasDosTracos(texto);
  while (fim < linhas.length && (ehEstilo(partir(linhas[fim])?.[0] ?? '') || locais.has(fim))) fim++;
  // estilo dos pontos pode estar abaixo de outra linha de ponto: tira o que houver do mesmo campo nos pontos
  const limpo = (valor ?? '').replace(/[\r\n]/g, ' ').trim();
  const ja = linhas.slice(dono + 1, fim).findIndex((l) => partir(l)?.[0] === campo);
  if (ja >= 0) {
    if (limpo) linhas[dono + 1 + ja] = `${campo}: ${limpo}`;
    else linhas.splice(dono + 1 + ja, 1);
  } else if (limpo) linhas.splice(fim, 0, `${campo}: ${limpo}`);
  return linhas.join('\n');
}

// ---- o tipo de cada traço, pelo painel ----

/** As duas expressões de um traço: (x, y) no paramétrico e nos vetores; (variável, y) na função; (θ, r) no polar. */
function partesDo(tipo: TipoTraco, valor: string, variavel: string): [string, string] {
  if (tipo === 'parametrica') return parParametrico(valor) ?? [variavel, valor];
  if (tipo === 'curva3d') { const t = trioParametrico(valor); return t ? [t[0], t[1]] : [variavel, valor]; }
  if (tipo === 'vetores') { const p = partirNoTopo(valor); return [p[0].trim(), p.slice(1).join(';').trim()]; }
  return [variavel, valor.trim()];
}

function linhaDoTipo(tipo: TipoTraco, x: string, y: string): string {
  if (tipo === 'parametrica') return `curva: (${x}; ${y})`;
  if (tipo === 'polar') return `polar: ${y}`;
  if (tipo === 'vetores') return `pontos: ${x}; ${y}`;
  if (tipo === 'superficie') return `superficie: ${y}`;
  if (tipo === 'curva3d') return `curva3d: (${x}; ${y}; 0)`;
  return `curva: ${y}`;
}

/** Troca o tipo de um traço, guardando a expressão do y (ou do r) e o estilo logo abaixo dele:
 *  `curva: x^2` vira `curva: (x; x^2)`, `polar: x^2` ou `pontos: x; x^2`, e volta. */
export function trocarTipo(texto: string, alvo: number, tipo: TipoTraco): string {
  const linhas = texto.split('\n');
  const dono = linhaDoAlvo(linhas, alvo);
  if (dono < 0) return texto;
  const [chave, valor] = partir(linhas[dono])!;
  const atual = tipoDaLinha(chave, valor)!;
  if (atual === tipo) return texto;
  const variavel = curvasDo(texto).find((c) => c.alvo === alvo)?.variavel || lerChave(texto, 'variavel') ||
    (atual === 'polar' ? 'θ' : 'x');
  const [x, y] = partesDo(atual, valor, variavel);
  linhas[dono] = linhaDoTipo(tipo, tipo === 'parametrica' || tipo === 'vetores' || tipo === 'curva3d' ? x : variavel, y);
  const saida = linhas.join('\n');
  return tipo === 'superficie' ? eixoYDaMalha(saida) : saida;
}

/** a superfície pede o eixo y da malha: variavel_y (y), de_y e ate_y (os de e ate do x, ou −2 e 2). */
function eixoYDaMalha(texto: string): string {
  let t = texto;
  if (!lerChave(t, 'variavel')) t = porChave(t, 'variavel', 'x');
  if (lerChave(t, 'de') === undefined && lerChave(t, 'ate') === undefined) t = porChave(porChave(t, 'de', '-2'), 'ate', '2');
  if (!lerChave(t, 'variavel_y')) t = porChave(t, 'variavel_y', lerChave(t, 'variavel') === 'y' ? 'w' : 'y');
  if (lerChave(t, 'de_y') === undefined && lerChave(t, 'ate_y') === undefined) {
    t = porChave(porChave(t, 'de_y', lerChave(t, 'de') ?? '-2'), 'ate_y', lerChave(t, 'ate') ?? '2');
  }
  return t;
}

/** Põe um traço novo do tipo pedido no fim (antes dos pontos soltos), com um modelo que já calcula: a função e o
 *  paramétrico ganham variavel, de e ate quando faltam; o polar usa a variavel (sem ela, θ numa volta); os vetores
 *  vêm com nomes a trocar (vx e vy). */
export function acrescentarTraco(texto: string, tipo: TipoTraco): string {
  let t = texto.replace(/\s+$/, '');
  if (tipo === 'superficie') {
    // uma superfície por gráfico; o modelo usa as variáveis da malha (x e y de fábrica, de −2 a 2)
    if (lerChave(t, 'superficie') !== undefined) return texto;
    t = eixoYDaMalha(t);
    return porTraco(t, `superficie: ${lerChave(t, 'variavel')}^2 + ${lerChave(t, 'variavel_y')}^2`);
  }
  if (tipo === 'curva3d') {
    // com superfície, o parâmetro é variavel_t (t, de 0 a 2π); sem ela, a variavel de sempre
    const comSup = lerChave(t, 'superficie') !== undefined;
    const [cv, cd, ca] = comSup ? ['variavel_t', 'de_t', 'ate_t'] : ['variavel', 'de', 'ate'];
    if (!lerChave(t, cv)) t = porChave(t, cv, 't');
    if (lerChave(t, cd) === undefined && lerChave(t, ca) === undefined) t = porChave(porChave(t, cd, '0'), ca, '2 * π');
    const p = lerChave(t, cv)!;
    return porTraco(t, `curva3d: (cos(${p}); sin(${p}); ${p})`);
  }
  let variavel = lerChave(t, 'variavel');
  if ((tipo === 'funcao' || tipo === 'parametrica') && !variavel) {
    variavel = tipo === 'parametrica' ? 't' : 'x';
    t = porChave(t, 'variavel', variavel);
  }
  if ((tipo === 'funcao' || tipo === 'parametrica') && lerChave(t, 'de') === undefined && lerChave(t, 'ate') === undefined) {
    t = porChave(porChave(t, 'de', '0'), 'ate', tipo === 'parametrica' ? '2 * π' : '10');
  }
  const v = variavel || 'θ';
  const nova = tipo === 'funcao' ? `curva: ${v}` : tipo === 'parametrica' ? `curva: (cos(${v}); sin(${v}))`
    : tipo === 'polar' ? `polar: 1 + cos(${v})` : 'pontos: vx; vy';
  return porTraco(t, nova);
}

/** A linha do traço novo no fim, antes dos pontos soltos (a linha vazia do fim não fica no meio). */
function porTraco(t: string, nova: string): string {
  const linhas = t ? t.split('\n') : [];
  while (linhas.length && !linhas[linhas.length - 1].trim()) linhas.pop();
  const ponto = linhas.findIndex((l) => partir(l)?.[0] === 'ponto');
  linhas.splice(ponto < 0 ? linhas.length : ponto, 0, nova);
  return linhas.join('\n');
}

/** Falta 1.0: põe, troca ou tira (valor vazio) a variável só de um traço, na linha logo abaixo dele. Tirar leva
 *  junto o `de` e o `ate` dela. Quando a única linha `variavel:` do gráfico está no bloco de um traço (por isso vale
 *  para o gráfico todo), ela sobe para antes dos traços, com o `de` e o `ate` logo abaixo dela: assim continua sendo do
 *  gráfico todo depois que o traço ganha a sua. */
export function porVariavelDoTraco(texto: string, alvo: number, valor: string | null): string {
  const limpo = (valor ?? '').replace(/[\r\n;]/g, ' ').trim();
  let linhas = texto.split('\n');
  const locais = linhasDosTracos(texto);
  const minhas = [...locais].filter(([, a]) => a === alvo).map(([k]) => k);
  const daVariavel = minhas.find((k) => partir(linhas[k])?.[0] === 'variavel');
  if (!limpo) return linhas.filter((_, k) => !minhas.includes(k)).join('\n');
  if (daVariavel !== undefined) { linhas[daVariavel] = `variavel: ${limpo}`; return linhas.join('\n'); }
  const variaveis = linhas.map((l, k) => (partir(l)?.[0] === 'variavel' ? k : -1)).filter((k) => k >= 0);
  const primeiroTraco = linhas.findIndex((l) => { const p = partir(l); return !!p && !!tipoDaLinha(p[0], p[1]); });
  if (variaveis.length === 1 && primeiroTraco >= 0 && variaveis[0] > primeiroTraco) {
    // a única variavel está abaixo de um traço: sobe (com o de e o ate logo abaixo) para antes do primeiro traço
    const k0 = variaveis[0];
    let k1 = k0 + 1;
    while (k1 < linhas.length && ['de', 'ate'].includes(partir(linhas[k1])?.[0] ?? '')) k1++;
    const sobe = linhas.slice(k0, k1);
    linhas = [...linhas.slice(0, k0), ...linhas.slice(k1)];
    linhas.splice(primeiroTraco, 0, ...sobe);
  }
  const dono = linhaDoAlvo(linhas, alvo);
  if (dono < 0) return texto;
  linhas.splice(dono + 1, 0, `variavel: ${limpo}`);
  return linhas.join('\n');
}
