// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// (k^2+9)/5 digitado corrido é k^(2+9)/5: o que ficou preso no expoente, embaixo da fração ou na raiz é anotado quando o parêntese fecha, e procurado de novo quando a linha termina. O editor refaz os átomos a cada barra, a cada
// Desfazer e a cada fórmula recebida; por isso a anotação é o que está escrito no grupo, e não o átomo. Sem o editor aqui: quem chama é MathField.svelte. Testes: testes/conta-presa.test.mjs.

/** O que se lê de cada átomo do MathLive. */
export interface Atomo {
  type?: string; value?: string; command?: string; leftDelim?: string; rightDelim?: string;
  readonly leftSibling?: Atomo; readonly branches?: readonly string[]; branch?(nome: any): readonly Atomo[] | undefined; readonly children?: readonly Atomo[];
}
export type OndePreso = 'fracao' | 'expoente' | 'raiz';
const RAMO: Record<OndePreso, [string, string]> = { fracao: ['genfrac', 'below'], expoente: ['subsup', 'superscript'], raiz: ['surd', 'body'] };
const VAZIOS = ['first', 'space', 'spacing'];

export function ondeFica(tipo: string | undefined, ramo: unknown): OndePreso | null {
  return (Object.keys(RAMO) as OndePreso[]).find((o) => RAMO[o][0] === tipo && RAMO[o][1] === ramo) ?? null;
}
/** O grupo por escrito, átomo por átomo, sem os espaços. 2+3 e (2+3) são diferentes. */
export function escritaDoGrupo(atomos: readonly Atomo[]): string {
  return atomos.filter((a) => !VAZIOS.includes(a.type ?? '')).map((a) => {
    const ramos = a.type === 'array' ? [] : a.branches ?? [], dentro = a.type === 'array' ? [escritaPlana(a.children ?? [])] : ramos.map((r) => `${r}{${escritaDoGrupo(a.branch?.(r) ?? [])}}`);
    return `${a.type}:${a.value ?? (ramos.length ? '' : a.command ?? '')}${a.leftDelim ?? ''}${dentro.join('')}`;
  }).join(' ');
}
const escritaPlana = (atomos: readonly Atomo[]): string => atomos.map((a) => `${a.type}:${a.value ?? ''}`).join(' ');

