// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// o modelo da folha livre. Funções puras, sem tela: cada operação recebe uma
// folha e devolve outra (a antiga fica intacta, o que dá o Desfazer de graça). Tudo em milímetros, com a posição
// relativa ao canto da página.
import { t } from '../textos.ts';
import { textoCru } from './textoCru.ts';
import { formulasDoTexto, idDaFormulaNoTexto, PASSO_DA_FORMULA_NO_TEXTO } from './texto.ts';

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
  /** seção fechada que tinha uma região ao lado da última linha dela: quanto as de baixo subiram, e quais, para voltarem ao mesmo lugar. No arquivo, vai no cabeçalho (recuosParaTexto). */
  recuo?: { mm: number; ids: string; lugares?: Map<string, [number, number]>; retrato?: string }; // `lugares`: onde estava cada uma antes de fechar, enquanto a folha está aberta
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
// Mesmo cálculo de ordem_de_calculo no motor. Converta as posições para
// décimos do arquivo antes de subtrair, inclusive na fronteira de 2,5 mm.
const decimo = (mm: number) => Math.round(mm * 10) / 10;
const outraFaixa = (y: number, topo: number) => y * 10 - topo * 10 >= MESMA_ALTURA_MM * 10;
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
  return [decimo(xi), decimo(yi)];
}

/** Uma versão anterior mandava para a página 10.000 a região mais alta que a página. Ao abrir, o vão de mais de mil páginas vazias some. As páginas continuam na mesma sequência, com as mesmas
 *  regiões em cada uma, então a ordem de leitura não muda. */
export function juntarPaginasVazias(f: Folha): Folha {
  const paginas = [...new Set(f.regioes.map((r) => r.pagina))].sort((a, b) => a - b), nova = new Map<number, number>();
  let tirar = 0;
  paginas.forEach((p, k) => { const antes = k ? paginas[k - 1] : 0; if (p - antes > 1000) tirar += p - antes - 1; nova.set(p, p - tirar); });
  return tirar ? trocar(f, f.regioes.map((r) => ({ ...r, pagina: nova.get(r.pagina)! }))) : f;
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
                            conteudo = '', tamanho: [number, number] | null = null, encaixe = true): [Folha, string] {
  // falta para a 1.0: a imagem colada entra no tamanho dela (imagem.ts, tamanhoDoPngMm), sem passar da área útil
  const [w, h] = tamanho ? caberNaLargura(f, tamanho) : TAMANHO_NOVA[tipo];
  // `encaixe` falso: o lugar veio do ponto de inserção, e é ali mesmo que ela nasce, sem arredondar de novo
  const [xi, yi] = encaixe ? pontoNaGrade(f, x, y, w) : [Math.max(f.margem, Math.min(x, tamanhoPagina(f)[0] - f.margem - w)), y];
  const id = `r${f.proximo}`;
  const nova: Regiao = { id, tipo, pagina: Math.max(1, Math.floor(pagina)), x: decimo(xi), y: decimo(yi), w, h, conteudo };
  const g = trocar(f, [...f.regioes, nova], { proximo: f.proximo + 1 });
  const pronta = guardarOrdem(f, ajustarSecoes(f.empurrar ? empurrarAbaixo(g, [id], true) : g, [id]), [id]);
  return [pronta, pronta === f ? '' : id];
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
  return editarRegiao(f, id, conteudo, tipo);
}

export function mudarConteudo(f: Folha, id: string, conteudo: string): Folha {
  return editarRegiao(f, id, conteudo);
}

function editarRegiao(f: Folha, id: string, conteudo: string, tipo?: TipoRegiao): Folha {
  const r = f.regioes.find((r) => r.id === id);
  if (!r) return f;
  const nova = { ...r, tipo: tipo ?? r.tipo, conteudo };
  const g = trocar(f, f.regioes.map((q) => q.id === id ? nova : q));
  // Uma caixa vazia não vai ao motor. A primeira tecla, a última exclusão
  // ou uma fórmula dentro do texto podem mudar o início de uma faixa.
  if (r.tipo === nova.tipo && (r.tipo === 'texto'
    ? !r.conteudo.includes('formula') && !conteudo.includes('formula')
    : !!r.conteudo.trim() === !!conteudo.trim())) return g;
  return guardarOrdem(f, g, [id], false);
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
  return cresceu && f.empurrar ? empurrarAbaixo(g, [id], false, true, antes) : g;
}

/** A tabela que chegou no pé da página ficava atrás do rodapé e no vão entre as páginas: ela passa inteira para o topo da seguinte, e quem vem depois dela na leitura desce junto, sem
 *  trocar a ordem. A que é maior que uma página fica onde está (na tela, ela rola; no papel, sai em pedaços). */
export function passarDaPagina(f: Folha, id: string): Folha {
  const r = f.regioes.find((q) => q.id === id), fundo = tamanhoPagina(f)[1] - f.margem;
  if (!r || !f.empurrar || r.y + r.h <= fundo + 0.5 || r.y <= f.margem || r.h > fundo - f.margem + 0.5 || escondidas(f).has(id)) return f;
  const ordem = ordemDeLeitura(f), g = trocar(f, f.regioes.map((q) => (q.id === id ? { ...q, pagina: q.pagina + 1, y: f.margem } : q)));
  const pronta = manterOrdem(levarConteudo(g, acertarOrdem(g, ordem, false, (a, b) => a.id === id || b.id === id)), ordem);
  return mesmaOrdemDoMotor(f, pronta) ? pronta : f;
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
    // O limite depende da altura/largura da folha e da caixa. Em papel
    // Carta, até uma posição já encaixada pode sair do décimo nessa subtração.
    return { ...r, pagina, x: decimo(x), y: decimo(y) };
  });
  const g = trocar(f, regioes);
  // a região solta numa seção aberta entra nela; tirada da faixa, sai (o conteúdo de uma seção movida fica)
  const soltas = pedidas.filter((id) => { const r = f.regioes.find((q) => q.id === id); return r && r.tipo !== 'secao' && !pedidas.includes(r.secao ?? ''); });
  return guardarOrdem(f, ajustarSecoes(f.empurrar ? empurrarAbaixo(g, ids, true) : g, soltas), ids);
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
  return guardarOrdem(f, trocar(f, regioes), ids);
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

// ---- o ponto de inserção: o traço que pisca é o lugar do primeiro algarismo ----

/** O primeiro algarismo dentro da caixa da fórmula, em mm: onde começa, o alto e o pé. Medido na tela (testes/apoio/ponto-no-navegador.mjs); os pontos da grade ficam no pé dele. */
export const ALGARISMO = { x: 2.05, topo: 2.85, pe: 6.4 };
/** A caixa da fórmula com um algarismo só. */
export const CAIXA_MINIMA: [number, number] = [11, 9.2];
/** Onde fica a linha de texto de cada fórmula, do topo da caixa ao pé das letras (mm), lida na tela: numa matriz ela é mais baixa. */
export type PesDasLinhas = Record<string, number>;

