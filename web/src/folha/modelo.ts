// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// o modelo da folha livre. Funções puras, sem tela: cada operação recebe uma
// folha e devolve outra (a antiga fica intacta, o que dá o Desfazer de graça). Tudo em milímetros, com a posição
// relativa ao canto da página.

export type TipoRegiao = 'formula' | 'texto' | 'grafico' | 'imagem' | 'quebra' | 'secao'; // quebra:; secao:
export type NomePapel = 'A4' | 'Carta';
export type Orientacao = 'retrato' | 'paisagem';

export interface Regiao {
  id: string;
  tipo: TipoRegiao;
  pagina: number; // 1, 2, 3...
  x: number;      // mm, do canto esquerdo da página
  y: number;      // mm, do topo da página (topo da região)
  w: number;      // largura, mm
  h: number;      // altura, mm (medida pela tela e guardada)
  conteudo: string; // LaTeX da fórmula, o texto, as linhas do gráfico, o endereço data: da imagem ou o título da seção
  legenda?: string;
  secao?: string;     // o id da seção em que a região está
  fechada?: boolean;  // só na seção: recolhida
  trancada?: boolean; // só na seção: o que está dentro não se edita, não se move e não se apaga
}

export interface Folha {
  papel: NomePapel;
  orientacao: Orientacao;
  grade: number;      // passo da grade, mm (5 de fábrica)
  margem: number;     // mm, nos quatro lados
  empurrar: boolean;  // a região que cresce empurra as de baixo
  regioes: Regiao[];
  proximo: number;    // contador de ids: um id nunca é reaproveitado
  titulo?: string;
  // o autor (vazio de fábrica; nunca deduzido) e o cabeçalho e rodapé (folha/cabecalho.ts).
  // Sem o campo, vale a fábrica e o arquivo não ganha linha.
  autor?: string;
  cabecalhoRodape?: import('./cabecalho.ts').CabecalhoRodape;
  extras?: Record<string, unknown>; // o que veio do arquivo e a folha não usa (guardado sem perda)
}

export const PAPEIS: Record<NomePapel, [number, number]> = { A4: [210, 297], Carta: [215.9, 279.4] };
export const MESMA_ALTURA_MM = 2.5;
const TAMANHO_NOVA: Record<TipoRegiao, [number, number]> = { formula: [40, 10], texto: [60, 10], grafico: [130, 90], imagem: [60, 40], quebra: [180, 4], secao: [180, 7] };
/** Altura da faixa da quebra de página na tela (mm); a largura é a da área útil. */
export const ALTURA_QUEBRA = 4;
/** O que um gráfico novo traz (o professor muda; docs/FORMATO.md). */
export const GRAFICO_NOVO = 'variavel: x\nde: 0\nate: 10\ncurva: x^2';
/** O que o botão 3D da paleta traz: o modelo de superfície do painel do gráfico (acrescentarTraco de graficoLinhas.ts,
 *  conferido em testes/paleta.test.mjs), com a malha de -2 a 2 nos dois eixos. */
export const GRAFICO_3D_NOVO = 'variavel: x\nde: -2\nate: 2\nvariavel_y: y\nde_y: -2\nate_y: 2\nsuperficie: x^2 + y^2';
const MAX_PASSOS = 100_000;

export function novaFolha(papel: NomePapel = 'A4', orientacao: Orientacao = 'retrato'): Folha {
  return { papel, orientacao, grade: 5, margem: 15, empurrar: true, regioes: [], proximo: 1 };
}

/** Largura e altura da página em mm, conforme o papel e a orientação. */
export function tamanhoPagina(f: Folha): [number, number] {
  const [l, a] = PAPEIS[f.papel];
  return f.orientacao === 'retrato' ? [l, a] : [a, l];
}

export function numeroDePaginas(f: Folha): number {
  return Math.max(1, ...f.regioes.map((r) => r.pagina));
}

export function encaixar(v: number, grade: number): number {
  return Math.round(v / grade) * grade;
}

function encaixarAcima(v: number, grade: number): number {
  return Math.ceil(v / grade - 1e-9) * grade;
}

/** Ponto encaixado na grade e dentro da área útil da página. */
export function pontoNaGrade(f: Folha, x: number, y: number, w = 0): [number, number] {
  const [largura, altura] = tamanhoPagina(f);
  const xi = Math.min(Math.max(encaixar(x, f.grade), f.margem), Math.max(f.margem, largura - f.margem - w));
  const yi = Math.min(Math.max(encaixar(y, f.grade), f.margem), altura - f.margem - f.grade);
  return [xi, yi];
}

function trocar(f: Folha, regioes: Regiao[], extra: Partial<Folha> = {}): Folha {
  return { ...f, ...extra, regioes };
}

/** A região que está no ponto (para saber se o clique foi num lugar vazio). */
export function regiaoNoPonto(f: Folha, pagina: number, x: number, y: number): Regiao | undefined {
  const fora = escondidas(f);
  return f.regioes.find((r) => !fora.has(r.id) && r.pagina === pagina && x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.h);
}

