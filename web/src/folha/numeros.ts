// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// casas decimais e notação, por região e da folha. Quem formata o resultado é o motor
// (docs/FORMATO.md, seção 3.1); aqui ficam a escolha guardada na folha e a prévia do quadro (QuadroCasas.svelte).
// As escolhas moram onde o arquivo já as guarda sem perda (arquivo.ts): as da folha em `extras.cabecalho_extra`
// (texto, como no cabeçalho do .mcl) e as da região em `extras.regioes[id]` (campos com tipo, como a janela manda).
// Funções puras; testes em testes/numeros.test.mjs.
import { t } from '../textos.ts';
import { calculadoEscrito } from '../naTela.ts';
import { novaFolha, type Folha, type NomePapel, type Orientacao } from './modelo.ts';

export type Notacao = 'automatica' | 'fixa' | 'cientifica' | 'engenharia';
/** a forma do complexo e a unidade do ângulo da forma polar (e do gráfico polar). */
export type FormaComplexo = 'retangular' | 'polar';
export type UnidadeAngulo = 'grau' | 'radiano';
/** Decisão 4 do professor: o → mostra a fração exata (de fábrica) ou o decimal. Só da região. */
export type FormaSimbolico = 'exato' | 'decimal';
export interface OpcoesNumero { casas: number | null; notacao: Notacao; complexo?: FormaComplexo; angulo?: UnidadeAngulo; simbolico?: FormaSimbolico }

export const NOTACOES: { id: Notacao; rotulo: string; dica: string }[] = [
  { id: 'automatica', rotulo: t('casas.automatica'), dica: t('casas.sem_zeros_sobrando_potencia_10') },
  { id: 'fixa', rotulo: t('casas.fixa'), dica: t('casas.sempre_mesmo_numero_casas_zeros') },
  { id: 'cientifica', rotulo: t('casas.cientifica'), dica: t('casas.algarismo_antes_virgula_potencia_10') },
  { id: 'engenharia', rotulo: t('casas.engenharia'), dica: t('casas.potencia_10_tres_tres_prefixo') },
];
export const PADRAO: OpcoesNumero = { casas: null, notacao: 'automatica' }; // complexo retangular e ângulo em grau, sem chave
export const FORMAS_COMPLEXO: { id: FormaComplexo; rotulo: string; dica: string }[] = [
  { id: 'retangular', rotulo: t('casas.retangular'), dica: t('casas.parte_real_imaginaria_3_4') },
  { id: 'polar', rotulo: t('casas.polar'), dica: t('casas.modulo_angulo_553_13') },
];
export const UNIDADES_ANGULO: { id: UnidadeAngulo; rotulo: string }[] = [
  { id: 'grau', rotulo: t('casas.grau') }, { id: 'radiano', rotulo: t('casas.radiano') },
];
export const FORMAS_SIMBOLICO: { id: FormaSimbolico; rotulo: string; dica: string }[] = [
  { id: 'exato', rotulo: t('casas.fracao_exata'), dica: '2,5·x → 5x/2' },
  { id: 'decimal', rotulo: t('casas.decimal'), dica: t('casas.2_5_2_5_casas') },
];
export function lerSimbolico(v: unknown): FormaSimbolico { return v === 'decimal' ? 'decimal' : 'exato'; }
export function lerComplexo(v: unknown): FormaComplexo { return v === 'polar' ? 'polar' : 'retangular'; }
export function lerAngulo(v: unknown): UnidadeAngulo { return v === 'radiano' ? 'radiano' : 'grau'; }
/** Só as escolhas gravadas (sem a chave, a região segue a folha e a folha segue a fábrica). */
function formaEAngulo(d: Record<string, unknown>): { complexo?: FormaComplexo; angulo?: UnidadeAngulo } {
  return { ...(d.complexo !== undefined ? { complexo: lerComplexo(d.complexo) } : {}),
    ...(d.angulo !== undefined ? { angulo: lerAngulo(d.angulo) } : {}) };
}
export const CASAS_MIN = -6;
export const CASAS_MAX = 15;

/** Casas aceitas pelo motor: inteiro de -6 a 15; o resto (vazio, texto, fração) é "não escolhido". */
export function lerCasas(v: unknown): number | null {
  if (v === null || v === undefined || v === '') return null;
  const n = typeof v === 'number' ? v : Number(String(v).trim());
  return Number.isInteger(n) && n >= CASAS_MIN && n <= CASAS_MAX ? n : null;
}

