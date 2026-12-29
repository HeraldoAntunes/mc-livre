<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT

  O editor de fórmulas (o <math-field> do MathLive) em dois jeitos: para escrever (editable) e só para mostrar LaTeX.
  As regras das teclas moram em teclasFormula.ts; aqui elas só são aplicadas ao editor. Também ficam aqui o quadro de
  linhas e colunas da matriz e o menu do botão direito em português.
  Testes: testes/montagem.test.mjs, testes/teclas-formula.test.mjs, testes/formula-no-texto.test.mjs.
-->
<script module lang="ts">
  import { porTextoComposto, deTeclaComum } from "./entradaComposta.ts";
  import { CONFIRMAR } from "./folha/confirmar.ts";
  import { MathfieldElement } from "mathlive";
  import { comPonto } from "./naTela.ts";

  // Vale para todos os campos, uma vez por carregamento. As pastas são resolvidas a partir da página, e não do
  // script: com caminho relativo, o MathLive procuraria dentro de assets/ e a janela ficaria sem as fontes.
  MathfieldElement.fontsDirectory = new URL("mathlive/fonts", document.baseURI).href;
  MathfieldElement.soundsDirectory = new URL("mathlive/sounds", document.baseURI).href;
  MathfieldElement.computeEngine = null; // quem calcula é o motor Python
  MathfieldElement.decimalSeparator = comPonto() ? "." : ",";
</script>

