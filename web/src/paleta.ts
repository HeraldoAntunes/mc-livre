// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// paleta de funções. Os botões moram em paleta.json (fonte única; o motor confere cada um em
// motor/tests/test_paleta.py). Aqui ficam só as regras puras: o estado da paleta (aberta, presa ou solta, posição,
// grupos recolhidos), guardado entre uma sessão e outra, e o agrupamento das unidades por grandeza.
// Testes: testes/paleta.test.mjs.
import { t, tPaleta } from './textos.ts';
import { comPonto } from './naTela.ts';
import nomesEmPortugues from '../../idiomas/pt-BR/paleta.json' with { type: 'json' };

export interface Botao {
  id: string; rotulo: string; latex: string; exemplo: string; dica?: string; icone?: string; grandeza?: string;
  emBreve?: boolean; // desligado até o motor aceitar
  comando?: string;  // roda um comando da janela em vez de inserir (abrir o quadro de constantes, inserir gráfico)
}
export interface Grupo { id: string; nome: string; botoes: Botao[] }

const CHAVE_DA_GRANDEZA = new Map(Object.entries(nomesEmPortugues).filter(([k]) => k.startsWith('grandeza.')).map(([k, v]) => [v, k]));

/** As teclas do decimal e do separador mostram o sinal do idioma. */
const ROTULO_DO_SINAL: Record<string, string> = comPonto() ? { virgula: '.', pontovirgula: ',', faixa_passo: 'a,s..b' } : {};

/** Os grupos com nome, rótulo, dica e grandeza do catálogo. O que não está nele é símbolo ou número, igual em todo idioma. */
export function comTextos(grupos: Grupo[]): Grupo[] {
  const ou = (chave: string | undefined, original: string) => (chave && tPaleta.tem(chave) ? tPaleta(chave) : original);
  return grupos.map((g) => ({ ...g, nome: ou(`grupo.${g.id}`, g.nome), botoes: g.botoes.map((b) => ({ ...b,
    rotulo: ROTULO_DO_SINAL[b.id] ?? ou(`${g.id}.${b.id}.rotulo`, b.rotulo),
    ...(b.dica !== undefined ? { dica: ou(`${g.id}.${b.id}.dica`, b.dica) } : {}),
    ...(b.grandeza !== undefined ? { grandeza: ou(CHAVE_DA_GRANDEZA.get(b.grandeza), b.grandeza) } : {}) })) }));
}

export interface EstadoPaleta { aberta: boolean; presa: boolean; x: number; y: number; recolhidos: string[] }
// de fábrica a paleta já vem aberta e presa ao lado da folha. A chave mudou para que o "fechada"
// gravado sozinho pela versão anterior (que abria fechada) não esconda a paleta de quem nunca a abriu.
export const ESTADO_INICIAL: EstadoPaleta = { aberta: true, presa: true, x: 80, y: 120, recolhidos: [] };
export const CHAVE = 'mclivre.paleta.r41';

/** Lê o estado guardado; qualquer coisa estranha volta ao de fábrica, campo a campo. */
export function lerEstado(texto: string | null): EstadoPaleta {
  let d: any = {};
  try { d = JSON.parse(texto ?? '{}') ?? {}; } catch { d = {}; }
  const num = (v: unknown, padrao: number) => (typeof v === 'number' && isFinite(v) ? Math.min(5000, Math.max(0, v)) : padrao);
  return {
    aberta: typeof d.aberta === 'boolean' ? d.aberta : ESTADO_INICIAL.aberta,
    presa: typeof d.presa === 'boolean' ? d.presa : ESTADO_INICIAL.presa,
    x: num(d.x, ESTADO_INICIAL.x),
    y: num(d.y, ESTADO_INICIAL.y),
    recolhidos: Array.isArray(d.recolhidos) ? d.recolhidos.filter((r: unknown) => typeof r === 'string').slice(0, 20) : [],
  };
}

export function alternarGrupo(e: EstadoPaleta, grupo: string): EstadoPaleta {
  const recolhidos = e.recolhidos.includes(grupo) ? e.recolhidos.filter((g) => g !== grupo) : [...e.recolhidos, grupo];
  return { ...e, recolhidos };
}

/** A janela solta não sai da tela: a posição fica dentro da área visível (com o título à mostra). */
export function dentroDaTela(x: number, y: number, largura: number, altura: number, larguraPaleta = 220): [number, number] {
  return [Math.min(Math.max(0, x), Math.max(0, largura - larguraPaleta)), Math.min(Math.max(0, y), Math.max(0, altura - 40))];
}

