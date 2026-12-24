// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Por que uma parte do gráfico ficou vazia. Lê o que o motor já manda com a curva (os pontos sem valor, os que a escala não mostra e onde o
// domínio acaba) e diz em palavras. Só afirma a causa quando ela é certa pela própria expressão; no resto, diz onde não há valor.
// Funções puras; testes em testes/explica-grafico.test.mjs.
import type { DadosGrafico, Serie } from './desenhoGrafico.ts';

/** Um pedaço do eixo x sem curva: de `de` a `ate`, na unidade do eixo, e o texto, já em linhas curtas. */
export interface Vazio { de: number; ate: number; linhas: string[] }
export interface Explicacao {
  vazios: Vazio[];
  /** O gráfico inteiro sem nada para ver: o que dizer no meio dele. */
  tudo: string[] | null;
  /** A curva continua para fora do quadro, pelos limites que a pessoa escreveu. */
  cortes: string[];
}

export function numeroCurto(v: number): string {
  const a = Math.abs(v);
  const t = v === 0 ? '0' : a >= 1e5 || a < 1e-3 ? v.toExponential(2).replace(/\.?0+e/, 'e').replace('e+', 'e') : String(Number(v.toPrecision(3)));
  return t.replace('.', ',').replace(/-/g, '−');
}

const CAUSAS: [RegExp, string][] = [
  [/^(sqrt|raiz)$/, 'raiz de número negativo'], [/^(ln|log|log10|log2)$/, 'logaritmo só de número maior que zero'],
  [/^(asin|acos|arcsen|arcsin|arccos)$/, 'arco seno e arco cosseno só de −1 a 1'],
];
const SEMPRE_VALEM = /^(sin|cos|sen|exp|abs|sinh|cosh|senh|atan|arctan|arctg)$/;

/** A causa, só quando a expressão deixa uma única: uma família de função que tem domínio e, fora ela, soma, produto e potência inteira
 *  da variável e de números. Com outro nome na conta, divisão ou função da pessoa, a causa pode ser outra: null. */