export function lerNotacao(v: unknown): Notacao {
  return NOTACOES.some((n) => n.id === v) ? (v as Notacao) : 'automatica';
}

function extras(f: Folha): Record<string, any> { return (f.extras ?? {}) as Record<string, any>; }

/** As escolhas da folha (cabeçalho do .mcl). */
export function opcoesDaFolha(f: Folha): OpcoesNumero {
  const c = extras(f).cabecalho_extra ?? {};
  return { casas: lerCasas(c.casas), notacao: lerNotacao(c.notacao), ...formaEAngulo(c) };
}

/** Folha nova com as escolhas da folha trocadas (o padrão tira as chaves do cabeçalho). */
export function comOpcoesDaFolha(f: Folha, op: OpcoesNumero): Folha {
  const e = extras(f);
  const c: Record<string, unknown> = { ...(e.cabecalho_extra ?? {}) };
  delete c.casas; delete c.notacao; delete c.complexo; delete c.angulo;
  const casas = lerCasas(op.casas);
  if (casas !== null) c.casas = String(casas);
  if (op.notacao !== 'automatica') c.notacao = op.notacao;
  if (lerComplexo(op.complexo) === 'polar') c.complexo = 'polar'; // de fábrica: retangular e grau (sem a chave)
  if (lerAngulo(op.angulo) === 'radiano') c.angulo = 'radiano';
  return { ...f, extras: { ...e, cabecalho_extra: c } };
}

/** As escolhas próprias da região, ou null quando ela segue a folha. */
export function opcoesDaRegiao(f: Folha, id: string): OpcoesNumero | null {
  const r = (extras(f).regioes ?? {})[id] ?? {};
  const casas = lerCasas(r.casas);
  if (casas === null && r.notacao === undefined && r.complexo === undefined && r.angulo === undefined && r.simbolico === undefined) return null;
  return { casas, notacao: lerNotacao(r.notacao), ...formaEAngulo(r), ...(r.simbolico !== undefined ? { simbolico: lerSimbolico(r.simbolico) } : {}) };
}

/** Folha nova com as escolhas da região trocadas; null volta a seguir a folha. */
export function comOpcoesDaRegiao(f: Folha, id: string, op: OpcoesNumero | null): Folha {
  const e = extras(f);
  const todas: Record<string, Record<string, unknown>> = { ...(e.regioes ?? {}) };
  const r: Record<string, unknown> = { ...(todas[id] ?? {}) };
  delete r.casas; delete r.notacao; delete r.complexo; delete r.angulo; delete r.simbolico;
  if (op) {
    const casas = lerCasas(op.casas);
    if (casas !== null) r.casas = casas;
    r.notacao = op.notacao;
    if (op.complexo !== undefined) r.complexo = lerComplexo(op.complexo);
    if (op.angulo !== undefined) r.angulo = lerAngulo(op.angulo);
    if (lerSimbolico(op.simbolico) === 'decimal') r.simbolico = 'decimal'; // de fábrica, exato (sem a chave)
  }
  if (Object.keys(r).length) todas[id] = r; else delete todas[id];
  return { ...f, extras: { ...e, regioes: todas } };
}

// ----, etapa 4: mostrar a substituição e ligar ou desligar o cálculo da região ----
// Moram nos mesmos lugares das casas: `substituir` da folha no cabeçalho (texto `sim`/`nao`; sem a chave vale `nao`),
// `substituir` e `desligada` da região em `extras.regioes[id]` (verdadeiro ou falso, como a janela manda).

const SIM = new Set(['sim', 'true', '1', 'verdadeiro']);
function booleano(v: unknown): boolean | null {
  if (typeof v === 'boolean') return v;
  if (v === null || v === undefined || v === '') return null;
  const t = String(v).trim().toLowerCase();
  return SIM.has(t) ? true : ['nao', 'não', 'false', '0', 'falso'].includes(t) ? false : null;
}

function comCampoDaRegiao(f: Folha, id: string, campo: string, valor: unknown): Folha {
  const e = extras(f);
  const todas: Record<string, Record<string, unknown>> = { ...(e.regioes ?? {}) };
  const r: Record<string, unknown> = { ...(todas[id] ?? {}) };
  if (valor === undefined) delete r[campo]; else r[campo] = valor;
  if (Object.keys(r).length) todas[id] = r; else delete todas[id];
  return { ...f, extras: { ...e, regioes: todas } };
}