<script lang="ts">
  import { t } from "./textos.ts";
  import { semDuvidaNova, formulaNaTela, resultadoNaTela, formulaNeutra, editorNoIdioma, teclaNeutra, comPonto as separaComVirgula, escritaDoIdioma, semPonto, funcoesDaFolha } from "./naTela.ts";
  import { conferirAnotados, copiarAnotados, anotar, contaSolta, unidadeNoFim, escritaDoGrupo, ondeFica, type Anotado, type OndePreso } from "./contaPresa.ts";
  import { marcarEspaco, semMarca, doArquivo } from "./espacoDigitado.ts";
  import { textoParaFormula } from "./elevadosDoHtml.ts";
  import { copiaSemMilhar, copiaComNeutra, neutraDaCopia, presosDaCopia, copiarDoMenu } from "./copiaDoResultado.ts";
  import { onMount, tick, untrack } from "svelte";
  import {
    teclaNaFormula, digitarNaFormula, fimDaUnidade, esquecerPendencias, ESPACO_SAI, latexDaMatriz, MAX_LADO_MATRIZ,
    type CampoDeTeclas, type EstadoDasTeclas, type EntradaFormula, TROCAS, letrasDeVolta, simboloDepoisDoEspaco, haTermo, type AntesDoAcento, type SaidaDoEspaco, semCircunflexo, lugarDaSegundaBarra, type LugarDaBarra,
  } from "./teclasFormula.ts";
  import { acertarTecla, caractereDepoisDaMorta, morreEmCircunflexo, papelDaTecla, sobraDaMorta } from "./teclado.ts";

  interface Props {
    id?: string;
    latex?: string;
    editable?: boolean;
    update?: (mudanca: { latex: string; montadaDe?: string }) => void;
    enter?: () => void;
    aoFecharMatriz?: () => void;
    autofocus?: boolean;
    /** conta os Desfazer e Refazer: quando muda, o editor mostra o que está na folha, mesmo com o cursor nele */
    voltas?: number;
    /** o que o programa calculou: aparece com o milhar, e se copia sem ele */
    calculado?: boolean;
    /** o que ficou preso num expoente ou numa fração desta linha (contaPresa.ts). Quem guarda é a folha: o editor é refeito quando a linha muda de página ou a seção se fecha */
    anotados?: Anotado<any>[];
  }
  let { id = undefined, latex = "", editable = false, update = undefined, enter = undefined, aoFecharMatriz, autofocus = false, voltas = 0, calculado = false, anotados = [] }: Props =
    $props();

  type MenuItem = MathfieldElement["menuItems"][number];

  let campo: MathfieldElement | undefined = $state();

  // índice aberto pelo `.` ou pelo `_`: dura enquanto o componente existir e vale também para digitar()
  const estadoTeclas: EstadoDasTeclas = { indice: false };
  // teclado em que o ^ é tecla morta (ABNT2): depois do Dead, o ^ que chega não pode virar outro expoente

  // quadro da matriz nova (os lados ficam guardados de uma abertura para a outra)
  let matrizAberta = $state(false);
  let linhasMatriz = $state(2);
  let colunasMatriz = $state(2);
  let entradaLinhas: HTMLInputElement | undefined = $state();

  /** Conta a mudança para quem usa o componente. Comandos executados por programa não disparam `input`. */
  function avisarMudanca() {
    if (!campo) return;
    if (daTecla) { deixado = impressao(); daTecla = false; }
    avisado = campo.value;
    update?.({ latex: paraFolha(campo.value) });
  }

  /** Onde a última tecla deixou o cursor, e com que fórmula. Se a tecla seguinte encontra outra coisa, houve um clique, uma colagem ou um Desfazer no meio. */
  let deixado: string | null = null, daTecla = false;
  const impressao = () => `${campo?.position}|${campo?.value}`;
  function antesDaTecla() {
    if (deixado !== null && !daTecla && deixado !== impressao()) esquecerPendencias(estadoTeclas);
    deixado = null;
    daTecla = true;
    try { // a raiz e o índice em que o cursor já não está também não contam
      let raizes = 0, indice = false;
      for (let a = modelo().at(modelo().position); a?.parent; a = a.parent) { if (a.parent.type === "surd") raizes++; if (a.parentBranch === "subscript") indice = true; }
      estadoTeclas.raizes = Math.min(estadoTeclas.raizes ?? 0, raizes);
      estadoTeclas.indice &&= indice;
    } catch { /* sem o modelo interno, fica o que estava */ }
  }

  /** A folha guarda a forma neutra; o editor mostra a do idioma da tela (naTela.ts). Em português as duas são a mesma. */
  const paraFolha = (valor: string) => marcarEspaco(formulaNeutra(semPonto(valor)), [...doArquivo(latex), ...colados]);
  const mostrado = $derived(calculado ? resultadoNaTela(latex, $funcoesDaFolha) : formulaNaTela(semMarca(latex), $funcoesDaFolha));
  /** 1 000 que veio colado: o espaço ali separa o milhar. */
  let colados: string[] = [];

  /** O último texto que o editor contou para a folha ou recebeu dela. */
  let avisado = "";
  function receber(vindo: string) { // na forma do idioma
    if (!campo) return;
    campo.setValue(vindo, { silenceNotifications: true, mode: 'math' });
    avisado = campo.value;
  }

  /** quem sai do campo vê o que a folha tem. Uma tecla que ainda não foi contada é contada antes; um lugar que ficou vazio, não. */
  function acertarAoSair() {
    if (!campo || !editable) return;
    largarVazio(true);
    verPreso();
    reescrever(arrumarNumeros);
    if (campo.value !== avisado && (!campo.value.includes("\\placeholder") || avisado.includes("\\placeholder"))) avisarMudanca(); // na matriz com casas vazias, a última tecla antes do Enter também conta
    tick().then(() => { if (campo && !campo.hasFocus() && campo.value !== mostrado) reescrever(() => receber(mostrado)); }); // mean( digitado em inglês ganha o desenho de função
  }

  /** Ao sair do campo, 1.234,56 aparece como 1234,56, que é o que a folha guardou. */
  function arrumarNumeros() {
    if (!campo) return;
    const limpo = semPonto(campo.value);
    if (limpo === campo.value) return;
    const contado = campo.value === avisado;
    campo.setValue(limpo, { silenceNotifications: true, mode: 'math' });
    if (contado) avisado = campo.value;
  }

  /** LaTeX entre duas posições; se o MathLive reclamar, nada. */
  function trecho(de: number, ate: number): string {
    try {
      return campo ? campo.getValue(de, ate, "latex") : "";
    } catch {
      return "";
    }
  }

  /** O cursor está numa célula de matriz? Não há pergunta pública para isso: consulta o modelo interno. */
  function cursorNaMatriz(): boolean {
    try {
      return Boolean((campo as any)?._mathfield?.model?.parentEnvironment);
    } catch {
      return false;
    }
  }

  /** O LaTeX antes do cursor. No começo de um parêntese, de uma raiz ou de uma fração, o editor não o mostra, e o que está logo antes pareceria ser o
   *  que vem de fora: em `inversa(` o colchete viraria índice de `inversa`. */
  function antesDoCursor(): string {
    if (!campo) return "";
    const texto = trecho(0, campo.position);
    try {
      const atomo = (campo as any)._mathfield.model.at(campo.position), pai = atomo?.parent;
      if (!["first", "placeholder"].includes(atomo?.type) || !pai) return texto;
      if (pai.type === "subsup") return texto.replace(/\\placeholder\{\}(\}*)$/, "$1"); // o quadradinho é só o desenho do lugar vazio
      if (pai.type === "leftright") return texto + "\\left(";
      if (pai.type === "surd") return texto.replace(/(?:\\sqrt\{?)?(?:\\placeholder\{\})?\}?$/, "") + "\\sqrt{";
      if (["genfrac", "array", "enclose"].includes(pai.type)) return texto + "{";
    } catch {
      // sem o modelo interno, vale o texto
    }
    return texto;
  }

  function abertoEmVolta(): { delimitador: "(" | "[" | null; grupos: number; raiz?: number; indice?: boolean } | null {
    let raiz: number | undefined, grupos = 0;
    try {
      let dentro = (campo as any)?._mathfield.model.at(campo?.position);
      for (let pai = dentro?.parent; pai?.parent; dentro = pai, pai = pai.parent) {
        if (pai.type === "leftright") {
          const ramo = (pai.branch?.("body") ?? []).filter((x: any) => x.type !== "space" && x.type !== "spacing"), indice = pai.parentBranch === "subscript" && pai.parent?.type === "subsup" && ramo.at(-1) === dentro && !["first", "placeholder"].includes(dentro.type);
          const abre = String(pai.leftDelim);
          return { delimitador: abre === "(" ? "(" : /^(?:\[|\\lbrack)$/.test(abre) ? "[" : null, grupos, raiz, ...(indice ? { indice } : {}) };
        }
        if (pai.type === "array") break;
        grupos++;
        if (pai.type === "surd") raiz ??= grupos;
      }
    } catch {
      return null; // sem o modelo interno, a tecla segue como sempre
    }
    return raiz ? { delimitador: null, grupos, raiz } : null;
  }

  /** Um número com outro fator colado, sem sinal (2x, 2(x+1), 2[m])? Em 100 [km]/2 [h] a unidade é do número de baixo, e não há dúvida. */
  function colado(antes: any, atomo: any, pai: any, ramo: any): boolean {
    const escrito = (x: any): string => String(x.value ?? (x.type === "mord" && Array.isArray(x.body) ? x.body.map((y: any) => y.value ?? "").join("") : "")); // a vírgula do ponto digitado vem num grupo
    if (!/^[\d,.]$/.test(escrito(antes)) || /^[\d,.°%!]$/.test(escrito(atomo)) || !["mord", "macro", "leftright", "surd", "operator", "mop"].includes(atomo.type)) return false;
    if (atomo.type !== "leftright" || !/^(?:\[|\\lbrack)$/.test(String(atomo.leftDelim))) return true;
    return pai.type !== "genfrac" || ramo !== "below" || !(pai.above ?? []).some((x: any) => x.type === "leftright" || /^\p{L}$/u.test(String(x.value ?? "")));
  }

  /** Quantos grupos o =, o <, o > e o ; deixam para trás; 0 quando algum deles tem mais de um termo ou é um limite. */
  function gruposAntesDoIgual(semOMenos = false): number {
    let grupos = 0;
    try {
      for (let a = (campo as any)?._mathfield.model.at(campo?.position); a?.parent?.parent; a = a.parent) {
        if (a.parent.type === "leftright" || a.parent.type === "array") break;
        // 2^{3+1} com o = dá 16, e quem digita corrido queria 2³ + 1: com conta dentro, a tecla fica, e a mensagem do motor ensina a seta
        const ramo = (typeof a.parent.branch === "function" ? a.parent.branch(a.parentBranch) ?? [] : []).filter((x: any) => !["first", "space", "spacing"].includes(x.type));
        if (semOMenos && !grupos && ramo.at(-1)?.type === "mbin") ramo.pop(); // o - de -> não é conta
        if (ramo.some((x: any, k: number) => x.type === "genfrac" || x.type === "mbin" && k > 0)) return 0;
        // x^2y com o = é x²·y ou x^(2y)? 1/2x, a mesma dúvida: com número colado a outro fator, a tecla também fica
        if (ramo.some((x: any, k: number) => k > 0 && colado(ramo[k - 1], x, a.parent, a.parentBranch))) return 0;
        if (a.parentBranch === "subscript" || a.parent.type !== "genfrac" && ["below", "above"].includes(a.parentBranch)) return 0; // em cima e embaixo da fração, sai; no limite do somatório, i=1 vale
        grupos++;
      }
    } catch { return 0; } // sem o modelo interno, a tecla segue como sempre
    return grupos;
  }

  function segundaBarra(): LugarDaBarra | null {
    try {
      const modelo = (campo as any)?._mathfield.model;
      return modelo?.selectionIsCollapsed ? lugarDaSegundaBarra(modelo.at(modelo.position)) : null;
    } catch {
      return null; // sem o modelo interno, a tecla segue como sempre
    }
  }

  function selecionarFracaoAntes() {
    try {
      const m = modelo(), a = m?.selectionIsCollapsed && m.at(m.position);
      if (!campo || a?.type !== "genfrac" || !a.leftSibling) return;
      const inicio = m.offsetOf(a.leftSibling);
      if (inicio >= 0 && inicio < m.position) campo.selection = { ranges: [[inicio, m.position]] };
    } catch { /* sem o modelo interno, a barra segue como sempre */ }
  }

  // ---- o lugar vazio: o quadradinho do expoente e do índice ----

  type Lugar = { pai: any; ramo: string };
  const modelo = () => (campo as any)?._mathfield?.model;
  const estaVazio = ({ pai, ramo }: Lugar): boolean => (pai.branch?.(ramo) ?? [null]).every((x: any) => x && (x.type === "first" || x.type === "placeholder"));

  /** O expoente ou o índice vazio em que o cursor está. */
  function lugarVazio(): Lugar | null {
    try {
      const m = modelo(), atomo = m.at(m.position), pai = atomo?.parent, ramo = atomo?.parentBranch;
      if (pai?.type !== "subsup" || !["superscript", "subscript"].includes(ramo) || !estaVazio({ pai, ramo })) return null;
      return { pai, ramo };
    } catch { return null; }
  }

  let mexendo = false; // os comandos daqui também mudam a seleção, e não podem chamar uns aos outros
  let ondeEstava: Lugar | null = null;
  let abertoPelaMorta = false;
  let aVoltar: { espacos: number; indice?: boolean } | null = null; // o acento veio depois de uma letra só: c^a pode virar câmara

  /** O cursor num expoente ou num índice sem nada: põe o quadradinho, o mesmo da paleta. No Desfazer, a folha fica como era. */
  function mostrarLugar() {
    const v = lugarVazio();
    if (!v || !campo || campo.mode === "text" || v.pai.branch(v.ramo).length > 1 || campo.canRedo()) return;
    mexendo = true;
    try { campo.executeCommand(["insert", "\\placeholder{}", { selectionMode: "placeholder" }]); } finally { mexendo = false; }
    ondeEstava = lugarVazio();
  }

  function abrirLugar(ramo: "superscript" | "subscript") {
    mexendo = true;
    try { campo?.executeCommand(ramo === "superscript" ? "moveToSuperscript" : "moveToSubscript"); } finally { mexendo = false; }
    mostrarLugar();
  }

  function apagarLugar() {
    mexendo = true;
    try { for (let k = 0; k < 3 && lugarVazio(); k++) campo?.executeCommand("deleteBackward"); } finally { mexendo = false; }
    ondeEstava = null;
    abertoPelaMorta = false;
  }

  /** O cursor saiu (seta, clique, outra região) e o lugar ficou vazio: ele sai da fórmula, e não fica um expoente que ninguém vê. */
  function largarVazio(saindo = false) {
    if (mexendo) return;
    const antes = ondeEstava, agora = saindo ? null : lugarVazio();
    if (antes && !(agora && agora.pai === antes.pai && agora.ramo === antes.ramo)) {
      ondeEstava = null;
      abertoPelaMorta = false;
      try {
        const m = modelo();
        let raiz = antes.pai;
        while (raiz?.parent) raiz = raiz.parent;
        if (raiz === m.root && antes.pai.branch(antes.ramo) && estaVazio(antes) && (saindo || m.selectionIsCollapsed)) {
          const atomo = m.at(m.position), depois = atomo === antes.pai;
          mexendo = true;
          m.position = m.offsetOf(antes.pai.branch(antes.ramo).at(-1));
          for (let k = 0; k < 3 && antes.pai.parent && antes.pai.branch(antes.ramo); k++) campo?.executeCommand("deleteBackward");
          if (!saindo && antes.pai.parent && depois) m.position = m.offsetOf(antes.pai);
          else if (!saindo && !depois && atomo.parent && m.offsetOf(atomo) >= 0) m.position = m.offsetOf(atomo);
          avisarMudanca();
        }
      } catch { /* sem o modelo interno, o quadradinho fica à vista */ } finally { mexendo = false; }
    }
    if (!saindo) ondeEstava = lugarVazio();
  }

  function aoMudarDeLugar() {
    if (mexendo || !editable || !campo?.hasFocus()) return;
    largarVazio();
    mostrarLugar(); // quem apagou o que havia no expoente vê o quadradinho de novo
  }

  /** O lugar em que se escreve, dentro do editor: vazio, um quadradinho azul do tamanho de um algarismo, com o cursor piscando; com algo dentro, um fundo claro no trecho inteiro (em cima ou embaixo da
   *  barra, no expoente, no índice, na raiz) até o cursor sair dali. No papel, nada disso sai. O editor escreve o vazio como um sinal qualquer, sem classe: a marca entra a cada desenho, antes de a
   *  tela pintar. */
  let vigiaDosLugares: MutationObserver | null = null;
  function pintarLugares() {
    const sombra = campo?.shadowRoot;
    if (!sombra || vigiaDosLugares) return;
    const estilo = document.createElement("style");
    estilo.textContent = `.ML__container { --_composition-background-color: #fff1c2 !important; --_composition-text-color: black !important; --_composition-underline-color: transparent !important; --_text-highlight-background-color: hsla(212, 40%, 50%, 0.1) !important; --_placeholder-color: hsl(212, 40%, 49%) !important; }
      .mc-lugar { color: transparent !important; position: relative; margin: 0 0 0 0.04em; }
      .mc-lugar::before { content: ""; position: absolute; left: 0.12em; right: 0.12em; bottom: 0.2em; height: 0.74em; box-sizing: border-box; border: max(1px, 0.06em) solid hsl(212, 30%, 62%); border-radius: 0.12em; }
      :host(:focus) .mc-lugar.ML__selected::before { border: max(1.5px, 0.09em) solid hsl(212, 75%, 42%); background: hsl(212, 90%, 92%); }
      :host(:focus) .mc-lugar.ML__selected::after { content: ""; position: absolute; left: calc(50% - 1px); width: 0; border-left: 2px solid hsl(212, 90%, 25%); bottom: 0.32em; height: 0.5em; animation: mc-pisca 1.05s step-end infinite; }
      @keyframes mc-pisca { 50% { opacity: 0; } }
      .mc-trecho { position: absolute; box-sizing: border-box; background: hsl(212, 90%, 93%); border-bottom: 1.5px solid hsl(212, 75%, 42%); border-radius: 2px; pointer-events: none; mix-blend-mode: multiply; }
      :host(:not(:focus)) .mc-trecho { display: none; }
      :host([data-lugar]:focus) .ML__selection, :host([data-lugar]) .ML__contains-highlight { background: transparent !important; }
      @media print { .mc-lugar::before, .mc-lugar::after, .mc-trecho { display: none !important; } }`;
    sombra.append(estilo);
    const marcar = () => {
      vigiaDosLugares?.disconnect();
      try {
        for (const e of sombra.querySelectorAll(".mc-trecho")) e.remove();
        let vazio = false;
        if (sombra.textContent?.includes("\u25a2")) for (const e of sombra.querySelectorAll("[data-atom-id], .ML__cmr")) if (e.textContent === "\u25a2" && !e.firstElementChild) { e.classList.add("mc-lugar"); vazio ||= e.classList.contains("ML__selected"); }
        const cheio = !vazio && editable && campo?.hasFocus() && marcarTrecho(sombra);
        campo?.toggleAttribute("data-lugar", vazio || !!cheio);
      } finally { vigiaDosLugares?.observe(sombra, { childList: true, subtree: true }); }
    };
    vigiaDosLugares = new MutationObserver(marcar);
    marcar();
  }

  /** O fundo claro do trecho em que o cursor está. */
  function marcarTrecho(sombra: ShadowRoot): boolean {
    const m = modelo(), folha = sombra.querySelector<HTMLElement>("[part=content]");
    if (!m?.selectionIsCollapsed || !folha) return false;
    let a = m.at(m.position);
    while (a?.parent && !["subsup", "genfrac", "surd"].includes(a.parent.type)) a = a.parent;
    if (!a?.parent) return false;
    let esq = Infinity, dir = -Infinity, topo = Infinity, pe = -Infinity;
    for (const x of a.parent.branch(a.parentBranch) ?? []) for (const e of x.id && x.type !== "first" ? sombra.querySelectorAll(`[data-atom-id="${x.id}"]`) : []) {
      const r = e.getBoundingClientRect();
      if (r.width) { esq = Math.min(esq, r.left); dir = Math.max(dir, r.right); topo = Math.min(topo, r.top); pe = Math.max(pe, r.bottom); }
    }
    if (dir <= esq) return false;
    const f = folha.getBoundingClientRect(), k = f.width / folha.offsetWidth || 1, d = document.createElement("div");
    d.className = "mc-trecho";
    d.style.cssText = `left:${(esq - f.left) / k + folha.scrollLeft - 1}px;top:${(topo - f.top) / k}px;width:${(dir - esq) / k + 3}px;height:${(pe - topo) / k}px`;
    folha.prepend(d);
    return true;
  }

  /** Os grupos em que a pessoa entrou com a seta ou com o mouse: ali o cursor está onde ela quis. */
  let porVontade: unknown[] = [];
  function grupos(): any[] {
    const saida: any[] = [];
    try { for (let a = modelo().at(modelo().position)?.parent; a?.parent; a = a.parent) saida.push(a); } catch { /* sem o modelo interno, nenhum */ }
    return saida;
  }
  /** O Esc dentro de um expoente, de uma fração, de um índice ou de uma raiz: sai deles, até a linha da conta ou o parêntese em volta. */
  function escNoCampo(e: Event) {
    let sai = 0;
    for (const g of grupos()) { if (!["subsup", "genfrac", "surd"].includes(g.type)) break; sai++; }
    if (!sai || !editable) return;
    e.preventDefault();
    for (let k = 0; k < sai && grupos().length; k++) campo?.executeCommand("moveAfterParent");
    estadoTeclas.indice = false;
  }
  const anotarLugar = () => setTimeout(() => { porVontade = grupos(); }, 0);

  export type Preso = { trecho: string; onde: OndePreso };
  /** O que ficou preso se procura pelo que está escrito, e não pelo átomo: sqrt(3^2+4^2) sai do expoente no ), e a barra depois refaz tudo. */
  let doPrograma = false, aoMontar = true;
  export function presoAgora(sobFracao: number[] | undefined = undefined): Preso | null {
    const reescrita = doPrograma || aoMontar && anotados.some((x) => x.ativo && x.conteudo === latex); // o editor foi refeito, com a mesma linha
    doPrograma = aoMontar = false;
    try { return conferirAnotados(modelo().root, anotados, latex, reescrita, sobFracao); } catch { return null; } // sem o modelo interno, não há como saber
  }
  /** O que está preso no trecho que se copia por dentro do editor, para ir junto até a linha em que ele se colar. */
  function presosEm([de, ate]: [number, number]): Anotado<any>[] {
    if (!anotados.length) return [];
    presoAgora();
    const copia = copiarAnotados(anotados);
    try { conferirAnotados({ children: modelo().getAtoms(de, ate, { includeChildren: true }) }, copia); } catch { return []; } // sem o modelo interno, a cópia vai como sempre
    return copiarAnotados(copia);
  }
  /** O programa vai trocar a escrita da linha: abs(...) vira |...|, e root(...), a raiz desenhada. O aviso vai junto. */
  export function vouReescrever() { presoAgora(); doPrograma = true; }
  function reescrever(faz: () => void) { if (!anotados.length) { faz(); return; } vouReescrever(); faz(); presoAgora(); }
  /** O cursor parou dentro de um denominador, de um expoente ou de uma raiz com uma conta sem parênteses ali: o pedaço da conta, na escrita da tela, e onde ele ficou. */
  function verPreso(): Preso | null {
    let achado: Preso | null = null;
    try {
      const m = modelo();
      for (let atomo = m.at(m.position); atomo?.parent?.parent; atomo = atomo.parent) {
        const pai = atomo.parent, ramo = atomo.parentBranch;
        if (pai.type === "leftright" || pai.type === "array" || comParentese.has(pai) || pai.type === "surd" && estadoTeclas.raizes) break; // sqrt(9 + 16): o parêntese é dela
        const onde = ondeFica(pai.type, ramo);
        if (!onde) break;
        if (porVontade.includes(pai)) continue;
        const solta = contaSolta(pai.branch(ramo));
        if (!solta) continue;
        const { sinal } = solta, dele: any[] = solta.dele, barra: any = solta.barra; // 2^1/2 e 12/3/2, que é 12/(3/2)
        const inicio = sinal > 0 ? m.offsetOf(dele[sinal - 1]) : barra ? m.offsetOf(barra.branch("above").at(-1)) : -1;
        if (inicio < 0) continue;
        const texto = trecho(barra && sinal <= 0 ? m.offsetOf(barra.branch("below")[0]) : inicio, m.offsetOf(dele.at(-1)));
        achado = { trecho: (barra && sinal <= 0 ? "/" : "") + texto, onde };
        anotar(anotados, achado, escritaDoGrupo(dele));
      }
    } catch { return null; } // sem o modelo interno, não há como saber
    return achado;
  }
  /** Um ), ] ou | vai fechar: o cursor sai de tudo o que está aberto lá dentro. Em 4 [m/s*kg] é unidade, e não conta. */
  function vaiFechar(tecla: string) {
    const c = noColchete();
    if (!c || !haTermo(c.fora) || noIndice()) verPreso();
    else if (tecla === "]") {
      // Só a digitação do ] marca o grupo. Abrir uma folha ou colar uma fórmula não passa por aqui.
      const unidade = grupos().find(a => a.type === "leftright"), pai = unidade?.parent;
      const onde = ondeFica(pai?.type, unidade?.parentBranch);
      if (!pai || !onde || onde === "expoente" || comParentese.has(pai)) return;
      const ramo = pai.branch(unidade.parentBranch);
      if (unidadeNoFim(ramo) !== unidade) return;
      const corpo = unidade.branch("body"), m = modelo();
      const texto = trecho(m.offsetOf(corpo[0]), m.offsetOf(corpo.at(-1)));
      if (texto) anotar(anotados, { onde, trecho: "[" + texto + "]" }, escritaDoGrupo([unidade]));
    }
  }
  function sairDaUnidade(): boolean {
    const fim = fimDaUnidade(campo);
    if (!campo || fim === null) return false;
    vaiFechar("]");
    campo.position = fim;
    return true;
  }
  function noIndice(): boolean {
    try { for (let a = modelo().at(modelo().position); a?.parent; a = a.parent) if (a.parentBranch === "subscript") return true; } catch { /* sem o modelo interno, não */ }
    return false;
  }

  function noColchete(): { fora: string; dentro: string } | null {
    try {
      const m = modelo();
      let a = m.at(m.position).parent;
      while (a && a.type !== "leftright") a = a.parent;
      if (!a || !/^(?:\[|\\lbrack)$/.test(String(a.leftDelim))) return null;
      const comeco = m.offsetOf(a.branch("body")[0]);
      return { fora: trecho(0, comeco - 1), dentro: trecho(comeco, m.position) };
    } catch { return null; }
  }

  /** Quantas letras há logo antes do cursor: distância é uma palavra, c^a é um expoente. O índice é parte do nome, e em V_max^a o expoente é do nome inteiro. */
  function nomeAntes(): AntesDoAcento {
    try {
      const m = modelo(), atomo = m.at(m.position), ramo: any[] = atomo.parent.branch(atomo.parentBranch), ate = ramo.slice(0, ramo.indexOf(atomo) + 1);
      if (atomo.parentBranch === "subscript") return ate.every((a) => a.type === "first" || /^\p{L}$/u.test(String(a.value ?? ""))) ? "indice" : "termo";
      while (["space", "spacing"].includes(ate.at(-1)?.type)) ate.pop();
      let nome = "";
      for (let a = ate.pop(); a?.type === "mord" && /^[\p{L}\p{N}]$/u.test(String(a.value ?? "")) && !/^\\[A-Za-z]+/.test(String(a.command ?? "")); a = ate.pop()) nome = a.value + nome;
      nome = nome.replace(/^\p{N}+/u, "");
      return !nome || /\p{N}$/u.test(nome) ? "termo" : nome.length === 1 ? "letra" : "palavra";
    } catch { return "termo"; } // sem o modelo interno, o circunflexo é o expoente
  }
  /** As raízes que já engoliram o ( delas: em sqrt((5-2)^2+(6-2)^2), o segundo ( é da conta. */
  const comParentese = new WeakSet<object>();
  function raizComParentese(marcar: boolean): boolean {
    let a: any = null;
    try { for (a = modelo().at(modelo().position)?.parent; a && a.type !== "surd"; a = a.parent); } catch { /* sem o modelo interno, vale o ( de antes */ }
    if (!a) return Boolean(estadoTeclas.engoliu);
    if (marcar) comParentese.add(a);
    return comParentese.has(a);
  }
  /** O último átomo do trecho, sem os espaços, se é um número, um nome ou um grupo; null se é um sinal ou se não há nada. */
  function termoNoRamo(atomos: any[]): any {
    const a = atomos.findLast((x) => !["first", "space", "spacing"].includes(x.type));
    return !a || ["placeholder", "mbin", "mrel", "mpunct", "mopen"].includes(a.type) || /^[-+−±∓*·⋅×<>=≤≥≠;,:]$/.test(String(a.value ?? "")) ? null : a;
  }
  /** Quantos espaços há entre o cursor e o termo antes dele, que a barra, o ^ e o _ pegam; 0 se não há termo. */
  function espacosAntes(deNome: boolean): number {
    try {
      const m = modelo(), atomo = m.at(m.position), ramo: any[] = atomo.parent.branch(atomo.parentBranch), ate = ramo.slice(0, ramo.indexOf(atomo) + 1), a = termoNoRamo(ate);
      return m.selectionIsCollapsed && a && (!deNome || /^\p{L}$/u.test(String(a.value ?? ""))) ? ate.length - 1 - ate.indexOf(a) : 0;
    } catch { return 0; } // sem o modelo interno, a tecla segue como sempre
  }

  /** O átomo depois do qual o cursor está: a posição é um número, e muda quando se escreve antes dela. */
  const lugar = (): unknown => { try { return modelo().at(modelo().position); } catch { return null; } };
  function irPara(atomo: any) {
    try { const m = modelo(), onde = atomo ? m.offsetOf(atomo) : -1; if (onde >= 0) m.position = onde; else campo?.executeCommand("moveToPreviousChar"); } catch { campo?.executeCommand("moveToPreviousChar"); }
  }

  /** O cursor, depois deste átomo, está no fim de um grupo do qual o espaço sai? */
  function fimDoGrupo(atomo: any): SaidaDoEspaco | null {
    const pai = atomo?.parent, ramo = atomo?.parentBranch;
    if (!pai || !(pai.type === "subsup" || pai.type === "surd" && ramo === "body" || pai.type === "genfrac" && ramo === "below")) return null;
    const irmaos: any[] = pai.branch(ramo);
    if (irmaos.slice(irmaos.indexOf(atomo) + 1).some((x) => x.type !== "space" && x.type !== "spacing")) return null; // no meio, o espaço é só espaço
    if (pai.type === "surd" && estadoTeclas.raizes) return null; // sqrt(9 + 16): o ( que a raiz engoliu ainda não fechou
    if (!termoNoRamo(irmaos.slice(0, irmaos.indexOf(atomo) + 1))) return null; // 10^ - 3 e 1/(2 * 3): depois do sinal, a conta continua ali
    let abertos = 0, barras = 0;
    for (const x of irmaos) { abertos += x.type === "mopen" ? 1 : x.type === "mclose" ? -1 : 0; if (/^(?:\||\\[lr]?vert|∣)$/.test(String(x.value ?? ""))) barras++; }
    return abertos > 0 || barras % 2 ? null : pai.type === "genfrac" ? "fracao" : ramo === "subscript" ? "indice" : "outro";
  }
  function espacoSai(): SaidaDoEspaco | null {
    try {
      const m = modelo(), atomo = m.at(m.position);
      if (!m.selectionIsCollapsed || !atomo?.parent || atomo.type === "first") return null;
      for (let a = atomo.parent; a; a = a.parent) if (a.type === "leftright" && /^(?:\[|\\lbrack)$/.test(String(a.leftDelim)) || a.type === "array") return null; // unidade, vetor e matriz: como sempre
      return fimDoGrupo(atomo);
    } catch { return null; } // sem o modelo interno, a tecla segue como sempre
  }

  /** O que as regras das teclas enxergam do editor. */
  const editorParaRegras: CampoDeTeclas = editorNoIdioma({
    executeCommand: (comando) => {
      const m = (campo as any)?._mathfield, solta = m?.flushInlineShortcutBuffer;
      if (!solta || !Array.isArray(comando) || comando[0] !== "typedText" || !/^[A-Za-z]$/.test(String(comando[1]))) return campo?.executeCommand(comando as any);
      // o editor esquece as letras depois de cada comando, e `theta` escrito enquanto o campo abria nunca virava θ
      m.flushInlineShortcutBuffer = (o: any) => { if (o?.defer) solta.call(m, o); };
      try { return campo?.executeCommand(comando as any); } finally { delete m.flushInlineShortcutBuffer; }
    },
    antes: antesDoCursor,
    abertoEmVolta,
    gruposAntesDoIgual,
    segundaBarra,
    selecionarFracaoAntes,
    depois: () => (campo ? trecho(campo.position, campo.lastOffset) : ""),
    naMatriz: cursorNaMatriz,
    noTexto: () => campo?.mode === "text",
    ...(ESPACO_SAI ? { espacoSai } : {}),
    lugar,
    irPara,
    espacosAntes,
    vaiFechar, sairDaUnidade,
    vaiSair: () => { verPreso(); },
    raizComParentese,
    nomeAntes,
    noColchete,
    colou: (neutro) => { colados.push(...doArquivo(neutro)); },
    noVazio: () => (lugarVazio()?.ramo as "superscript" | "subscript" | undefined) ?? null,
    abrirLugar,
    apagarLugar,
  });

  /** O menu do próprio MathLive está aberto? Ele mora dentro da sombra do campo enquanto aparece. */
  function menuDoEditorAberto(): boolean {
    return Boolean(campo?.shadowRoot?.querySelector('[part~="ui-menu-container"]'));
  }

  function haSelecao(): boolean {
    if (!campo) return false;
    const total = campo.selection.ranges.reduce((soma, [ini, fim]) => soma + Math.abs(fim - ini), 0);
    return total > 0;
  }

  // ---- menu do botão direito ----

  function itemDeComando(rotulo: string, comando: string, extra: object = {},
    depois: (() => void) | null = null): MenuItem {
    return {
      label: rotulo,
      onMenuSelect: () => {
        campo?.executeCommand(comando as any);
        depois?.();
      },
      ...extra,
    } as MenuItem;
  }

  function itemDaMatriz(rotulo: string, comando: string, atalho = ""): MenuItem {
    return itemDeComando(rotulo, comando, { visible: cursorNaMatriz, ...(atalho ? { keyboardShortcut: atalho } : {}) },
      avisarMudanca);
  }

  function montarMenu(paraEditar: boolean): MenuItem[] {
    const copiar = { label: t('formula.menu.copiar'), keyboardShortcut: "Ctrl+C", onMenuSelect: () => campo && copiarDoMenu(campo as any) } as MenuItem;
    const tudo = itemDeComando(t('formula.menu.selecionar_tudo'), "selectAll", { keyboardShortcut: "Ctrl+A" });
    if (!paraEditar) return [copiar, tudo];
    return [
      itemDeComando(t('formula.menu.desfazer'), "undo", { keyboardShortcut: "Ctrl+Z", enabled: () => campo?.canUndo() ?? false }),
      itemDeComando(t('formula.menu.refazer'), "redo", { keyboardShortcut: "Ctrl+Y", enabled: () => campo?.canRedo() ?? false }),
      { type: "divider" },
      itemDeComando(t('formula.menu.recortar'), "cutToClipboard", { keyboardShortcut: "Ctrl+X", enabled: haSelecao }),
      copiar,
      itemDeComando(t('formula.menu.colar'), "pasteFromClipboard", { keyboardShortcut: "Ctrl+V" }),
      tudo,
      { type: "divider" },
      { label: t('formula.menu.matriz_nova'), keyboardShortcut: "Ctrl+M", onMenuSelect: () => abrirMatriz() },
      itemDaMatriz(t('formula.menu.acrescentar_linha_abaixo'), "addRowAfter", "Alt+Enter"),
      itemDaMatriz(t('formula.menu.acrescentar_linha_acima'), "addRowBefore"),
      itemDaMatriz(t('formula.menu.acrescentar_coluna_direita'), "addColumnAfter", "Shift+Alt+Enter"),
      itemDaMatriz(t('formula.menu.acrescentar_coluna_esquerda'), "addColumnBefore"),
      itemDaMatriz(t('formula.menu.tirar_linha'), "removeRow", "Shift+Delete"),
      itemDaMatriz(t('formula.menu.tirar_coluna'), "removeColumn", "Shift+Backspace"),
    ];
  }

  /** Opções de cada campo; repetidas quando o MathLive avisa que montou (podem chegar antes ou depois). */
  function ajustarCampo() {
    if (!campo) return;
    pintarLugares();
    receberComposto();
    if (!calculado) copiaComNeutra(campo as any, presosEm);
    if (editable) {
      campo.mathVirtualKeyboardPolicy = "manual";
      campo.inlineShortcutTimeout = 0;
      campo.smartSuperscript = false;
      campo.mathModeSpace = "\\:";
      campo.inlineShortcuts = TROCAS as any;
      campo.onInlineShortcut = (_campo, palavra) => {
        const simbolo = campo ? simboloDepoisDoEspaco(palavra, campo.getValue(0, campo.position)) : "";
        if (simbolo) return simbolo;
        const letras = letrasDeVolta(palavra, abertoEmVolta()?.delimitador === "[");
        // o editor desfaz a troca no Backspace seguinte; aqui as letras são o que a pessoa escreveu, e o Backspace apaga uma delas
        if (letras) queueMicrotask(() => { try { (campo as any)._mathfield.undoManager.lastOp = "insert"; } catch { /* sem o modelo interno, fica o de sempre */ } });
        return letras;
      };
    } else {
      campo.readOnly = true;
      if (calculado) copiaSemMilhar(campo as any, untrack(() => mostrado !== formulaNaTela(latex, $funcoesDaFolha)));
    }
    campo.menuItems = montarMenu(editable);
  }

  /** O texto que chega por composição (teclado chinês) ou de uma vez (Win + ponto, ditado): o editor descartava calado o que não conhece. */
  function receberComposto() {
    const interno = (campo as any)?._mathfield;
    if (!interno || !editable || interno.__composto) return;
    interno.__composto = true;
    const por = (texto: string) => {
      porTextoComposto({ valor: () => campo!.value, digitar: (c) => digitarNaFormula(editorParaRegras, c, estadoTeclas, escritaDoIdioma()),
        inserir: (latex) => campo!.executeCommand(["insert", latex, { insertionMode: "replaceSelection", selectionMode: latex.includes("#?") ? "placeholder" : "after", format: "latex" }]) }, texto);
      avisarMudanca();
    };
    const fim = interno.onCompositionEnd, entrada = interno.onInput;
    interno.onCompositionEnd = function (texto: string) {
      if (campo?.mode === "text") return fim.call(this, texto);
      fim.call(this, ""); // o editor tira o rascunho da composição e volta ao estado comum
      if (texto) por(texto);
    };
    interno.onInput = function (texto: string, ...resto: unknown[]) {
      if (campo?.mode === "text" || deTeclaComum(texto)) return entrada.call(this, texto, ...resto);
      por(texto);
    };
  }

  // ---- teclado ----

  function pedirLista(modo: "funcoes" | "tudo") {
    campo?.dispatchEvent(new CustomEvent("mclivre-lista", { bubbles: true, composed: true, detail: { modo } }));
  }

  function teclaNoCampo(e: KeyboardEvent) {
    // a tecla morta e a que vem depois dela não valem pelo keydown: o texto chega em `caractereNoCampo`, uma vez só
    const papel = papelDaTecla(e);
    if (papel !== "normal") {
      // o ^ do teclado brasileiro fica preso no Windows até a tecla seguinte, e a tela não mostrava nada: o expoente já se abre aqui, e o que vier depois entra nele
      if (papel === "morta" && editable && campo?.mode !== "text" && morreEmCircunflexo(e) && !lugarVazio() && haTermo(editorParaRegras.antes()) && nomeAntes() !== "palavra") {
        antesDaTecla();
        const classe = nomeAntes(), daLetra = classe === "indice" ? { espacos: 0, indice: true } : classe === "letra" ? { espacos: espacosAntes(true) } : null;
        teclaNaFormula(editorParaRegras, { key: "^" }, estadoTeclas);
        abertoPelaMorta = lugarVazio()?.ramo === "superscript";
        aVoltar = daLetra;
        avisarMudanca();
      }
      e.stopImmediatePropagation();
      return;
    }
    acertarTecla(e);
    if (!editable) return;
    if (!["Shift", "Control", "Alt", "AltGraph", "CapsLock", "Meta"].includes(e.key)) antesDaTecla();
    // o cursor vai para o fim, para o começo ou para outra casa da matriz: quem escreveu 2^3+1, Tab e Enter não escolheu sair do expoente. A seta para o lado é a saída que as mensagens ensinam
    if (["Tab", "Home", "End"].includes(e.key) || (/^Arrow(?:Up|Down)$/.test(e.key) || e.altKey) && cursorNaMatriz()) verPreso();
    if (/^(?:Arrow|Home$|End$)/.test(e.key)) anotarLugar();
    if (e.key !== "Process") {
      const tecla = teclaNeutra(e), separa = tecla === ";" && separaComVirgula() && campo?.mode !== "text";
      let resposta = teclaNaFormula(editorParaRegras, separa ? { key: tecla } : e, estadoTeclas);
      if (separa && resposta.tipo === "seguir") {
        campo?.executeCommand(["insert", e.key === ";" ? ";" : ","]);
        resposta = { tipo: "tratada" };
      }
      if (resposta.tipo !== "seguir") {
        e.preventDefault();
        e.stopPropagation();
        if (resposta.tipo === "tratada") avisarMudanca();
        else if (resposta.tipo === "lista") pedirLista(resposta.modo);
        else abrirMatriz();
        return;
      }
    }
    if (e.key === "Enter" && !menuDoEditorAberto()) {
      e.preventDefault();
      enter?.();
    }
  }

  /** O que uma tecla morta escreveu: `^` com espaço, `^2`, `~a`, `ê`. */
  function caractereNoCampo(e: KeyboardEvent) {
    let texto = caractereDepoisDaMorta(e);
    if (texto === null) {
      if (sobraDaMorta(e) || e.charCode === 94 && lugarVazio()?.ramo === "superscript") { e.preventDefault(); e.stopImmediatePropagation(); }
      return;
    }
    e.preventDefault();
    e.stopImmediatePropagation();
    if (!editable) return;
    antesDaTecla();
    let acento: EstadoDasTeclas["volta"] = null;
    if (abertoPelaMorta) {
      abertoPelaMorta = false;
      if (lugarVazio()) {
        if (semCircunflexo(texto)) { acento = aVoltar && { letra: texto, ...aVoltar }; texto = semCircunflexo(texto)!; } // o â é o a, no expoente que já está aberto
        else if (texto !== "^") apagarLugar(); // o acento era outro
      }
    }
    const resposta = digitarNaFormula(editorParaRegras, texto, estadoTeclas, escritaDoIdioma());
    if (acento) estadoTeclas.volta = acento;
    if (resposta?.tipo === "lista") pedirLista(resposta.modo);
    avisarMudanca();
  }

  /** O texto colado passa pelo leitor de colagem.ts, também pelo menu Colar. Dentro das aspas, e vindo de outra fórmula do programa, quem cola é o editor. */
  function colarNoCampo(e: ClipboardEvent) {
    if (!campo || !editable || !e.clipboardData || campo.mode === "text") return;
    for (const x of presosDaCopia(e.clipboardData)) anotar(anotados, x.preso, x.escrita);
    const neutra = neutraDaCopia(e.clipboardData);
    if (neutra !== null) {
      e.preventDefault();
      e.stopImmediatePropagation();
      campo.executeCommand(["insert", formulaNaTela(neutra)]);
      avisarMudanca();
      return;
    }
    if (e.clipboardData.getData("application/x-latex")) return;
    const texto = textoParaFormula(e.clipboardData); // 10³ do Word: o 3 no alto vem no HTML
    if (!texto.trim()) return;
    esquecerPendencias(estadoTeclas);
    e.preventDefault();
    e.stopImmediatePropagation();
    const el = campo, regiao = campo.closest(".regiao"), segurar = (ev: Event) => ev.stopPropagation();
    el.addEventListener("focusout", segurar); // a troca do editor pelo campo de letras não é sair da linha
    digitarNaFormula(editorParaRegras, [{ colar: texto }], estadoTeclas, escritaDoIdioma());
    avisarMudanca();
    // o que não se leu virou o campo de letras (textoCru.ts), no lugar deste editor: quem colou segue digitando nele
    tick().then(() => {
      el.removeEventListener("focusout", segurar);
      const letras = regiao?.querySelector<HTMLInputElement>("input.texto-cru");
      if (letras) { letras.focus(); letras.setSelectionRange(letras.value.length, letras.value.length); }
    });
  }

  // ---- quadro da matriz ----

  function fecharMatriz(inserir: boolean) {
    aoFecharMatriz?.();
    matrizAberta = false;
    if (!campo) return;
    campo.focus();
    if (!inserir) return;
    campo.executeCommand(["insert", latexDaMatriz(linhasMatriz, colunasMatriz), { selectionMode: "placeholder" }]);
    avisarMudanca();
  }

  function teclaNaMatriz(e: KeyboardEvent) {
    if (e.key !== "Enter" && e.key !== "Escape") return;
    e.preventDefault();
    e.stopPropagation();
    fecharMatriz(e.key === "Enter");
  }

  // ---- o que a folha chama pela instância ----

  export function getMathField(): MathfieldElement | undefined {
    return campo;
  }

  export function focus() {
    campo?.focus();
  }

  /** A linha terminou sem o editor ter recebido o foco: acerta o que acertaria ao perdê-lo. */
  export function terminarSemFoco() {
    // Sem blur, o MathLive juntaria a próxima digitação ao lote anterior.
    (campo as any)?._mathfield?.stopCoalescingUndo?.();
    acertarAoSair();
  }

  export function setLatex(novo: string) {
    if (!campo) return;
    colados.push(...doArquivo(novo));
    campo.value = formulaNaTela(semMarca(novo));
    campo.position = campo.lastOffset;
    avisarMudanca();
  }

  export async function abrirMatriz() {
    if (!editable) return;
    matrizAberta = true;
    await tick();
    entradaLinhas?.focus();
    entradaLinhas?.select();
  }

  export function digitar(texto: EntradaFormula) {
    if (!campo || !texto) return;
    digitarNaFormula(editorParaRegras, texto, estadoTeclas, escritaDoIdioma());
    daTecla = true;
    avisarMudanca();
  }

  // ---- ciclo de vida ----

  onMount(() => {
    const el = campo;
    if (!el) return;
    const pedidoDeMatriz = () => abrirMatriz();
    el.addEventListener("keydown", teclaNoCampo, { capture: true });
    el.addEventListener("keypress", caractereNoCampo, { capture: true });
    el.addEventListener("paste", colarNoCampo, { capture: true });
    el.addEventListener("input", avisarMudanca);
    el.addEventListener("blur", acertarAoSair);
    el.addEventListener("selection-change", aoMudarDeLugar);
    const aoClicar = () => { if (editable && el.hasFocus()) verPreso(); };
    el.addEventListener("pointerdown", aoClicar, { capture: true });
    el.addEventListener("pointerup", anotarLugar);
    el.addEventListener("mclivre-esc", escNoCampo);
    el.addEventListener("mount", ajustarCampo);
    el.addEventListener("mclivre-abrir-matriz", pedidoDeMatriz);
    el.addEventListener("mclivre-sair-unidade", sairDaUnidade);
    // antes de salvar: a última tecla já está no editor, e o aviso dele chega depois
    if (editable) (el as any).valorParaFolha = () => paraFolha(el.value);
    const agora = () => { if (editable && el.hasFocus() && el.value !== avisado) avisarMudanca(); };
    window.addEventListener(CONFIRMAR, agora);
    ajustarCampo();
    if (editable) {
      // Somente esta instalação do valor pode normalizar a escrita sem edição humana.
      const inicial = mostrado;
      el.setValue(inicial, { silenceNotifications: true, mode: 'math' });
      el.position = el.lastOffset;
      avisado = el.value;
      if (el.value !== inicial) update?.({ latex: marcarEspaco(semDuvidaNova(formulaNeutra(el.value), latex), doArquivo(latex)), montadaDe: latex });
      if (autofocus) el.focus();
    } else {
      el.value = mostrado;
    }
    return () => {
      el.removeEventListener("keydown", teclaNoCampo, { capture: true });
      el.removeEventListener("keypress", caractereNoCampo, { capture: true });
      el.removeEventListener("paste", colarNoCampo, { capture: true });
      el.removeEventListener("input", avisarMudanca);
      el.removeEventListener("blur", acertarAoSair);
      vigiaDosLugares?.disconnect();
      el.removeEventListener("selection-change", aoMudarDeLugar);
      el.removeEventListener("pointerdown", aoClicar, { capture: true });
      el.removeEventListener("pointerup", anotarLugar);
      el.removeEventListener("mclivre-esc", escNoCampo);
      el.removeEventListener("mount", ajustarCampo);
      el.removeEventListener("mclivre-abrir-matriz", pedidoDeMatriz);
      el.removeEventListener("mclivre-sair-unidade", sairDaUnidade);
      window.removeEventListener(CONFIRMAR, agora);
    };
  });

  // a prop mudou por fora: em edição, não atropela quem está digitando. Desfazer e Refazer valem na hora, com o cursor no fim
  let voltasVistas = untrack(() => voltas), latexVisto = untrack(() => latex);
  $effect(() => {
    const vindo = mostrado, voltou = voltas !== voltasVistas;
    voltasVistas = voltas;
    if (editable && anotados.length && campo && campo.value !== vindo && !campo.hasFocus() && (latex === latexVisto || latex === untrack(() => paraFolha(campo!.value)))) untrack(vouReescrever); // a fórmula é a mesma, e a tela a escreve de outro jeito: o nome de uma função mudou, ou a última tecla só chegou à folha depois do Enter
    latexVisto = latex;
    if (campo && calculado) copiaSemMilhar(campo as any, vindo !== formulaNaTela(latex, $funcoesDaFolha));
    if (!campo || campo.value === vindo) return;
    const comCursor = editable && campo.hasFocus();
    if (comCursor && !voltou) return;
    receber(vindo);
    if (comCursor) campo.position = campo.lastOffset;
  });
</script>

<span class="lugar-da-formula">
  <math-field bind:this={campo} {id} role="textbox" class="formula" class:editable></math-field>
  {#if matrizAberta}
    <div class="quadro-matriz" role="dialog" aria-label={t('formula.menu.matriz_nova_2')} tabindex="-1" onkeydown={teclaNaMatriz}>
      <label>{t('formula.menu.linhas')}
        <input type="number" min="1" max={MAX_LADO_MATRIZ} bind:value={linhasMatriz} bind:this={entradaLinhas} />
      </label>
      <label>{t('formula.menu.colunas')}
        <input type="number" min="1" max={MAX_LADO_MATRIZ} bind:value={colunasMatriz} />
      </label>
      <span class="botoes">
        <button type="button" onclick={() => fecharMatriz(true)}>{t('formula.menu.inserir')}</button>
        <button type="button" onclick={() => fecharMatriz(false)}>{t('formula.menu.cancelar')}</button>
      </span>
    </div>
  {/if}
</span>

<style>
  .lugar-da-formula {
    position: relative;
    display: inline-block;
  }

  /* o tamanho fica sem peso de seletor, para os seletores globais dos outros componentes mudarem por fora */
  :where(math-field.formula) {
    font-size: 20px;
  }

  math-field.formula {
    /* a folha é sempre branca, e o editor trocava estas cores quando o Windows está no tema escuro: o trecho em edição ficava preto sobre cinza-escuro */
    --contains-highlight-background-color: hsl(212, 40%, 95%);
    --selection-color: #000;
    --selection-background-color: hsl(212, 97%, 85%);
    --caret-color: hsl(212, 40%, 49%);
    --latex-color: hsl(212, 40%, 50%);
    --primary: hsl(212, 40%, 50%);
    --smart-fence-color: currentColor;
    --smart-fence-opacity: 0.5;
    background: transparent;
    border: none;
    margin: 0 2px;
    min-height: 0;
    line-height: 1;
    outline: none;
  }
  math-field.formula.editable {
    margin: 0;
    min-width: 2rem;
    padding: 1px 2px;
  }
  math-field.formula:focus,
  math-field.formula:focus-within {
    outline: none;
  }
  math-field.formula::part(container) {
    padding: 0;
    min-height: 0;
    line-height: 1;
  }
  /* O editor recorta o que passa da caixa, e a curva do 0, do 3 e do 8 passa um pouco. A folga fica dentro do recorte; a
     margem desconta o mesmo tanto, e a fórmula não muda de lugar nem de altura. */
  math-field.formula::part(content) {
    padding: 0.2em 1px;
    margin: -0.2em 0;
    min-height: 0;
    line-height: 1;
  }
  math-field.formula::part(virtual-keyboard-toggle),
  math-field.formula::part(menu-toggle) {
    display: none;
  }

  .quadro-matriz {
    position: absolute;
    top: 100%;
    left: 0;
    z-index: 30;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px 10px;
    margin-top: 4px;
    padding: 8px 10px;
    min-width: 16rem;
    background: #ffffff;
    color: #222222;
    border: 1px solid #b9b9b9;
    border-radius: 4px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.18);
    font: 13px system-ui, sans-serif;
  }
  .quadro-matriz label {
    display: inline-flex;
    align-items: center;
    gap: 4px;
  }
  .quadro-matriz input {
    width: 3.5em;
  }
  .quadro-matriz .botoes {
    display: inline-flex;
    gap: 6px;
  }

  @media print {
    math-field.formula {
      border: none;
    }
  }
</style>
