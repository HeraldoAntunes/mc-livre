// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O ajuste de curva na folha. Quem calcula é o motor (motor/mc_motor/ajuste.py); aqui se escrevem as fórmulas: os coeficientes, o
// R², a função ajustada e o gráfico com os pontos e a curva. São fórmulas comuns, que a pessoa lê, muda e usa em outra conta.
// Funções puras; testes em testes/ajuste-na-folha.test.mjs.
import { criarRegiao, tamanhoPagina, type Folha, type TipoRegiao } from './modelo.ts';
import { nomeLatex } from './tabelaDados.ts';
import { nomesQueJaExistem } from './dadosNaFolha.ts';

export type Modelo = 'reta' | 'parabola' | 'exponencial';
export const MODELOS: { id: Modelo; rotulo: string; funcao: string; coeficientes: string[]; minimo: number }[] = [
  { id: 'reta', rotulo: 'Reta: y = a·x + b', funcao: 'regressao', coeficientes: ['inclinação a', 'intercepto b', 'R²'], minimo: 2 },
  { id: 'parabola', rotulo: 'Parábola: y = a·x² + b·x + c', funcao: 'ajusteparabola', coeficientes: ['coeficiente a', 'coeficiente b', 'coeficiente c', 'R²'], minimo: 3 },
  { id: 'exponencial', rotulo: 'Exponencial: y = A·e^(k·x)', funcao: 'ajusteexp', coeficientes: ['coeficiente A', 'expoente k', 'R² (na reta de ln y)'], minimo: 2 },
];
const modeloDe = (m: Modelo) => MODELOS.find((q) => q.id === m)!;

export interface Serie { nome: string; unidade: string; titulo: string; valores: string[] }

const numero = (t: string) => Number(t.replace(',', '.'));

/** O motivo de o modelo não servir para estes pontos (null: serve), e o aviso quando a curva passa por todos eles. O motor confere de novo. */
export function conferirAjuste(m: Modelo, x: Serie, y: Serie): { recusa: string | null; aviso: string | null } {
  const { minimo } = modeloDe(m), nome = m === 'reta' ? 'A reta' : m === 'parabola' ? 'A parábola' : 'A exponencial';
  if (x.nome === y.nome) return { recusa: 'Escolha colunas diferentes para x e y.', aviso: null };
  const diferentes = new Set(x.valores.map(numero)).size;
  if (diferentes < minimo) return { recusa: `${nome} pede ao menos ${minimo} valores diferentes de x; aqui há ${diferentes}.`, aviso: null };
  if (m === 'exponencial') {
    const k = y.valores.findIndex((v) => !(numero(v) > 0));
    if (k >= 0) return { recusa: `A exponencial pede y maior que zero, e o ${k + 1}º valor de ${y.nome} é ${y.valores[k]}.`, aviso: null };
  }
  return { recusa: null, aviso: diferentes === minimo && x.valores.length === minimo
    ? `Com ${minimo} pontos, a curva passa por todos, e R² = 1 não diz se o modelo é bom.` : null };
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
    folha = { ...nova, regioes: nova.regioes.map((q) => (q.id === id && r.legenda ? { ...q, legenda: r.legenda } : q)) };
    ids.push(id);
    y = Math.ceil(y / f.grade) * f.grade + r.tamanho[1];
  }
  return [folha, ids];
}
