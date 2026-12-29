<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  região de texto formatado. Edita em HTML (contenteditable, comandos do próprio WebView2) e guarda a
  marcação de texto.ts. O que é colado passa pela mesma lista fechada (texto.ts) antes de entrar.
  barrinha com ícones nossos (web/icones), título de nível 3 e Ctrl+B, Ctrl+I e Ctrl+U aqui dentro
  (tabela ATALHOS_TEXTO de menus.ts; a folha deixa essas teclas passarem quando o foco está no texto).
  fórmula em linha. O botão da barrinha ou Ctrl+Shift+F põe uma fórmula pequena no cursor e
  abre o editor dela num quadro logo abaixo; Enter ou sair do quadro grava. Um clique na fórmula abre de novo. A
  fórmula aparece em 2D com o resultado (o motor calcula na posição do texto; resultados chegam em `resultados`).
-->
<script lang="ts">
  import { t } from "../textos.ts";
  import { doMotor } from "../mensagens.ts";
  import { onMount, tick, untrack } from "svelte";
  import { lerTexto, escreverTexto, textoParaHtml, htmlParaTexto, formulaHtml, latexSeguro } from "./texto";
  import Icone from "../Icone.svelte";
  import MathField from "../MathField.svelte";
  import { copiaSemMilhar } from "../copiaDoResultado.ts";
  import { formulaNaTela, resultadoNaTela, valorDoEditor, funcoesDaFolha, avisoDaVirgula } from "../naTela.ts";
  import { CONFIRMAR } from "./confirmar.ts";
  import { atalhoDoEvento, atalhoDoTexto } from "../menus";
  import { desenhoDoResultado, type BlocoResultado } from "./resultado";
  import { marcasNoTexto } from "./mensagensPapel";

  // continuar: o que entra logo depois de o texto abrir, com o cursor no fim (o espaço que virou a fórmula em texto)
  interface Props { conteudo: string; mudou: (marcacao: string) => void; focar?: boolean; continuar?: string | null;
    /** conta os Desfazer e Refazer: o texto aberto volta a mostrar o que está na folha */
    voltas?: number;
    /** o resultado de cada fórmula em linha, na ordem em que aparecem */
    resultados?: (BlocoResultado | undefined)[] }
  let { conteudo, mudou, focar = false, continuar = null, voltas = 0, resultados = [] }: Props = $props();

  let caixa: HTMLDivElement;
  let ativo = $state(false);
  let ultimo = "";
  let voltasVistas = untrack(() => voltas);

  function mostrar(marcacao: string) {
    caixa.innerHTML = textoParaHtml(lerTexto(marcacao)) || "<div><br></div>";
    ultimo = marcacao;
    desenharFormulas();
  }

  // ---- fórmula em linha ----
  /** Cada fórmula em linha com o resultado dela (o mesmo desenho das outras: folha/resultado.ts). */
  function desenharFormulas() {
    if (!caixa) return;
    caixa.querySelectorAll<HTMLElement>(".formula-em-linha").forEach((span, k) => {
      const latex = span.dataset.latex ?? "";
      const b = resultados[k];
      const depois = desenhoDoResultado(b, latex).latex ?? "";
      let mf = span.querySelector("math-field") as any;
      // o math-field que entra pelo insertHTML do editor de texto nasce sem o desenho dele (sem shadowRoot): troca
      if (!mf || !mf.shadowRoot) {
        const novo = document.createElement("math-field") as any;
        novo.setAttribute("read-only", "");
        novo.tabIndex = -1;
        if (mf) mf.replaceWith(novo); else span.append(novo);
        mf = novo;
      }
      const mostrado = formulaNaTela(latex) + resultadoNaTela(depois);
      copiaSemMilhar(mf, mostrado !== formulaNaTela(latex) + formulaNaTela(depois));
      if (mf.value !== mostrado) mf.value = mostrado;
      let selo = span.querySelector<HTMLElement>(".selo-calculo");
      if (b?.selo) {
        if (!selo) { selo = document.createElement("span"); span.append(selo); }
        selo.className = b.selo === "conferido" ? "selo-calculo conferido" : "selo-calculo";
        selo.textContent = doMotor(b.selo);
      } else selo?.remove();
      // o motivo da falha fica à vista, na tela e no papel, e não só na dica do ponteiro
      const marcas = marcasNoTexto(b);
      let nota = span.querySelector<HTMLElement>(".nota:not(.virgula)");
      if (marcas.nota) {
        if (!nota) { nota = document.createElement("span"); span.append(nota); }
        nota.className = marcas.informativa ? "nota informativa" : "nota";
        nota.textContent = marcas.nota;
      } else nota?.remove();
      // a nota da vírgula, como na fórmula solta; recusada, a frase dela fica no lugar da do motor
      const virgula = avisoDaVirgula(latex);
      let separou = span.querySelector<HTMLElement>(".virgula");
      if (virgula?.recusa && nota?.isConnected) nota.textContent = virgula.texto;
      if (virgula && !(virgula.recusa && nota?.isConnected)) {
        if (!separou) { separou = document.createElement("span"); span.append(separou); }
        separou.className = "nota informativa";
        separou.classList.add("virgula");
        separou.textContent = virgula.texto;
      } else separou?.remove();
      span.classList.toggle("vazia", !latex.trim());
      span.classList.toggle("com-erro", !!marcas.nota && !marcas.informativa);
      span.title = marcas.nota ? t('texto.clique_editar', { nota: marcas.nota }) : t('texto.clique_editar_formula');
    });
  }
  $effect(() => { void resultados; void $funcoesDaFolha; desenharFormulas(); });

  let editor: { span: HTMLElement; latex: string; x: number; y: number } | null = $state(null);

  let quadroFormula: HTMLDivElement | undefined = $state();
  function abrirEditor(span: HTMLElement) {
    editor = { span, latex: span.dataset.latex ?? "", x: span.offsetLeft, y: span.offsetTop + span.offsetHeight };
    // o editor recém-criado pode ainda não aceitar o foco: tenta por alguns quadros
    let tentativas = 0;
    const focar = () => {
      const mf = quadroFormula?.querySelector("math-field") as HTMLElement | null;
      if (mf) mf.focus();
      if (!mf || (document.activeElement !== mf && ++tentativas < 20)) requestAnimationFrame(focar);
    };
    tick().then(focar);
  }

  /** Grava a fórmula do quadro no texto (vazia, sai) e fecha o quadro. */
  function fecharEditor() {
    if (!editor) return;
    const { span } = editor;
    // o valor do editor, lido dele mesmo: o MathLive nem sempre dispara o "input" da última tecla antes do Enter
    const mf = quadroFormula?.querySelector("math-field") as any;
    // 1.234,5 digitado fica 1234,5, como na fórmula comum
    const latex = mf ? valorDoEditor(mf) : editor.latex;
    editor = null;
    const limpo = latexSeguro(latex).trim();
    const vivo = caixa.contains(span);
    if (!limpo) span.remove();
    else span.dataset.latex = limpo;
    lido();
    desenharFormulas();
    if (vivo && limpo && document.activeElement?.closest?.(".editor-formula")) { // Enter: o cursor volta para depois dela
      caixa.focus();
      const r = document.createRange();
      const prox = span.nextSibling;
      if (prox?.nodeType === Node.TEXT_NODE && prox.textContent?.startsWith("\u00a0")) r.setStart(prox, 1); // depois do espaço
      else r.setStartAfter(span);
      r.collapse(true);
      getSelection()?.removeAllRanges();
      getSelection()?.addRange(r);
    }
  }

  /** Botão da barrinha e Ctrl+Shift+F: uma fórmula nova no cursor, com o quadro já aberto. */
  function inserirFormula() {
    // pelo Range, não pelo insertHTML: o insertHTML do WebView2 punha a fórmula fora do parágrafo, na linha de baixo
    const sel = getSelection();
    let r = sel?.rangeCount ? sel.getRangeAt(0) : null;
    if (!r || !caixa.contains(r.startContainer)) {
      r = document.createRange();
      r.selectNodeContents(caixa.lastElementChild ?? caixa);
      r.collapse(false);
    }
    r.deleteContents();
    const molde = document.createElement("template");
    molde.innerHTML = formulaHtml("");
    const span = molde.content.firstElementChild as HTMLElement;
    r.insertNode(span);
    span.after(document.createTextNode("\u00a0"));
    const pai = span.parentElement, fimDoPai = pai?.lastChild; // o <br> do parágrafo vazio sobraria numa linha a mais
    if (pai && pai !== caixa && fimDoPai?.nodeName === "BR" && pai.childNodes.length > 1) fimDoPai.remove();
    desenharFormulas();
    abrirEditor(span);
  }

  /** na descida do evento, porque o MathLive o segura e ele não sobe da fórmula até aqui. */
  function cliqueNoTexto(e: MouseEvent) {
    const span = (e.target as HTMLElement).closest?.(".formula-em-linha") as HTMLElement | null;
    if (span && caixa.contains(span)) { e.preventDefault(); abrirEditor(span); }
  }

  /** Antes de salvar ou fechar: a fórmula aberta entra no texto como está, e o quadro continua. */
  function confirmar() {
    const mf = editor && (quadroFormula?.querySelector("math-field") as any);
    const limpo = mf ? latexSeguro(valorDoEditor(mf)).trim() : "";
    if (!editor || !limpo || !caixa.contains(editor.span)) return;
    editor.span.dataset.latex = limpo;
    lido();
    desenharFormulas(); // o papel mostra o desenho, e não o quadro
  }

  onMount(() => {
    window.addEventListener(CONFIRMAR, confirmar);
    return () => window.removeEventListener(CONFIRMAR, confirmar);
  });

  onMount(() => {
    document.execCommand("styleWithCSS", false, "true");
    mostrar(conteudo);
    if (focar) {
      caixa.focus();
      if (continuar !== null) {
        const sel = getSelection();
        const fim = document.createRange();
        fim.selectNodeContents(caixa);
        fim.collapse(false);
        sel?.removeAllRanges();
        sel?.addRange(fim);
        if (continuar) document.execCommand("insertText", false, continuar);
        lido();
      }
    }
  });

  // o Desfazer da folha muda o conteúdo por fora; o campo segue, a não ser enquanto se digita nele
  $effect(() => {
    const novo = conteudo, voltou = voltas !== voltasVistas;
    voltasVistas = voltas;
    if (!caixa || novo === ultimo || (document.activeElement === caixa && !voltou)) return;
    if (voltou) editor = null; // o quadro da fórmula em linha era do texto que saiu
    mostrar(novo);
    if (document.activeElement === caixa) getSelection()?.selectAllChildren(caixa), getSelection()?.collapseToEnd();
  });

  function lido() {
    const marcacao = escreverTexto(htmlParaTexto(caixa.innerHTML));
    if (marcacao !== ultimo) {
      ultimo = marcacao;
      mudou(marcacao);
    }
  }

  function comando(nome: string, valor: string = "") {
    caixa.focus();
    document.execCommand(nome, false, valor);
    lido();
  }

  const COMANDO_DA_TECLA = { negrito: "bold", italico: "italic", sublinhado: "underline" } as const;

  /** Ctrl+B, Ctrl+I e Ctrl+U formatam o texto; Ctrl+Shift+F põe a fórmula em linha (tabela de menus.ts). */
  function teclaNoTexto(e: KeyboardEvent) {
    const acao = atalhoDoTexto(atalhoDoEvento(e));
    if (!acao) return;
    e.preventDefault();
    if (acao === "formula") inserirFormula();
    else comando(COMANDO_DA_TECLA[acao]);
  }

  function colar(e: ClipboardEvent) {
    const dados = e.clipboardData;
    if (!dados) return;
    if (dados.files.length && !dados.getData("text/plain")) return; // imagem: a folha cuida
    e.preventDefault();
    const html = dados.getData("text/html");
    const seguro = html ? textoParaHtml(htmlParaTexto(html)) : textoParaHtml(lerTexto(dados.getData("text/plain").replace(/[\\*[\]{}]/g, "\\$&")));
    document.execCommand("insertHTML", false, seguro);
    lido();
  }

  const FONTES = ["Segoe UI", "serif", "sans-serif", "monospace", "Times New Roman", "Arial", "Georgia", "Courier New"];
  const TAMANHOS: [string, string][] = [["1", "8"], ["2", "10"], ["3", "12"], ["4", "14"], ["5", "18"], ["6", "24"], ["7", "36"]];
  // [ícone, dica, comando do editor, valor]
  const BOTOES: [string, string, string, string][] = [
    ["negrito", t('texto.negrito_ctrl'), "bold", ""], ["italico", t('texto.italico_ctrl'), "italic", ""],
    ["sublinhado", t('texto.sublinhado_ctrl'), "underline", ""],
    ["titulo-1", t('texto.titulo_1'), "formatBlock", "h1"], ["titulo-2", t('texto.titulo_2'), "formatBlock", "h2"],
    ["titulo-3", t('texto.titulo_3'), "formatBlock", "h3"], ["paragrafo", t('texto.paragrafo'), "formatBlock", "div"],
    ["lista", t('texto.lista_marcadores'), "insertUnorderedList", ""], ["lista-numerada", t('texto.lista_numerada'), "insertOrderedList", ""],
    ["texto-esquerda", t('texto.alinhar_esquerda'), "justifyLeft", ""], ["texto-centro", t('texto.centralizar'), "justifyCenter", ""],
    ["texto-direita", t('texto.alinhar_direita'), "justifyRight", ""], ["texto-justificado", t('texto.justificar'), "justifyFull", ""],
  ];
