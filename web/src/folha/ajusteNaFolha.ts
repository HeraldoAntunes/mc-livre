// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O ajuste de curva na folha. Quem calcula é o motor (motor/mc_motor/ajuste.py); aqui se escrevem as fórmulas: os coeficientes, o
// R², a função ajustada e o gráfico com os pontos e a curva. São fórmulas comuns, que a pessoa lê, muda e usa em outra conta.
// Funções puras; testes em testes/ajuste-na-folha.test.mjs.
import { t } from '../textos.ts';
import { criarRegiao, tamanhoPagina, type Folha, type TipoRegiao } from './modelo.ts';
import { nomeLatex } from './tabelaDados.ts';
import { nomesQueJaExistem } from './dadosNaFolha.ts';

export type Modelo = 'reta' | 'parabola' | 'exponencial';
export const MODELOS: { id: Modelo; rotulo: string; funcao: string; coeficientes: string[]; minimo: number }[] = [
  { id: 'reta', rotulo: t('ajuste.reta_ax'), funcao: 'regressao', coeficientes: [t('ajuste.inclinacao'), t('ajuste.intercepto'), 'R²'], minimo: 2 },
  { id: 'parabola', rotulo: t('ajuste.parabola_ax_bx'), funcao: 'ajusteparabola', coeficientes: [t('ajuste.coeficiente'), t('ajuste.coeficiente_2'), t('ajuste.coeficiente_3'), 'R²'], minimo: 3 },
  { id: 'exponencial', rotulo: t('ajuste.exponencial_ae_kx'), funcao: 'ajusteexp', coeficientes: [t('ajuste.coeficiente_4'), t('ajuste.expoente'), t('ajuste.reta_ln')], minimo: 2 },
];
const modeloDe = (m: Modelo) => MODELOS.find((q) => q.id === m)!;

export interface Serie { nome: string; unidade: string; titulo: string; valores: string[] }

const numero = (t: string) => Number(t.replace(',', '.'));

/** O motivo de o modelo não servir para estes pontos (null: serve), e o aviso quando a curva passa por todos eles. O motor confere de novo. */
export function conferirAjuste(m: Modelo, x: Serie, y: Serie): { recusa: string | null; aviso: string | null } {
  const { minimo } = modeloDe(m);
  if (x.nome === y.nome) return { recusa: t('ajuste.escolha_colunas_diferentes'), aviso: null };
  const diferentes = new Set(x.valores.map(numero)).size;
  if (diferentes < minimo) return { recusa: t(`ajuste.poucos.${m}`, { minimo, n: diferentes }), aviso: null };
  if (m === 'exponencial') {
    const k = y.valores.findIndex((v) => !(numero(v) > 0));
    if (k >= 0) return { recusa: t('ajuste.exponencial_pede_maior_zero_valor', { k: k + 1, nome: y.nome, k2: y.valores[k] }), aviso: null };
  }
  return { recusa: null, aviso: diferentes === minimo && x.valores.length === minimo
    ? t('ajuste.pontos_curva_passa_todos_1', { minimo }) : null };
}

export interface RegiaoDoAjuste { tipo: TipoRegiao; conteudo: string; legenda: string; tamanho: [number, number] }

/** Um nome que a folha ainda não usa: `f_V`, `f_V2`, `f_V3`... */
function nomeLivre(f: Folha, base: string, y: string, usados: Set<string>): string {
  const indice = y.replace(/_/g, '');
  for (let k = 1; ; k++) {
    const nome = `${base}_${indice}${k > 1 ? k : ''}`;
    if (!usados.has(nome) && !nomesQueJaExistem(f, [nomeLatex(nome), `${nomeLatex(nome)}\\left(x\\right)`]).length) { usados.add(nome); return nome; }
  }
}

export function regioesDoAjuste(f: Folha, m: Modelo, x: Serie, y: Serie): RegiaoDoAjuste[] {
  const { funcao, coeficientes, rotulo } = modeloDe(m), usados = new Set([x.nome, y.nome]);
  const g = nomeLivre(f, 'ajuste', y.nome, usados), c = nomeLivre(f, 'f', y.nome, usados);
  const G = nomeLatex(g), C = nomeLatex(c);
  const coef = (k: number) => `{${G}}_{\\left\\lbrack ${k}\\right\\rbrack}`;
  const corpo = m === 'reta' ? `${coef(1)}\\cdot x+${coef(2)}` : m === 'parabola' ? `${coef(1)}\\cdot x^{2}+${coef(2)}\\cdot x+${coef(3)}`
    : `${coef(1)}\\cdot e^{${coef(2)}\\cdot x}`;
  const formula = (conteudo: string, legenda: string): RegiaoDoAjuste => ({ tipo: 'formula', conteudo, legenda, tamanho: [90, 10] });
  const eixo = (s: Serie) => s.titulo.replace(/\s*[([][^)\]]*[)\]]\s*$/, '').trim() || s.nome;
  const curva = rotulo.split(':')[0].toLowerCase();
  const linhas = [`variavel: x`, `de: min(${x.nome})`, `ate: max(${x.nome})`, `curva: ${c}(x)`, `nome: ${curva}`, `pontos: ${x.nome}; ${y.nome}`, 'nome: dados', 'marcador: circulo',
    ...(x.unidade ? [`unidade_x: ${x.unidade}`] : []), ...(y.unidade ? [`unidade_y: ${y.unidade}`] : []), `rotulo_x: ${eixo(x)}`, `rotulo_y: ${eixo(y)}`];
  return [
    formula(`${G}:=\\operatorname{${funcao}}\\left(${nomeLatex(x.nome)};${nomeLatex(y.nome)}\\right)`, rotulo.toLowerCase().replace('a·e', 'A·e')),
    ...coeficientes.map((nome, k) => formula(`${coef(k + 1)}=`, nome)),
    formula(`${C}\\left(x\\right):=${corpo}`, `${curva} ajustada`),
    { tipo: 'grafico', conteudo: linhas.join('\n'), legenda: '', tamanho: [130, 90] },
  ];
}

/** Uma região embaixo da outra, a partir do fim das regiões `depoisDe`. */
export function inserirAjuste(f: Folha, regioes: RegiaoDoAjuste[], depoisDe: string[]): [Folha, string[]] {
  const [, altura] = tamanhoPagina(f), acima = f.regioes.filter((r) => depoisDe.includes(r.id));
  let pagina = Math.max(...acima.map((r) => r.pagina)), folha = f;
  const x = Math.min(...acima.map((r) => r.x)), ids: string[] = [];
  let y = Math.max(...acima.filter((r) => r.pagina === pagina).map((r) => r.y + r.h)) + f.grade;
  for (const r of regioes) {
    if (y + r.tamanho[1] > altura - f.margem) { pagina++; y = f.margem; }
    const [nova, id] = criarRegiao(folha, r.tipo, pagina, x, Math.ceil(y / f.grade) * f.grade, r.conteudo, r.tamanho);
    if (!id) return [f, []];
    folha = { ...nova, regioes: nova.regioes.map((q) => (q.id === id && r.legenda ? { ...q, legenda: r.legenda } : q)) };
    ids.push(id);
    y = Math.ceil(y / f.grade) * f.grade + r.tamanho[1];
  }
  return [folha, ids];
}