/** Clicar num lugar vazio cria uma região ali, encaixada na grade. Devolve a folha e o id novo. */
export function criarRegiao(f: Folha, tipo: TipoRegiao, pagina: number, x: number, y: number,
                            conteudo = '', tamanho: [number, number] | null = null): [Folha, string] {
  // falta para a 1.0: a imagem colada entra no tamanho dela (imagem.ts, tamanhoDoPngMm), sem passar da área útil
  const [w, h] = tamanho ? caberNaLargura(f, tamanho) : TAMANHO_NOVA[tipo];
  const [xi, yi] = pontoNaGrade(f, x, y, w);
  const id = `r${f.proximo}`;
  const nova: Regiao = { id, tipo, pagina: Math.max(1, Math.floor(pagina)), x: xi, y: yi, w, h, conteudo };
  const g = trocar(f, [...f.regioes, nova], { proximo: f.proximo + 1 });
  return [ajustarSecoes(f.empurrar ? empurrarAbaixo(g, [id]) : g, [id]), id];
}

/** O tamanho pedido, reduzido na mesma proporção se passar da largura útil da página. */
function caberNaLargura(f: Folha, [w, h]: [number, number]): [number, number] {
  const util = tamanhoPagina(f)[0] - 2 * f.margem;
  const k = w > util ? util / w : 1;
  return [Math.max(1, w * k), Math.max(1, h * k)];
}

export function mudarLegenda(f: Folha, id: string, legenda: string): Folha {
  return trocar(f, f.regioes.map((r) => (r.id === id ? { ...r, legenda: legenda.slice(0, 200) } : r)));
}

/** Redimensionar pelo canto (imagem): a largura encaixa na grade; a altura vem da medida da tela. */
export function redimensionar(f: Folha, id: string, w: number): Folha {
  const [largura] = tamanhoPagina(f);
  const antes = f.regioes.find((r) => r.id === id);
  if (!antes) return f;
  const w1 = Math.min(Math.max(encaixar(w, f.grade), f.grade * 2), largura - f.margem - antes.x);
  return w1 === antes.w ? f : trocar(f, f.regioes.map((r) => (r.id === id ? { ...r, w: w1 } : r)));
}

/** a fórmula que era texto vira região de texto, no mesmo lugar e com o mesmo id. */
export function mudarTipo(f: Folha, id: string, tipo: TipoRegiao, conteudo: string): Folha {
  return trocar(f, f.regioes.map((r) => (r.id === id ? { ...r, tipo, conteudo } : r)));
}

export function mudarConteudo(f: Folha, id: string, conteudo: string): Folha {
  return trocar(f, f.regioes.map((r) => (r.id === id ? { ...r, conteudo } : r)));
}

/** A tela mede a região e guarda a largura e a altura (mm, uma casa). Se cresceu, as de baixo descem. */
/** `encolher` falso (falta para a 1.0): a medida só faz crescer. É o gráfico fora da edição: o memorial antigo, medido
 *  com o painel dentro da região, não encolhe ao abrir (a de baixo não subiria sozinha e sobraria um buraco). */
export function medir(f: Folha, id: string, w: number, h: number, encolher = true): Folha {
  const antes = f.regioes.find((r) => r.id === id);
  if (!antes || antes.tipo === 'quebra' || antes.tipo === 'secao') return f; // a largura é a da área útil, não a da tela
  // imagem: a largura é a escolhida (canto ou fábrica) e desenha a própria imagem; a medida da tela inclui a borda e o
  // recuo da região, e trocar a largura por ela fazia a imagem crescer sem parar (prova com janela no PC)
  let w1 = antes.tipo === 'imagem' ? antes.w : Math.round(Math.max(1, w) * 10) / 10;
  if (!encolher) w1 = Math.max(w1, antes.w);
  let h1 = Math.round(Math.max(1, h) * 10) / 10;
  if (!encolher) h1 = Math.max(h1, antes.h);
  if (w1 === antes.w && h1 === antes.h) return f;
  const g = trocar(f, f.regioes.map((r) => (r.id === id ? { ...r, w: w1, h: h1 } : r)));
  const cresceu = h1 > antes.h || w1 > antes.w;
  return cresceu && f.empurrar ? empurrarAbaixo(g, [id]) : g;
}

/** Arrastar: desloca as regiões escolhidas, encaixa na grade e passa de página quando cruza o fim ou o começo.
 *  Com `encaixe` falso (Shift+seta), anda o que foi pedido, sem encaixar. */
export function mover(f: Folha, ids: string[], dx: number, dy: number, encaixe = true): Folha {
  const ajustar = (v: number) => (encaixe ? encaixar(v, f.grade) : Math.round(v * 10) / 10);
  const [largura, altura] = tamanhoPagina(f);
  const util = altura - 2 * f.margem;
  const pedidas = ids;
  ids = comConteudo(f, ids); // a seção leva o que está dentro; o de dentro de uma trancada não se move sozinho
  const escolhidas = new Set(ids);
  const regioes = f.regioes.map((r) => {
    if (!escolhidas.has(r.id)) return r;
    let pagina = r.pagina;
    let y = r.y + dy;
    while (y + r.h > altura - f.margem && pagina < 10_000) { y -= util; pagina++; }
    while (y < f.margem && pagina > 1) { y += util; pagina--; }
    const x = Math.min(Math.max(ajustar(r.x + dx), f.margem), Math.max(f.margem, largura - f.margem - r.w));
    y = Math.min(Math.max(ajustar(y), f.margem), Math.max(f.margem, altura - f.margem - r.h));
    return { ...r, pagina, x, y };
  });
  const g = trocar(f, regioes);
  // a região solta numa seção aberta entra nela; tirada da faixa, sai (o conteúdo de uma seção movida fica)
  const soltas = pedidas.filter((id) => { const r = f.regioes.find((q) => q.id === id); return r && r.tipo !== 'secao' && !pedidas.includes(r.secao ?? ''); });
  return ajustarSecoes(f.empurrar ? empurrarAbaixo(g, ids) : g, soltas);
}

