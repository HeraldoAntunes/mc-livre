// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Falta para a 1.0, o quadro do painel do gráfico (RegiaoFolha.svelte): perto do fim da página ou da janela, ele
// abria para baixo e saía da área visível. Agora abre do lado que cabe (abaixo de preferência, senão acima, senão do
// lado com mais espaço, e a folha rola até ele). Regra pura, em px da tela; testes em testes/painel-grafico.test.mjs.

export type LadoDoPainel = 'abaixo' | 'acima';

export interface Caixa { top: number; bottom: number }

/** Para que lado o quadro abre: `grafico` é a caixa do gráfico; `limite` é a área visível (a parte da página que está
 *  dentro da janela); `altura`, a altura do quadro. */
export function ladoDoPainel(grafico: Caixa, limite: Caixa, altura: number): LadoDoPainel {
  const embaixo = limite.bottom - grafico.bottom;
  const emcima = grafico.top - limite.top;
  if (altura <= embaixo) return 'abaixo';
  if (altura <= emcima) return 'acima';
  return emcima > embaixo ? 'acima' : 'abaixo';
}

/** A área visível para o quadro: a página cortada pela janela. */
export function areaVisivel(pagina: Caixa, alturaJanela: number): Caixa {
  return { top: Math.max(0, pagina.top), bottom: Math.min(alturaJanela, pagina.bottom) };
}