/** O último lugar da página, na grade, em que uma fórmula ainda começa. */
function ultimoLugar(f: Folha): [number, number] {
  const [largura, altura] = tamanhoPagina(f), abaixo = (v: number) => Math.floor(v / f.grade + 1e-9) * f.grade;
  return [abaixo(largura - f.margem - CAIXA_MINIMA[0]), abaixo(altura - f.margem - f.grade)];
}

/** Um lugar da folha (canto da região), encaixado na grade e dentro da área útil. */
export function pontoDeInsercao(f: Folha, pagina: number, x: number, y: number): Ponto {
  const [xi, yi] = pontoNaGrade(f, x, y), [xf, yf] = ultimoLugar(f);
  return [Math.max(1, Math.floor(pagina)), Math.min(xi, xf), Math.min(yi, yf)];
}

/** A região que começa antes do ponto e que a fórmula nova cobriria: ali não dá para escrever. Com `aoLado`, vale também a da mesma altura, à esquerda (o ponto cairia no meio do texto
 *  dela). A que começa no ponto, ou depois dele, não impede nada: ela desce, e a nova fica antes dela. */
function noCaminho(f: Folha, [pagina, x, y]: Ponto, aoLado: boolean): Regiao | undefined {
  // a altura medida muda até 0,2 mm com o zoom, e a folga de cobre() deixaria a nova encostada em 100% e por cima em 150%
  const fora = escondidas(f), nova = { pagina, x, y, w: CAIXA_MINIMA[0], h: CAIXA_MINIMA[1] } as Regiao;
  return f.regioes.find((r) => !fora.has(r.id) && r.tipo !== 'quebra' && cobre({ ...r, h: r.h + 0.7 }, nova) && (r.y < y - 0.05 || (aoLado && r.x < x - 0.05 && !outraFaixa(r.y, y))));
}

/** Perto da linha de texto de uma fórmula da página, a altura que põe a nova na mesma linha. Se isso fizesse a conta mudar de vez na leitura (à esquerda de uma matriz, a nova começa bem abaixo do
 *  topo dela e seria calculada depois), vale o topo da vizinha. */
function naLinhaDaVizinha(f: Folha, pagina: number, x: number, y: number, pes: PesDasLinhas): number | null {
  const fora = escondidas(f), longe = (r: Regiao) => Math.max(r.x - x, x - r.x - r.w, 0);
  const perto = f.regioes.filter((r) => r.tipo === 'formula' && r.pagina === pagina && pes[r.id] && !fora.has(r.id)).map((r) => {
    const desce = pes[r.id] - ALGARISMO.pe;
    return { r, y: Math.abs(desce) < 0.2 ? r.y : Math.round((r.y + desce) * 10) / 10 };
  }).filter((v) => !outraFaixa(Math.max(v.y, y), Math.min(v.y, y)) && v.y >= f.margem)
    .sort((a, b) => Math.abs(a.y - y) - Math.abs(b.y - y) || longe(a.r) - longe(b.r))[0];
  if (!perto) return null;
  const vez = (yy: number) => ordemDeLeitura({ ...f, regioes: [...f.regioes, { ...perto.r, id: '(nova)', x, y: yy }] }).indexOf('(nova)');
  return vez(perto.y) === vez(perto.r.y) ? perto.y : perto.r.y;
}

/** Ponto de inserção: o clique no vazio, em mm da página. Vale a linha de texto que a pessoa apontou: o mouse fica no meio do algarismo, e não no canto da região. */
export function pontoDoMouse(f: Folha, pagina: number, x: number, y: number, pes: PesDasLinhas = {}): Ponto {
  const topo = y - (ALGARISMO.topo + ALGARISMO.pe) / 2;
  let p = pontoDeInsercao(f, pagina, x - ALGARISMO.x, topo);
  p[2] = naLinhaDaVizinha(f, p[0], p[1], topo, pes) ?? p[2];
  const [xf, yf] = ultimoLugar(f);
  let aoLado = true;
  for (let r = noCaminho(f, p, aoLado), k = 0; r && k <= f.regioes.length; r = noCaminho(f, p, aoLado), k++) {
    const depois = encaixarAcima(r.x + r.w, f.grade);
    if (aoLado && x >= r.x + r.w && depois <= xf) { p = [p[0], depois, p[2]]; continue; } // encostado à direita: segue na mesma linha
    aoLado = false;
    const abaixo = encaixarAcima(r.y + r.h, f.grade);
    p = abaixo > yf ? [p[0] + 1, p[1], f.margem] : [p[0], p[1], abaixo];
  }
  const nela = noCaminho(f, p, true); // sem vão entre duas linhas, a nova entra no lugar da de baixo, que desce: o traço vai para o começo dela, e não para o meio do texto
  return nela ? [p[0], nela.x, p[2]] : p;
}

/** Setas sem nada selecionado movem o ponto (um passo da grade, ou fino); passa de página no fim e no começo. Pula o que está escrito, onde a nova ficaria por cima, e para na linha de texto da vizinha. */
export function moverPonto(f: Folha, p: Ponto, dx: number, dy: number, encaixe = true, pes: PesDasLinhas = {}): Ponto {
  const [xf, yf] = ultimoLugar(f), ajustar = (v: number) => (encaixe ? encaixar(v, f.grade) : Math.round(v * 10) / 10);
  let [pagina, x, y] = p;
  for (let k = 0; k < 1000; k++) {
    const antes: Ponto = [pagina, x, y];
    if (dx) x = Math.min(Math.max(ajustar(x + dx), f.margem), Math.max(xf, p[1]));
    if (dy) {
      y += dy;
      if (y > yf + f.grade / 2) { pagina++; y = f.margem; }
      else if (y < f.margem && pagina > 1) { pagina--; y = yf; }
      y = Math.min(Math.max(ajustar(y), f.margem), yf);
      const linha = encaixe && pagina === antes[0] ? naLinhaDaVizinha(f, pagina, x, y, pes) : null;
      if (linha !== null && (linha - antes[2]) * dy > 0) y = linha;
    }
    if (pagina === antes[0] && x === antes[1] && y === antes[2]) return p; // chegou ao fim da folha sem achar lugar
    if (!noCaminho(f, [pagina, x, y], true)) return [pagina, x, y];
    if (encaixe) { dx = Math.sign(dx) * f.grade; dy = Math.sign(dy) * f.grade; }
  }
  return p;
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

/** O ponto de inserção depois de uma medida: o resultado que chega depois do Enter (uma matriz, uma fração alta) faz a
 *  região crescer e desce as de baixo, mas o ponto não é região e ficava no lugar velho; a linha seguinte nascia por
 *  cima do resultado. O ponto fica sempre abaixo do que estava acima dele e na mesma linha de quem estava ao lado, para
 *  a ordem de cálculo não mudar. Nenhuma região se move por causa dele, e ele nunca sobe. */
export function pontoDepoisDaMedida(antes: Folha, depois: Folha, ponto: Ponto): Ponto {
  const [pagina, x, y] = ponto, fora = escondidas(depois), velhas = new Map(antes.regioes.map((r) => [r.id, r]));
  let onde = ponto;
  for (const r of depois.regioes) {
    const v = velhas.get(r.id);
    if (!v || fora.has(r.id) || v.pagina !== pagina) continue;
    if (v.y === r.y && v.h === r.h && v.w === r.w && v.pagina === r.pagina) continue;
    // ao lado: na mesma altura, ou à direita de uma região alta que desceu, na linha de texto dela
    const aoLado = Math.abs(v.y - y) < depois.grade / 2 || (x >= v.x + v.w && y > v.y && y < v.y + v.h && (v.y !== r.y || v.pagina !== r.pagina));
    if (!aoLado && (v.y > y || x < r.x || x >= r.x + r.w)) continue;
    const [p, , yy] = aoLado ? [r.pagina, x, Math.max(depois.margem, Math.round((r.y + (y - v.y)) * 10) / 10)] : linhaAbaixo(depois, r.id)!;
    if (p > onde[0] || (p === onde[0] && yy > onde[2])) onde = [p, x, yy];
  }
  return onde;
}

function sobrepoemNaHorizontal(a: Regiao, b: Regiao): boolean {
  return a.x < b.x + b.w && b.x < a.x + a.w;
}

const COBRE_MM = 1; // a caixa tem folga em volta do que se lê: menos que isto não esconde nada
/** Uma fica por cima da outra, à vista? */
export function cobre(a: Regiao, b: Regiao): boolean {
  return a.pagina === b.pagina && Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x) > COBRE_MM && Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y) > COBRE_MM;
}