/** "Mostrar a substituição nas contas" da folha (Arquivo → Configurar página). */
export function substituirDaFolha(f: Folha): boolean {
  return booleano((extras(f).cabecalho_extra ?? {}).substituir) ?? false;
}
export function comSubstituirDaFolha(f: Folha, ligar: boolean): Folha {
  const e = extras(f);
  return { ...f, extras: { ...e, cabecalho_extra: { ...(e.cabecalho_extra ?? {}), substituir: ligar ? 'sim' : 'nao' } } };
}

/** Folha nova do programa: a substituição vem ligada (proposta da; grava `substituir: sim`). */
export function folhaNova(papel: NomePapel = 'A4', orientacao: Orientacao = 'retrato'): Folha {
  return comSubstituirDaFolha(novaFolha(papel, orientacao), true);
}

/** A escolha própria da região, ou null quando segue a folha. */
export function substituirDaRegiao(f: Folha, id: string): boolean | null {
  return booleano(((extras(f).regioes ?? {})[id] ?? {}).substituir);
}
/** Menu Fórmula → Mostrar a substituição: a região passa a mostrar o contrário do que mostra agora. */
export function alternarSubstituir(f: Folha, id: string): Folha {
  const agora = substituirDaRegiao(f, id) ?? substituirDaFolha(f);
  return comCampoDaRegiao(f, id, 'substituir', !agora);
}

export function regiaoDesligada(f: Folha, id: string): boolean {
  return booleano(((extras(f).regioes ?? {})[id] ?? {}).desligada) === true;
}
/** Ctrl+Shift+D: liga ou desliga o cálculo da região (desligada, o motor a pula; o que ela define não vale abaixo). */
export function alternarDesligada(f: Folha, id: string): Folha {
  return comCampoDaRegiao(f, id, 'desligada', regiaoDesligada(f, id) ? undefined : true);
}

/** O que vai em cada região do pedido `regioes` da janela (FORMATO 3.1): as escolhas próprias da região. */
export function opcoesDoPedido(f: Folha, id: string): { casas?: number; notacao?: Notacao; substituir?: boolean; desligada?: boolean;
  complexo?: FormaComplexo; angulo?: UnidadeAngulo; simbolico?: FormaSimbolico; campo?: string; opcoes?: string; escolha?: string } {
  const op = opcoesDaRegiao(f, id);
  const sub = substituirDaRegiao(f, id);
  const campo = ((extras(f).regioes ?? {})[id] ?? {}).opcoes_extra; // o campo do aluno: o motor vê o branco e confere a escolha com o valor (campos.ts)
  return {
    ...(campo?.campo === 'livre' || campo?.campo === 'lista' ? { campo: String(campo.campo) } : {}),
    ...(campo?.campo === 'lista' && campo.opcoes ? { opcoes: String(campo.opcoes), escolha: String(campo.escolha ?? '') } : {}),
    ...(op && op.casas !== null ? { casas: op.casas } : {}), ...(op ? { notacao: op.notacao } : {}),
    ...(op?.complexo !== undefined ? { complexo: op.complexo } : {}), ...(op?.angulo !== undefined ? { angulo: op.angulo } : {}),
    ...(op?.simbolico === 'decimal' ? { simbolico: 'decimal' as const } : {}),
    ...(sub !== null ? { substituir: sub } : {}), ...(regiaoDesligada(f, id) ? { desligada: true } : {}),
  };
}
/** As escolhas da folha, no campo `folha` do pedido. */
export function folhaDoPedido(f: Folha): { casas?: number; notacao?: Notacao; substituir: boolean; complexo?: FormaComplexo; angulo?: UnidadeAngulo } {
  const op = opcoesDaFolha(f);
  return { ...(op.casas !== null ? { casas: op.casas } : {}), ...(op.notacao !== 'automatica' ? { notacao: op.notacao } : {}),
    ...(op.complexo === 'polar' ? { complexo: 'polar' as const } : {}), ...(op.angulo === 'radiano' ? { angulo: 'radiano' as const } : {}),
    substituir: substituirDaFolha(f) };
}

// ---- prévia do quadro (o número de verdade sai do motor, com o valor exato) ----

// Intl usa o valor decimal e desempata para longe do zero. Somar uma tolerância
// proporcional criava casas inexistentes quando o número de dígitos aumentava.
function decimal(v: number, n: number): string {
  const t = new Intl.NumberFormat('en-US', {
    useGrouping: false, minimumFractionDigits: n, maximumFractionDigits: n,
  }).format(v);
  return Number(t) === 0 ? t.replace(/^-/, '') : t;
}

