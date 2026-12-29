// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// autocompletar ao digitar, desde a primeira letra. Regras puras: que palavra está antes do cursor, o que
// combina com ela (variáveis da folha, funções, constantes e unidades do catálogo do motor) e quais teclas fecham a
// lista sem inserir. A lista nunca rouba o foco da fórmula. Testes: testes/autocompletar.test.mjs.

import { t } from './textos.ts';
import nomes from './nomes.json' with { type: 'json' };
import { marcasNoTexto } from './folha/mensagensPapel.ts';

export type TipoItem = 'variavel' | 'funcao' | 'constante' | 'unidade';
export interface ItemCatalogo {
  selo?: string; aviso?: string;
  nome: string; tipo: TipoItem; inserir: string; titulo: string; descricao: string;
  definicao?: string | null; uso?: string; busca: string[];
}

export const MAX_SUGESTOES = 8;
const ORDEM: Record<TipoItem, number> = { variavel: 0, funcao: 1, constante: 2, unidade: 3 };
export const ROTULO_TIPO: Record<TipoItem, string> = { variavel: t('autocompletar.variavel'), funcao: t('autocompletar.funcao'), constante: t('autocompletar.constante'), unidade: t('autocompletar.unidade') };

/** As letras logo antes do cursor (no LaTeX até o cursor), ou '' se não há palavra sendo digitada.
 *  Um comando LaTeX (\cdot, \sin) não conta: é o editor que o escreveu. */
