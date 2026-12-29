// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// as telas de Ajuda. Guia de uso, lido de docs/GUIA-DE-USO.md; Funções prontas e Unidades,
// com a mesma lista que o agente recebe (listar_funcoes e listar_unidades do motor, pedido `ajuda` da janela).
// Funções puras; testes em testes/ajuda.test.mjs. A tela é folha/Ajuda.svelte.

import { t, tAgente } from './textos.ts';
export type TelaAjuda = 'guia' | 'funcoes' | 'unidades';

export function escHtml(t: string): string {
  return t.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]!));
}

/** Dentro de uma linha: `código`, **negrito**, *itálico*. Tudo escapado antes; nada de HTML de fora passa. */
function emLinha(t: string): string {
  return escHtml(t)
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>')
    .replace(/(^|[\s(])\*([^*\s][^*]*)\*/g, '$1<i>$2</i>');
}

/** Markdown simples do guia -> HTML seguro: títulos, parágrafos, listas, citações, tabelas e blocos de código. Sem
 *  ligação, sem imagem, sem HTML cru (comentários somem). Os títulos ganham id para o índice. */
export function markdownSimples(md: string): string {
  const linhas = md.replace(/\r/g, '').replace(/<!--[\s\S]*?-->/g, '').split('\n');
  const saida: string[] = [];
  let par: string[] = [];
  let lista = false;
  let tabela: string[][] | null = null;
  let codigo: string[] | null = null;
  const fecharPar = () => { if (par.length) { saida.push(`<p>${emLinha(par.join(' '))}</p>`); par = []; } };
  const fecharLista = () => { if (lista) { saida.push('</ul>'); lista = false; } };
  const fecharTabela = () => {
    if (!tabela) return;
    const [cab, ...corpo] = tabela.filter((l) => !l.every((c) => /^:?-{2,}:?$/.test(c)));
    saida.push(`<table><thead><tr>${(cab ?? []).map((c) => `<th>${emLinha(c)}</th>`).join('')}</tr></thead><tbody>`
      + corpo.map((l) => `<tr>${l.map((c) => `<td>${emLinha(c)}</td>`).join('')}</tr>`).join('') + '</tbody></table>');
    tabela = null;
  };
  const fecharTudo = () => { fecharPar(); fecharLista(); fecharTabela(); };
  for (const bruta of linhas) {
    const l = bruta.trimEnd();
    if (codigo) {
      if (/^```/.test(l)) { saida.push(`<pre>${escHtml(codigo.join('\n'))}</pre>`); codigo = null; } else codigo.push(bruta);
      continue;
    }
    if (/^```/.test(l)) { fecharTudo(); codigo = []; continue; }
    const tit = /^(#{1,4})\s+(.*)$/.exec(l);
    if (tit) {
      fecharTudo();
      const n = Math.min(4, tit[1].length + 1);
      saida.push(`<h${n} id="${ancora(tit[2])}">${emLinha(tit[2])}</h${n}>`);
      continue;
    }
    if (/^\|.*\|$/.test(l)) {
      fecharPar(); fecharLista();
      (tabela ??= []).push(l.slice(1, -1).split(/(?<!\\)\|/).map((c) => c.trim().replace(/\\\|/g, '|')));
      continue;
    }
    fecharTabela();
    const item = /^\s*[-*]\s+(.*)$/.exec(l) ?? /^\s*\d+\.\s+(.*)$/.exec(l);
    if (item) {
      fecharPar();
      if (!lista) { saida.push('<ul>'); lista = true; }
      saida.push(`<li>${emLinha(item[1])}</li>`);
      continue;
    }
    if (!l.trim()) { fecharPar(); fecharLista(); continue; }
    if (lista && /^\s{2,}\S/.test(bruta)) { // continuação do item da lista
      saida[saida.length - 1] = saida[saida.length - 1].replace(/<\/li>$/, ` ${emLinha(l.trim())}</li>`);
      continue;
    }
    const cit = /^>\s?(.*)$/.exec(l);
    if (cit) { fecharPar(); fecharLista(); saida.push(`<blockquote>${emLinha(cit[1])}</blockquote>`); continue; }
    par.push(l.trim());
  }
  if (codigo) saida.push(`<pre>${escHtml(codigo.join('\n'))}</pre>`);
  fecharTudo();
  return saida.join('\n');
}

export function ancora(titulo: string): string {
  return 'g-' + titulo.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
}

/** Os títulos de seção (##) do guia, para o índice ao lado. */
export function indiceDoGuia(md: string): { titulo: string; id: string }[] {
  return [...md.replace(/\r/g, '').matchAll(/^##\s+(.*)$/gm)].map((m) => ({ titulo: m[1].trim(), id: ancora(m[1].trim()) }));
}

// ---- Funções prontas (listar_funcoes) ----
export interface FuncaoAjuda { nome: string; uso: string; exemplo: string; apelidos: string[] }
export interface GrupoAjuda { grupo: string; funcoes: FuncaoAjuda[] }

const sem = (t: string) => t.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');

/** A resposta de listar_funcoes -> grupos em lista. `uso` vem pronto ou montado com os argumentos. */
export function gruposDeFuncoes(dados: any): GrupoAjuda[] {
  const grupos = dados?.grupos && typeof dados.grupos === 'object' ? dados.grupos : {};
  return Object.entries(grupos).map(([grupo, lista]) => ({
    grupo,
    funcoes: (Array.isArray(lista) ? lista : []).map((f: any) => ({
      nome: String(f?.nome ?? ''),
      uso: String(f?.uso ?? (f?.argumentos ? `${f.nome}(${f.argumentos})` : f?.nome ?? '')),
      exemplo: String(f?.exemplo ?? ''),
      apelidos: Array.isArray(f?.apelidos) ? f.apelidos.map(String) : [],
    })).filter((f: FuncaoAjuda) => f.nome),
  })).filter((g) => g.funcoes.length);
}

/** Busca sem acento e sem maiúscula, no nome, nos apelidos, no uso e no nome do grupo. */
export function filtrarFuncoes(grupos: GrupoAjuda[], busca: string): GrupoAjuda[] {
  const b = sem(busca.trim());
  if (!b) return grupos;
  return grupos.map((g) => ({
    grupo: g.grupo,
    funcoes: sem(g.grupo).includes(b) ? g.funcoes
      : g.funcoes.filter((f) => [f.nome, ...f.apelidos, f.uso].some((t) => sem(t).includes(b))),
  })).filter((g) => g.funcoes.length);
}

// ---- Unidades (listar_unidades) ----
export interface UnidadeAjuda { nome: string; dimensao: string; aceita_prefixo: boolean }

/** A resposta de listar_unidades -> unidades por grandeza (dimensão), na ordem em que vieram; com busca. */
/** Os títulos e as regras que o motor manda em português com a lista da Ajuda (listar_funcoes, listar_unidades), no idioma da tela. */
const DA_LISTA = new Map(['ajuda.lista.trigonometricas', 'ajuda.lista.hiperbolicas', 'ajuda.lista.logaritmo', 'ajuda.lista.raizes', 'ajuda.lista.arredondamento', 'ajuda.lista.agregados', 'ajuda.lista.inteiros', 'ajuda.lista.geometria', 'ajuda.lista.funcoes_especiais', 'ajuda.lista.complexos', 'ajuda.lista.especiais', 'ajuda.lista.numerico', 'ajuda.lista.matrizes', 'ajuda.lista.faixas', 'ajuda.lista.mais_menos', 'ajuda.lista.sistemas', 'ajuda.lista.estatistica', 'ajuda.lista.simbolico', 'ajuda.lista.texto', 'ajuda.lista.logicos', 'ajuda.lista.sem_dimensao', 'ajuda.lista.kelvin', 'ajuda.lista.como_escrever', 'ajuda.lista.regras'].map((k) => [tAgente(k), k]));
export function daLista(texto: string): string { const k = DA_LISTA.get(texto); return k ? t(k) : texto; }

export function unidadesPorDimensao(dados: any, busca = ''): { dimensao: string; unidades: UnidadeAjuda[] }[] {
  const b = sem(busca.trim());
  const saida: { dimensao: string; unidades: UnidadeAjuda[] }[] = [];
  for (const u of Array.isArray(dados?.unidades) ? dados.unidades : []) {
    const item = { nome: String(u?.nome ?? ''), dimensao: String(u?.dimensao ?? ''), aceita_prefixo: !!u?.aceita_prefixo };
    if (!item.nome) continue;
    if (b && !sem(item.nome).includes(b) && !sem(item.dimensao).includes(b)) continue;
    const g = saida.find((x) => x.dimensao === item.dimensao);
    if (g) g.unidades.push(item); else saida.push({ dimensao: item.dimensao, unidades: [item] });
  }
  return saida;
}

/** Os prefixos (k, M, m, μ...) em ordem do maior para o menor fator. */
export function prefixos(dados: any): { simbolo: string; fator: string }[] {
  const p = dados?.prefixos && typeof dados.prefixos === 'object' ? dados.prefixos : {};
  // o motor manda o fator como texto exato: "1000", "1/1000"
  const valor = (f: string) => { const [a, b] = String(f).split('/').map(Number); const n = b ? a / b : a; return isFinite(n) ? n : 0; };
  return Object.entries(p).map(([simbolo, fator]) => ({ simbolo, fator: String(fator) }))
    .sort((a, b) => valor(b.fator) - valor(a.fator));
}
