<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  editar o cabeçalho ou o rodapé na própria página. As três partes (esquerda, centro e direita) ficam editáveis
  no lugar, com a barrinha de formatação (só o que cabe numa linha: negrito, itálico, sublinhado, cor, tamanho
  e fonte), o botão "Inserir campo" (título, data, página X de Y, autor, arquivo e, no cabeçalho, o logo) e o botão
  "Remover". Esc, Enter ou clique fora terminam; a folha grava tudo de uma vez (uma entrada no Ctrl+Z). As regras
  ficam em folha/cabecalho.ts; aqui só a tela.
-->
<script lang="ts">
  import { onMount } from "svelte";
  import Icone from "../Icone.svelte";
  import { LUGARES, CAMPOS_DA_EDICAO, NOME_FAIXA, MAX_LOGO, ALTURA_LOGO_MM, tamanhoDoLogo, htmlDaParte, parteEditada,
    type Lugar, type Partes, type QualFaixa } from "./cabecalho";
  import { validarImagem } from "./imagem";
  import { atalhoDoEvento, atalhoDoTexto } from "../menus";

  interface Props {
    faixa: QualFaixa; partes: Partes; logo: string | null; logoLugar: Lugar; primeira: boolean; lugar: Lugar;
    /** posição na página, em mm (a mesma da faixa desenhada) */
    topo: number; margem: number;
    terminar: (partes: Partes, logo: string | null, logoLugar: Lugar) => void;
    remover: () => void;
  }
  let { faixa, partes, logo, logoLugar, primeira, lugar, topo, margem, terminar, remover }: Props = $props();

  const caixas: Partial<Record<Lugar, HTMLDivElement>> = {};
  let raiz: HTMLDivElement;
  let arquivo: HTMLInputElement;
  // svelte-ignore state_referenced_locally
  let novoLogo = $state<string | null>(logo);
  // svelte-ignore state_referenced_locally
  let novoLugar = $state<Lugar>(logoLugar);
  // svelte-ignore state_referenced_locally
  let ultimo: Lugar = lugar;
  let menuCampos = $state(false);
  let erro = $state("");
  let escolhendo = false;
  let acabou = false;
  const NOME_LUGAR: Record<Lugar, string> = { esquerda: "esquerda", centro: "centro", direita: "direita" };

  onMount(() => {
    for (const l of LUGARES) caixas[l]!.innerHTML = partes[l].trim() ? htmlDaParte(partes[l]) : "";
    focarNoFim(ultimo);
  });

  function focarNoFim(l: Lugar) {
    const el = caixas[l];
    if (!el) return;
    el.focus();
    const sel = getSelection();
    if (!sel) return;
    const r = document.createRange();
    r.selectNodeContents(el);
    r.collapse(false);
    sel.removeAllRanges();
    sel.addRange(r);
  }

  /** Termina a edição (uma vez só): a folha compara e grava. */
  function fim() {
    if (acabou) return;
    acabou = true;
    const novas = Object.fromEntries(LUGARES.map((l) => [l, parteEditada(partes[l], caixas[l]?.innerHTML ?? "")])) as unknown as Partes;
    terminar(novas, novoLogo, novoLugar);
  }

  /** Clique fora: o foco saiu da edição (para a folha, outra região ou outro programa). */
  function saiu(e: FocusEvent) {
    if (raiz.contains(e.relatedTarget as Node)) return;
    setTimeout(() => { if (!escolhendo && !raiz.contains(document.activeElement)) fim(); }, 0);
  }

  function comando(nome: string, valor = "") {
    if (!raiz.contains(document.activeElement)) focarNoFim(ultimo);
    document.execCommand(nome, false, valor);
  }

  const COMANDO_DA_TECLA: Record<string, string> = { negrito: "bold", italico: "italic", sublinhado: "underline" };

  /** As teclas ficam aqui (a folha não as vê: Delete, Ctrl+Z e os atalhos dela não mexem nas regiões). O Esc passa:
   *  a folha solta o foco, e a edição termina. Enter termina (uma parte é uma linha). */
  function teclaNaParte(e: KeyboardEvent) {
    if (e.key === "Escape") return;
    e.stopPropagation();
    if (e.key === "Enter") { e.preventDefault(); (e.currentTarget as HTMLElement).blur(); fim(); return; }
    const acao = atalhoDoTexto(atalhoDoEvento(e));
    if (acao && COMANDO_DA_TECLA[acao]) { e.preventDefault(); comando(COMANDO_DA_TECLA[acao]); }
  }

  /** Colar entra como texto simples, numa linha. */
  function colar(e: ClipboardEvent) {
    e.preventDefault();
    const t = (e.clipboardData?.getData("text/plain") ?? "").replace(/[\r\n]+/g, " ");
    document.execCommand("insertText", false, t);
  }

  function porCampo(texto: string) {
    menuCampos = false;
    comando("insertText", texto);
  }

  function escolherLogo() {
    menuCampos = false;
    escolhendo = true;
    arquivo.click();
  }

  async function logoEscolhido(e: Event) {
    const arq = (e.target as HTMLInputElement).files?.[0];
    (e.target as HTMLInputElement).value = "";
    escolhendo = false;
    try {
      if (!arq) return;
      if (arq.size > MAX_LOGO) throw new Error("o logo tem de ter até 256 KB");
      const { url } = validarImagem(new Uint8Array(await arq.arrayBuffer()));
      if (tamanhoDoLogo(url) > MAX_LOGO) throw new Error("o logo tem de ter até 256 KB");
      erro = "";
      novoLogo = url;
      novoLugar = ultimo;
    } catch (err) {
      erro = err instanceof Error ? err.message : String(err);
    } finally {
      focarNoFim(ultimo);
    }
  }

  function semEscolha() { escolhendo = false; focarNoFim(ultimo); }

  const TAMANHOS: [string, string][] = [["1", "8"], ["2", "10"], ["3", "12"], ["4", "14"], ["5", "18"], ["6", "24"], ["7", "36"]];
  const FONTES = ["Segoe UI", "serif", "sans-serif", "monospace", "Times New Roman", "Arial", "Georgia", "Courier New"];
  const BOTOES: [string, string, string][] = [["negrito", "Negrito (Ctrl+B)", "bold"], ["italico", "Itálico (Ctrl+I)", "italic"],
    ["sublinhado", "Sublinhado (Ctrl+U)", "underline"]];
  const segurar = (e: Event) => { if (!(e.target as HTMLElement).closest("[contenteditable], select, input")) e.preventDefault(); };
