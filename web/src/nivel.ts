// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// níveis da interface e barras compactas, no jeito do Giz Livre (lá, o modo Compacto das
// barras é uma classe no quadro, lembrada, que tira os nomes e encolhe os botões; aqui, uma classe no <html>).
// - Básico: esconde o avançado nos menus e na paleta (a lista mora só aqui, ESCONDIDOS_NO_BASICO). Os atalhos
//   continuam valendo, e o memorial que já usa o avançado abre e calcula igual: só some o botão, nada da folha.
// - Completo (de fábrica): mostra tudo.
// - Barras compactas: menus, barra e paleta menores (estilo em global.css, html.compactas).
// - Estilo da interface: Clássica ou Profissional, independente do nível e das barras compactas; a Aula é
//   temporária e mora em folha/aula.ts. Só a escolha do usuário se grava (Exibir → Estilo da interface).
// As escolhas são lembradas. Testes: testes/nivel.test.mjs e testes/tres-interfaces.test.mjs.
import { t } from './textos.ts';
import type { Menu, ItemMenu, EstiloDeEdicao } from './menus';
import type { Grupo } from './paleta';

export type NivelInterface = 'basico' | 'completo';
export const CHAVE_NIVEL = 'mclivre.nivel';
export const CHAVE_COMPACTAS = 'mclivre.compactas';
export const CLASSE_COMPACTAS = 'compactas';
export const CLASSE_BASICO = 'nivel-basico';

/** O que o nível básico esconde. Proposta documentada no guia ("Níveis e barras compactas"). */
export const ESCONDIDOS_NO_BASICO = {
  /** grupos inteiros da paleta */
  grupos: ['matrizes', 'complexos', 'sistemas', 'estatistica', 'simbolico', 'programacao'],
  /** botões soltos da paleta (grupo:botão) */
  botoes: ['graficos:grafico3d', 'operadores:derivada', 'operadores:integral'],
  /** tipos de traço no painel do gráfico (EditorGrafico.svelte) */
  tiposDeTraco: ['superficie', 'curva3d'],
  /** menus inteiros */
  menus: [t('menu.nome.ia')],
  /** itens de menu */
  itens: ['inserir_secao', 'trancar_secao', 'campo_aluno', 'so_campos', 'matriz', 'simbolico', 'simplificar', 'derivada', 'integral', 'resolver', 'isolar',
    'desligar_regiao', 'mostrar_substituicao'],
} as const;

export function lerNivel(texto: string | null): NivelInterface {
  return texto === 'basico' ? 'basico' : 'completo';
}

export function lerCompactas(texto: string | null): boolean {
  return texto === 'sim';
}

export function gravarCompactas(ligado: boolean): string {
  return ligado ? 'sim' : 'nao';
}

export function alternarNivel(n: NivelInterface): NivelInterface {
  return n === 'basico' ? 'completo' : 'basico';
}

/** Os menus do nível: no básico, sem os menus e itens avançados (e sem separador sobrando no começo). Vale também
 *  dentro dos submenus; submenu e menu que ficam vazios saem. */
export function menusDoNivel(menus: Menu[], nivel: NivelInterface): Menu[] {
  if (nivel === 'completo') return menus;
  const fora = new Set<string>(ESCONDIDOS_NO_BASICO.itens);
  const filtrar = (lista: ItemMenu[]): ItemMenu[] => {
    const itens: ItemMenu[] = [];
    let separar = false;
    for (const original of lista) {
      const i = original.submenu ? { ...original, submenu: filtrar(original.submenu) } : original;
      if (fora.has(i.id) || (i.submenu && !i.submenu.length)) { separar ||= !!i.separarAntes; continue; }
      const sep = itens.length > 0 && (separar || !!i.separarAntes);
      itens.push({ ...i, separarAntes: sep });
      separar = false;
    }
    return itens;
  };
  return menus.filter((m) => !(ESCONDIDOS_NO_BASICO.menus as readonly string[]).includes(m.nome))
    .map((m) => ({ ...m, itens: filtrar(m.itens) })).filter((m) => m.itens.length);
}

/** Os grupos da paleta do nível: no básico, sem os grupos e botões avançados (grupo que fica vazio sai). */
export function paletaDoNivel(grupos: Grupo[], nivel: NivelInterface): Grupo[] {
  if (nivel === 'completo') return grupos;
  const fora = new Set<string>(ESCONDIDOS_NO_BASICO.botoes);
  return grupos.filter((g) => !(ESCONDIDOS_NO_BASICO.grupos as readonly string[]).includes(g.id))
    .map((g) => ({ ...g, botoes: g.botoes.filter((b) => !fora.has(`${g.id}:${b.id}`)) }))
    .filter((g) => g.botoes.length);
}