/** Arredonda com o empate para longe do zero, em n casas (n negativo: dezenas, centenas). */
export function arredondar(v: number, n: number): number {
  if (n >= 0) return Number(decimal(v, n));
  const passo = 10 ** -n;
  return Math.sign(v) * Math.round(Math.abs(v) / passo) * passo;
}

const virgula = (t: string) => calculadoEscrito(t.replace('.', ','));
const PREFIXO: Record<number, string> = { [-12]: 'p', [-9]: 'n', [-6]: 'μ', [-3]: 'm', 0: '', 3: 'k', 6: 'M', 9: 'G', 12: 'T' };

function semZeros(t: string): string {
  const [numero, expoente] = t.split('e');
  const curto = numero.includes('.') ? numero.replace(/0+$/, '').replace(/\.$/, '') : numero;
  return expoente === undefined ? curto : curto + 'e' + expoente;
}

function mantissa(v: number, casas: number | null, passo: 1 | 3): [number, number] {
  if (v === 0) return [0, 0];
  const [base, potencia] = v.toExponential().split('e');
  const expBase = Number(potencia);
  let exp = passo === 3 ? Math.floor(expBase / 3) * 3 : expBase;
  let m = Number(base + 'e' + (expBase - exp));
  if (casas !== null) m = arredondar(m, Math.max(0, casas));
  if (Math.abs(m) >= 10 ** passo) { m /= 10 ** passo; exp += passo; } // 9,99 com 1 casa vira 10,0
  return [m, exp];
}

/** Como o número aparece com estas escolhas (prévia do quadro; segue as regras do FORMATO 3.1). */
export function previa(v: number, op: OpcoesNumero): string {
  if (!isFinite(v)) return String(v);
  const casas = lerCasas(op.casas);
  switch (op.notacao) {
    case 'fixa': {
      const c = casas ?? 2;
      return virgula(c > 0 ? decimal(v, c) : String(arredondar(v, c)));
    }
    case 'cientifica': {
      const [m, e] = mantissa(v, casas, 1);
      const t = casas !== null ? decimal(m, Math.max(0, casas)) : semZeros(m.toPrecision(10));
      return virgula(t) + (e ? `e${e}` : '');
    }
    case 'engenharia': {
      const [m, e] = mantissa(v, casas, 3);
      const t = casas !== null ? decimal(m, Math.max(0, casas)) : semZeros(m.toPrecision(10));
      const p = PREFIXO[e];
      return virgula(t) + (p === undefined ? `e${e}` : p ? ` ${p}` : '');
    }
    default: {
      const a = Math.abs(v);
      if (casas === null) {
        if (a !== 0 && (a < 1e-6 || a >= 1e15)) {
          const [m, e] = mantissa(v, null, 1);
          return virgula(semZeros(m.toPrecision(10))) + `e${e}`;
        }
        return virgula(semZeros(v.toPrecision(10)));
      }
      const r = arredondar(v, casas);
      if (r === 0 && v !== 0) { // o número sumiria: potência de 10
        const [m, e] = mantissa(v, Math.max(0, casas), 1);
        return virgula(semZeros(m.toFixed(Math.max(0, casas)))) + `e${e}`;
      }
      return virgula(casas > 0 ? semZeros(decimal(r, casas)) : String(r));
    }
  }
}

// ---- Falta para a 1.0: o "mostrar tudo" da tabela da faixa fica gravado no .mcl ----
// Mora nas opções da região como `tabela: toda` (docs/FORMATO.md 3.1); o motor não usa a chave para calcular, e ela
// vai e volta pelo `opcoes_extra` da região, como as outras opções que o cálculo não lê.

/** A tabela da faixa desta região está aberta inteira ("mostrar tudo")? */
export function tabelaToda(f: Folha, id: string): boolean {
  const extra = (((extras(f).regioes ?? {})[id] ?? {}).opcoes_extra ?? {}) as Record<string, unknown>;
  return String(extra.tabela ?? '').trim().toLowerCase() === 'toda';
}

/** "mostrar tudo" e "mostrar menos": liga ou desliga `tabela: toda` na região. */
export function alternarTabelaToda(f: Folha, id: string): Folha {
  const atual = (((extras(f).regioes ?? {})[id] ?? {}).opcoes_extra ?? {}) as Record<string, unknown>;
  const { tabela: _, ...resto } = atual;
  const novo = tabelaToda(f, id) ? resto : { ...resto, tabela: 'toda' };
  return comCampoDaRegiao(f, id, 'opcoes_extra', Object.keys(novo).length ? novo : undefined);
}
