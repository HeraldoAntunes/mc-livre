// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// a ligação da página com o cálculo. Funções puras (testadas em testes/folha.test.mjs) e a chamada à janela.
// A página não traduz nada: manda o LaTeX do editor e a posição de cada linha; o motor devolve o resultado, também
// em LaTeX.

import { t } from './textos.ts';
import { numeroEscrito, comPonto } from './naTela.ts';
import { textoDoErro } from './erroSistema.ts';
import { codigos, erroDoPedido, REGIOES_DEMAIS } from './mensagens.ts';
export { aviso } from './mensagens.ts';

export interface Regiao {
  id: string; pagina?: number; x: number; y: number; latex?: string; grafico?: string;
  // (FORMATO 3.1): as escolhas próprias da região
  casas?: number; notacao?: string; substituir?: boolean; desligada?: boolean; complexo?: string; angulo?: string;
  simbolico?: string; // `decimal` mostra o → em decimal
}
/** As escolhas da folha (cabeçalho do .mcl), no campo `folha` do pedido. */
export interface OpcoesDaFolha { casas?: number; notacao?: string; substituir?: boolean; complexo?: string; angulo?: string }
export interface Bloco {
  selo?: string;
  unidades_sob_fracao?: number[]; // índices entre as medidas com colchetes, no denominador com numerador adimensional
  id: string; tipo: string; valor: string | null; valor_latex: string | null; aviso: string | null; erro: string | null;
  constantes?: string[] | null;
  lido?: { de: string; latex: string } | null; // o texto que o motor não lia, corrigido (folha/textoCru.ts)
  grafico?: any;
  latex_substituida?: string | null; // a expressão com os valores no lugar das variáveis
  substituir?: boolean;              // a escolha da região ou da folha, já resolvida pelo motor
  // (FORMATO 3.4 a 3.7): o tipo do valor e o que a tela desenha (folha/resultado.ts)
  nome?: string | null; tipo_valor?: string | null; dimensao?: number[] | null; partes?: number[] | null;
  mais_menos?: boolean; valores_latex?: string[] | null;
  tabela?: { linhas: number; colunas: { titulo?: string; titulo_latex?: string; unidade?: string | null; valores?: string[]; valores_latex?: string[] }[] } | null;
}

export interface Constante {
  nome: string; latex: string; descricao: string; unidade: string;
  area?: string; fonte?: string; valor_latex?: string | null; // quadro de constantes
  // achado 20: exata, medida, nominal ou convenção; a incerteza padrão (em SI) e a relativa só nas medidas
  natureza?: string; incerteza?: string; incerteza_relativa?: string;
}

const SOBRESCRITO: Record<string, string> = { '-': '⁻', '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹' };

/** "2.2e-05" -> "2,2 × 10⁻⁵"; sem expoente, só a vírgula. */
export function numeroBr(texto: string): string {
  const m = /^([-\d.]+)(?:e([+-]?)0*(\d+))?$/.exec(texto.trim());
  if (!m) return texto;
  const base = numeroEscrito(m[1].replace('.', ','));
  if (!m[3]) return base;
  const exp = (m[2] === '-' ? '-' : '') + m[3];
  return `${base} × 10${[...exp].map((c) => SOBRESCRITO[c]).join('')}`;
}

/** A linha da incerteza no cartão da constante medida (achado 20): só informa, a conta usa o valor central. */
export function textoDaIncerteza(c: Constante): string {
  if (c.natureza !== 'medida' || !c.incerteza_relativa) return '';
  return t('constante.incerteza_relativa', { incerteza: numeroBr(c.incerteza_relativa) });
}

/** Resposta do motor -> resultado por linha. Resposta de um pedido antigo (seq menor que o último) é ignorada. */
export function lerResposta(resposta: any): Record<string, Bloco> {
  const saida: Record<string, Bloco> = {};
  // texto(2,5 [m]; 2) sai "2.50 m" onde o decimal é o ponto. O valor que o motor compara é sempre o da vírgula
  for (const b of resposta?.resultado?.blocos ?? []) saida[b.id] = b.texto_com_ponto && comPonto() ? { ...b, valor: b.texto_com_ponto[0], valor_latex: b.texto_com_ponto[1] } : b;
  return saida;
}

/** O professor cancelou o cálculo (achado 14): nenhum resultado daquela conta vale. */
export class CalculoCancelado extends Error {
  constructor() { super(t('folha.calculo_cancelado')); this.name = 'CalculoCancelado'; }
}

/** reauditoria, achado 7: o motor recusou o pedido inteiro ({"erro_arquivo"}: regiões demais, id repetido). Não há
 *  resultado nenhum, e isso nunca vale como cálculo em dia: a tela mostra o erro, e copiar, PDF e imprimir recusam. O
 *  erro de uma fórmula é outra coisa: vem no bloco dela, dentro do resultado. */
export class ErroDoMotor extends Error {
  constructor(mensagem: string) { super(mensagem); this.name = 'ErroDoMotor'; }
}