/** Quanto da caixa não tem letra, em cima e embaixo: a linha simples tem 9 mm de caixa e uns 5 de letra; a fração e a matriz enchem quase tudo. */
const folgaDaCaixa = (r: Regiao): number => (r.tipo === 'formula' && r.h <= 10 ? 2 : 0.5);
/** Ao abrir: a letra de uma fica por cima da letra da outra? `cobre` olha a caixa, e separava contas que se liam bem, uma logo abaixo da outra. */
export function tampa(a: Regiao, b: Regiao): boolean {
  return cobre(a, b) && Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y) > COBRE_MM + folgaDaCaixa(a) + folgaDaCaixa(b);
}

/** As regiões encostadas por baixo descem até o fim da que cresceu (em cascata); a que passa do fim da página vai
 *  para o topo da próxima. Regiões acima não se movem. Decisão 1 do professor (opção A): a
 *  linha desce inteira. As regiões que começavam na mesma linha da que foi empurrada (topo a menos de meio passo da
 *  grade) descem o mesmo tanto, em cascata, e passam de página juntas.
 *  O empurrão nunca troca a ordem de leitura entre duas regiões: a que cresce não mexe no que vem antes dela, e quem ficaria na frente de uma que desceu desce também
 *  (manterOrdem). Só a pessoa muda a ordem. `daPessoa`: as origens foram postas ali por ela, ao criar, colar ou arrastar, e o lugar delas é o novo.
 *  E ninguém fica por cima de ninguém: quando a que cresceu alcança uma vizinha um pouco mais alta, desce a que vem depois na leitura. `antes` é a que cresceu, com o tamanho
 *  de antes: o que ela já cobria fica como a pessoa deixou. */
export function empurrarAbaixo(f: Folha, origens: string[], daPessoa = false, comLinha = true, antes: Regiao | null = null): Folha {
  const ordemAntes = ordemDeLeitura(f), lugar = new Map(ordemAntes.map((id, k) => [id, k]));
  const primeira = Math.min(...origens.map((id) => lugar.get(id) ?? Infinity));
  const vemAntes = (id: string) => !daPessoa && (lugar.get(id) ?? Infinity) < primeira;
  const [, altura] = tamanhoPagina(f);
  const fundo = altura - f.margem;
  const fora = escondidas(f); // o conteúdo de uma seção fechada não empurra nem é empurrado; vai com a linha dela
  const regioes = f.regioes.filter((r) => !fora.has(r.id)).map((r) => ({ ...r }));
  const porId = new Map(regioes.map((r) => [r.id, r]));
  const inicio = new Map(regioes.map((r) => [r.id, [r.pagina, r.y] as const])); // a linha de cada uma, antes de tudo
  const tolerancia = f.grade / 2;
  const fila = [...origens];
  const mesmaLinha = (a: Regiao, b: Regiao) => { const [p, y] = inicio.get(a.id)!, [q, z] = inicio.get(b.id)!; return p === q && Math.abs(y - z) < tolerancia; };
  // desce s para (pagina, y) e leva junto quem começava na mesma linha e ainda está nela. Se quem empurrou é da própria linha, ela se parte ali: levá-la junto faria as duas descerem sem fim
  const descer = (s: Regiao, pagina: number, y: number, porQuem?: Regiao): void => {
    const eraY = s.y, eraPagina = s.pagina, partiu = !comLinha || (!!porQuem && mesmaLinha(porQuem, s));
    s.y = y;
    s.pagina = pagina;
    fila.push(s.id);
    if (partiu) return;
    const [p0, y0] = inicio.get(s.id)!;
    for (const t of regioes) {
      const [tp0, ty0] = inicio.get(t.id)!;
      if (t === s || origens.includes(t.id) || vemAntes(t.id) || tp0 !== p0 || Math.abs(ty0 - y0) >= tolerancia) continue;
      if (t.pagina !== eraPagina || Math.abs(t.y - eraY - (ty0 - y0)) > 1e-6) continue; // já se separou
      // O arquivo guarda décimos. Usar aqui a mesma posição, antes de comparar as faixas.
      let ty = Math.max(f.margem, Math.round((y + (ty0 - y0)) * 10) / 10);
      let tp = pagina;
      if (ty + t.h > fundo) {
        if (t.h > fundo - f.margem) continue; // não cabe em página nenhuma: fica
        tp++;
        ty = f.margem;
      }
      if (tp > t.pagina || (tp === t.pagina && ty > t.y)) descer(t, tp, ty);
    }
  };
  const cobreAgora = (a: Regiao, s: Regiao) => s.tipo !== 'quebra' && a.tipo !== 'quebra' && cobre(a, s) && !(antes && [a.id, s.id].includes(antes.id)
    && [a, s].every((r) => { const [p, y] = inicio.get(r.id)!; return r.pagina === p && r.y === y; }) && cobre(antes, a.id === antes.id ? s : a));
  const cabe = (r: Regiao) => r.h <= fundo - f.margem;
  let passos = 0;
  while (fila.length && passos++ < (comLinha ? 200 + 40 * regioes.length : MAX_PASSOS)) {
    const a = porId.get(fila.shift()!);
    if (!a) continue;
    if (!daPessoa && cabe(a)) { // alargou por baixo de quem vem antes: quem desce é ela, com a linha dela
      const alta = regioes.filter((s) => s.id !== a.id && lugar.get(s.id)! < lugar.get(a.id)! && cobreAgora(a, s)).sort((p, q) => q.y + q.h - p.y - p.h)[0];
      if (alta) {
        const y = encaixarAcima(alta.y + alta.h, f.grade);
        if (y + a.h > fundo) descer(a, a.pagina + 1, f.margem, alta); else descer(a, a.pagina, y, alta);
        continue;
      }
    }
    const abaixo = regioes
      .filter((s) => s.id !== a.id && s.pagina === a.pagina && s.y < a.y + a.h && sobrepoemNaHorizontal(a, s) && (s.y >= a.y || (cabe(s) && lugar.get(s.id)! > lugar.get(a.id)! && cobreAgora(a, s))))
      .sort((p, q) => p.y - q.y || p.x - q.x);
    for (const s of abaixo) {
      // empate: na mesma altura, a que veio primeiro (a origem) fica; a outra desce
      if (s.y === a.y && origens.includes(s.id) && !origens.includes(a.id)) continue;
      if (!daPessoa && lugar.get(s.id)! < lugar.get(a.id)!) continue; // nunca para cima na leitura: quem vem antes não desce por causa de quem vem depois
      let y = encaixarAcima(a.y + a.h, f.grade);
      let pagina = s.pagina;
      if (y + s.h > fundo) {
        if (s.y === f.margem && s.h > fundo - f.margem) continue; // não cabe em página nenhuma: fica
        pagina++;
        y = f.margem;
      }
      if (y !== s.y || pagina !== s.pagina) descer(s, pagina, y, a);
    }
  }
  if (fila.length && comLinha) return empurrarAbaixo(f, origens, daPessoa, false, antes); // linhas cruzadas, uma puxando a outra: cada região desce por si, e isso termina
  const novas = new Map(regioes.map((r) => [r.id, r]));
  const g = levarConteudo(f, trocar(f, f.regioes.map((r) => novas.get(r.id) ?? r)));
  if (!daPessoa) {
    const pronta = manterOrdem(g, ordemAntes);
    if (mesmaOrdemDoMotor(f, pronta)) return pronta;
    return antes ? separarCobertas(f) : f;
  }
  // o que a pessoa pôs fica no lugar que ficou; as outras, entre elas, como estavam
  const dela = new Set(origens), outras = ordemAntes.filter((id) => !dela.has(id));
  let k = 0;
  const pronta = manterOrdem(g, ordemDeLeitura(g).map((id) => (dela.has(id) ? id : outras[k++])));
  return mesmaOrdemDoMotor(f, pronta, origens) ? pronta : f;
}