// Prova no PC: no modo projetor, numa janela de 1100 px, a folha ampliada mais a paleta presa não cabiam
// lado a lado, e a paleta saía pela direita. Quando não cabe, a paleta presa encosta na borda direita da janela,
// recolhida numa aba; um clique abre por cima da folha, com rolagem própria.
export const LARGURA_PALETA_MM = 62; // .paleta em folha/Paleta.svelte
export const VAO_MM = 4;             // .area { gap } em folha/Folha.svelte
export const PX_POR_MM = 96 / 25.4;
export const FOLGA_PX = 56;          // o recuo da folha (1 rem de cada lado) e a barra de rolagem

/** A página (na largura do papel, em mm, já com o zoom) e a paleta presa cabem lado a lado na janela? */
export function cabeAoLado(larguraJanelaPx: number, larguraPaginaMm: number, zoom: number): boolean {
  const precisa = (larguraPaginaMm * zoom + VAO_MM + LARGURA_PALETA_MM) * PX_POR_MM + FOLGA_PX;
  return larguraJanelaPx >= precisa;
}

/** Botões de um grupo divididos em linhas por grandeza (só as unidades têm grandeza; os outros ficam numa linha). */
export function porGrandeza(g: Grupo): { grandeza: string; botoes: Botao[] }[] {
  const saida: { grandeza: string; botoes: Botao[] }[] = [];
  for (const b of g.botoes) {
    const nome = b.grandeza ?? '';
    const ultimo = saida[saida.length - 1];
    if (ultimo && ultimo.grandeza === nome) ultimo.botoes.push(b);
    else saida.push({ grandeza: nome, botoes: [b] });
  }
  return saida;
}

export function dicaDo(b: Botao): string {
  const dica = b.dica ?? (b.grandeza ? t('paleta.unidade', { rotulo: b.rotulo, grandeza: b.grandeza }) : b.rotulo);
  return b.emBreve ? `${dica} (${MOTIVO_EM_BREVE})` : dica;
}

// ---- Para onde vai o botão da paleta (retorno de, print 14) ----
// (a) fórmula em edição: no cursor dela; (b) ponto de inserção ativo: fórmula nova ali; (c) uma fórmula selecionada,
// sem edição: entra nela e insere no fim; (d) nada disso: fórmula nova no próximo lugar livre, abaixo da última região.
export type DestinoPaleta =
  | { caso: 'a' }
  | { caso: 'b' }
  | { caso: 'c'; id: string }
  | { caso: 'd' };

export function destinoDaPaleta(e: {
  formulaEmEdicao: boolean;      // o foco está num editor de fórmula (ou a região em edição é uma fórmula)
  ponto: boolean;                // há ponto de inserção na folha
  selecao: { id: string; tipo: string }[];
}): DestinoPaleta {
  if (e.formulaEmEdicao) return { caso: 'a' };
  if (e.ponto) return { caso: 'b' };
  if (e.selecao.length === 1 && e.selecao[0].tipo === 'formula') return { caso: 'c', id: e.selecao[0].id };
  return { caso: 'd' };
}

/** O que diz o botão apagado: por que ainda não funciona. */
export const MOTIVO_EM_BREVE = t('paleta.breve_calculo_ainda_aceita_sinal');

// ---- a paleta em abas (estilo Profissional) ----
// As mesmas entradas, os mesmos 17 grupos, agrupados por categoria numa aba cada. Nada sai: o teste confere que todo
// grupo de paleta.json está em exatamente uma aba. No nível Básico, aba sem grupo nenhum some.
export interface AbaDaPaleta { id: string; nome: string; grupos: string[] }
export const ABAS_PALETA: readonly AbaDaPaleta[] = [
  { id: 'geral', nome: t('paleta.geral'), grupos: ['teclado', 'operadores', 'comparacoes', 'faixas', 'texto'] },
  { id: 'funcoes', nome: t('paleta.funcoes'), grupos: ['funcoes', 'estatistica', 'simbolico', 'sistemas', 'programacao'] },
  { id: 'letras', nome: t('paleta.letras_constantes'), grupos: ['gregas', 'gregas_maiusculas', 'constantes'] },
  { id: 'unidades', nome: t('paleta.unidades'), grupos: ['unidades'] },
  { id: 'matrizes', nome: t('paleta.matrizes_complexos'), grupos: ['matrizes', 'complexos'] },
  { id: 'graficos', nome: t('paleta.graficos'), grupos: ['graficos'] },
];

/** As abas com os grupos (já filtrados pelo nível) de cada uma; aba vazia sai. */
export function abasComGrupos(grupos: Grupo[]): { aba: AbaDaPaleta; grupos: Grupo[] }[] {
  const porId = new Map(grupos.map((g) => [g.id, g]));
  return ABAS_PALETA.map((aba) => ({ aba, grupos: aba.grupos.map((id) => porId.get(id)).filter((g): g is Grupo => !!g) }))
    .filter((a) => a.grupos.length);
}