export type ModoAlinhar = 'esquerda' | 'direita' | 'topo' | 'base' | 'centro_h' | 'centro_v' | 'distribuir_v' | 'distribuir_h';

/** alinha as regiões escolhidas pela primeira referência comum (a mais à esquerda, a mais alta...).
 *  O que mexe no y vale por página (regiões de páginas diferentes não se alinham na altura). Distribuir deixa
 *  vãos iguais entre as caixas, sem mexer na primeira e na última; pede três ou mais. Não encaixa na grade, para
 *  não desfazer o alinhamento; nada sai da página. */
export function alinhar(f: Folha, ids: string[], modo: ModoAlinhar): Folha {
  const escolhidas = f.regioes.filter((r) => ids.includes(r.id) && r.tipo !== 'secao' && !presa(f, r));
  if (escolhidas.length < 2) return f;
  const [largura, altura] = tamanhoPagina(f);
  const um = (v: number) => Math.round(v * 10) / 10;
  const novo = new Map<string, { x?: number; y?: number }>();
  const porPagina = new Map<number, Regiao[]>();
  for (const r of escolhidas) porPagina.set(r.pagina, [...(porPagina.get(r.pagina) ?? []), r]);
  const todas = [escolhidas];
  const grupos = ['topo', 'base', 'centro_v', 'distribuir_v'].includes(modo) ? [...porPagina.values()] : todas;
  for (const g of grupos) {
    if (g.length < 2) continue;
    const esq = Math.min(...g.map((r) => r.x)), dir = Math.max(...g.map((r) => r.x + r.w));
    const topo = Math.min(...g.map((r) => r.y)), base = Math.max(...g.map((r) => r.y + r.h));
    for (const r of g) {
      if (modo === 'esquerda') novo.set(r.id, { x: esq });
      else if (modo === 'direita') novo.set(r.id, { x: dir - r.w });
      else if (modo === 'centro_h') novo.set(r.id, { x: (esq + dir) / 2 - r.w / 2 });
      else if (modo === 'topo') novo.set(r.id, { y: topo });
      else if (modo === 'base') novo.set(r.id, { y: base - r.h });
      else if (modo === 'centro_v') novo.set(r.id, { y: (topo + base) / 2 - r.h / 2 });
    }
    if ((modo === 'distribuir_v' || modo === 'distribuir_h') && g.length >= 3) {
      const v = modo === 'distribuir_v';
      const ord = [...g].sort((a, b) => (v ? a.y - b.y : a.x - b.x));
      const ini = v ? ord[0].y : ord[0].x;
      const fim = v ? ord[ord.length - 1].y + ord[ord.length - 1].h : ord[ord.length - 1].x + ord[ord.length - 1].w;
      const ocupado = ord.reduce((s, r) => s + (v ? r.h : r.w), 0);
      const vao = (fim - ini - ocupado) / (ord.length - 1);
      let pos = ini;
      for (const r of ord) {
        novo.set(r.id, v ? { y: pos } : { x: pos });
        pos += (v ? r.h : r.w) + vao;
      }
    }
  }
  if (!novo.size) return f;
  const regioes = f.regioes.map((r) => {
    const n = novo.get(r.id);
    if (!n) return r;
    const x = n.x === undefined ? r.x : um(Math.min(Math.max(n.x, f.margem), Math.max(f.margem, largura - f.margem - r.w)));
    const y = n.y === undefined ? r.y : um(Math.min(Math.max(n.y, f.margem), Math.max(f.margem, altura - f.margem - r.h)));
    return x === r.x && y === r.y ? r : { ...r, x, y };
  });
  return trocar(f, regioes);
}

/** Para o Desfazer: o mesmo conteúdo, lugar e página (a medida da tela, w e h, não conta). */
export function mesmaFolha(a: Folha, b: Folha): boolean {
  if (a === b) return true;
  if (a.papel !== b.papel || a.orientacao !== b.orientacao || a.empurrar !== b.empurrar || a.regioes.length !== b.regioes.length) return false;
  return a.regioes.every((r, i) => {
    const s = b.regioes[i];
    return r === s || (r.id === s.id && r.tipo === s.tipo && r.conteudo === s.conteudo && r.pagina === s.pagina &&
      r.x === s.x && r.y === s.y && r.legenda === s.legenda && r.secao === s.secao && !!r.fechada === !!s.fechada &&
      !!r.trancada === !!s.trancada);
  });
}

export type Ponto = [number, number, number]; // página, x, y (mm)

/** Retângulo de seleção: as regiões da página que o retângulo toca. */
export function regioesNoRetangulo(f: Folha, pagina: number, x0: number, y0: number, x1: number, y1: number): string[] {
  const [xa, xb] = [Math.min(x0, x1), Math.max(x0, x1)];
  const [ya, yb] = [Math.min(y0, y1), Math.max(y0, y1)];
  const fora = escondidas(f);
  return f.regioes.filter((r) => !fora.has(r.id) && r.pagina === pagina && r.x < xb && r.x + r.w > xa && r.y < yb && r.y + r.h > ya)
    .map((r) => r.id);
}

