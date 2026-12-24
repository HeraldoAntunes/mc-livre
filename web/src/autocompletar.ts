// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// autocompletar ao digitar, desde a primeira letra. Regras puras: que palavra está antes do cursor, o que
// combina com ela (variáveis da folha, funções, constantes e unidades do catálogo do motor) e quais teclas fecham a
// lista sem inserir. A lista nunca rouba o foco da fórmula. Testes: testes/autocompletar.test.mjs.

import { marcasNoTexto } from './folha/mensagensPapel.ts';

export type TipoItem = 'variavel' | 'funcao' | 'constante' | 'unidade';
export interface ItemCatalogo {
  selo?: string; aviso?: string;
  nome: string; tipo: TipoItem; inserir: string; titulo: string; descricao: string;
  definicao?: string | null; uso?: string; busca: string[];
}

export const MAX_SUGESTOES = 8;
const ORDEM: Record<TipoItem, number> = { variavel: 0, funcao: 1, constante: 2, unidade: 3 };
export const ROTULO_TIPO: Record<TipoItem, string> = { variavel: 'variável', funcao: 'função', constante: 'constante', unidade: 'unidade' };

/** As letras logo antes do cursor (no LaTeX até o cursor), ou '' se não há palavra sendo digitada.
 *  Um comando LaTeX (\cdot, \sin) não conta: é o editor que o escreveu. */
export function palavraAntesDoCursor(latexAteCursor: string): string {
  const m = /(\\?)([A-Za-zΩμµ°]+)$/.exec(latexAteCursor);
  if (!m || m[1]) return '';
  // dentro de um subscrito aberto (R_{2...), o índice não é nome a completar
  if (/_\{?$/.test(latexAteCursor.slice(0, latexAteCursor.length - m[2].length))) return '';
  return m[2];
}

/** O que combina com a palavra: primeiro quem começa igual (maiúscula e minúscula contam: m e M são outras
 *  unidades), depois quem começa igual sem contar maiúscula; dentro disso, variável, função, constante, unidade,
 *  e o nome mais curto primeiro. */
export function sugestoes(itens: ItemCatalogo[], palavra: string, limite = MAX_SUGESTOES): ItemCatalogo[] {
  if (!palavra) return [];
  const p = palavra.toLowerCase();
  const nota = (it: ItemCatalogo): number => {
    if (it.busca.some((b) => b === palavra)) return 0;
    if (it.busca.some((b) => b.startsWith(palavra))) return 1;
    if (it.busca.some((b) => b.toLowerCase().startsWith(p))) return 2;
    return 9;
  };
  return itens.map((it) => ({ it, n: nota(it) })).filter((x) => x.n < 9)
    .sort((a, b) => a.n - b.n || ORDEM[a.it.tipo] - ORDEM[b.it.tipo] || a.it.nome.length - b.it.nome.length
      || a.it.nome.localeCompare(b.it.nome))
    .slice(0, limite).map((x) => x.it);
}

/** Teclas que fecham a lista sem inserir: espaço e operadores. */
export function fechaSemInserir(tecla: string): boolean {
  return tecla === ' ' || '+-*/^=();:,<>!|[]{}'.includes(tecla) && tecla.length === 1;
}

/** Nome em texto simples a partir do LaTeX do nome (R_{2} -> R_2; \alpha -> α). */
const GREGAS: Record<string, string> = {
  alpha: 'α', beta: 'β', gamma: 'γ', delta: 'δ', varepsilon: 'ε', epsilon: 'ε', zeta: 'ζ', eta: 'η', theta: 'θ', iota: 'ι',
  kappa: 'κ', lambda: 'λ', mu: 'μ', nu: 'ν', xi: 'ξ', rho: 'ρ', sigma: 'σ', tau: 'τ', upsilon: 'υ', varphi: 'φ', phi: 'φ',
  chi: 'χ', psi: 'ψ', omega: 'ω', Gamma: 'Γ', Delta: 'Δ', Theta: 'Θ', Lambda: 'Λ', Xi: 'Ξ', Pi: 'Π', Sigma: 'Σ',
  Phi: 'Φ', Psi: 'Ψ', Omega: 'Ω',
};
export function nomeSimples(latex: string): string {
  // o editor escreve o nome de função de duas letras ou mais como \operatorname{fq}
  return latex.replace(/\\(?:mathrm|operatorname)\{([^}]*)\}/g, '$1').replace(/\\([A-Za-z]+)/g, (t, n) => GREGAS[n] ?? t)
    .replace(/_\{([^}]*)\}/g, '_$1').replace(/[{}\s]/g, '');
}

