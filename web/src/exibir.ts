// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Exibir → Modo projetor. Uma classe no <html> (estilo em global.css: letra maior na interface,
// contraste alto, sem sombras nem animações) e a folha ampliada pelo zoom de sempre (as medidas das regiões não
// mudam, então o arquivo e as páginas ficam iguais). Testes: testes/exibir.test.mjs.
// o comando virou o Modo aula (folha/aula.ts), que começa sempre fora; a classe continua daqui. A chave lembrada
// do projetor de antes não liga mais nada: só conta como preferência antiga na escolha do estilo de fábrica.

export const CHAVE_PROJETOR = 'mclivre.projetor';
export const CLASSE_PROJETOR = 'projetor';
/** O zoom mínimo da folha no modo projetor. */
export const ZOOM_PROJETOR = 1.3;

export function lerProjetor(texto: string | null): boolean {
  return texto === 'sim';
}

export function gravarProjetor(ligado: boolean): string {
  return ligado ? 'sim' : 'nao';
}

/** O zoom ao ligar o modo projetor (nunca diminui o que o professor já ampliou); ao desligar, volta ao de antes. */
export function zoomDoProjetor(ligado: boolean, zoomAtual: number, zoomAntes: number | null): number {
  return ligado ? Math.max(zoomAtual, ZOOM_PROJETOR) : (zoomAntes ?? zoomAtual);
}

/** Liga ou desliga a classe no documento (fora do navegador, não faz nada). */
export function aplicarProjetor(ligado: boolean, raiz: { classList: { toggle: (c: string, f: boolean) => void } } | undefined =
  globalThis.document?.documentElement): void {
  raiz?.classList.toggle(CLASSE_PROJETOR, ligado);
}