/** Ponto de inserção: o clique no vazio, encaixado na grade e dentro da área útil. */
export function pontoDeInsercao(f: Folha, pagina: number, x: number, y: number): Ponto {
  const [xi, yi] = pontoNaGrade(f, x, y);
  return [Math.max(1, Math.floor(pagina)), xi, yi];
}

/** Setas sem nada selecionado movem o ponto (um passo da grade, ou fino); passa de página no fim e no começo. */
export function moverPonto(f: Folha, p: Ponto, dx: number, dy: number, encaixe = true): Ponto {
  const [largura, altura] = tamanhoPagina(f);
  let [pagina, x, y] = p;
  x += dx;
  y += dy;
  if (y > altura - f.margem - f.grade) { pagina++; y = f.margem; }
  else if (y < f.margem && pagina > 1) { pagina--; y = altura - f.margem - f.grade; }
  const ajustar = (v: number) => (encaixe ? encaixar(v, f.grade) : Math.round(v * 10) / 10);
  x = Math.min(Math.max(ajustar(x), f.margem), largura - f.margem - f.grade);
  y = Math.min(Math.max(ajustar(y), f.margem), altura - f.margem - f.grade);
  return [pagina, x, y];
}

/** Enter no fim de uma fórmula: o ponto vai para a linha de baixo, no mesmo x, na grade. */
/** Caso (d) da paleta: o próximo lugar livre é a linha abaixo da região mais baixa da folha (na margem esquerda,
 *  se a folha está vazia, no topo da primeira página). */
export function proximoLugarLivre(f: Folha): Ponto {
  const fora = escondidas(f); // o conteúdo de uma seção fechada não ocupa lugar na folha
  const vistas = f.regioes.filter((r) => !fora.has(r.id));
  if (!vistas.length) return pontoDeInsercao(f, 1, f.margem, f.margem);
  const ultima = vistas.reduce((a, b) => (b.pagina > a.pagina || (b.pagina === a.pagina && b.y + b.h > a.y + a.h) ? b : a));
  return linhaAbaixo(f, ultima.id)!;
}

/** Onde nasce a região nova de um comando (botão Fórmula da barra, menu Inserir, atalho) para que a ordem de cálculo
 *  siga a ordem em que o autor cria. O ponto de inserção (clique no vazio ou Enter) manda; sem ele, logo abaixo da
 *  região em edição ou da última selecionada (na ordem da folha); sem isso, logo abaixo da última criada; sem nada,
 *  abaixo da mais baixa da folha. Região escondida numa seção fechada vale pela linha da seção. Nunca volta a um
 *  clique antigo: a nova nascia ali, acima das anteriores, e a consulta lia o valor de antes sem aviso. */
export function lugarDaNova(f: Folha, ponto: Ponto | null, alvos: string[], ultima: string | null): Ponto {
  if (ponto) return ponto;
  const fora = escondidas(f);
  const visivel = (id: string): Regiao | null => {
    const r = f.regioes.find((q) => q.id === id);
    if (!r) return null;
    if (!fora.has(r.id)) return r;
    const s = f.regioes.find((q) => q.id === r.secao);
    return s && !fora.has(s.id) ? s : null;
  };
  const escolhidas = alvos.map(visivel).filter((r): r is Regiao => !!r);
  const ref = (escolhidas.length ? ordemDeCalculo(escolhidas).at(-1) : null) ?? (ultima ? visivel(ultima) : null);
  if (!ref) return proximoLugarLivre(f);
  const onde = linhaAbaixo(f, ref.id)!;
  // sem empurrar, um lugar já ocupado embaralharia a ordem: vai para o fim da folha
  return !f.empurrar && regiaoNoPonto(f, ...onde) ? proximoLugarLivre(f) : onde;
}

export function linhaAbaixo(f: Folha, id: string): Ponto | null {
  const r = f.regioes.find((q) => q.id === id);
  if (!r) return null;
  const [, altura] = tamanhoPagina(f);
  const y = encaixarAcima(r.y + r.h, f.grade);
  return y > altura - f.margem - f.grade ? [r.pagina + 1, r.x, f.margem] : [r.pagina, r.x, y];
}

function sobrepoemNaHorizontal(a: Regiao, b: Regiao): boolean {
  return a.x < b.x + b.w && b.x < a.x + a.w;
}

/** As regiões encostadas por baixo descem até o fim da que cresceu (em cascata); a que passa do fim da página vai
 *  para o topo da próxima. Regiões acima não se movem. Decisão 1 do professor (opção A): a
 *  linha desce inteira. As regiões que começavam na mesma linha da que foi empurrada (topo a menos de meio passo da
 *  grade) descem o mesmo tanto, em cascata, e passam de página juntas; assim crescer nunca muda a ordem de cálculo. */