/** Prova da rc.1 na VM, achado 4: o motor recusa mais de LIMITE_REGIOES regiões ("regiões demais (o limite é
 *  10.000)", motor/mc_motor/cli.py). O aviso diz isso e o limite, e não "regiões inválidas". */
export const LIMITE_REGIOES = 10_000;
export const AVISO_REGIOES_DEMAIS = t('folha.memorial_regioes_demais_exportar_limite');
export const AVISO_REGIOES_DEMAIS_CALCULO = t('folha.memorial_regioes_demais_calcular_limite');
export class RegioesDemais extends ErroDoMotor {
  constructor(mensagem = AVISO_REGIOES_DEMAIS) { super(mensagem); this.name = 'RegioesDemais'; }
}

/** O aviso de uma saída (PDF, imagem, cópia, impressão) que falhou: regiões demais diz o limite sem prefixo. */
export function avisoDeSaida(prefixo: string, e: unknown): string {
  return e instanceof RegioesDemais ? `${e.message}.` : `${prefixo}: ${textoDoErro(e)}`;
}

let contasNoMotor = 0; // pedidos de cálculo que ainda esperam resposta (da tela e de outras folhas)

export async function calcular(regioes: Regiao[], folha: OpcoesDaFolha = {}): Promise<any> {
  const tauri = (globalThis as any).__TAURI_INTERNALS__;
  if (!tauri) throw new Error(t('folha.fora_janela_mc_livre_calculo'));
  let resposta: any;
  contasNoMotor++;
  try { resposta = await tauri.invoke('calcular_latex', { regioes, folha }); } finally { contasNoMotor--; }
  if (resposta?.cancelado === true) throw new CalculoCancelado();
  if (!resposta || typeof resposta !== 'object') throw new ErroDoMotor(t('folha.nao_motor_respondeu_calculo'));
  if (resposta.erro_arquivo !== undefined && resposta.erro_arquivo !== null) {
    if (codigos(resposta.erro_arquivo_partes).includes(REGIOES_DEMAIS) || String(resposta.erro_arquivo).startsWith('regiões demais')) throw new RegioesDemais(AVISO_REGIOES_DEMAIS_CALCULO);
    throw new ErroDoMotor(t('folha.motor_recusou_calculo', { motivo: erroDoPedido(resposta) || t('folha.sem_motivo') }));
  }
  // auditoria 3, achado 8: só vale com a lista de blocos (vazia é a folha vazia); sem ela, nada de cálculo em dia
  if (!Array.isArray(resposta.resultado?.blocos)) throw new ErroDoMotor(t('folha.motor_respondeu_sem_resultados'));
  return resposta;
}

/** Botão "Cancelar" do cálculo longo: o motor encerra o trabalhador da conta em andamento e continua aberto. */
export async function cancelarCalculo(): Promise<boolean> {
  const tauri = (globalThis as any).__TAURI_INTERNALS__;
  if (!tauri) return false;
  return Boolean(await tauri.invoke('cancelar_calculo'));
}

/** Opção D: o cálculo da folha da tela. Uma edição nova durante uma conta lenta (a serra leva os 25 s
 *  do orçamento) cancela a conta em andamento pelo mesmo caminho do botão "Cancelar" e pede a folha nova; sem isso,
 *  o pedido novo esperava a trava do motor e a tela ficava uns 20 s sem resultado novo. O pedido de mesma chave (a
 *  mesma folha: Recalcular, cálculo em dia do PDF) não cancela. Só cancela quando todas as contas no motor são da
 *  tela: a conta de outra folha (aula, papel, agente) nunca é cancelada por uma edição. Quem descarta o resultado
 *  velho é quem chama (o `pedido` do recalcular): a conta cancelada responde "cancelado" e é tida como superada. */
export class ContaDaTela {
  private chave: string | null = null; // a folha da última conta da tela que ainda não respondeu
  private noMotor = 0;
  private vez = 0;

  async calcular(chave: string, regioes: Regiao[], folha: OpcoesDaFolha = {}): Promise<any> {
    if (this.chave !== null && this.chave !== chave && this.noMotor > 0 && this.noMotor === contasNoMotor) {
      try { await cancelarCalculo(); } catch { /* a conta já terminou */ }
    }
    const minha = ++this.vez;
    this.chave = chave;
    this.noMotor++;
    try {
      return await calcular(regioes, folha);
    } finally {
      this.noMotor--;
      if (minha === this.vez) this.chave = null;
    }
  }
}

/** Botão "simplificar" (Ctrl+Shift+M): devolve o LaTeX simplificado ou lança o erro do motor. */
export async function simplificar(latex: string, folha: string[] = []): Promise<string> {
  const tauri = (globalThis as any).__TAURI_INTERNALS__;
  if (!tauri) throw new Error(t('folha.fora_janela_mc_livre_calculo'));
  const r = await tauri.invoke('simplificar', { latex, folha });
  if (r.erro) throw new Error(erroDoPedido(r, 'erro'));
  return r.resultado.latex;
}

// ---------- arquivo ----------

