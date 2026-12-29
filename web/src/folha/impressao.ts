// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// impressão e PDF. O tamanho do papel vem da folha. O cabeçalho e o rodapé saem em texto (o PDF
// fica pesquisável): desde o são os editáveis de folha/cabecalho.ts, desenhados na própria
// página da tela, que a impressão e o PDF imprimem. Funções puras, testadas em testes/impressao.test.mjs.
import { t } from '../textos.ts';
import { dataNoIdioma } from '../idioma.ts';

/** Regra @page do papel da folha (tamanho exato, sem margem: as margens são as da folha). */
export function regraDePagina(larguraMm: number, alturaMm: number): string {
  return `@page { size: ${larguraMm}mm ${alturaMm}mm; margin: 0; }`;
}

/** A data do campo {data}, no idioma da tela: 15/12/2031 em português, 15 Dec 2031 em inglês. */
export function dataBr(d: Date): string { return dataNoIdioma(d, t.idioma); }

/** Páginas que vão para o papel: todas até a última com conteúdo (a página em branco do fim fica de fora). */
export function paginasImpressas(paginasComConteudo: number): number {
  return Math.max(1, paginasComConteudo);
}

/** Nome sugerido para o PDF, sem os sinais que o Windows recusa. */
export function nomeDoPdf(titulo: string | undefined, arquivo: string): string {
  const base = (titulo || arquivo.replace(/\.mcl$/i, '') || 'memorial').replace(/[\\/:*?"<>|]/g, '_').trim() || 'memorial';
  return `${base}.pdf`;
}

/** O editor de fórmulas só redesenha no quadro seguinte ao da troca: medir antes disso dá o tamanho do desenho velho. Com a janela
 *  coberta o navegador não faz quadros, e aí o prazo solta a espera. */
export function desenhado(prazo = 1000): Promise<void> {
  return new Promise((ok) => {
    setTimeout(ok, prazo);
    requestAnimationFrame(() => requestAnimationFrame(() => ok()));
  });
}

/** A página e a caixa já incluem o mesmo zoom. Só o CSS de impressão usa a redução.
 * A caixa inclui resultado, unidade, legenda e avisos. Abaixo de 40% pedir outra disposição.
 * Quem cabe no papel fica como está. Quem passa dele é reduzido até a margem da folha (`margem`, em partes da página);
 * se isso pedir menos de 40%, até onde couber no papel. */
export async function ajustarFormulasNoPapel<T>(paginas: HTMLElement[], fazer: () => Promise<T> | T,
  margem: { lateral: number; base: number } = { lateral: 0, base: 0 }): Promise<T> {
  const ajustes = new Map<HTMLElement, number>();
  for (const [i, pagina] of paginas.entries()) {
    if (!pagina) continue;
    const papel = pagina.getBoundingClientRect();
    const folga = papel.width / 200;
    for (const linha of pagina.querySelectorAll('.linha-formula')) {
      const regiao = linha.parentElement!;
      const caixa = regiao.getBoundingClientRect();
      if (!caixa.width || !caixa.height) continue;
      const fator = Math.min((papel.right - caixa.left - folga) / caixa.width,
        (papel.bottom - caixa.top - folga) / caixa.height);
      if (fator < 0.4) {
        throw new Error(t('papel.pagina_formula_cabe_mova_divida', { i: i + 1, id: regiao.dataset.id }));
      }
      if (fator >= 1) continue;
      const ateMargem = (sobra: number, tamanho: number, parte: number) => sobra < tamanho ? (sobra + folga - parte) / tamanho : 1;
      const comMargem = Math.min(ateMargem(papel.right - caixa.left - folga, caixa.width, Math.max(folga, papel.width * margem.lateral)),
        ateMargem(papel.bottom - caixa.top - folga, caixa.height, Math.max(folga, papel.height * margem.base || 0)));
      ajustes.set(regiao, Math.max(Math.min(fator, comMargem), 0.4));
    }
  }
  try {
    for (const [r, fator] of ajustes) {
      // O zoom do papel reduz também a caixa. Compensar a posição absoluta em milímetros.
      r.style.setProperty('--papel-x', r.style.left);
      r.style.setProperty('--papel-y', r.style.top);
      r.style.setProperty('--escala-papel', String(fator));
    }
    return await fazer();
  } finally {
    for (const r of ajustes.keys()) {
      for (const nome of ['--papel-x', '--papel-y', '--escala-papel']) r.style.removeProperty(nome);
    }
  }
}