export function empurrarAbaixo(f: Folha, origens: string[]): Folha {
  const [, altura] = tamanhoPagina(f);
  const fundo = altura - f.margem;
  const fora = escondidas(f); // o conteúdo de uma seção fechada não empurra nem é empurrado; vai com a linha dela
  const regioes = f.regioes.filter((r) => !fora.has(r.id)).map((r) => ({ ...r }));
  const porId = new Map(regioes.map((r) => [r.id, r]));
  const inicio = new Map(regioes.map((r) => [r.id, [r.pagina, r.y] as const])); // a linha de cada uma, antes de tudo
  const tolerancia = f.grade / 2;
  const fila = [...origens];
  // desce s para (pagina, y) e leva junto quem começava na mesma linha que ela; só desce, então a cascata termina
  const descer = (s: Regiao, pagina: number, y: number): void => {
    s.y = y;
    s.pagina = pagina;
    fila.push(s.id);
    const [p0, y0] = inicio.get(s.id)!;
    for (const t of regioes) {
      const [tp0, ty0] = inicio.get(t.id)!;
      if (t === s || origens.includes(t.id) || tp0 !== p0 || Math.abs(ty0 - y0) >= tolerancia) continue;
      let ty = Math.max(f.margem, y + (ty0 - y0));
      let tp = pagina;
      if (ty + t.h > fundo) {
        if (t.h > fundo - f.margem) continue; // não cabe em página nenhuma: fica
        tp++;
        ty = f.margem;
      }
      if (tp > t.pagina || (tp === t.pagina && ty > t.y)) descer(t, tp, ty);
    }
  };
  let passos = 0;
  while (fila.length && passos++ < MAX_PASSOS) {
    const a = porId.get(fila.shift()!);
    if (!a) continue;
    const abaixo = regioes
      .filter((s) => s.id !== a.id && s.pagina === a.pagina && s.y >= a.y && s.y < a.y + a.h && sobrepoemNaHorizontal(a, s))
      .sort((p, q) => p.y - q.y || p.x - q.x);
    for (const s of abaixo) {
      // empate: na mesma altura, a que veio primeiro (a origem) fica; a outra desce
      if (s.y === a.y && origens.includes(s.id) && !origens.includes(a.id)) continue;
      let y = encaixarAcima(a.y + a.h, f.grade);
      let pagina = s.pagina;
      if (y + s.h > fundo) {
        if (s.y === f.margem && s.h > fundo - f.margem) continue; // não cabe em página nenhuma: fica
        pagina++;
        y = f.margem;
      }
      if (y !== s.y || pagina !== s.pagina) descer(s, pagina, y);
    }
  }
  const novas = new Map(regioes.map((r) => [r.id, r]));
  return levarConteudo(f, trocar(f, f.regioes.map((r) => novas.get(r.id) ?? r)));
}

export function apagar(f: Folha, ids: string[]): Folha {
  const fora = new Set(comConteudo(f, ids, true)); // a seção vai com o que está dentro; a trancada fica
  return trocar(f, f.regioes.filter((r) => !fora.has(r.id)));
}

type RegiaoCopiada = Regiao & { opcoesCopiadas?: Record<string, unknown> };

/** A cópia leva as opções da própria região. A folha de destino pode ter outra região com o mesmo id. */
export function copiar(f: Folha, ids: string[]): RegiaoCopiada[] {
  const escolhidas = new Set(comConteudo(f, ids));
  const opcoes = f.extras?.regioes as Record<string, Record<string, unknown>> | undefined;
  return f.regioes.filter((r) => escolhidas.has(r.id)).map((r) => {
    const dados = opcoes?.[r.id];
    return dados ? { ...r, opcoesCopiadas: { ...dados } } : { ...r };
  });
}

export function colar(f: Folha, guardadas: RegiaoCopiada[], pagina: number, x: number, y: number): [Folha, string[]] {
  if (!guardadas.length) return [f, []];
  const [largura, altura] = tamanhoPagina(f);
  const util = altura - 2 * f.margem;
  // posição na área útil das páginas empilhadas, para colar grupos que atravessam páginas
  const empilhado = (p: number, yy: number) => (p - 1) * util + (yy - f.margem);
  const x0 = Math.min(...guardadas.map((r) => r.x));
  const y0 = Math.min(...guardadas.map((r) => empilhado(r.pagina, r.y)));
  const [xi, yi] = pontoNaGrade(f, x, y);
  const destino = empilhado(Math.max(1, Math.floor(pagina)), yi);
  let proximo = f.proximo;
  const opcoes: Record<string, Record<string, unknown>> = {};
  const novas: Regiao[] = guardadas.map(({ opcoesCopiadas, ...r }) => {
    const e = destino + (empilhado(r.pagina, r.y) - y0);
    const p = Math.floor(e / util) + 1;
    const ny = f.margem + (e - (p - 1) * util);
    const nx = Math.min(Math.max(xi + (r.x - x0), f.margem), Math.max(f.margem, largura - f.margem - r.w));
    const id = `r${proximo++}`;
    if (opcoesCopiadas) opcoes[id] = { ...opcoesCopiadas };
    return { ...r, id, pagina: p, x: encaixar(nx, f.grade), y: encaixar(ny, f.grade) };
  });
  // a seção colada leva o seu conteúdo (com os ids novos); o que veio sem a seção fica solto
  const novoId = new Map(guardadas.map((r, i) => [r.id, novas[i].id]));
  for (const r of novas) {
    if (r.secao && novoId.has(r.secao) && guardadas.some((q) => q.id === r.secao && q.tipo === 'secao')) r.secao = novoId.get(r.secao);
    else delete r.secao;
  }
  const extra: Partial<Folha> = { proximo };
  if (Object.keys(opcoes).length) {
    extra.extras = { ...f.extras, regioes: { ...(f.extras?.regioes as object), ...opcoes } };
  }
  const g = trocar(f, [...f.regioes, ...novas], extra);
  const ids = novas.map((r) => r.id);
  const h = f.empurrar ? empurrarAbaixo(g, ids) : g;
  return [ajustarSecoes(h, ids.filter((id) => !novas.find((r) => r.id === id)?.secao)), ids];
}

