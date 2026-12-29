// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A troca de documento e a cópia de recuperação (auditoria B01 e B05). Regras puras, testadas em
// testes/documento.test.mjs; a folha (Folha.svelte) liga estas peças à tela e à janela.
//
// Cada documento aberto na sessão (abrir, novo, recuperar) ganha um identificador próprio: a cópia de recuperação de
// A nunca é sobrescrita pela de B. As gravações passam por uma fila em série: uma resposta tardia nunca passa por cima
// de uma cópia mais nova, nem recria uma cópia já descartada.

/** Espera entre a última mudança e a gravação da cópia (curta: o que se perde numa queda é no máximo isto). */
import { t } from '../textos.ts';
import { separarErro } from '../erroSistema.ts';
import { SEM_NOME } from '../folha.ts';
import { dizer } from '../mensagens.ts';
export const ESPERA_RECUPERACAO_MS = 300;
/** Prazo da página para guardar a cópia quando a janela fecha. Passou dele ou a cópia falhou: a página pergunta se
 *  sai mesmo assim (reauditoria, achado 4); a janela só fecha sozinha se a página não responder ao aviso de fechar. */
export const PRAZO_FECHAR_MS = 3000;
/** Depois do prazo de fechar, por quanto tempo um pedido de salvar ainda espera a fórmula receber as teclas. A barra diz
 *  que a gravação está pendente, e nada é gravado antes de a edição entrar na folha. */
export const PRAZO_GRAVAR_MS = 30000;

/** Identificador de um documento da sessão: letras minúsculas, algarismos e hífen (a janela confere o mesmo). */
export function novoDocId(agora: number = Date.now(), sorte: () => number = Math.random): string {
  return `d${agora.toString(36)}-${Math.floor(sorte() * 36 ** 6).toString(36).padStart(6, '0')}`;
}

export function docIdValido(doc: unknown): doc is string {
  return typeof doc === 'string' && /^[a-z0-9-]{1,40}$/.test(doc);
}

/** O aviso de um arquivo aberto só para leitura (versão do formato mais nova que a deste programa). */
export const AVISO_SOMENTE_LEITURA = t('documento.arquivo_versao_nova_mc_livre');

/** A marca de somente leitura que o motor devolve ao abrir (motor/mc_motor/formato.py: `somente_leitura: true` e
 *  `motivo_somente_leitura` na folha; também aceita a marca na resposta), ou null. O texto vai para o aviso. */
export function marcaSomenteLeitura(resposta: any): string | null {
  const noIdioma = Array.isArray(resposta?.motivo_partes) ? dizer(resposta.motivo_partes).trim() : ''; // com o código, no idioma da tela
  for (const onde of [resposta, resposta?.folha]) {
    const m = onde?.somente_leitura;
    const motivo = noIdioma || (typeof onde?.motivo_somente_leitura === 'string' && onde.motivo_somente_leitura.trim()
      ? onde.motivo_somente_leitura.trim() : null);
    if (m === true) return motivo ? motivo.charAt(0).toUpperCase() + motivo.slice(1) + (/[.!。]$/.test(motivo) ? '' : /[。，：；]/.test(motivo) ? '。' : '.') : AVISO_SOMENTE_LEITURA;
    if (typeof m === 'string' && m.trim()) return m.trim();
    if (m && typeof m === 'object') return typeof m.motivo === 'string' && m.motivo.trim() ? m.motivo.trim() : AVISO_SOMENTE_LEITURA;
  }
  return null;
}

/** O que a janela faz com as cópias (janela/src/recuperacao.rs). */
export interface Gravador {
  gravar(doc: string, nome: string, texto: string): Promise<void>;
  descartar(doc: string): Promise<void>;
}

/** A fila das cópias de recuperação. `revisao` sobe a cada mudança da folha. */
export class Recuperacao {
  private fila: Promise<void> = Promise.resolve();
  private gravada = new Map<string, number>();   // doc -> revisão da cópia que está no disco
  private limite = new Map<string, number>();    // doc -> revisão até a qual a cópia foi descartada

  private g: Gravador;
  private falhou: (mensagem: string, detalhe: string) => void;

  constructor(g: Gravador, falhou: (mensagem: string, detalhe: string) => void = () => {}) {
    this.g = g;
    this.falhou = falhou;
  }

  /** Grava a cópia do documento na revisão dada. `texto` é chamado na vez da gravação (a folha já capturada).
   *  A promessa falha quando a gravação falha (reauditoria, achado 4: quem fecha a janela precisa saber); o aviso aparece
   *  do mesmo jeito, e a fila segue para os próximos pedidos. */
  gravar(doc: string, nome: string, revisao: number, texto: () => Promise<string>): Promise<void> {
    return this.enfileirar(true, async () => {
      if (revisao <= (this.limite.get(doc) ?? -Infinity)) return;  // descartada depois do pedido (salvou, trocou)
      if (revisao <= (this.gravada.get(doc) ?? -Infinity)) return;  // já há uma cópia igual ou mais nova
      const t = await texto();
      if (revisao <= (this.limite.get(doc) ?? -Infinity)) return;
      await this.g.gravar(doc, nome, t);
      this.gravada.set(doc, revisao);
    });
  }