type Posicao = Pick<Regiao, 'id' | 'pagina' | 'x' | 'y' | 'secao'>;
type ItemDoMotor = Posicao & { tipo?: 'secao'; latex?: string; grafico?: string; em_texto?: boolean };
type Entrada = ItemDoMotor & { origem: string };

/** A lista enviada pela folha, sem as opções de exibição. A posição de uma fórmula
 *  em linha é a do texto mais o passo de cada trecho, inclusive após um trecho vazio. */
function projetar(f: Folha) {
  const secoes = new Set(f.regioes.filter((r) => r.tipo === 'secao').map((r) => r.id));
  const contas: Entrada[] = [], titulos: Entrada[] = [], trechos: Entrada[] = [];
  for (const r of f.regioes) {
    const { id, pagina, x, y } = r;
    if (r.tipo === 'secao') { titulos.push({ origem: id, id, pagina, x, y, tipo: 'secao' }); continue; }
    const pos: Entrada = { origem: id, id, pagina, x, y };
    if (r.secao && secoes.has(r.secao)) pos.secao = r.secao;
    if (r.tipo === 'texto') {
      formulasDoTexto(r.conteudo).forEach((latex, i) => {
        if (!latex.trim()) return;
        // Uma fórmula em linha não é um campo de letras editável. O id
        // sozinho não identifica a origem, pois uma caixa pode se chamar t~f1.
        const trecho: Entrada = { ...pos, id: idDaFormulaNoTexto(id, i + 1), x: x + (i + 1) * PASSO_DA_FORMULA_NO_TEXTO, latex };
        if (textoCru(latex) !== null) trecho.em_texto = true;
        trechos.push(trecho);
      });
    } else if ((r.tipo === 'formula' || r.tipo === 'grafico') && r.conteudo.trim()) {
      contas.push(r.tipo === 'grafico' ? { ...pos, grafico: r.conteudo } : { ...pos, latex: r.conteudo });
    }
  }
  return { contas, titulos, trechos };
}

/** As opções pertencem à caixa da fórmula ou do gráfico, não aos trechos de texto.
 *  A origem é interna e não se deduz da grafia do id escolhido para a caixa. */
export function itensDoMotor(f: Folha, opcoes?: (item: ItemDoMotor) => object): ItemDoMotor[] {
  const { contas, titulos, trechos } = projetar(f);
  return contas.concat(titulos, trechos).map(({ origem, ...r }) =>
    opcoes && !r.tipo && origem === r.id ? { ...r, ...opcoes(r) } : r);
}

function comSecoes<T extends Posicao & { tipo?: string }>(regioes: T[]): T[] {
  const secoes = new Set(regioes.filter((r) => r.tipo === 'secao').map((r) => r.id));
  const dentro = new Map<string, T[]>(), soltas: T[] = [];
  for (const r of regioes) {
    if (r.tipo !== 'secao' && r.secao && secoes.has(r.secao)) {
      if (!dentro.has(r.secao)) dentro.set(r.secao, []);
      dentro.get(r.secao)!.push(r);
    } else soltas.push(r);
  }
  const saida: T[] = [];
  for (const r of ordemDeCalculo(soltas)) {
    saida.push(r);
    if (dentro.has(r.id)) saida.push(...ordemDeCalculo(dentro.get(r.id)!));
  }
  return saida;
}

/** Como em cli.calcular_regioes_latex: os títulos entram por último no desempate
 *  e só são retirados depois de expandir as seções, inclusive as recolhidas. */
function listaDoMotor(f: Folha): Entrada[] {
  const { contas, trechos, titulos } = projetar(f);
  return contas.concat(trechos, titulos);
}

function emOrdemDoMotor(f: Folha): Entrada[] {
  return comSecoes(listaDoMotor(f));
}

export function ordemDoMotor(f: Folha, livres?: Set<string>): string[] {
  return emOrdemDoMotor(f).filter((r) => !r.tipo && !livres?.has(r.origem)).map((r) => r.id);
}