/** Ordem de cálculo: página, depois o topo; topos a menos de 2,5 mm são a mesma altura e vão da
 *  esquerda para a direita. A mesma regra do motor (motor/mc_motor/calculo.py). */
export function ordemDeCalculo(regioes: Regiao[]): Regiao[] {
  const por = [...regioes].sort((a, b) => a.pagina - b.pagina || a.y - b.y || a.x - b.x);
  const saida: Regiao[] = [];
  let faixa: Regiao[] = [];
  for (const r of por) {
    if (faixa.length && (r.pagina !== faixa[0].pagina || r.y - faixa[0].y >= MESMA_ALTURA_MM)) {
      saida.push(...faixa.sort((a, b) => a.x - b.x));
      faixa = [];
    }
    faixa.push(r);
  }
  return [...saida, ...faixa.sort((a, b) => a.x - b.x)];
}

// ---- quebra de página manual, Ctrl+Enter ----

/** Uma região "quebra" na largura útil, na altura pedida da página. O que está abaixo dela na mesma página vai para
 *  a página seguinte, e as páginas que vinham depois descem uma (como inserir uma página ali). */
export function inserirQuebra(f: Folha, pagina: number, y: number): [Folha, string] {
  const [largura, altura] = tamanhoPagina(f);
  const p = Math.max(1, Math.floor(pagina));
  const yi = Math.min(Math.max(encaixar(y, f.grade), f.margem + f.grade), altura - f.margem - f.grade);
  const id = `r${f.proximo}`;
  const q: Regiao = { id, tipo: 'quebra', pagina: p, x: f.margem, y: yi, w: largura - 2 * f.margem, h: ALTURA_QUEBRA, conteudo: '' };
  const regioes = f.regioes.map((r) => {
    if (r.pagina > p) return { ...r, pagina: r.pagina + 1 };
    if (r.pagina === p && r.y >= yi) return { ...r, pagina: p + 1, y: encaixar(f.margem + (r.y - yi), f.grade) };
    return r;
  });
  return [respeitarQuebras(trocar(f, [...regioes, q], { proximo: f.proximo + 1 })), id];
}

/** A paginação com quebras: nada fica abaixo de uma quebra na mesma página. O que foi parar lá (arrastado, colado,
 *  empurrado) desce para a página seguinte, no mesmo vão que tinha da quebra, e empurra o que já estava lá. Uma quebra
 *  no topo da página (empurrada para lá) não quebra nada. Sem quebras, devolve a mesma folha. */
export function respeitarQuebras(f: Folha): Folha {
  if (!f.regioes.some((r) => r.tipo === 'quebra')) return f;
  let g = f;
  const ordem = f.regioes.filter((r) => r.tipo === 'quebra').sort((a, b) => a.pagina - b.pagina || a.y - b.y).map((r) => r.id);
  for (const qid of ordem) {
    const q = g.regioes.find((r) => r.id === qid);
    if (!q || q.y <= f.margem + 1e-9) continue;
    const fim = q.y + q.h;
    const fora = escondidas(g);
    const abaixo = new Set(g.regioes.filter((r) => r.id !== q.id && !fora.has(r.id) && r.pagina === q.pagina && r.y >= q.y).map((r) => r.id));
    if (!abaixo.size) continue;
    const regioes = g.regioes.map((r) => abaixo.has(r.id)
      ? { ...r, pagina: r.pagina + 1, y: encaixar(f.margem + Math.max(0, r.y - fim), f.grade) } : r);
    g = empurrarAbaixo(levarConteudo(g, trocar(g, regioes)), [...abaixo]);
  }
  return g;
}

// ---- seções recolhíveis ----
// A seção é uma região `secao` (a linha da seta e do título, na largura útil). O que está dentro leva `secao` com o
// id dela e guarda a posição que tem com a seção aberta. Fechada, o conteúdo some da tela e as regiões de baixo sobem;
// aberta, descem de novo. O motor calcula o conteúdo no lugar da linha da seção (motor/mc_motor/calculo.py,
// ordem_com_secoes), então a conta não muda ao fechar.

/** Altura da linha da seção (mm). */
export const ALTURA_SECAO = 7;
export const TITULO_SECAO = 'Seção';

function secaoDe(f: Folha, id: string | undefined): Regiao | undefined {
  return id ? f.regioes.find((r) => r.id === id && r.tipo === 'secao') : undefined;
}

/** As regiões que estão dentro da seção. */
export function conteudoDaSecao(f: Folha, sid: string): Regiao[] {
  return secaoDe(f, sid) ? f.regioes.filter((r) => r.secao === sid && r.tipo !== 'secao') : [];
}

/** As regiões escondidas: o que está dentro das seções fechadas. */
export function escondidas(f: Folha): Set<string> {
  const fechadas = new Set(f.regioes.filter((r) => r.tipo === 'secao' && r.fechada).map((r) => r.id));
  return new Set(fechadas.size ? f.regioes.filter((r) => r.tipo !== 'secao' && r.secao && fechadas.has(r.secao)).map((r) => r.id) : []);
}

