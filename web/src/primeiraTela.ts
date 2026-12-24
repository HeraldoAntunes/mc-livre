// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A folha é a primeira tela (1.0). A prova do editor da F1 só aparece para quem desenvolve, abrindo a página com
// "?prova-do-editor" no endereço (servidor do vite ou navegador de teste); a janela do programa nunca põe isso.

export type Tela = "folha" | "prova";

export const PARAMETRO_PROVA = "prova-do-editor";

export function telaInicial(busca: string | undefined): Tela {
  if (!busca) return "folha";
  return new URLSearchParams(busca).has(PARAMETRO_PROVA) ? "prova" : "folha";
}