function janela(): any {
  const tauri = (globalThis as any).__TAURI_INTERNALS__;
  if (!tauri) throw new Error(t('folha.fora_janela_mc_livre_arquivo'));
  return tauri;
}

/** Folha do arquivo -> texto .mcl canônico (o motor escreve). */
export async function paraTexto(arquivo: Record<string, unknown>): Promise<string> {
  const r = await janela().invoke('folha_para_texto', { folha: arquivo });
  if (r.erro_arquivo) throw new Error(erroDoPedido(r));
  return r.texto;
}

/** Texto .mcl -> folha do arquivo (o motor lê). */
export async function deTexto(texto: string): Promise<any> {
  const r = await janela().invoke('texto_para_folha', { texto });
  if (r.erro_arquivo) throw new Error(erroDoPedido(r));
  return r.folha;
}

/** A marca do memorial que ainda não tem arquivo. Vai na cópia de recuperação, então não muda com o idioma; o que se lê é nomeNaTela. */
export const SEM_NOME = 'sem nome';
export function nomeNaTela(nome: string): string { return nome === SEM_NOME ? t('folha.sem_nome') : nome; }

/** o nome do arquivo na barra de título da janela (fora da janela, só no título da página). */
export async function mudarTitulo(arquivo: string): Promise<void> {
  const nome = arquivo && arquivo !== SEM_NOME ? arquivo : '';
  document.title = nome ? `${nome} · MC Livre` : 'MC Livre';
  try { await janela().invoke('titulo', { arquivo: nome }); } catch { /* fora da janela */ }
}

/** Cópia de recuperação de um documento da sessão (folha/documento.ts; janela/src/recuperacao.rs). */
export async function gravarRecuperacao(doc: string, nome: string, texto: string): Promise<void> { await janela().invoke('gravar_recuperacao', { doc, nome, texto }); }
/** As cópias guardadas, da mais nova para a mais velha ({ doc, nome, texto }). */
export async function lerRecuperacao(): Promise<unknown> { return janela().invoke('ler_recuperacao'); }
export async function descartarRecuperacao(doc: string): Promise<void> { await janela().invoke('descartar_recuperacao', { doc }); }

/** Texto .mcl -> folha e a marca de somente leitura do motor (arquivo de uma versão mais nova do formato). */
export async function deTextoComMarca(texto: string): Promise<{ folha: any; resposta: any }> {
  const r = await janela().invoke('texto_para_folha', { texto });
  if (r.erro_arquivo) throw new Error(erroDoPedido(r));
  return { folha: r.folha, resposta: r };
}

/** catálogo do autocompletar (unidades, funções e constantes, do motor). */
export async function listarCatalogo(): Promise<any[]> {
  const r = await janela().invoke('listar_catalogo');
  return r.catalogo ?? [];
}

/** Ajuda → Funções prontas e Unidades, com a mesma lista que o agente recebe (listar_funcoes, listar_unidades). */
export async function listarAjuda(): Promise<{ funcoes: any; unidades: any }> {
  const r = await janela().invoke('listar_ajuda');
  return { funcoes: r.funcoes ?? { grupos: {} }, unidades: r.unidades ?? { unidades: [] } };
}

/** Constantes embutidas, para o menu Fórmula → Constantes. */
export async function listarConstantes(): Promise<Constante[]> {
  const r = await janela().invoke('listar_constantes');
  return r.constantes ?? [];
}

/** A marca discreta de "constante embutida" que a região mostra (vazia se não usou nenhuma). */
export function marcaDeConstantes(b: Bloco | undefined): string {
  return b?.constantes?.length ? t('folha.constante_embutida', { constantes: b.constantes.join(', ') }) : '';
}

/** PDF da folha pelo WebView2 (bytes do PDF). */
/** Cópia como imagem (prova no PC): o PNG (com os ppp) vai para a área de transferência pela janela, sem o
 *  WebView2 regravar. Devolve os ppp lidos de volta de lá; fora da janela, null (a página usa o navegador). */
export function naJanela(): boolean { return !!(globalThis as any).__TAURI_INTERNALS__; }
export async function copiarImagemPelaJanela(png: Uint8Array): Promise<{ ppp: number | null }> {
  return janela().invoke('copiar_imagem', png);
}

/** A mensagem depois de copiar: os ppp que a área de transferência guardou batem com os pedidos? */
export function avisoDaCopia(pedidos: number, lidos: number | null, n: number): string {
  if (lidos === pedidos) return t('imagem.copiada', { n, ppp: String(pedidos) });
  return lidos ? t('imagem.copiada_outro_ppp', { n, lidos: String(lidos), pedidos: String(pedidos) }) : t('imagem.copiada_sem_ppp', { n, pedidos: String(pedidos) });
}

export async function gerarPdf(larguraMm: number, alturaMm: number): Promise<ArrayBuffer> {
  return janela().invoke('gerar_pdf', { larguraMm, alturaMm });
}

/** Abre uma página do repositório no navegador do sistema (a janela só aceita endereços do próprio repositório). */
export async function abrirPagina(url: string): Promise<void> {
  await janela().invoke('abrir_pagina', { url });
}