/** A região está dentro de uma seção trancada (não se edita, não se move sozinha e não se apaga). */
export function presa(f: Folha, r: Regiao | undefined): boolean {
  return !!r && r.tipo !== 'secao' && !!secaoDe(f, r.secao)?.trancada;
}

/** Os ids pedidos, mais o conteúdo das seções pedidas; sem o que está preso numa seção trancada. Com `apagando`, a
 *  seção trancada também fica (apagá-la levaria o conteúdo). */
export function comConteudo(f: Folha, ids: string[], apagando = false): string[] {
  const saida = new Set<string>();
  for (const id of ids) {
    const r = f.regioes.find((q) => q.id === id);
    if (!r) continue;
    if (r.tipo === 'secao') {
      if (apagando && r.trancada) continue;
      saida.add(id);
      for (const m of conteudoDaSecao(f, id)) saida.add(m.id);
    } else if (!presa(f, r)) saida.add(id);
  }
  return [...saida];
}

/** Onde o conteúdo da seção começa e termina (mm, na página dela), com a seção aberta: da linha encaixada na grade até
 *  a base da região mais baixa de dentro (encaixada); sem conteúdo, dois passos da grade. `sem` deixa uma região de
 *  fora da conta (para saber se ela, arrastada, ainda está dentro). */
export function faixaDaSecao(f: Folha, s: Regiao, sem: string | null = null): [number, number] {
  const topo = encaixarAcima(s.y + s.h, f.grade);
  const dentro = f.regioes.filter((r) => r.secao === s.id && r.tipo !== 'secao' && r.id !== sem && r.pagina === s.pagina);
  const base = dentro.length ? Math.max(...dentro.map((r) => r.y + r.h)) : topo;
  return [topo, Math.max(topo + 2 * f.grade, encaixarAcima(base, f.grade))];
}

/** Desloca regiões na mesma página (dy em mm) e passa para a página seguinte o que sair pelo fim, mantendo o vão. */
function deslocar(f: Folha, ids: Set<string>, dy: number): Folha {
  const [, altura] = tamanhoPagina(f);
  const fundo = altura - f.margem, util = altura - 2 * f.margem;
  const passaram: string[] = [];
  const regioes = f.regioes.map((r) => {
    if (!ids.has(r.id)) return r;
    let y = r.y + dy, pagina = r.pagina;
    while (y + r.h > fundo + 1e-9 && pagina < 10_000) { y = Math.max(f.margem, y - util); pagina++; }
    if (pagina !== r.pagina) passaram.push(r.id);
    return { ...r, y: Math.max(f.margem, Math.round(y * 10) / 10), pagina };
  });
  const g = trocar(f, regioes);
  return passaram.length && f.empurrar ? empurrarAbaixo(g, passaram) : g;
}

/** O que está abaixo da linha da seção, na mesma página, e não é dela: sobe ao fechar e desce ao abrir. Uma seção
 *  fechada lá embaixo vai com o seu conteúdo escondido. */
function abaixoDaSecao(f: Folha, s: Regiao): Set<string> {
  const fora = escondidas(f);
  const ids = new Set(f.regioes.filter((r) => r.id !== s.id && r.secao !== s.id && !fora.has(r.id) && r.pagina === s.pagina
    && r.y >= s.y + s.h - 1e-9).map((r) => r.id));
  for (const r of f.regioes) if (r.tipo === 'secao' && ids.has(r.id)) for (const m of conteudoDaSecao(f, r.id)) ids.add(m.id);
  return ids;
}

/** Seta da seção: fecha (o conteúdo some e o de baixo sobe) ou abre (o de baixo desce). Um passo só no Desfazer. */
export function alternarSecao(f: Folha, sid: string): Folha {
  const s = secaoDe(f, sid);
  if (!s) return f;
  const [topo, fim] = faixaDaSecao(f, s);
  const abaixo = abaixoDaSecao(f, s);
  const marcada = trocar(f, f.regioes.map((r) => (r.id === sid ? { ...r, fechada: !s.fechada } : r)));
  return deslocar(marcada, abaixo, s.fechada ? fim - topo : topo - fim);
}

/** Fecha ou abre todas as seções (PDF e impressão, Configurar página). */
export function todasAsSecoes(f: Folha, fechadas: boolean): Folha {
  let g = f;
  const ordem = f.regioes.filter((r) => r.tipo === 'secao').sort((a, b) => b.pagina - a.pagina || b.y - a.y).map((r) => r.id);
  for (const id of ordem) if (!!secaoDe(g, id)?.fechada !== fechadas) g = alternarSecao(g, id);
  return g;
}

export function renomearSecao(f: Folha, sid: string, titulo: string): Folha {
  const limpo = titulo.replace(/\s+/g, ' ').trim().slice(0, 200) || TITULO_SECAO;
  const s = secaoDe(f, sid);
  return !s || s.conteudo === limpo ? f : trocar(f, f.regioes.map((r) => (r.id === sid ? { ...r, conteudo: limpo } : r)));
}

export function trancarSecao(f: Folha, sid: string): Folha {
  const s = secaoDe(f, sid);
  return s ? trocar(f, f.regioes.map((r) => (r.id === sid ? { ...r, trancada: !s.trancada } : r))) : f;
}