export function palavraAntesDoCursor(latexAteCursor: string): string {
  const m = /(\\?)([A-Za-zΩμµ°]+)$/.exec(latexAteCursor);
  if (!m || m[1]) return '';
  // dentro de um subscrito aberto (R_{2...), o índice não é nome a completar
  if (/_\{?$/.test(latexAteCursor.slice(0, latexAteCursor.length - m[2].length))) return '';
  return m[2];
}

/** O campo de fórmula, no que interessa à lista. */
export interface CampoDaLista {
  position: number; getValue(de: number, ate: number, formato: 'latex'): string;
  _mathfield?: { model?: { at?(posicao: number): { parentBranch?: unknown; parent?: { type?: string } } | undefined } };
}

/** O que está escrito antes do cursor, com a divisa das partes marcada por uma chave. O editor devolve só as letras quando o cursor está dentro de uma parte: em m/V, com o cursor
 *  no V, diz `mV`, e a sugestão apagava a fração inteira. A palavra é feita das letras vizinhas na mesma parte: numerador, denominador, expoente, índice, raiz, limite ou célula. */
export function textoAntesDoCursor(campo: CampoDaLista): string {
  const simbolos: Record<string, string> = { mu: 'μ', Omega: 'Ω', degree: '°' };
  const fim = campo.position, antes = campo.getValue(0, fim, 'latex')
    .replace(/\\(mu|Omega|degree)(?![A-Za-z])\s*/g, (_, n) => simbolos[n]);
  const junto = palavraAntesDoCursor(antes);
  let n = 0;
  while (n < junto.length && n < fim && /^(?:[A-Za-zΩμµ°]|\\(?:Omega|mu|degree))$/.test(campo.getValue(fim - n - 1, fim - n, 'latex').trim())) n++;
  const lugar = campo._mathfield?.model?.at?.(fim), indice = lugar?.parentBranch === 'subscript' && lugar.parent?.type === 'subsup';
  if (n === junto.length && !indice) return antes;
  return antes.slice(0, antes.length - n) + (indice ? '_{' : '{') + antes.slice(antes.length - n);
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

/** A lista pedida antes de o catálogo chegar ainda vale? Só enquanto a pessoa está na mesma palavra: depois de um sinal, de um espaço ou de outra parte da
 *  conta, ela abriria no meio da digitação. */
export function listaAindaVale(antesNoPedido: string, agora: string): boolean {
  if (agora === antesNoPedido) return true;
  const pedida = palavraAntesDoCursor(antesNoPedido), escrita = palavraAntesDoCursor(agora);
  return !!escrita && escrita.startsWith(pedida) && (pedida !== '' || agora.slice(0, -escrita.length) === antesNoPedido);
}

/** O que o Enter faz com a lista aberta: só insere se a pessoa andou nela com a seta para cima ou para baixo. Senão, fecha a lista e termina a fórmula: em E := m*g*h, o h é a letra
 *  digitada, e não a hora que a lista mostra. Quem sai da letra com a seta para o lado, Home ou End também fecha. */
export function teclaNaLista(tecla: string, andou: boolean): 'inserir' | 'fechar' | 'descer' | 'subir' | null {
  if (tecla === 'ArrowDown') return 'descer';
  if (tecla === 'ArrowUp') return 'subir';
  if (tecla === 'Tab' || tecla === 'Enter' && andou) return 'inserir';
  return ['Enter', 'ArrowLeft', 'ArrowRight', 'Home', 'End', 'PageUp', 'PageDown'].includes(tecla) || fechaSemInserir(tecla) ? 'fechar' : null;
}

/** Os argumentos da função que a linha está definindo, f(m; v) := ..., para virem primeiro na lista: ali, m é o argumento, e não o metro. `latex` na forma neutra. */
export function argumentosDaLinha(latex: string): ItemCatalogo[] {
  const m = /^[^=]*?(?:\\left)?\((.*?)(?:\\right)?\)\s*(?::=|\\coloneqq?(?![a-zA-Z]))/.exec(latex);
  return (m?.[1] ?? '').split(';').map((a) => a.replace(/\\[:,; ]/g, '').trim()).filter((a) => /^(?:\\[a-zA-Z]+|\p{L}[\p{L}\d]*)(?:_\{?[\p{L}\d]+\}?)?$|^\\(?:mathrm|operatorname)\{[\p{L}\d]+\}$/u.test(a))
    .map((a) => ({ nome: nomeSimples(a), tipo: 'variavel' as const, inserir: a, titulo: nomeSimples(a), descricao: t('autocompletar.argumento'), definicao: null, busca: [nomeSimples(a)] }));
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
    saida.push({ nome, tipo: 'variavel', inserir: latex, titulo: nome, descricao: t('autocompletar.definida_folha'),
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
      descricao: t('autocompletar.funcao_definida_folha'), definicao: r.conteudo, uso: assinatura, busca: [nome] });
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

/** As letras depois do cursor, sem ultrapassar o fator, o expoente ou o ramo. */
export function fimDoNome(campo: any): { fim: number; resto: string } {
  const modelo = campo._mathfield?.model;
  let fim = campo.position, resto = '', direita = modelo?.at(fim)?.rightSibling;
  while (direita && /^\p{L}$/u.test(direita.value ?? '')) {
    fim = modelo.offsetOf(direita);
    resto += direita.value;
    direita = direita.rightSibling;
  }
  return { fim, resto };
}

/** O catálogo mostra só alguns exemplos com prefixo. Os nomes válidos vêm das tabelas do motor. */
export function unidadeInteira(palavra: string): boolean {
  const u = palavra.replaceAll('µ', 'μ').replaceAll('Ω', 'Ω').replaceAll('ohm', 'Ω');
  return nomes.unidades.includes(u) || nomes.prefixos.includes(u[0]) && nomes.com_prefixo.includes(u.slice(1));
}

/** Um valor fechado antes do símbolo permite oferecer a grafia com prefixo que ainda não consta do catálogo.
 *  O LaTeX parcial não indica a fronteira do denominador e a letra de um comando não faz parte do número. */
export function aposNumero(antes: string, palavra: string, campo?: any): boolean {
  if (!palavra) return false;
  const modelo = campo?._mathfield?.model;
  if (!modelo) {
    const prefixo = antes.slice(0, -palavra.length).replace(/(?:\s|\\[:;,! ])+$/, '');
    return /(?:^|[^\p{L}\d_])\d+$/u.test(prefixo);
  }
  let a = modelo.at(campo.position - palavra.length);
  while (a?.type === 'space' || a?.type === 'spacing') a = a.leftSibling;
  if (a?.type === 'genfrac' || a?.type === 'surd' || a?.type === 'leftright' && a.leftDelim === '(') return true;
  if (a?.type === 'subsup') {
    const pot = a.branch?.('superscript')?.filter((x: any) => x.type !== 'first');
    return !!pot?.length && pot.every((x: any) => /^[+\-−\d.,]$/.test(x.value ?? ''));
  }
  if (!/^\d$/.test(a?.value ?? '')) return false;
  while (a && /^\d$/.test(a.value ?? '')) a = a.leftSibling;
  if (/^[eE]$/.test(a?.value ?? '')) return /^\d$/.test(a?.leftSibling?.value ?? '');
  return !/^\p{L}$/u.test(a?.value ?? '');
}

/** A grafia de uma unidade só pode mudar com escolha explícita. Funções aceitam nomes locais, como sen e tg. */
export function podeCompletar(item: ItemCatalogo, palavra: string): boolean {
  return item.tipo !== 'unidade' || item.nome.startsWith(palavra);
}

/** O que a lista mostra, conforme o modo e a palavra antes do cursor. */
export function itensDaLista(itens: ItemCatalogo[], palavra: string, modo: ModoLista, naUnidade = false, comNumero = true): ItemCatalogo[] {
  if (naUnidade) itens = itens.filter(i => i.tipo === 'unidade');
  if (modo === 'funcoes') {
    const funcoes = itens.filter((i) => i.tipo === 'funcao');
    return palavra ? sugestoes(funcoes, palavra, MAX_LISTA) : emOrdem(funcoes).slice(0, MAX_LISTA);
  }
  if (modo === 'tudo' && !palavra) return emOrdem(itens).slice(0, MAX_SUGESTOES);
  const lista = sugestoes(itens, palavra);
  if (!unidadeInteira(palavra) || lista[0]?.nome === palavra) return lista;
  if (!naUnidade) {
    if (!comNumero || itens.some(i => i.tipo !== 'unidade' && i.nome.startsWith(palavra))) return lista;
    // Antes da chegada do catálogo, não antecipar uma unidade se há um nome concorrente.
    if (!itens.some(i => i.tipo === 'unidade') && [...nomes.funcoes, ...nomes.constantes].some(n => n.startsWith(palavra))) return lista;
  }
  // Tab sem escolha explícita nunca troca mPa por MPa ou kH por kHz. A alternativa continua na lista.
  const exata = itens.find(it => it.nome === palavra) ?? {
    tipo: 'unidade' as const, nome: palavra, titulo: palavra, descricao: '', busca: [palavra],
    inserir: "\\left\\lbrack \\mathrm{" + palavra + "}\\right\\rbrack ",
  };
  return [exata, ...lista.filter(i => i !== exata)].slice(0, MAX_SUGESTOES);
}
