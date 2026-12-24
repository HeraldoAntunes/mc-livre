// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O MathLive empilha as linhas de uma matriz sem folga: o denominador de uma linha encosta no numerador da linha de baixo.
// Na montagem, a linha que desce mais do que uma linha de números (fração, matriz dentro de matriz) ganha um respiro embaixo.
// O colchete, que o MathLive faz até meio em mais curto que o conteúdo, cresce junto e cobre a fração de cima e a de baixo.
// As matrizes só de números ficam exatamente como estavam. A escrita da fórmula não muda.
// Testes: testes/espaco-da-matriz.test.mjs.

/** Em em da fórmula. Letra com perna e índice descem até 0,25; a fração menor, 0,34. */
export const DESCE = 0.3;
export const RESPIRO = 0.25;
/** O que falta ao colchete de cada lado: o MathLive aceita o delimitador 0,5 em menor que o conteúdo. */
export const COLCHETE = 0.25;

const TRECHO =
  /(\w+) ?< ?(\w+) ?- ?1 ?&& ?!(\w+)\(this\.environmentName\) ?&& ?this\.environmentName ?!== ?"cases" ?&& ?this\.environmentName ?!== ?"array"(?: ?&& ?\(|\)\s*)(\w+) ?\+= ?(\w+)\.getRegisterAsEm\("jot"\)(\)|;)[,\s]*(\w+)\.height ?=/g;

// a altura e a profundidade que o colchete tem de cobrir, logo depois de juntar as colunas; antes, as linhas (m[0].height)
const DELIMITADOR = /("ML__mtable"[\s\S]{1,200}?(\w+)\.height ?= ?(\w+)\[0\]\.height[\s\S]{1,420}?(?:let|const) (\w+) ?= ?\2\.height)([,;]\s*(?:const )?(\w+) ?= ?\2\.depth)/g;

/** O código do MathLive com o respiro. Falha se o trecho não aparecer uma vez só: uma versão nova do MathLive pede revisão. */
export function darRespiroAsMatrizes(codigo: string): string {
  const achados = [...codigo.matchAll(TRECHO)];
  if (achados.length !== 1) throw new Error(`espaço das matrizes: o trecho do MathLive apareceu ${achados.length} vezes`);
  const [todo, linha, linhas, ehMatriz, desce, contexto, fim, registro] = achados[0];
  const conta = `${desce}+=${ehMatriz}(this.environmentName)?${registro}.cells.some((c)=>c.depth>${DESCE})?(${registro}.comRespiro=!0,${RESPIRO}):0:` +
    `this.environmentName!=="cases"&&this.environmentName!=="array"?${contexto}.getRegisterAsEm("jot"):0`;
  const trecho = todo.slice(0, todo.lastIndexOf(fim) + 1);
  const novo = fim === ")" ? `${linha}<${linhas}-1&&(${conta})` : `${linha}<${linhas}-1)${conta};`;
  const delimitadores = [...codigo.matchAll(DELIMITADOR)];
  if (delimitadores.length !== 1) throw new Error(`colchete das matrizes: o trecho do MathLive apareceu ${delimitadores.length} vezes`);
  const [inteiro, altura, , corpo, , profundidade] = delimitadores[0];
  const folga = `(${ehMatriz}(this.environmentName)` +
    `&&${corpo}.some((l)=>l.comRespiro)?${COLCHETE}:0)`;
  return codigo.replace(trecho, () => novo).replace(inteiro, () => `${altura}+${folga}${profundidade}+${folga}`);
}
