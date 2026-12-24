// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// avisa a janela que a folha pintou a primeira vez, para a tela de abertura nativa
// (janela/src/abertura.rs) sair num fade. Dois quadros depois de montar: o primeiro monta, o segundo já está na tela.
// Fora da janela (navegador, testes), não faz nada. Testes: testes/abertura.test.mjs.

type Quadro = (f: () => void) => unknown;

export function avisarQuePintou(tauri: any = (globalThis as any).__TAURI_INTERNALS__,
  quadro: Quadro | undefined = (globalThis as any).requestAnimationFrame?.bind(globalThis)): boolean {
  if (!tauri?.invoke) return false;
  const avisar = () => { Promise.resolve(tauri.invoke('abertura_pronta')).catch(() => {}); };
  if (quadro) quadro(() => quadro(avisar));
  else avisar();
  return true;
}