/** Os tipos de traço do painel do gráfico no nível: no básico, sem o 3D. O tipo que o traço já tem fica na lista (o
 *  memorial que já usa o 3D abre e mostra igual; só não se escolhe o 3D de novo). */
export function tiposDoNivel<T extends { tipo: string }>(tipos: readonly T[], nivel: NivelInterface, atual?: string): T[] {
  if (nivel === 'completo') return [...tipos];
  const fora = new Set<string>(ESCONDIDOS_NO_BASICO.tiposDeTraco);
  return tipos.filter((t) => !fora.has(t.tipo) || t.tipo === atual);
}

/** Liga ou desliga as classes no documento (fora do navegador, não faz nada). */
export function aplicarInterface(nivel: NivelInterface, compactas: boolean,
  raiz: { classList: { toggle: (c: string, f: boolean) => void } } | undefined = globalThis.document?.documentElement): void {
  raiz?.classList.toggle(CLASSE_COMPACTAS, compactas);
  raiz?.classList.toggle(CLASSE_BASICO, nivel === 'basico');
}

// ---- o estilo da interface (Clássica ou Profissional) ----
export type EstiloInterface = EstiloDeEdicao;
export const CHAVE_ESTILO = 'mclivre.estilo';
export const ESTILOS: readonly EstiloInterface[] = ['classica', 'profissional'];
export const NOME_DO_ESTILO: Readonly<Record<EstiloInterface, string>> = { classica: t('estilo.classica'), profissional: t('estilo.profissional') };
/** O comando de Exibir → Estilo da interface de cada estilo (menus.ts). */
export const COMANDO_DO_ESTILO: Readonly<Record<EstiloInterface, string>> = { classica: 'estilo_classica', profissional: 'estilo_profissional' };

function estiloValido(texto: string | null | undefined): EstiloInterface | null {
  return texto === 'classica' || texto === 'profissional' ? texto : null;
}

/** Lê o estilo guardado (leitura defensiva: o que não for um estilo conhecido vale o de fábrica). */
export function lerEstilo(texto: string | null, fabrica: EstiloInterface = 'classica'): EstiloInterface {
  return estiloValido(texto?.trim()) ?? fabrica;
}

/** O estilo que um comando de menu escolhe (`estilo_classica`, `estilo_profissional`), ou null. */
export function estiloDoComando(id: string): EstiloInterface | null {
  return (ESTILOS.find((e) => COMANDO_DO_ESTILO[e] === id)) ?? null;
}

/** As marcas (✓) do submenu Estilo da interface. */
export function marcasDoEstilo(estilo: EstiloInterface): Record<string, boolean> {
  return Object.fromEntries(ESTILOS.map((e) => [COMANDO_DO_ESTILO[e], e === estilo]));
}

/** Liga a classe do estilo no documento (`estilo-classica` ou `estilo-profissional`); fora do navegador, nada. */
export function aplicarEstilo(estilo: EstiloInterface,
  raiz: { classList: { toggle: (c: string, f: boolean) => void } } | undefined = globalThis.document?.documentElement): void {
  for (const e of ESTILOS) raiz?.classList.toggle(`estilo-${e}`, e === estilo);
}

// ---- o estilo de fábrica (proposta, "Preferências que não devem se confundir") ----
// Instalação nova abre na Profissional; quem já usava o MC Livre (há preferências antigas no armazenamento local, que
// a versão de antes gravava sozinha ao abrir: nível, barras, paleta, recentes, régua, projetor...) abre na Clássica.
// O de fábrica decidido na primeira abertura fica guardado à parte, para que as preferências que esta versão grava
// ao abrir não o troquem na segunda vez; a escolha do usuário (CHAVE_ESTILO) só se grava quando ele escolhe.
export const CHAVE_ESTILO_FABRICA = 'mclivre.estilo.fabrica';

/** Há preferência de uma versão anterior do MC Livre (qualquer chave `mclivre.` que não seja a do estilo)? */
export function temPreferenciasAntigas(chaves: readonly string[]): boolean {
  return chaves.some((c) => c.startsWith('mclivre.') && c !== CHAVE_ESTILO && c !== CHAVE_ESTILO_FABRICA);
}

/** O estilo ao abrir: a escolha do usuário; senão, o de fábrica guardado; senão, decide agora (e manda guardar). */
export function estiloInicial(ler: (chave: string) => string | null, chaves: readonly string[]):
  { estilo: EstiloInterface; fabrica: EstiloInterface; gravarFabrica: boolean } {
  const guardada = estiloValido(ler(CHAVE_ESTILO_FABRICA)?.trim());
  const fabrica = guardada ?? (temPreferenciasAntigas(chaves) ? 'classica' : 'profissional');
  return { estilo: lerEstilo(ler(CHAVE_ESTILO), fabrica), fabrica, gravarFabrica: !guardada };
}