/** Há mais de um termo solto no grupo? `sinal`: a posição do termo em que a conta continua (2+9, ou 2 F com o espaço entre os fatores); `barra`: o grupo é só uma fração, como em 12/3/2. null: não há o que avisar. */
export function contaSolta(cru: readonly Atomo[]): { dele: Atomo[]; sinal: number; barra: Atomo | null } | null {
  const dele = cru.filter((x) => !VAZIOS.includes(x.type ?? '')), letra = (x?: Atomo) => /^\p{L}$/u.test(String(x?.value ?? ''));
  const termo = (x?: Atomo) => x?.type === 'leftright' && !/^(?:\[|\\lbrack)$/.test(String(x.leftDelim)) || x?.type === 'mord' && /^[\p{L}\d]$/u.test(String(x.value ?? ''));
  // 1/2 F: com o espaço, quem escreve costuma querer metade de F. Em sen x, não: antes do espaço há uma palavra
  const outroFator = (x: Atomo, k: number) => ['space', 'spacing'].includes(cru[cru.indexOf(x) - 1]?.type ?? '') && termo(dele[k - 1]) && !(termo(dele[k - 2]) && letra(dele[k - 1])) && (termo(x) || ['surd', 'genfrac', 'mop', 'operator'].includes(x.type ?? ''));
  // A escrita científica é contígua. Em 2 e + 3 o sinal ainda é uma operação.
  const sinalDoExpoente = (x: Atomo) => {
    if (!/^[+−-]$/.test(x.value ?? '')) return false;
    const k = cru.indexOf(x);
    return /^\d$/.test(cru[k - 2]?.value ?? '') && /^[eE]$/.test(cru[k - 1]?.value ?? '') && /^\d$/.test(cru[k + 1]?.value ?? '');
  };
  const sinal = dele.findIndex((x, k) => k > 0 && (x.type === 'mbin' && !sinalDoExpoente(x) || outroFator(x, k))), barra = dele.length === 1 && dele[0].type === 'genfrac' ? dele[0] : null;
  return sinal > 0 || barra ? { dele, sinal, barra } : null;
}

const colchete = (a: Atomo) => a.type === 'leftright' && /^(?:\[|\\lbrack)$/.test(a.leftDelim ?? '');

/** Último fator do grupo. Parênteses postos pela pessoa mantêm o número e a unidade juntos em outro ramo. */
export function unidadeNoFim(grupo: readonly Atomo[]): Atomo | undefined {
  const termos = grupo.filter(a => !VAZIOS.includes(a.type ?? '')), ultimo = termos.at(-1);
  return ultimo && aposNumero(ultimo) ? ultimo : undefined;
}

function antesDoColchete(a: Atomo): Atomo | undefined {
  if (!colchete(a)) return;
  let antes = a.leftSibling;
  while (antes && VAZIOS.includes(antes.type ?? '') && antes.type !== 'first') antes = antes.leftSibling;
  return antes;
}

/** Conte todas as medidas, mesmo as de nomes ou parênteses. Só o número colado à unidade recebe a dica. */
function medida(a: Atomo): boolean {
  const antes = antesDoColchete(a);
  return !!antes && (/^[\p{L}\d]$/u.test(antes.value ?? '') || ['leftright', 'genfrac', 'subsup', 'surd', 'array', 'mop', 'operator'].includes(antes.type ?? ''));
}

function aposNumero(a: Atomo): boolean {
  let antes = antesDoColchete(a);
  if (antes?.type === 'subsup' && antes.branch?.('superscript')?.length) antes = antes.leftSibling;
  if (!/^\d$/.test(antes?.value ?? '')) return false;
  // Em 2e3 e 2E3 a letra separa algarismos. Em x2, xe3 ou e3 o dígito termina um nome.
  while (antes && /^\d$/.test(antes.value ?? '')) antes = antes.leftSibling;
  if (/^[eE]$/.test(antes?.value ?? '')) return /^\d$/.test(antes?.leftSibling?.value ?? '');
  return !/^\p{L}$/u.test(antes?.value ?? '');
}

/** A anotação de unidade guarda somente [unidade]. Os demais trechos começam pelo operador ou pelo fator preso. */
const unidadePresa = (p: { trecho?: string }) => p?.trecho?.startsWith('[') && p.trecho.endsWith(']');

/** `ativo`: estava na linha na última conferência, quando ela dizia `conteudo`. */
export interface Anotado<P extends { onde: OndePreso } = { onde: OndePreso }> { preso: P; escrita: string; ativo?: boolean; conteudo?: string }
/** Confere o que foi anotado contra a fórmula de agora, e devolve o primeiro que continua preso. `doPrograma`: quem mudou a escrita foi o programa, e não a pessoa (abs(...) vira |...|, a tela troca de idioma): o grupo que ele
 *  reescreveu é procurado pelo tipo, entre os que têm conta solta e ninguém anotou, e a anotação vai junto. */
export function conferirAnotados<P extends { onde: OndePreso; trecho?: string }>(raiz: Atomo, anotados: Anotado<P>[], conteudo = '', doPrograma = false, sobFracao?: readonly number[]): P | null {
  if (!anotados.length) return null;
  const grupos: { unidade?: Atomo; onde: OndePreso; escrita: string; solta: boolean }[] = [];
  for (const a of raiz.children ?? []) for (const [onde, [tipo, ramo]] of Object.entries(RAMO) as [OndePreso, [string, string]][]) if (a.type === tipo) { const g = a.branch?.(ramo); if (g) grupos.push({ unidade: unidadeNoFim(g), onde, escrita: escritaDoGrupo(g), solta: !!contaSolta(g) }); }
  const coincide = (x: Anotado<P>, g: typeof grupos[number]) => g.onde === x.preso.onde &&
    x.escrita === (unidadePresa(x.preso) && g.unidade ? escritaDoGrupo([g.unidade]) : g.escrita);
  const aqui = (x: Anotado<P>) => grupos.some(g => coincide(x, g));
  const perdidos = doPrograma ? anotados.filter((x) => x.ativo && !unidadePresa(x.preso) && !aqui(x)) : [];
  for (const x of anotados) x.ativo = aqui(x);
  for (const onde of new Set(perdidos.map((x) => x.preso.onde))) {
    const deles = perdidos.filter((x) => x.preso.onde === onde), novos = grupos.filter((g) => g.onde === onde && g.solta && !anotados.some((x) => x.preso.onde === onde && x.escrita === g.escrita));
    novos.forEach((g, k) => anotados.push({ preso: deles[Math.min(k, deles.length - 1)].preso, escrita: g.escrita, ativo: true }));
  }
  for (const x of anotados) if (x.ativo) x.conteudo = conteudo;
  // O aviso pode sumir e voltar só por mudar o valor de um nome acima. Conserve a anotação mesmo assim.
  let medidas: Atomo[] | undefined;
  return anotados.find(x => {
    if (!x.ativo || !sobFracao || x.preso.onde !== 'fracao' || !unidadePresa(x.preso)) return x.ativo;
    medidas ??= (raiz.children ?? []).filter(medida);
    return grupos.some(g => g.unidade && coincide(x, g) && sobFracao.includes(medidas!.indexOf(g.unidade)));
  })?.preso ?? null;
}
/** O que acompanha a cópia de uma linha: só o que está preso nela agora. Cada linha fica com a sua anotação, e corrigir uma não mexe na outra. */
export const copiarAnotados = <P extends { onde: OndePreso; trecho?: string }>(anotados: readonly Anotado<P>[]): Anotado<P>[] => anotados.filter((x) => x.ativo && !unidadePresa(x.preso)).map((x) => ({ ...x }));
/** Anota o grupo, ou põe na frente o que já estava anotado. */
export function anotar<P extends { onde: OndePreso }>(anotados: Anotado<P>[], preso: P, escrita: string): void {
  const k = anotados.findIndex((x) => x.escrita === escrita && x.preso.onde === preso.onde), [x] = k < 0 ? [{ preso, escrita }] : anotados.splice(k, 1);
  anotados.unshift(x);
}
