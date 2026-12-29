// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Erro do sistema dito com as nossas palavras (prova da rc.1 na VM, achado 3: a pergunta do fechar mostrava "Acesso
// negado. (os error 5)"). A janela manda a frase no idioma da tela e, depois de MARCA_DETALHE, o texto e o código do Windows
// (janela/src/erro_sistema.rs). Aqui a frase vai para a tela e o detalhe fica à parte, para um detalhe recolhido.
// Uma mensagem que ainda chegue com "(os error N)" ganha a frase pelo mesmo código.
// Testes: testes/erro-sistema.test.mjs.
import { t } from './textos.ts';

/** O mesmo texto de janela/src/erro_sistema.rs. */
export const MARCA_DETALHE = "\n[detalhe] ";

/** Frases pelo código do Windows (as mesmas da janela, sem saber se era gravar ou ler). */
const FRASES: Record<number, string> = {
  5: t('erro_do_windows.windows_negou_acesso'),
  2: t('erro_do_windows.arquivo_pasta_existe'), 3: t('erro_do_windows.arquivo_pasta_existe'),
  32: t('erro_do_windows.arquivo_aberto_outro_programa'), 33: t('erro_do_windows.arquivo_aberto_outro_programa'),
  1224: t('erro_do_windows.arquivo_aberto_outro_programa'),
  39: t('erro_do_windows.disco_cheio'), 112: t('erro_do_windows.disco_cheio'),
  19: t('erro_do_windows.disco_protegido_contra_gravacao'), 21: t('erro_do_windows.nao_disco_pronto'),
  80: t('erro_do_windows.existe_arquivo_esse_nome'), 183: t('erro_do_windows.existe_arquivo_esse_nome'),
  111: t('erro_do_windows.caminho_longo_demais'), 206: t('erro_do_windows.caminho_longo_demais'),
  123: t('erro_do_windows.nome_caracteres_windows_aceita'),
  109: t('erro_do_windows.ligacao_outro_programa_fechou'), 232: t('erro_do_windows.ligacao_outro_programa_fechou'),
  233: t('erro_do_windows.ligacao_outro_programa_fechou'),
  225: t('erro_do_windows.antivirus_bloqueou_arquivo'), 1260: t('erro_do_windows.regra_windows_bloqueou_programa'),
  53: t('erro_do_windows.pasta_rede_respondeu'), 64: t('erro_do_windows.pasta_rede_respondeu'), 67: t('erro_do_windows.pasta_rede_respondeu'),
  1231: t('erro_do_windows.pasta_rede_respondeu'),
};

const CODIGO_CRU = /\s*\(os error (\d+)\)\s*$/;

/** A frase para a tela e o detalhe técnico (vazio se não houver). */
export function separarErro(e: unknown): { texto: string; detalhe: string } {
  const msg = e instanceof Error ? e.message : String(e ?? "");
  const i = msg.indexOf(MARCA_DETALHE);
  if (i >= 0) return { texto: msg.slice(0, i), detalhe: msg.slice(i + MARCA_DETALHE.length) };
  // reserva: o texto cru do Windows que ainda escapar ("Acesso negado. (os error 5)")
  const m = CODIGO_CRU.exec(msg);
  if (m) {
    const codigo = Number(m[1]);
    // o texto do Windows fica no detalhe; o que veio antes dele (nosso, "não consegui gravar: ") fica na frase
    const antes = msg.slice(0, m.index);
    const nosso = /^[\s\S]*(: |：)/.exec(antes)?.[0] ?? ""; // o chinês usa os dois-pontos largos
    return { texto: nosso + (FRASES[codigo] ?? t('erro_do_windows.windows_recusou_operacao')),
      detalhe: t('erro_do_windows.codigo_windows', { codigo, n: antes.slice(nosso.length).trim() }) };
  }
  return { texto: msg, detalhe: "" };
}

/** Só a frase, para a linha de situação e os avisos curtos. */
export function textoDoErro(e: unknown): string {
  return separarErro(e).texto;
}
