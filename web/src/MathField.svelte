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
  import { MathfieldElement } from "mathlive";

  // Vale para todos os campos, uma vez por carregamento. As pastas são resolvidas a partir da página, e não do
  // script: com caminho relativo, o MathLive procuraria dentro de assets/ e a janela ficaria sem as fontes.
  MathfieldElement.fontsDirectory = new URL("mathlive/fonts", document.baseURI).href;
  MathfieldElement.soundsDirectory = new URL("mathlive/sounds", document.baseURI).href;
  MathfieldElement.computeEngine = null; // quem calcula é o motor Python
  MathfieldElement.decimalSeparator = ",";
</script>

<script lang="ts">
  import { onMount, tick, untrack } from "svelte";
  import {
    teclaNaFormula, digitarNaFormula, latexDaMatriz, MAX_LADO_MATRIZ,
    type CampoDeTeclas, type EstadoDasTeclas, type EntradaFormula, TROCAS, letrasDeVolta, simboloDepoisDoEspaco, semPontoDigitado,
  } from "./teclasFormula.ts";
  import { acertarTecla, caractereDepoisDaMorta, papelDaTecla } from "./teclado.ts";

  interface Props {
    id?: string;
    latex?: string;
    editable?: boolean;
    update?: (mudanca: { latex: string; montadaDe?: string }) => void;
    enter?: () => void;
    autofocus?: boolean;
    /** conta os Desfazer e Refazer: quando muda, o editor mostra o que está na folha, mesmo com o cursor nele */
    voltas?: number;
  }
  let { id = undefined, latex = "", editable = false, update = undefined, enter = undefined, autofocus = false, voltas = 0 }: Props =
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
    avisado = campo.value;
    update?.({ latex: semPontoDigitado(campo.value) });
  }

  /** O último texto que o editor contou para a folha ou recebeu dela. */
  let avisado = "";
  function receber(vindo: string) {
    if (!campo) return;
    campo.setValue(vindo, { silenceNotifications: true, mode: 'math' });
    avisado = campo.value;
  }

  /** quem sai do campo vê o que a folha tem. Uma tecla que ainda não foi contada é contada antes; um lugar que ficou vazio, não. */
  function acertarAoSair() {
    if (!campo || !editable) return;
    arrumarNumeros();
    if (campo.value !== avisado && !campo.value.includes("\\placeholder")) avisarMudanca();
    tick().then(() => { if (campo && !campo.hasFocus() && campo.value !== latex) receber(latex); });
  }

  /** Ao sair do campo, 1.234,56 aparece como 1234,56, que é o que a folha guardou. */
  function arrumarNumeros() {
    if (!campo) return;
    const limpo = semPontoDigitado(campo.value);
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
      if (pai.type === "leftright") return texto + "\\left(";
      if (pai.type === "surd") return texto.replace(/(?:\\sqrt\{?)?(?:\\placeholder\{\})?\}?$/, "") + "\\sqrt{";
      if (["genfrac", "array", "enclose"].includes(pai.type)) return texto + "{";
    } catch {
      // sem o modelo interno, vale o texto
    }
    return texto;
  }

  function abertoEmVolta(): { delimitador: "(" | "[" | null; grupos: number; raiz?: number } | null {
    let raiz: number | undefined, grupos = 0;
    try {
      for (let pai = (campo as any)?._mathfield.model.at(campo?.position)?.parent; pai?.parent; pai = pai.parent) {
        if (pai.type === "leftright") {
          const abre = String(pai.leftDelim);
          return { delimitador: abre === "(" ? "(" : /^(?:\[|\\lbrack)$/.test(abre) ? "[" : null, grupos, raiz };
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

  /** Quantos grupos o =, o <, o > e o ; deixam para trás; 0 quando algum deles tem mais de um termo ou é um limite. */
  function gruposAntesDoIgual(semOMenos = false): number {
    let grupos = 0;
    try {
      for (let a = (campo as any)?._mathfield.model.at(campo?.position); a?.parent?.parent; a = a.parent) {
        if (a.parent.type === "leftright" || a.parent.type === "array") break;
        // 2^{3+1} com o = dá 16, e quem digita corrido queria 2³ + 1: com conta dentro, a tecla fica, e a mensagem do motor ensina a seta
        const ramo = (typeof a.parent.branch === "function" ? a.parent.branch(a.parentBranch) ?? [] : []).filter((x: any) => x.type !== "first" && x.type !== "space");
        if (semOMenos && !grupos && ramo.at(-1)?.type === "mbin") ramo.pop(); // o - de -> não é conta
        if (ramo.some((x: any, k: number) => x.type === "genfrac" || x.type === "mbin" && k > 0)) return 0;
        if (a.parentBranch === "subscript" || a.parent.type !== "genfrac" && ["below", "above"].includes(a.parentBranch)) return 0; // em cima e embaixo da fração, sai; no limite do somatório, i=1 vale
        grupos++;
      }
    } catch { return 0; } // sem o modelo interno, a tecla segue como sempre
    return grupos;
  }

  /** O que as regras das teclas enxergam do editor. */
  const editorParaRegras: CampoDeTeclas = {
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
    depois: () => (campo ? trecho(campo.position, campo.lastOffset) : ""),
    naMatriz: cursorNaMatriz,
    noTexto: () => campo?.mode === "text",
  };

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
    const copiar = itemDeComando("Copiar", "copyToClipboard", { keyboardShortcut: "Ctrl+C" });
    const tudo = itemDeComando("Selecionar tudo", "selectAll", { keyboardShortcut: "Ctrl+A" });
    if (!paraEditar) return [copiar, tudo];
    return [
      itemDeComando("Desfazer", "undo", { keyboardShortcut: "Ctrl+Z", enabled: () => campo?.canUndo() ?? false }),
      itemDeComando("Refazer", "redo", { keyboardShortcut: "Ctrl+Y", enabled: () => campo?.canRedo() ?? false }),
      { type: "divider" },
      itemDeComando("Recortar", "cutToClipboard", { keyboardShortcut: "Ctrl+X", enabled: haSelecao }),
      copiar,
      itemDeComando("Colar", "pasteFromClipboard", { keyboardShortcut: "Ctrl+V" }),
      tudo,
      { type: "divider" },
      { label: "Matriz nova…", keyboardShortcut: "Ctrl+M", onMenuSelect: () => abrirMatriz() },
      itemDaMatriz("Acrescentar linha abaixo", "addRowAfter", "Alt+Enter"),
      itemDaMatriz("Acrescentar linha acima", "addRowBefore"),
      itemDaMatriz("Acrescentar coluna à direita", "addColumnAfter", "Shift+Alt+Enter"),
      itemDaMatriz("Acrescentar coluna à esquerda", "addColumnBefore"),
      itemDaMatriz("Tirar a linha", "removeRow", "Shift+Delete"),
      itemDaMatriz("Tirar a coluna", "removeColumn", "Shift+Backspace"),
    ];
  }

  /** Opções de cada campo; repetidas quando o MathLive avisa que montou (podem chegar antes ou depois). */
  function ajustarCampo() {
    if (!campo) return;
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
    }
    campo.menuItems = montarMenu(editable);
  }

  // ---- teclado ----

  function pedirLista(modo: "funcoes" | "tudo") {
    campo?.dispatchEvent(new CustomEvent("mclivre-lista", { bubbles: true, composed: true, detail: { modo } }));
  }

  function teclaNoCampo(e: KeyboardEvent) {
    // a tecla morta e a que vem depois dela não valem pelo keydown: o texto chega em `caractereNoCampo`, uma vez só
    if (papelDaTecla(e) !== "normal") {
      e.stopImmediatePropagation();
      return;
    }
    acertarTecla(e);
    if (!editable) return;
    if (e.key !== "Process") {
      const resposta = teclaNaFormula(editorParaRegras, e, estadoTeclas);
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
    const texto = caractereDepoisDaMorta(e);
    if (texto === null) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    if (!editable) return;
    const resposta = digitarNaFormula(editorParaRegras, texto, estadoTeclas);
    if (resposta?.tipo === "lista") pedirLista(resposta.modo);
    avisarMudanca();
  }

  // ---- quadro da matriz ----

  function fecharMatriz(inserir: boolean) {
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

  export function setLatex(novo: string) {
    if (!campo) return;
    campo.value = novo;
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
    digitarNaFormula(editorParaRegras, texto, estadoTeclas);
    avisarMudanca();
  }

  // ---- ciclo de vida ----

  onMount(() => {
    const el = campo;
    if (!el) return;
    const pedidoDeMatriz = () => abrirMatriz();
    el.addEventListener("keydown", teclaNoCampo, { capture: true });
    el.addEventListener("keypress", caractereNoCampo, { capture: true });
    el.addEventListener("input", avisarMudanca);
    el.addEventListener("blur", acertarAoSair);
    el.addEventListener("mount", ajustarCampo);
    el.addEventListener("mclivre-abrir-matriz", pedidoDeMatriz);
    ajustarCampo();
    if (editable) {
      // Somente esta instalação do valor pode normalizar a escrita sem edição humana.
      const inicial = latex;
      el.setValue(inicial, { silenceNotifications: true, mode: 'math' });
      el.position = el.lastOffset;
      avisado = el.value;
      if (el.value !== inicial) update?.({ latex: el.value, montadaDe: inicial });
      if (autofocus) el.focus();
    } else {
      el.value = latex;
    }
    return () => {
      el.removeEventListener("keydown", teclaNoCampo, { capture: true });
      el.removeEventListener("keypress", caractereNoCampo, { capture: true });
      el.removeEventListener("input", avisarMudanca);
      el.removeEventListener("blur", acertarAoSair);
      el.removeEventListener("mount", ajustarCampo);
      el.removeEventListener("mclivre-abrir-matriz", pedidoDeMatriz);
    };
  });

  // a prop mudou por fora: em edição, não atropela quem está digitando. Desfazer e Refazer valem na hora, com o cursor no fim
  let voltasVistas = untrack(() => voltas);
  $effect(() => {
    const vindo = latex, voltou = voltas !== voltasVistas;
    voltasVistas = voltas;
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
    <div class="quadro-matriz" role="dialog" aria-label="Matriz nova" tabindex="-1" onkeydown={teclaNaMatriz}>
      <label>Linhas
        <input type="number" min="1" max={MAX_LADO_MATRIZ} bind:value={linhasMatriz} bind:this={entradaLinhas} />
      </label>
      <label>Colunas
        <input type="number" min="1" max={MAX_LADO_MATRIZ} bind:value={colunasMatriz} />
      </label>
      <span class="botoes">
        <button type="button" onclick={() => fecharMatriz(true)}>Inserir</button>
        <button type="button" onclick={() => fecharMatriz(false)}>Cancelar</button>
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