/** Ordenar antes de filtrar: até uma conta recém-inserida delimita a faixa. */
export function mesmaOrdemDoMotor(antes: Folha, depois: Folha, movidas: string[] = []): boolean {
  if (antes === depois) return true;
  const livres = new Set(movidas);
  const a = ordemDoMotor(antes, livres), b = ordemDoMotor(depois, livres);
  const antigos = new Set(a), novos = new Set(b);
  const comuns = b.filter((id) => antigos.has(id));
  let i = 0;
  return a.every((id) => !novos.has(id) || id === comuns[i++]);
}

/** Para posicionar, cada texto ocupa um lugar só. Regiões sem cálculo mantêm
 *  seus lugares na lista visual sem decidir a ordem relativa das contas. */
export function ordemDeLeitura(f: Folha): string[] {
  const visual = comSecoes(f.regioes);
  const contas = new Set(emOrdemDoMotor(f).map((r) => r.origem));
  const ids = [...contas];
  let k = 0;
  return visual.map((r) => contas.has(r.id) ? ids[k++] : r.id);
}

/** A folha com as regiões na ordem de leitura pedida. Percorre uma por uma: a que ficou antes da anterior desce para depois dela, sem cobrir o que já está no lugar. Ninguém sobe, e cada
 *  uma se acerta uma vez só, então isto sempre termina. Quem já está certo não se move. */
export function manterOrdem(f: Folha, ordem: string[]): Folha {
  const igual = (g: Folha) => ordemDeLeitura(g).every((id, k) => id === ordem[k]);
  if (igual(f)) return f;
  const g = levarConteudo(f, acertarOrdem(f, ordem, false));
  return igual(g) ? g : acertarOrdem(g, ordem, true);
}

/** As contas em que a pessoa não tocou continuam, entre elas, na ordem de antes. Uma linha de leitura junta o que está a menos de 2,5 mm: uma região a mais ou a menos muda onde a linha começa, e outras
 *  duas, desalinhadas em 1 ou 2 mm, trocavam de vez. As tocadas ficam onde foram postas. Se nada mudou, ninguém se mexe. */
function guardarOrdem(antes: Folha, depois: Folha, tocadas: string[], mover = true): Folha {
  const dela = new Set(tocadas), ha = new Set(depois.regioes.map((r) => r.id)), agora = ordemDeLeitura(depois);
  const outras = ordemDeLeitura(antes).filter((id) => ha.has(id) && !dela.has(id));
  let k = 0;
  let pronta = depois;
  if (!agora.every((id) => dela.has(id) || id === outras[k++])) {
    k = 0;
    pronta = manterOrdem(depois, agora.map((id) => (dela.has(id) ? id : outras[k++])));
  }
  const livres = mover ? tocadas : [];
  if (mesmaOrdemDoMotor(antes, pronta, livres)) return pronta;

  // Se o ajuste automático separou trechos intercalados, tente conservar
  // o lugar original das demais caixas sem perder a edição solicitada.
  const originais = new Map(antes.regioes.map((r) => [r.id, r]));
  const parada = trocar(depois, depois.regioes.map((r) => dela.has(r.id) ? r : originais.get(r.id) ?? r));
  return mesmaOrdemDoMotor(antes, parada, livres) ? parada : antes;
}

/** Ao abrir uma folha: a conta que já vinha coberta desce para se ler, e a ordem de leitura fica. Fórmula com fórmula ou com texto se embaralham. Imagem e gráfico só escondem o que está
 *  atrás deles na lista: a anotação posta por cima de uma figura fica onde a pessoa pôs. O resto não se mexe. */
export function separarCobertas(f: Folha): Folha {
  if (!f.empurrar) return f;
  const naLista = new Map(f.regioes.map((r, k) => [r.id, k])), fundo = tamanhoPagina(f)[1] - f.margem;
  const conta = (r: Regiao) => r.tipo === 'formula', figura = (r: Regiao) => r.tipo === 'imagem' || r.tipo === 'grafico';
  const esconde = (a: Regiao, b: Regiao) => {
    if (a.h > fundo - f.margem || b.h > fundo - f.margem) return false; // maior que a página: não tem para onde ir
    if (conta(a) && conta(b) || conta(a) && b.tipo === 'texto' || conta(b) && a.tipo === 'texto') return true;
    const [atras, frente] = naLista.get(a.id)! < naLista.get(b.id)! ? [a, b] : [b, a];
    return figura(frente) && (conta(atras) || atras.tipo === 'grafico');
  };
  const fora = escondidas(f), v = f.regioes.filter((r) => !fora.has(r.id));
  if (!v.some((a, k) => v.slice(k + 1).some((b) => tampa(a, b) && esconde(a, b)))) return f;
  const ordem = ordemDeLeitura(f);
  const pronta = manterOrdem(levarConteudo(f, acertarOrdem(f, ordem, false, (a, b) => tampa(a, b) && esconde(a, b))), ordem);
  return mesmaOrdemDoMotor(f, pronta) ? pronta : f;
}

/** Uma passada de manterOrdem: as regiões à vista ou, com `soEscondidas`, o conteúdo das seções fechadas, que não cobre ninguém. `separar`: os
 *  pares que não podem ficar um por cima do outro mesmo que ninguém os tenha mexido. */