export function causaCerta(expressao: string, variavel: string): string | null {
  if (/[/!<>=[\]|;"°]/.test(expressao) || /\^\s*(?!\d+(?![\d,.]))/.test(expressao)) return null;
  let causa: string | null = null;
  for (const m of expressao.matchAll(/(\p{L}[\p{L}\p{N}_]*)\s*(\(?)/gu)) {
    const [, nome, chama] = m;
    if (!chama) { if (nome !== variavel && nome !== 'π' && nome !== 'pi') return null; continue; }
    if (nome === variavel) return null; // x(…): um produto escrito assim, ou uma função da pessoa
    const c = CAUSAS.find(([r]) => r.test(nome))?.[1];
    if (c) { if (causa && causa !== c) return null; causa = c; } else if (!SEMPRE_VALEM.test(nome)) return null;
  }
  return causa;
}

const temX = (s: Serie) => s.tipo === 'funcao' && s.x.length > 1 && s.x.every((v) => v !== null && Number.isFinite(v));

/** As beiradas do domínio vêm na unidade interna do motor; `intervalo` é o começo e o fim da malha nela. */
function beiradas(s: Serie): number[] {
  const t = s.tracado, i = t?.intervalo;
  if (!i || !(i[1] > i[0])) return [];
  const xs = s.x as number[], lo = Math.min(...xs), hi = Math.max(...xs);
  return (t!.descontinuidades ?? []).map((d) => lo + (d.em - i[0]) / (i[1] - i[0]) * (hi - lo));
}

/** O que o motor disse de cada ponto do pedaço, se disse o mesmo de todos. */
function motivoDoMotor(s: Serie, a: number, b: number): string | null {
  const primeiro = s.motivos?.[a];
  for (let k = a; k <= b; k++) if (!s.motivos?.[k] || s.motivos[k] !== primeiro) return null;
  return primeiro ?? null;
}

function vaziosDa(s: Serie, d: DadosGrafico, soComMotivo = false): Vazio[] {
  const xs = s.x as number[], fora = new Set(s.tracado?.fora_escala ?? []), bordas = beiradas(s), saida: Vazio[] = [];
  const u = d.unidade_x ? ` ${d.unidade_x}` : '', causa = causaCerta(s.nome, s.tracado?.parametro ?? d.nome_x ?? 'x');
  const sem = (k: number) => k >= 0 && k < xs.length && s.y[k] === null;
  for (let a = 0; a < xs.length; a++) {
    if (!sem(a)) continue;
    let b = a;
    while (sem(b + 1) && fora.has(b + 1) === fora.has(a)) b++;
    // a beirada exata entre a última amostra com valor e a primeira sem; sem ela, "perto de"
    const beira = (fora_: number, dentro: number): [number, string] => {
      if (fora_ < 0 || fora_ >= xs.length) return [xs[dentro], numeroCurto(xs[dentro])];
      const [p, q] = [Math.min(xs[fora_], xs[dentro]), Math.max(xs[fora_], xs[dentro])], folga = (q - p) * 1e-9;
      const exata = bordas.find((v) => v >= p - folga && v <= q + folga);
      return exata !== undefined ? [exata, numeroCurto(Math.abs(exata) < folga ? 0 : exata)] : [xs[dentro], `perto de ${numeroCurto(xs[dentro])}`];
    };
    const motivo = motivoDoMotor(s, a, b);
    if ((b > a || xs.length === 1) && (motivo || !soComMotivo)) { // um ponto só é um polo, que a própria curva mostra
      const pontas = [beira(a - 1, a), beira(b + 1, b)].sort((p, q) => p[0] - q[0]);
      saida.push({ de: pontas[0][0], ate: pontas[1][0], linhas: fora.has(a)
        ? ['a escala log só mostra', 'número maior que zero']
        : ['sem valor', `de ${pontas[0][1]} a ${pontas[1][1]}${u}`, ...(motivo ?? causa ? [(motivo ?? causa)!] : [])] });
    }
    a = b;
  }
  return saida;
}

export function explicar(d: DadosGrafico & { avisos?: string[] }, quadro: { x0: number; x1: number; y0: number; y1: number }): Explicacao {
  const nada: Explicacao = { vazios: [], tudo: null, cortes: [] };
  if (d.tres_d) return nada;
  const valido = (s: Serie, k: number) => s.x[k] !== null && s.y[k] !== null && s.x[k] !== undefined;
  const { x0, x1, y0, y1 } = quadro, incerto = d.series.some((s) => s.tracado?.incerto); // aí o motor não decidiu, e já avisa
  const visivel = (s: Serie, k: number) => valido(s, k) && s.x[k]! >= x0 && s.x[k]! <= x1 && s.y[k]! >= y0 && s.y[k]! <= y1;
  const conta = (f: (s: Serie, k: number) => boolean) => d.series.reduce((n, s) => n + s.x.filter((_, k) => f(s, k)).length, 0);
  if (!d.series.length) return { ...nada, tudo: ['Nenhuma curva para desenhar.', ...(d.avisos?.length ? ['Veja o aviso embaixo do gráfico.'] : [])] };
  if (!conta(valido)) {
    if (d.series.some((s) => s.tracado?.fora_escala?.length)) return { ...nada, tudo: ['Nada para ver: a escala log só mostra', 'número maior que zero.'] };
    const causas = new Set(d.series.map((s) => causaCerta(s.nome, s.tracado?.parametro ?? d.nome_x ?? 'x')));
    const causa = causas.size === 1 ? [...causas][0] : null;
    if (incerto) return { ...nada, tudo: ['O programa não achou valor em nenhum', 'ponto deste intervalo.'] };
    return { ...nada, tudo: ['A conta não tem valor real em nenhum', 'ponto deste intervalo' + (causa ? ':' : '.'), ...(causa ? [causa + '.'] : [])] };
  }
  const limites = ([['x_min', 'x mín.'], ['x_max', 'x máx.'], ['y_min', 'y mín.'], ['y_max', 'y máx.']] as const)
    .filter(([k]) => typeof d[k] === 'number' && d[k] === { x_min: x0, x_max: x1, y_min: y0, y_max: y1 }[k]);
  if (!conta(visivel) && limites.length) { // a curva pode atravessar o quadro entre duas amostras: só diz se elas ficam todas do mesmo lado
    const lados = [(s: Serie, k: number) => s.x[k]! < x0, (s: Serie, k: number) => s.x[k]! > x1, (s: Serie, k: number) => s.y[k]! < y0, (s: Serie, k: number) => s.y[k]! > y1];
    if (lados.some((f) => d.series.every((s) => s.x.every((_, k) => !valido(s, k) || f(s, k)))))
      return { ...nada, tudo: ['A curva está fora do quadro.', `Confira ${limites.map(([, n]) => n).join(', ')}`, 'no painel do gráfico.'] };
  }
  const cortes: string[] = [];
  for (const [k, nome] of limites) {
    const v = d[k]!, eixo = k[0] as 'x' | 'y', menor = k.endsWith('min');
    if (conta((s, i) => valido(s, i) && (menor ? s[eixo][i]! < v : s[eixo][i]! > v))) cortes.push(`${nome} ${numeroCurto(v)}`);
  }
  // com mais de uma curva, só o pedaço em que nenhuma tem valor está vazio de verdade
  const funcoes = d.series.filter((s) => temX(s));
  // na integral, o motor não garante a continuidade da curva, mas sabe onde ela não existe
  if (funcoes.length !== d.series.length || incerto && funcoes.length > 1) return { ...nada, cortes };
  const vazios = vaziosDa(funcoes[0], d, incerto).filter((v) => funcoes.slice(1).every((s) => s.x.every((x, k) => s.y[k] === null || x! <= v.de || x! >= v.ate)));
  if (funcoes.length > 1) vazios.forEach((v) => { if (v.linhas.length > 2) v.linhas.length = 2; }); // a causa seria só da primeira
  return { ...nada, cortes, vazios };
}