</script>

<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<div class="edicao-faixa {faixa}" bind:this={raiz} role="group"
  aria-label="Editando o {NOME_FAIXA[faixa]}{primeira ? ' da primeira página' : ''}"
  style="top: {topo}mm; height: {ALTURA_LOGO_MM + 1}mm; left: {margem}mm; right: {margem}mm"
  onfocusout={saiu} onmousedown={segurar} oninput={(e) => e.stopPropagation()}>
  {#each LUGARES as l (l)}
    <div class="parte {l}">
      {#if faixa === "cabecalho" && novoLogo && novoLugar === l}<img src={novoLogo} alt="logo" style="height: {ALTURA_LOGO_MM}mm; width: {ALTURA_LOGO_MM}mm" />{/if}
      <div class="caixa" bind:this={caixas[l]} contenteditable="true" role="textbox" tabindex="0" data-vazio={NOME_LUGAR[l]}
        aria-label="{NOME_FAIXA[faixa]}, {NOME_LUGAR[l]}"
        onfocus={() => (ultimo = l)} onkeydown={teclaNaParte} onpaste={colar}></div>
    </div>
  {/each}
  <div class="ferramentas" role="toolbar" aria-label="Formatação do {NOME_FAIXA[faixa]}">
    {#each BOTOES as [icone, dica, nome] (icone)}
      <button type="button" title={dica} aria-label={dica} onclick={() => comando(nome)}><Icone nome={icone} tamanho={14} /></button>
    {/each}
    <label class="cor" title="Cor do texto"><Icone nome="cor-texto" tamanho={14} />
      <input type="color" aria-label="Cor do texto" onchange={(e) => comando("foreColor", (e.target as HTMLInputElement).value)} /></label>
    <label title="Tamanho (pt)"><Icone nome="tamanho-texto" tamanho={14} />
      <select aria-label="Tamanho (pt)" onchange={(e) => comando("fontSize", (e.target as HTMLSelectElement).value)}>
        {#each TAMANHOS as [v, pt]}<option value={v} selected={v === "3"}>{pt}</option>{/each}
      </select></label>
    <select title="Fonte" aria-label="Fonte" onchange={(e) => comando("fontName", (e.target as HTMLSelectElement).value)}>
      {#each FONTES as f}<option value={f}>{f}</option>{/each}
    </select>
    <span class="campos">
      <button type="button" title="Inserir campo" aria-label="Inserir campo" aria-expanded={menuCampos}
        onclick={() => (menuCampos = !menuCampos)}><Icone nome="campo" tamanho={14} /> Inserir campo</button>
      {#if menuCampos}
        <span class="lista-campos" role="menu">
          {#each CAMPOS_DA_EDICAO as [nome, rotulo, texto] (nome)}
            <button type="button" role="menuitem" title={texto} onclick={() => porCampo(texto)}>{rotulo}</button>
          {/each}
          {#if faixa === "cabecalho"}
            <button type="button" role="menuitem" title="Imagem PNG, JPG ou SVG até 256 KB, nesta parte do cabeçalho"
              onclick={escolherLogo}><Icone nome="imagem" tamanho={12} /> {novoLogo ? "Trocar o logo" : "Logo"}</button>
            {#if novoLogo}
              <button type="button" role="menuitem" onclick={() => { novoLugar = ultimo; menuCampos = false; }}>Pôr o logo nesta parte</button>
              <button type="button" role="menuitem" onclick={() => { novoLogo = null; menuCampos = false; }}>Tirar o logo</button>
            {/if}
          {:else}
            <button type="button" role="menuitem" disabled title="O logo fica no cabeçalho">Logo</button>
          {/if}
        </span>
      {/if}
    </span>
    <button type="button" class="remover" title="Remover o {NOME_FAIXA[faixa]}{primeira ? ' da primeira página' : ''} (Ctrl+Z volta)"
      onclick={() => { acabou = true; remover(); }}><Icone nome="remover-faixa" tamanho={14} /> Remover {NOME_FAIXA[faixa]}</button>
    {#if erro}<span class="erro">{erro}</span>{/if}
    <input type="file" accept=".png,.jpg,.jpeg,.svg" bind:this={arquivo} onchange={logoEscolhido} oncancel={semEscolha} hidden />
  </div>
</div>

<style>
  .edicao-faixa { position: absolute; z-index: 25; display: grid; grid-template-columns: 1fr 1fr 1fr; align-items: center;
    gap: 2mm; font: 3mm "Segoe UI", sans-serif; color: #2b2b28; background: white; border: 1px dashed #2e5e48;
    border-radius: 1mm; padding: 0 1mm; }
  .parte { display: flex; align-items: center; gap: 2mm; min-width: 0; }
  .parte.centro { justify-content: center; }
  .parte.direita { justify-content: flex-end; }
  .parte img { object-fit: contain; }
  .caixa { min-width: 12mm; max-width: 100%; outline: none; white-space: nowrap; overflow: hidden; padding: 0 .5mm;
    border-bottom: 1px solid #d6e2da; }
  .caixa:focus { border-bottom-color: #2e5e48; background: #f4f8f5; }
  .parte.centro .caixa { text-align: center; }
  .parte.direita .caixa { text-align: right; }
  .caixa:empty::before { content: attr(data-vazio); color: #a3a39e; }
  .ferramentas { position: absolute; left: 0; display: flex; gap: 1px; align-items: center; background: #f4f4f2;
    border: 1px solid #c9c9c4; padding: 1px; white-space: nowrap; }
  .cabecalho .ferramentas { top: 100%; margin-top: 1mm; }
  .rodape .ferramentas { bottom: 100%; margin-bottom: 1mm; }
  .ferramentas button, .ferramentas select { font-size: 3mm; padding: 0 1mm; height: 6mm; background: none;
    border: 1px solid transparent; border-radius: 2px; color: #2b2b28; cursor: pointer; display: inline-flex;
    align-items: center; gap: 1mm; }
  .ferramentas button:hover:not(:disabled) { background: #e7efe9; border-color: #c4d6cb; }
  .ferramentas button:disabled { opacity: .45; cursor: default; }
  .ferramentas label { display: inline-flex; align-items: center; gap: .5mm; padding: 0 .8mm; }
  .ferramentas input[type="color"] { width: 5mm; height: 4.5mm; padding: 0; border: none; background: none; }
  .campos { position: relative; display: inline-flex; }
  .lista-campos { position: absolute; top: 100%; left: 0; z-index: 2; display: flex; flex-direction: column;
    background: white; border: 1px solid #c9c9c4; box-shadow: 0 1mm 3mm rgba(0, 0, 0, .15); padding: 1px; }
  .rodape .lista-campos { top: auto; bottom: 100%; }
  .lista-campos button { justify-content: flex-start; }
  .remover { margin-left: 2mm; border-left: 1px solid #dcdcd6 !important; }
  .erro { color: #a33; padding: 0 1mm; }
  @media print { .edicao-faixa { display: none; } }
</style>