function acertarOrdem(f: Folha, ordem: string[], soEscondidas: boolean, separar: (a: Regiao, b: Regiao) => boolean = () => false): Folha {
  const [, altura] = tamanhoPagina(f), fundo = altura - f.margem, fora = escondidas(f);
  const porId = new Map(f.regioes.map((r) => [r.id, { ...r }])), secoes = new Set(f.regioes.filter((r) => r.tipo === 'secao').map((r) => r.id));
  const empilhado = (pagina: number, y: number) => pagina * 10_000 + y;
  /** A última linha de leitura de cada grupo (as soltas, e o conteúdo de cada seção): o topo mais alto dela, o mais baixo, o x e o topo da última região, e onde a linha de antes começa. */
  const linhas = new Map<string, { topo: number; x: number; y: number; antes: number; dela: number; lista: number }>();
  // A primeira região visual da faixa pode ser só uma legenda. Exigir também
  // a distância até a primeira que efetivamente participa da ordem do motor.
  const calculadas = new Map<string, { inicio: number; fim: number; indice: number }>();
  listaDoMotor(f).forEach(({ origem: chave, x }, indice) => {
    calculadas.set(chave, { inicio: calculadas.get(chave)?.inicio ?? x, fim: x, indice });
  });
  const naLista = new Map(f.regioes.map((r, k) => [r.id, k]));
  const postas: Regiao[] = [], mexidas = new Set<string>();
  for (const id of ordem) {
    const r = porId.get(id);
    if (!r || fora.has(id) !== soEscondidas) continue;
    const grupo = r.tipo !== 'secao' && r.secao && secoes.has(r.secao) ? r.secao : '';
    const conta = calculadas.get(id);
    const chaves = [{ chave: grupo, inicio: r.x, fim: r.x, indice: naLista.get(id)! }];
    if (conta) chaves.push({ chave: '~' + grupo, ...conta });
    let pagina = r.pagina, y = r.y;
    const descer = (p: number, novo: number) => {
      if (novo + r.h > fundo && (r.h <= fundo - f.margem || novo > fundo - f.grade)) { p++; novo = f.margem; } // a maior que a página fica, se ainda aparece nela
      if (empilhado(p, novo) > empilhado(pagina, y)) { pagina = p; y = novo; mexidas.add(id); return true; }
      return false;
    };
    for (let voltas = 0, mudou = true; mudou && voltas < 1000; voltas++) {
      mudou = false;
      const e = empilhado(pagina, y);
      for (const { chave, inicio, indice } of chaves) {
        const l = linhas.get(chave);
        if (!l) continue;
        const mesmaLinha = !outraFaixa(Math.max(e, l.y), Math.min(e, l.topo)) && outraFaixa(Math.min(e, l.topo), l.antes) && (inicio > l.x || (inicio === l.x && (e > l.dela || (e === l.dela && indice > l.lista)))); // no mesmo ponto, decide a posição na lista
        if (!mesmaLinha && !outraFaixa(e, l.topo)) {
          const p = Math.floor(l.topo / 10_000);
          mudou = descer(p, encaixarAcima(l.topo - p * 10_000 + MESMA_ALTURA_MM, f.grade));
          if (mudou) break;
        }
      }
      if (mudou) continue;
      if (!soEscondidas) for (const q of postas) {
        const voltou = cobre({ ...r, pagina, y }, q) && separar(q, { ...r, pagina, y });
        if (q.pagina !== pagina || (!voltou && !mexidas.has(id) && !mexidas.has(q.id))) continue; // o que já se cobria antes, e ninguém mexeu, fica
        if (q.tipo === 'quebra' && q.y > f.margem && y >= q.y) mudou = descer(pagina + 1, f.margem);
        else if (sobrepoemNaHorizontal(q, r) && y < q.y + q.h && q.y < y + r.h) mudou = descer(pagina, encaixarAcima(q.y + q.h, f.grade));
        if (mudou) break;
      }
    }
    r.pagina = pagina; r.y = y;
    const e = empilhado(pagina, y);
    for (const { chave, fim, indice } of chaves) {
      const l = linhas.get(chave);
      if (l && !outraFaixa(Math.max(e, l.y), Math.min(e, l.topo))) linhas.set(chave, { topo: Math.min(e, l.topo), x: fim, y: Math.max(e, l.y), antes: l.antes, dela: e, lista: indice });
      else linhas.set(chave, { topo: e, x: fim, y: e, antes: l?.topo ?? -Infinity, dela: e, lista: indice });
    }
    postas.push(r);
  }
  return trocar(f, f.regioes.map((r) => porId.get(r.id)!));
}

export function apagar(f: Folha, ids: string[]): Folha {
  const fora = new Set(comConteudo(f, ids, true)); // a seção vai com o que está dentro; a trancada fica
  return guardarOrdem(f, trocar(f, f.regioes.filter((r) => !fora.has(r.id))), []);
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
  const h = f.empurrar ? empurrarAbaixo(g, ids, true) : g;
  const pronta = guardarOrdem(f, ajustarSecoes(h, ids.filter((id) => !novas.find((r) => r.id === id)?.secao)), ids);
  return [pronta, pronta === f ? [] : ids];
}

/** Ordem de cálculo: página, depois o topo; topos a menos de 2,5 mm são a mesma altura e vão da
 *  esquerda para a direita. A mesma regra do motor (motor/mc_motor/calculo.py). */