/** Cria a seção. Com regiões escolhidas: pega também o que está na mesma faixa de altura delas, na página da mais alta;
 *  a linha entra no topo da faixa e tudo dali para baixo desce a altura dela. Sem escolha: seção vazia no ponto pedido,
 *  e o que estiver dali para baixo desce. Devolve a folha e o id da seção. */
export function criarSecao(f: Folha, ids: string[], onde: Ponto, titulo = TITULO_SECAO): [Folha, string] {
  const [largura] = tamanhoPagina(f);
  const fora = escondidas(f);
  const pedidas = f.regioes.filter((r) => ids.includes(r.id) && r.tipo !== 'secao' && r.tipo !== 'quebra' && !fora.has(r.id) && !presa(f, r));
  const primeira = pedidas.length ? pedidas.reduce((a, b) => (b.pagina < a.pagina || (b.pagina === a.pagina && b.y < a.y) ? b : a)) : null;
  const pagina = primeira ? primeira.pagina : onde[0];
  const nelas = pedidas.filter((r) => r.pagina === pagina);
  const y0 = primeira ? primeira.y : pontoNaGrade(f, onde[1], onde[2])[1];
  const y1 = nelas.length ? Math.max(...nelas.map((r) => r.y + r.h)) : y0;
  const dentro = new Set(nelas.length ? f.regioes.filter((r) => r.pagina === pagina && r.tipo !== 'secao' && r.tipo !== 'quebra'
    && !fora.has(r.id) && !presa(f, r) && r.y >= y0 - 1e-9 && r.y < y1).map((r) => r.id) : []);
  const id = `r${f.proximo}`;
  const s: Regiao = { id, tipo: 'secao', pagina, x: f.margem, y: y0, w: largura - 2 * f.margem, h: ALTURA_SECAO,
    conteudo: titulo };
  const descer = encaixarAcima(ALTURA_SECAO, f.grade);
  const abaixo = new Set(f.regioes.filter((r) => r.pagina === pagina && !fora.has(r.id) && r.y >= y0 - 1e-9).map((r) => r.id));
  for (const r of f.regioes) if (r.tipo === 'secao' && abaixo.has(r.id)) for (const m of conteudoDaSecao(f, r.id)) abaixo.add(m.id);
  const marcadas = f.regioes.map((r) => (dentro.has(r.id) ? { ...r, secao: id } : r));
  const g = deslocar(trocar(f, [...marcadas, s], { proximo: f.proximo + 1 }), abaixo, descer);
  return [g, id];
}

/** Quem é da seção (depois de criar, colar ou arrastar): a região cuja beirada de cima cai na faixa de uma seção
 *  aberta e destrancada, na mesma página, entra nela; a que saiu da faixa da sua seção aberta fica solta. */
export function ajustarSecoes(f: Folha, ids: string[]): Folha {
  const abertas = f.regioes.filter((r) => r.tipo === 'secao' && !r.fechada);
  if (!abertas.length && !ids.some((id) => f.regioes.find((r) => r.id === id)?.secao)) return f;
  let mudou = false;
  const regioes = f.regioes.map((r) => {
    if (!ids.includes(r.id) || r.tipo === 'secao' || r.tipo === 'quebra') return r;
    const atual = secaoDe(f, r.secao);
    if (atual?.fechada) return r;
    const casa = abertas.find((s) => {
      if (s.pagina !== r.pagina || (s.trancada && s.id !== r.secao)) return false;
      const [topo, fim] = faixaDaSecao(f, s, r.id);
      // quem já é da seção continua nela até uma linha vazia abaixo do resto (a mais baixa não sai sozinha)
      return r.y >= topo - 1e-9 && r.y < fim + (r.secao === s.id ? 2 * f.grade : 0);
    });
    if (casa?.id === r.secao) return r;
    mudou = true;
    if (casa) return { ...r, secao: casa.id };
    const { secao: _, ...solta } = r;
    return solta;
  });
  return mudou ? trocar(f, regioes) : f;
}

/** O conteúdo escondido das seções fechadas vai junto quando a linha da seção muda de lugar (empurrada por uma região
 *  que cresceu ou por uma quebra de página): mesmo deslocamento, contando as páginas empilhadas. */
function levarConteudo(antes: Folha, depois: Folha): Folha {
  const fora = escondidas(depois);
  if (!fora.size) return depois;
  const [, altura] = tamanhoPagina(depois);
  const util = altura - 2 * depois.margem;
  const empilhado = (r: Regiao) => (r.pagina - 1) * util + r.y;
  const delta = new Map<string, number>();
  for (const s of depois.regioes) {
    if (s.tipo !== 'secao' || !s.fechada) continue;
    const a = antes.regioes.find((r) => r.id === s.id);
    if (a && empilhado(a) !== empilhado(s)) delta.set(s.id, empilhado(s) - empilhado(a));
  }
  if (!delta.size) return depois;
  return trocar(depois, depois.regioes.map((r) => {
    const d = fora.has(r.id) ? delta.get(r.secao!) : undefined;
    if (d === undefined) return r;
    const e = empilhado(r) + d - depois.margem;
    const pagina = Math.max(1, Math.floor(e / util) + 1);
    return { ...r, pagina, y: Math.round((depois.margem + e - (pagina - 1) * util) * 10) / 10 };
  }));
}