/** Variáveis definidas na folha (o que vem antes de ":="), menos as da região em edição, com o valor calculado. */
export function variaveisDaFolha(regioes: { id: string; tipo: string; conteudo: string }[], valores: Record<string, string | null | undefined>,
  menos: string | null, resultados: Record<string, { selo?: string; aviso?: string | null; valor?: string | null }> = {}): ItemCatalogo[] {
  const vistos = new Set<string>();
  const saida: ItemCatalogo[] = [];
  for (const r of regioes) {
    if (r.tipo !== 'formula' || r.id === menos) continue;
    const m = /^(.+?)(?<!\\):=/.exec(r.conteudo);
    if (!m) continue;
    const latex = m[1].trim();
    if (/\\left\(|\(/.test(latex)) continue; // f(x) := ... é função do usuário: vem de funcoesDaFolha
    const nome = nomeSimples(latex);
    if (!nome || vistos.has(nome)) continue;
    vistos.add(nome);
    const v = valores[r.id], marcas = marcasNoTexto(resultados[r.id]);
    saida.push({ nome, tipo: 'variavel', inserir: latex, titulo: nome, descricao: 'definida na folha',
      definicao: v ? `${latex}=${v}` : null, busca: [nome],
      ...(v && resultados[r.id]?.selo ? { selo: resultados[r.id].selo } : {}), ...(v && marcas.nota && !marcas.informativa ? { aviso: marcas.nota } : {}) });
  }
  return saida;
}

/** Falta para a 1.0: as funções do usuário (`f(x) := ...`, `g(a; b) := ...`) definidas acima da região em edição
 *  (página, depois altura, depois da esquerda para a direita; sem região em edição, todas). Entram com os
 *  parênteses e um lugar para cada argumento. */
export function funcoesDaFolha(regioes: { id: string; tipo: string; conteudo: string; pagina?: number; x?: number; y?: number }[],
  menos: string | null): ItemCatalogo[] {
  const aqui = regioes.find((r) => r.id === menos);
  const antes = (r: { pagina?: number; x?: number; y?: number }) => !aqui
    || (r.pagina ?? 1) < (aqui.pagina ?? 1)
    || ((r.pagina ?? 1) === (aqui.pagina ?? 1) && ((r.y ?? 0) < (aqui.y ?? 0) || ((r.y ?? 0) === (aqui.y ?? 0) && (r.x ?? 0) < (aqui.x ?? 0))));
  const vistos = new Set<string>();
  const saida: ItemCatalogo[] = [];
  for (const r of regioes) {
    if (r.tipo !== 'formula' || r.id === menos || !antes(r)) continue;
    const m = /^\s*(.+?)\s*(?:\\left\(|\()(.*?)(?:\\right\)|\))\s*(?<!\\):=/.exec(r.conteudo);
    if (!m) continue;
    const latexNome = m[1].trim();
    if (/[()]|\\left|\\right/.test(latexNome)) continue;
    const nome = nomeSimples(latexNome);
    const args = m[2].split(/\\;|;/).map((a) => nomeSimples(a.trim())).filter(Boolean);
    if (!nome || !args.length || vistos.has(nome)) continue;
    vistos.add(nome);
    const assinatura = `${nome}(${args.join('; ')})`;
    saida.push({ nome, tipo: 'funcao', inserir: `${latexNome}\\left(${args.map(() => '#?').join(';')}\\right)`, titulo: assinatura,
      descricao: 'função definida na folha', definicao: r.conteudo, uso: assinatura, busca: [nome] });
  }
  return saida;
}

// ---- Ctrl+E (lista de funções, com busca) e Ctrl+Espaço (autocompletar à força) ----
/** normal: abre sozinho ao digitar uma letra; funcoes: Ctrl+E, só funções, todas, e a palavra digitada filtra;
 *  tudo: Ctrl+Espaço, abre mesmo sem palavra (variáveis da folha primeiro). */
export type ModoLista = 'normal' | 'funcoes' | 'tudo';
export const MAX_LISTA = 300;

function emOrdem(itens: ItemCatalogo[]): ItemCatalogo[] {
  return [...itens].sort((a, b) => ORDEM[a.tipo] - ORDEM[b.tipo] || a.nome.localeCompare(b.nome, 'pt-BR'));
}

/** O que a lista mostra, conforme o modo e a palavra antes do cursor. */
export function itensDaLista(itens: ItemCatalogo[], palavra: string, modo: ModoLista): ItemCatalogo[] {
  if (modo === 'funcoes') {
    const funcoes = itens.filter((i) => i.tipo === 'funcao');
    return palavra ? sugestoes(funcoes, palavra, MAX_LISTA) : emOrdem(funcoes).slice(0, MAX_LISTA);
  }
  if (modo === 'tudo' && !palavra) return emOrdem(itens).slice(0, MAX_SUGESTOES);
  return sugestoes(itens, palavra);
}