export function ordemDeCalculo<T extends Posicao>(regioes: T[]): T[] {
  const por = [...regioes].sort((a, b) => a.pagina - b.pagina || a.y - b.y || a.x - b.x);
  const saida: T[] = [];
  let faixa: T[] = [];
  for (const r of por) {
    if (faixa.length && (r.pagina !== faixa[0].pagina || outraFaixa(r.y, faixa[0].y))) {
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
  const descem = linhasInteiras(f, new Set(f.regioes.filter((r) => r.pagina === p && r.y >= yi).map((r) => r.id)));
  const regioes = f.regioes.map((r) => {
    if (r.pagina > p) return { ...r, pagina: r.pagina + 1 };
    if (descem.has(r.id)) return { ...r, pagina: p + 1, y: encaixar(f.margem + Math.max(0, r.y - yi), f.grade) };
    return r;
  });
  const pronta = comAMesmaOrdem(respeitarQuebras(trocar(f, [...regioes, q], { proximo: f.proximo + 1 })), ordemDeLeitura(f));
  return mesmaOrdemDoMotor(f, pronta) ? [pronta, id] : [f, ''];
}

/** Os ids, com o resto da linha de leitura de cada um: numa linha torta, com topos a menos de 2,5 mm, a quebra não separa quem se lê junto. */
function linhasInteiras(f: Folha, ids: Set<string>): Set<string> {
  const fora = escondidas(f), saida = new Set(ids), grupos = new Map<string, Regiao[]>();
  for (const r of f.regioes) if (r.tipo !== 'quebra' && !fora.has(r.id)) grupos.set(r.secao ?? '', [...(grupos.get(r.secao ?? '') ?? []), r]);
  for (const grupo of grupos.values()) {
    let linha: Regiao[] = [];
    const fechar = () => { if (linha.some((r) => ids.has(r.id))) for (const r of linha) saida.add(r.id); };
    for (const r of [...grupo].sort((a, b) => a.pagina - b.pagina || a.y - b.y)) {
      if (linha.length && (r.pagina !== linha[0].pagina || outraFaixa(r.y, linha[0].y))) { fechar(); linha = []; }
      linha.push(r);
    }
    fechar();
  }
  return saida;
}
/** As quebras não calculam: ficam onde estão, e as outras regiões, entre elas, na ordem dada. */
function comAMesmaOrdem(g: Folha, ordemAntes: string[]): Folha {
  const quebras = new Set(g.regioes.filter((r) => r.tipo === 'quebra').map((r) => r.id)), outras = ordemAntes.filter((id) => !quebras.has(id));
  let k = 0;
  return manterOrdem(g, ordemDeLeitura(g).map((id) => (quebras.has(id) ? id : outras[k++])));
}

/** A paginação com quebras: nada fica abaixo de uma quebra na mesma página. O que foi parar lá (arrastado, colado,
 *  empurrado) desce para a página seguinte, no mesmo vão que tinha da quebra, e empurra o que já estava lá. Uma quebra
 *  no topo da página (empurrada para lá) não quebra nada. Sem quebras, devolve a mesma folha. */
export function respeitarQuebras(f: Folha): Folha {
  if (!f.regioes.some((r) => r.tipo === 'quebra')) return f;
  const ordemAntes = ordemDeLeitura(f);
  let g = f;
  const ordem = f.regioes.filter((r) => r.tipo === 'quebra').sort((a, b) => a.pagina - b.pagina || a.y - b.y).map((r) => r.id);
  for (const qid of ordem) {
    const q = g.regioes.find((r) => r.id === qid);
    if (!q || q.y <= f.margem + 1e-9) continue;
    const fim = q.y + q.h;
    const fora = escondidas(g);
    const abaixo = linhasInteiras(g, new Set(g.regioes.filter((r) => r.id !== q.id && !fora.has(r.id) && r.pagina === q.pagina && r.y >= q.y).map((r) => r.id)));
    if (!abaixo.size) continue;
    const regioes = g.regioes.map((r) => abaixo.has(r.id)
      ? { ...r, pagina: r.pagina + 1, y: encaixar(f.margem + Math.max(0, r.y - fim), f.grade) } : r);
    g = empurrarAbaixo(levarConteudo(g, trocar(g, regioes)), [...abaixo]);
  }
  const pronta = g === f ? f : comAMesmaOrdem(g, ordemAntes);
  return mesmaOrdemDoMotor(f, pronta) ? pronta : f;
}

// ---- seções recolhíveis ----
// A seção é uma região `secao` (a linha da seta e do título, na largura útil). O que está dentro leva `secao` com o
// id dela e guarda a posição que tem com a seção aberta. Fechada, o conteúdo some da tela e as regiões de baixo sobem;
// aberta, descem de novo. O motor calcula o conteúdo no lugar da linha da seção (motor/mc_motor/calculo.py,
// ordem_com_secoes), então a conta não muda ao fechar.

/** Altura da linha da seção (mm). */
export const ALTURA_SECAO = 7;
export const TITULO_SECAO = t('secao.secao');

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

/** Desloca regiões na mesma página (dy em mm) e passa para a página seguinte o que sair pelo fim, mantendo o vão. A que é mais alta que a página não cabe em nenhuma: ao descer, passa uma vez
 *  só, para o topo da seguinte; ao subir, não passa. `volta`: a seção se abre, e ela desce no lugar, para ficar onde estava antes de fechar. O conteúdo escondido vai com a linha da seção dele. */
function deslocar(f: Folha, ids: Set<string>, dy: number, volta = false): Folha {
  const [, altura] = tamanhoPagina(f);
  const fundo = altura - f.margem, util = altura - 2 * f.margem;
  const passaram: string[] = [], fora = escondidas(f);
  const regioes = f.regioes.map((r) => {
    if (!ids.has(r.id)) return r;
    let y = r.y + dy, pagina = r.pagina;
    if (r.h > util + 1e-9) {
      if (dy > 0 && !((volta || fora.has(r.id)) && y <= fundo - f.grade + 1e-9)) { y = f.margem; pagina++; }
    } else while (y + r.h > fundo + 1e-9 && pagina < 10_000) { y = Math.max(f.margem, y - util); pagina++; }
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

const idsAbaixo = (f: Folha, s: Regiao): string => [...abaixoDaSecao(f, s)].sort().join(' ');
const maisAlta = (f: Folha, s: Regiao): number | null => { const a = abaixoDaSecao(f, s), y = f.regioes.filter((r) => a.has(r.id)).map((r) => r.y); return y.length ? Math.round(Math.min(...y) * 10) / 10 : null; };
/** O que subiu em cada seção fechada, para o cabeçalho do arquivo: `s1 35 40` é a seção, os mm e o topo da primeira região abaixo dela. "" se não há o que dizer. */
export function recuosParaTexto(f: Folha): string {
  return f.regioes.flatMap((s) => (s.tipo === 'secao' && s.fechada && s.recuo && s.recuo.ids === idsAbaixo(f, s) && s.recuo.mm !== faixaDaSecao(f, s)[1] - faixaDaSecao(f, s)[0] ? [`${s.id} ${Math.round(s.recuo.mm * 10) / 10} ${maisAlta(f, s)}`] : [])).join('; ');
}
/** Se a folha foi mexida por fora, ou numa versão que não conhece a linha, o topo não confere, e a seção abre como sempre: o que está abaixo desce a altura inteira do conteúdo. */
export function comRecuos(f: Folha, texto: string): Folha {
  const dados = new Map(texto.split(';').map((t) => t.trim().split(/\s+/)).filter((p) => p.length === 3).map(([id, mm, y]) => [id, [Number(mm), Number(y)]]));
  if (!dados.size) return f;
  return trocar(f, f.regioes.map((s) => {
    const [mm, y] = dados.get(s.id) ?? [NaN, NaN];
    if (s.tipo !== 'secao' || !s.fechada || !(mm >= 0) || y !== maisAlta(f, s)) return s;
    const [topo, fim] = faixaDaSecao(f, s);
    return mm < fim - topo ? { ...s, recuo: { mm, ids: idsAbaixo(f, s) } } : s;
  }));
}

const retrato = (f: Folha): string => f.regioes.map((r) => [r.id, r.pagina, r.x, r.y, r.w, r.h, r.secao ?? ''].join(' ')).join(';');

/** Seta da seção: fecha (o conteúdo some e o de baixo sobe) ou abre (o de baixo desce). Um passo só no Desfazer. */
export function alternarSecao(f: Folha, sid: string): Folha {
  const s = secaoDe(f, sid);
  if (!s) return f;
  const pronta = reposicionarSecao(f, s);
  if (mesmaOrdemDoMotor(f, pronta)) return pronta;
  // Dois textos sobrepostos podem ter trechos intercalados. Abra ou feche
  // sem deslocar as caixas se não for possível separá-los com a ordem original.
  return trocar(f, f.regioes.map((r) => r.id === sid ? { ...r, fechada: !s.fechada, recuo: undefined } : r));
}

function reposicionarSecao(f: Folha, s: Regiao): Folha {
  const sid = s.id;
  const [topo, fim] = faixaDaSecao(f, s);
  const abaixo = abaixoDaSecao(f, s);
  const ids = idsAbaixo(f, s), { recuo, ...sem } = s;
  if (s.fechada && recuo?.lugares && recuo.retrato === retrato(f)) { // nada mudou desde que fechou: cada uma volta exatamente para onde estava
    return trocar(f, f.regioes.map((r) => { const l = recuo.lugares!.get(r.id); return r.id === sid ? { ...sem, fechada: false } : l ? { ...r, pagina: l[0], y: l[1] } : r; }));
  }
  // ao fechar, a mais alta das de baixo para logo depois da linha da seção, também se estava ao lado do fim do conteúdo; ao abrir, elas voltam o que subiram
  const alto = Math.min(fim, ...f.regioes.filter((r) => abaixo.has(r.id)).map((r) => r.y));
  const mm = s.fechada ? (recuo?.ids === ids ? recuo.mm : fim - topo) : Math.max(0, alto - topo);
  const ordem = ordemDeLeitura(f), nova: Regiao = { ...sem, fechada: !s.fechada };
  const g = manterOrdem(deslocar(trocar(f, f.regioes.map((r) => (r.id === sid ? nova : r))), abaixo, s.fechada ? mm : -mm, s.fechada), ordem); // o que sobe não passa na frente do que estava ao lado da seção
  if (s.fechada) {
    if (!f.empurrar) return g;
    const separada = levarConteudo(g, acertarOrdem(g, ordem, false, (a, b) => (a.secao === sid) !== (b.secao === sid)));
    // Conserve a descida que abriu espaço para a seção, mesmo se duas
    // caixas de texto intercaladas não puderem ser separadas entre si.
    return mesmaOrdemDoMotor(f, separada) ? separada : g;
  }
  const lugares = new Map(f.regioes.map((r) => [r.id, [r.pagina, r.y] as [number, number]]));
  return trocar(g, g.regioes.map((r) => (r.id === sid ? { ...r, recuo: { mm, ids, lugares, retrato: retrato(g) } } : r)));
}

/** Fecha ou abre todas as seções (PDF e impressão, Configurar página). */
export function todasAsSecoes(f: Folha, fechadas: boolean): Folha {
  let g = f;
  const ordem = f.regioes.filter((r) => r.tipo === 'secao').sort((a, b) => b.pagina - a.pagina || b.y - a.y).map((r) => r.id);
  if (!fechadas) ordem.reverse(); // abre na ordem contrária à de fechar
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
 *  e o que estiver dali para baixo desce. Devolve a folha e o id da seção. As escolhidas que não são seguidas na leitura (com outra seção no meio, por exemplo) não cabem num bloco só sem mudar a
 *  ordem das contas: devolve a mesma folha e o id vazio. */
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
  // criada no meio de outra seção, a de antes acaba ali: o que vinha nela depois fica solto, abaixo da nova. Se continuasse na de antes, seria calculado antes do que a nova pegou
  const antes = ordemDeLeitura(f), k = antes.findIndex((i) => dentro.has(i)), partida = f.regioes.find((r) => r.id === antes[k])?.secao, depois = new Set(partida ? antes.slice(k) : []);
  const marcadas = f.regioes.map((r) => {
    if (dentro.has(r.id)) return { ...r, secao: id };
    return partida && r.secao === partida && depois.has(r.id) ? comSecao(r, undefined) : r;
  });
  const g = deslocar(trocar(f, [...marcadas, s], { proximo: f.proximo + 1 }), abaixo, descer);
  // o que passou de página não troca de vez com a conta que estava na mesma linha: a seção e o que ela pegou ficam juntos, e o resto, na ordem de antes
  let n = 0;
  const ordem = dentro.size ? [...antes.slice(0, k), id, ...antes.filter((i) => dentro.has(i)), ...antes.slice(k).filter((i) => !dentro.has(i))]
    : ordemDeLeitura(g).map((i) => (i === id ? i : antes[n++]));
  const pronta = manterOrdem(g, ordem);
  return mesmaOrdemDoMotor(f, pronta) ? [pronta, id] : [f, ''];
}

/** Os pares em que uma das regiões pedidas se lê antes e aparece depois, ou o contrário, entre as que estão à vista. É o que acontece no meio de uma seção: ela se calcula inteira, no lugar da linha dela. */
function trocadas(f: Folha, ids: string[]): string[] {
  const fora = escondidas(f);
  // No ponto de inserção ainda não se digitou a primeira tecla. Simule
  // apenas a caixa que se está colocando ali para testar o destino.
  const candidatas = new Set(ids);
  const teste = { ...f, regioes: f.regioes.map((r) => {
    if (!candidatas.has(r.id)) return r;
    if (r.tipo === 'texto' && !formulasDoTexto(r.conteudo).some((s) => s.trim())) return { ...r, conteudo: '[1]{formula}' };
    if ((r.tipo === 'formula' || r.tipo === 'grafico') && !r.conteudo.trim()) return { ...r, conteudo: '1' };
    return r;
  }) };
  const itens = listaDoMotor(teste);
  const visivel = (r: Entrada) => !r.tipo && !fora.has(r.origem);
  const visiveis = (lista: Entrada[]) => [...new Set(lista.filter(visivel).map((r) => r.origem))];
  const vistas = visiveis(ordemDeCalculo(itens.filter(visivel)));
  const lidas = visiveis(comSecoes(itens));
  if (lidas.every((id, k) => id === vistas[k])) return [];
  const vez = new Map(lidas.map((id, k) => [id, k])), saida: string[] = [];
  for (const id of new Set(ids)) {
    const a = vistas.indexOf(id), b = vez.get(id);
    if (a >= 0) vistas.forEach((j, k) => { if (j !== id && (k < a) !== (vez.get(j)! < b!)) saida.push(`${id} ${j}`); });
  }
  return saida;
}

/** Depois de criar, colar ou arrastar: alguma das regiões ficou num lugar em que se calcula fora da ordem em que aparece? (No meio de uma seção trancada, ou uma seção no meio de outra.) */
export function foraDaOrdem(antes: Folha, depois: Folha, ids: string[]): boolean {
  const velhas = new Set(trocadas(antes, ids));
  return trocadas(depois, ids).some((p) => !velhas.has(p));
}

function comSecao(r: Regiao, secao: string | undefined): Regiao {
  const { secao: _, ...solta } = r;
  return secao ? { ...solta, secao } : solta;
}

/** Quem é da seção (depois de criar, colar ou arrastar): a região cuja beirada de cima cai na faixa de uma seção
 *  aberta e destrancada, na mesma página, entra nela; a que saiu da faixa da sua seção aberta fica solta. Se com
 *  isso ela se calcula fora da ordem em que aparece (encostada no título, ou onde a seção continua na outra página), entra ou sai da seção que acerta a ordem. */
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
    return comSecao(r, undefined);
  });
  let g = mudou ? trocar(f, regioes) : f;
  for (let volta = 0, mexeu = true; mexeu && volta < 4; volta++) {
    mexeu = false;
    for (const id of new Set(trocadas(g, ids).map((p) => p.split(' ')[0]))) {
      const r = g.regioes.find((q) => q.id === id)!;
      let melhor = trocadas(g, [id]).length;
      for (const casa of [undefined, ...abertas.filter((s) => !s.trancada).map((s) => s.id)]) {
        if (!melhor || casa === r.secao || presa(g, r)) continue;
        const outra = trocar(g, g.regioes.map((q) => (q.id === id ? comSecao(q, casa) : q))), erradas = trocadas(outra, [id]).length;
        if (erradas < melhor) { melhor = erradas; g = outra; mexeu = true; }
      }
    }
  }
  return g;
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