  /** Tira a cópia do documento: tudo até `revisao` está salvo ou foi descartado pelo professor. Uma cópia mais nova
   *  que já está no disco fica (a edição feita depois de mandar salvar não se perde). */
  descartar(doc: string, revisao: number): Promise<void> {
    this.limite.set(doc, Math.max(revisao, this.limite.get(doc) ?? -Infinity));
    return this.enfileirar(false, async () => {
      if ((this.gravada.get(doc) ?? -Infinity) > revisao) return;
      await this.g.descartar(doc);
      this.gravada.delete(doc);
    });
  }

  /** Espera tudo o que já foi pedido. */
  esperar(): Promise<void> { return this.fila; }

  /** `repassar`: a promessa devolvida falha junto com a tarefa (a fila em si nunca fica falhada). */
  private enfileirar(repassar: boolean, fazer: () => Promise<void>): Promise<void> {
    const vez = this.fila.then(fazer);
    this.fila = vez.catch((e) => {
      // prova da rc.1, achado 3: a frase é nossa; o texto e o código do Windows vão no detalhe
      const { texto, detalhe } = separarErro(e);
      this.falhou(t('documento.nao_consegui_gravar_copia_recuperacao', { texto }), detalhe);
    });
    return repassar ? vez : this.fila;
  }
}

/** Espera uma promessa até o prazo: true se ela terminou bem; false se falhou ou se o prazo venceu. */
export function comPrazo(p: Promise<unknown>, ms: number): Promise<boolean> {
  return new Promise((ok) => {
    const t = setTimeout(() => ok(false), ms);
    p.then(() => { clearTimeout(t); ok(true); }, () => { clearTimeout(t); ok(false); });
  });
}

/** Uma cópia guardada que a janela oferece ao abrir. */
export interface CopiaGuardada { doc: string; nome: string; texto: string }

/** As cópias que a janela devolveu, conferidas (o formato antigo, um texto só, vira uma cópia sem nome). */
export function copiasGuardadas(r: unknown): CopiaGuardada[] {
  if (typeof r === 'string') return r ? [{ doc: 'antiga', nome: SEM_NOME, texto: r }] : [];
  if (!Array.isArray(r)) return [];
  return r.filter((c) => c && docIdValido(c.doc) && typeof c.texto === 'string' && c.texto)
    .map((c) => ({ doc: c.doc, nome: typeof c.nome === 'string' && c.nome.trim() ? c.nome.trim() : SEM_NOME, texto: c.texto }));
}

// ---- o estado do documento à vista (estilo Profissional) ----
// Lido do que os blocos B01, B02, B05 e B06 já guardam: revisão salva (mudança não salva), o cálculo em andamento
// (o mesmo `pedido` que o calculoEmDia espera) e a falha do motor ou do salvar. Ordem: erro, calculando, somente
// leitura, alterações pendentes, salvo. Cada estado tem um ícone e uma palavra (nunca só a cor).
export type EstadoDoDocumento = 'salvo' | 'pendente' | 'calculando' | 'erro' | 'leitura';
export const ROTULO_DO_ESTADO: Readonly<Record<EstadoDoDocumento, string>> = {
  salvo: t('documento.salvo'), pendente: t('documento.alteracoes_pendentes'), calculando: t('documento.calculando'), erro: t('documento.erro'), leitura: t('documento.somente_leitura'),
};
export const ICONE_DO_ESTADO: Readonly<Record<EstadoDoDocumento, string>> = {
  salvo: 'salvo', pendente: 'pendente', calculando: 'calculando', erro: 'erro', leitura: 'cadeado',
};

export function estadoDoDocumento(e: { somenteLeitura: boolean; naoSalva: boolean; calculando: boolean; erro: boolean }): EstadoDoDocumento {
  if (e.erro) return 'erro';
  if (e.calculando) return 'calculando';
  if (e.somenteLeitura) return 'leitura';
  return e.naoSalva ? 'pendente' : 'salvo';
}

/** O nome que a caixa de Salvar sugere: o do arquivo de onde veio a cópia recuperada; senão, o título da folha. */
export function nomeParaSalvar(titulo: string | undefined, doArquivo: string | null): string {
  return `${(doArquivo?.replace(/\.mcl$/i, '') || titulo || 'memorial').replace(/[\\/:*?"<>|]/g, '_')}.mcl`;
}
