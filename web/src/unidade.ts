// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A unidade que a pessoa escreve em texto vale o mesmo que digitada na fórmula: a barra leva para baixo tudo o que vem depois, e W/m·K é W/(m·K), como nos livros.
// O motor lê a escrita linear da esquerda para a direita, W/m*K como (W/m)*K, e assim continua, por causa das folhas gravadas. Por isso a troca é feita na entrada, uma
// vez só: ao colar (colagem.ts), na tabela e no .xlsx (tabelaDados.ts), na lista do campo do aluno (campos.ts), nas linhas do gráfico e no campo de letras (RegiaoFolha.svelte).
// Funções puras; testes em testes/unidade.test.mjs, e as contas em motor/tests/test_unidade_da_tela.py.

/** W/m*K é W/(m*K) e J/kg/s*K é J/(kg*s*K). Sem produto depois da barra, a escrita fica como veio: J/kg/K já é J/(kg*K) para o motor. */
export function barraDaUnidade(u: string): string {
  let fundo = 0, barra = -1, produto = false, baixo = '';
  for (const c of u) {
    if (c === '(' || c === '{') fundo++; else if (c === ')' || c === '}') fundo--;
    if (barra < 0) { if (c === '/' && !fundo) barra = baixo.length; }
    else if (c === '*' && !fundo) produto = true;
    baixo += barra >= 0 && baixo.length > barra && c === '/' && !fundo ? '*' : c;
  }
  return produto ? `${u.slice(0, barra)}/(${baixo.slice(barra + 1).trim()})` : u;
}

/** Uma unidade sozinha, com · ou *. O ² e o ³ viram ^2 e ^3, que é o que o arquivo lê; no mais, o que a regra não muda volta igual, letra por letra. */
export function comoSeDigita(u: string): string {
  const sem = u.replace(/²/g, '^2').replace(/³/g, '^3'), limpa = sem.replace(/[·⋅]/g, '*'), nova = barraDaUnidade(limpa);
  return nova === limpa ? sem : nova;
}

/** As unidades entre colchetes de uma conta em texto. O índice v_[1/2*4] e o vetor [1; 2] não são unidade. */
export function unidadesDaConta(conta: string): string {
  return conta.replace(/(?<!_)\[([^[\];|]*[/²³][^[\];|]*)\]/g, (tudo, u: string) => (/\p{L}/u.test(u) ? `[${comoSeDigita(u)}]` : tudo));
}

/** As linhas do gráfico que a pessoa mudou. As de `antes`, já na folha, ficam como estão. */
export function unidadesDoGrafico(linhas: string, antes: string): string {
  const guardadas = new Set(antes.split('\n'));
  return linhas.split('\n').map((l) => {
    if (guardadas.has(l)) return l;
    const m = /^(\s*(?:unidade_[xyz])\s*:\s*)(.*)$/.exec(l);
    return m ? m[1] + comoSeDigita(m[2]) : /^\s*(titulo|nome|rotulo_[xyz])\s*:/.test(l) ? l : unidadesDaConta(l);
  }).join('\n');
}

/** A escrita que ainda dá a leitura de antes, da esquerda para a direita: W/m*K é (W/m)*K. */
function comoAntes(u: string): string {
  while (barraDaUnidade(u) !== u) {
    let fundo = 0, barra = false, k = 0;
    for (; k < u.length; k++) {
      if (u[k] === '(') fundo++; else if (u[k] === ')') fundo--;
      else if (!fundo && u[k] === '/') barra = true;
      else if (!fundo && barra && u[k] === '*') break;
    }
    u = `(${u.slice(0, k)})${u.slice(k)}`;
  }
  return u;
}
/** A unidade que já estava no gráfico e muda de leitura porque a pessoa mexeu na linha dela. null: nenhuma. */
export function unidadeRelida(linhas: string, antes: string): { escrita: string; agora: string; antes: string } | null {
  const guardadas = new Set(antes.split('\n')), estavam = new Set([...antes.matchAll(/\[([^[\];|]*)\]|^\s*unidade_[xyz]\s*:\s*(.*)$/gm)].map((m) => (m[1] ?? m[2]).trim()));
  for (const l of linhas.split('\n')) {
    if (guardadas.has(l) || /^\s*(titulo|nome|rotulo_[xyz])\s*:/.test(l)) continue;
    for (const m of l.matchAll(/(?<!_)\[([^[\];|]*)\]|^\s*unidade_[xyz]\s*:\s*(.*)$/g)) {
      const u = (m[1] ?? m[2]).trim(), agora = comoSeDigita(u), produto = u.replace(/[·⋅]/g, '*');
      if (estavam.has(u) && barraDaUnidade(produto) !== produto) return { escrita: u, agora, antes: comoAntes(produto) };
    }
  }
  return null;
}
