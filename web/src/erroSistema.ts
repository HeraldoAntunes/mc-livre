// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Erro do sistema dito com as nossas palavras (prova da rc.1 na VM, achado 3: a pergunta do fechar mostrava "Acesso
// negado. (os error 5)"). A janela manda a frase em pt-BR e, depois de MARCA_DETALHE, o texto e o código do Windows
// (janela/src/erro_sistema.rs). Aqui a frase vai para a tela e o detalhe fica à parte, para um detalhe recolhido.
// Uma mensagem que ainda chegue com "(os error N)" ganha a frase pelo mesmo código.
// Testes: testes/erro-sistema.test.mjs.

/** O mesmo texto de janela/src/erro_sistema.rs. */
export const MARCA_DETALHE = "\n[detalhe] ";

/** Frases pelo código do Windows (as mesmas da janela, sem saber se era gravar ou ler). */
const FRASES: Record<number, string> = {
  5: "o Windows negou o acesso",
  2: "o arquivo ou a pasta não existe mais", 3: "o arquivo ou a pasta não existe mais",
  32: "o arquivo está aberto em outro programa", 33: "o arquivo está aberto em outro programa",
  1224: "o arquivo está aberto em outro programa",
  39: "o disco está cheio", 112: "o disco está cheio",
  19: "o disco está protegido contra gravação", 21: "o disco não está pronto",
  80: "já existe um arquivo com esse nome", 183: "já existe um arquivo com esse nome",
  111: "o caminho é longo demais", 206: "o caminho é longo demais",
  123: "o nome tem caracteres que o Windows não aceita",
  109: "a ligação com o outro programa fechou", 232: "a ligação com o outro programa fechou",
  233: "a ligação com o outro programa fechou",
  225: "o antivírus bloqueou o arquivo", 1260: "uma regra do Windows bloqueou o programa",
  53: "a pasta de rede não respondeu", 64: "a pasta de rede não respondeu", 67: "a pasta de rede não respondeu",
  1231: "a pasta de rede não respondeu",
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
    const doisPontos = antes.lastIndexOf(": ");
    const nosso = doisPontos >= 0 ? antes.slice(0, doisPontos + 2) : "";
    return { texto: nosso + (FRASES[codigo] ?? "o Windows recusou a operação"),
      detalhe: `código ${codigo} do Windows: ${antes.slice(nosso.length).trim()}` };
  }
  return { texto: msg, detalhe: "" };
}

/** Só a frase, para a linha de situação e os avisos curtos. */
export function textoDoErro(e: unknown): string {
  return separarErro(e).texto;
}