</script>

<div class="rico" onfocusin={() => (ativo = true)} onfocusout={(e) => { if (!(e.currentTarget as HTMLElement).contains(e.relatedTarget as Node)) ativo = false; }}>
  {#if ativo}
    <div class="ferramentas" role="toolbar" aria-label={t('texto.formatacao_texto')}>
      {#each BOTOES as [icone, dica, nome, valor] (icone)}
        <button title={dica} aria-label={dica} onmousedown={(e) => e.preventDefault()} onclick={() => comando(nome, valor)}><Icone nome={icone} tamanho={14} /></button>
      {/each}
      <label class="cor" title={t('texto.cor_texto')}><Icone nome="cor-texto" tamanho={14} />
        <input type="color" aria-label={t('texto.cor_texto')} onchange={(e) => comando("foreColor", (e.target as HTMLInputElement).value)} /></label>
      <label class="tamanho" title={t('texto.tamanho_pt')}><Icone nome="tamanho-texto" tamanho={14} />
        <select aria-label={t('texto.tamanho_pt')} onchange={(e) => comando("fontSize", (e.target as HTMLSelectElement).value)}>
          {#each TAMANHOS as [v, pt]}<option value={v} selected={v === "3"}>{pt}</option>{/each}
        </select></label>
      <select title={t('texto.fonte')} aria-label={t('texto.fonte')} onchange={(e) => comando("fontName", (e.target as HTMLSelectElement).value)}>
        {#each FONTES as f}<option value={f}>{f}</option>{/each}
      </select>
      <button title={t('texto.formula_texto_ctrl_shift_calcula')} aria-label={t('texto.formula_texto')}
        onmousedown={(e) => e.preventDefault()} onclick={inserirFormula}><Icone nome="formula" tamanho={14} /></button>
    </div>
  {/if}
  <div class="texto" bind:this={caixa} contenteditable="true" role="textbox" aria-multiline="true" tabindex="0"
    oninput={lido} onpaste={colar} onkeydown={teclaNoTexto} onclickcapture={cliqueNoTexto}></div>
  {#if editor}
    <!-- o editor da fórmula em linha, logo abaixo dela; Enter ou sair daqui grava -->
    <div class="editor-formula" bind:this={quadroFormula} style="left: {editor.x}px; top: {editor.y}px" role="dialog" aria-label={t('texto.formula_texto')}
      onfocusout={(e) => { if (!(e.currentTarget as HTMLElement).contains(e.relatedTarget as Node)) fecharEditor(); }}>
      <MathField editable={true} autofocus={true} latex={editor.latex} update={(e) => { if (editor) editor.latex = e.latex; }}
        enter={fecharEditor} />
    </div>
  {/if}
</div>

<style>
  .rico { position: relative; min-width: 55mm; }
  .texto { outline: none; min-height: 5mm; font-size: 11pt; line-height: 1.35; }
  .texto :global(h1) { font-size: 16pt; margin: 0; }
  .texto :global(h2) { font-size: 13pt; margin: 0; }
  .texto :global(h3) { font-size: 12pt; margin: 0; }
  .texto :global(ul), .texto :global(ol) { margin: 0; padding-left: 6mm; }
  .ferramentas { position: absolute; bottom: 100%; left: 0; display: flex; gap: 1px; background: #f4f4f2;
    border: 1px solid #c9c9c4; padding: 1px; z-index: 5; white-space: nowrap; }
  .ferramentas button, .ferramentas select { font-size: 3mm; padding: 0 1mm; height: 6mm; background: none;
    border: 1px solid transparent; border-radius: 2px; color: #2b2b28; cursor: pointer; display: inline-flex; align-items: center; }
  .ferramentas button:hover { background: #e7efe9; border-color: #c4d6cb; }
  .ferramentas label { display: inline-flex; align-items: center; gap: 0.5mm; padding: 0 0.8mm; }
  .ferramentas input[type="color"] { width: 5mm; height: 4.5mm; padding: 0; border: none; background: none; }
  /* a fórmula em linha, no tamanho do texto; vazia, um quadradinho tracejado */
  .texto :global(.formula-em-linha) { display: inline-block; cursor: pointer; border-radius: 2px; vertical-align: middle; }
  .texto :global(.formula-em-linha:hover) { background: #eef3ef; }
  .texto :global(.formula-em-linha math-field) { font-size: 15px; background: transparent; border: none; min-height: 0;
    pointer-events: none; }
  .texto :global(.formula-em-linha.vazia) { min-width: 4mm; min-height: 4mm; border: 1px dashed #9ab5a6; }
  .texto :global(.formula-em-linha.com-erro) { border-bottom: 1px dashed #b3261e; }
  .texto :global(.formula-em-linha:has(.selo-calculo, .nota)) { max-width: 100%; }
  .texto :global(.formula-em-linha .selo-calculo) { display: block; }
  .texto :global(.formula-em-linha .nota) { color: #8a5a1a; font-size: 3mm; margin-left: 1mm; white-space: normal; }
  .editor-formula { position: absolute; z-index: 30; margin-top: 1mm; min-width: 30mm; padding: 1mm; background: white;
    border: 1px solid #2e5e48; border-radius: 2px; box-shadow: 0 1mm 3mm rgba(0, 0, 0, .15); }
  @media print { .ferramentas, .editor-formula { display: none; } .texto :global(.formula-em-linha:hover) { background: none; } }
</style>
