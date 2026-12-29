// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Editar → Procurar (Ctrl+F). Busca no modelo da folha (não na tela), sem diferença de maiúscula e de
// acento, em fórmulas (pelo que se lê: R_1, kΩ, sin), textos, linhas do gráfico e legendas de imagem. Devolve as
// regiões achadas na ordem da folha (página, de cima para baixo, da esquerda para a direita). Rolar até a achada é da
// folha. Acha também o que está dentro de uma seção fechada (falta para a 1.0): a folha abre a seção ao achar
// (secaoParaAbrir). Funções puras; testes em testes/procurar.test.mjs. A barra é BarraProcurar.svelte.
import { textoCru } from './textoCru.ts';
import { formulaNaTela, linearNaTela, graficoNaTela } from '../naTela.ts';
import type { Folha, Regiao } from './modelo.ts';
import { lerTexto } from './texto.ts';

const GREGAS: Record<string, string> = {
  alpha: 'α', beta: 'β', gamma: 'γ', delta: 'δ', varepsilon: 'ε', epsilon: 'ε', zeta: 'ζ', eta: 'η', theta: 'θ', iota: 'ι',
  kappa: 'κ', lambda: 'λ', mu: 'μ', nu: 'ν', xi: 'ξ', pi: 'π', rho: 'ρ', sigma: 'σ', tau: 'τ', upsilon: 'υ', varphi: 'φ',
  phi: 'φ', chi: 'χ', psi: 'ψ', omega: 'ω', Gamma: 'Γ', Delta: 'Δ', Theta: 'Θ', Lambda: 'Λ', Xi: 'Ξ', Pi: 'Π', Sigma: 'Σ',
  Upsilon: 'Υ', Phi: 'Φ', Psi: 'Ψ', Omega: 'Ω', hbar: 'ħ', cdot: '·', times: '×', le: '≤', ge: '≥', ne: '≠', equiv: '≡',
  int: '∫', sum: 'Σ', prod: 'Π', infty: '∞', circ: '°', degree: '°',
};

/** O que se lê numa fórmula, em texto simples e sem espaços: `R_{1}:=4{,}7\left\lbrack \mathrm{k\Omega}\right\rbrack` vira
 *  `R_1:=4,7[kΩ]`. */
export function latexParaTexto(latex: string): string {
  return latex
    .replace(/\\(?:left|right)\s*(\\[lr]brack|\\\{|\\\}|[()[\]|.])/g, (_t, d) => ({ '\\lbrack': '[', '\\rbrack': ']', '\\{': '{', '\\}': '}', '.': '' }[d as string] ?? d))
    .replace(/\\(?:operatorname|mathrm|text|mathit|mathbf)\s*\{([^{}]*)\}/g, '$1')
    .replace(/\\frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}/g, '$1/$2')
    .replace(/\\sqrt/g, '√')
    .replace(/\{,\}/g, ',')
    .replace(/\\([A-Za-z]+)/g, (t, n) => GREGAS[n] ?? (/^(sin|cos|tan|ln|log|exp|sec|csc|cot|sinh|cosh|tanh|arcsin|arccos|arctan|max|min)$/.test(n) ? n : ''))
    .replace(/\\[,:;! ]/g, ' ')
    .replace(/[{}]/g, '')
    .replace(/\s+/g, '')
    .trim();
}

export function textoDaRegiao(r: Regiao): string {
  // o que se procura é o que se lê na tela: 4.7 e mean( em inglês
  if (r.tipo === 'formula') { const cru = textoCru(r.conteudo); return cru !== null ? linearNaTela(cru) : latexParaTexto(formulaNaTela(r.conteudo)); }
  if (r.tipo === 'texto') {
    try {
      return lerTexto(r.conteudo).map((b) => [...(b.trechos ?? []), ...(b.itens ?? []).flat()].map((t) => t.texto).join('')).join('\n');
    } catch { return r.conteudo; }
  }
  if (r.tipo === 'grafico') return graficoNaTela(r.conteudo);
  return r.legenda ?? '';
}

/** Sem acento, sem maiúscula, sem espaço e sem o `_` dos índices: "R 1", "r_1" e "R₁" acham R_{1}. */
export function normalizar(t: string): string {
  return t.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()
    .replace(/[₀-₉]/g, (c) => String(c.charCodeAt(0) - 0x2080)).replace(/µ/g, 'μ').replace(/[\s_]/g, '');
}

/** Ids das regiões onde o termo aparece, na ordem da folha. Termo vazio não acha nada. */
export function procurar(f: Folha, termo: string): string[] {
  const t = normalizar(termo);
  if (!t) return [];
  return f.regioes
    .filter((r) => normalizar(textoDaRegiao(r)).includes(t) || (r.legenda && normalizar(r.legenda).includes(t)))
    .sort((a, b) => a.pagina - b.pagina || a.y - b.y || a.x - b.x)
    .map((r) => r.id);
}

/** A próxima achada (ou a anterior), dando a volta. */
export function proximaAchada(achadas: string[], atual: string | null, passo: 1 | -1): string | null {
  if (!achadas.length) return null;
  const k = atual ? achadas.indexOf(atual) : -1;
  if (k < 0) return passo === 1 ? achadas[0] : achadas[achadas.length - 1];
  return achadas[(k + passo + achadas.length) % achadas.length];
}

/** A seção fechada que esconde a região achada (a folha abre essa seção para mostrar a região), ou null. */
export function secaoParaAbrir(f: Folha, id: string): string | null {
  const r = f.regioes.find((q) => q.id === id);
  if (!r || r.tipo === 'secao' || !r.secao) return null;
  const s = f.regioes.find((q) => q.id === r.secao && q.tipo === 'secao');
  return s?.fechada ? s.id : null;
}
