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
  import { t } from "../textos.ts";
  import { onMount } from "svelte";
  import Icone from "../Icone.svelte";
  import { LUGARES, CAMPOS_DA_EDICAO, MAX_LOGO, ALTURA_LOGO_MM, tamanhoDoLogo, htmlDaParte, parteEditada,
    type Lugar, type Partes, type QualFaixa } from "./cabecalho";
  import { validarImagem } from "./imagem";
  import { atalhoDoEvento, atalhoDoTexto, comandoDoAtalho } from "../menus";
  import { CONFIRMAR } from "./confirmar.ts";

  interface Props {
    faixa: QualFaixa; partes: Partes; logo: string | null; logoLugar: Lugar; primeira: boolean; lugar: Lugar;
    /** posição na página, em mm (a mesma da faixa desenhada) */
    topo: number; margem: number;
    /** `segue`: grava o que há até aqui, e a edição continua aberta */
    terminar: (partes: Partes, logo: string | null, logoLugar: Lugar, segue?: boolean) => void;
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
  const NOME_LUGAR: Record<Lugar, string> = { esquerda: t('faixa.quadro.esquerda').toLowerCase(),
    centro: t('faixa.quadro.centro').toLowerCase(), direita: t('faixa.quadro.direita').toLowerCase() };

  onMount(() => {
    for (const l of LUGARES) caixas[l]!.innerHTML = partes[l].trim() ? htmlDaParte(partes[l]) : "";
    focarNoFim(ultimo);
    window.addEventListener(CONFIRMAR, confirmar);
    return () => window.removeEventListener(CONFIRMAR, confirmar);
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
    terminar(escritas(), novoLogo, novoLugar);
  }

  const escritas = () => Object.fromEntries(LUGARES.map((l) => [l, parteEditada(partes[l], caixas[l]?.innerHTML ?? "")])) as unknown as Partes;
  function confirmar() { if (!acabou) terminar(escritas(), novoLogo, novoLugar, true); }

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

  /** Os atalhos do arquivo continuam com a folha, que antes confirma o que está escrito aqui. */
  const DA_FOLHA = new Set(["novo", "abrir", "salvar", "salvar_como", "exportar_pdf", "copiar_imagem", "imprimir", "fechar"]);

  /** As outras teclas ficam aqui (a folha não as vê: Delete, Ctrl+Z e os atalhos dela não mexem nas regiões). O Esc passa:
   *  a folha solta o foco, e a edição termina. Enter termina (uma parte é uma linha). */
  function teclaNaParte(e: KeyboardEvent) {
    if (e.key === "Escape") return;
    if (DA_FOLHA.has(comandoDoAtalho(atalhoDoEvento(e), true, false) ?? "")) return;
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
      if (arq.size > MAX_LOGO) throw new Error(t('faixa.logo_ter_ate_256_kb'));
      const { url } = validarImagem(new Uint8Array(await arq.arrayBuffer()));
      if (tamanhoDoLogo(url) > MAX_LOGO) throw new Error(t('faixa.logo_ter_ate_256_kb'));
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
  const BOTOES: [string, string, string][] = [["negrito", t('faixa.negrito_ctrl'), "bold"], ["italico", t('faixa.italico_ctrl'), "italic"],
    ["sublinhado", t('faixa.sublinhado_ctrl'), "underline"]];
  const segurar = (e: Event) => { if (!(e.target as HTMLElement).closest("[contenteditable], select, input")) e.preventDefault(); };
</script>

<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<div class="edicao-faixa {faixa}" bind:this={raiz} role="group"
  aria-label={t(`faixa.${primeira ? 'editando_primeira' : 'editando'}.${faixa}`)}
  style="top: {topo}mm; height: {ALTURA_LOGO_MM + 1}mm; left: {margem}mm; right: {margem}mm"
  onfocusout={saiu} onmousedown={segurar} oninput={(e) => e.stopPropagation()}>
  {#each LUGARES as l (l)}
    <div class="parte {l}">
      {#if faixa === "cabecalho" && novoLogo && novoLugar === l}<img src={novoLogo} alt={t('faixa.logo_imagem')} style="height: {ALTURA_LOGO_MM}mm; width: {ALTURA_LOGO_MM}mm" />{/if}
      <div class="caixa" bind:this={caixas[l]} contenteditable="true" role="textbox" tabindex="0" data-vazio={NOME_LUGAR[l]}
        aria-label="{t(`faixa.nome.${faixa}`)}, {NOME_LUGAR[l]}"
        onfocus={() => (ultimo = l)} onkeydown={teclaNaParte} onpaste={colar}></div>
    </div>
  {/each}
  <div class="ferramentas" role="toolbar" aria-label={t(`faixa.formatacao.${faixa}`)}>
    {#each BOTOES as [icone, dica, nome] (icone)}
      <button type="button" title={dica} aria-label={dica} onclick={() => comando(nome)}><Icone nome={icone} tamanho={14} /></button>
    {/each}
    <label class="cor" title={t('faixa.cor_texto')}><Icone nome="cor-texto" tamanho={14} />
      <input type="color" aria-label={t('faixa.cor_texto')} onchange={(e) => comando("foreColor", (e.target as HTMLInputElement).value)} /></label>
    <label title={t('faixa.tamanho_pt')}><Icone nome="tamanho-texto" tamanho={14} />
      <select aria-label={t('faixa.tamanho_pt')} onchange={(e) => comando("fontSize", (e.target as HTMLSelectElement).value)}>
        {#each TAMANHOS as [v, pt]}<option value={v} selected={v === "3"}>{pt}</option>{/each}
      </select></label>
    <select title={t('faixa.fonte')} aria-label={t('faixa.fonte')} onchange={(e) => comando("fontName", (e.target as HTMLSelectElement).value)}>
      {#each FONTES as f}<option value={f}>{f}</option>{/each}
    </select>
    <span class="campos">
      <button type="button" title={t('faixa.inserir_campo')} aria-label={t('faixa.inserir_campo')} aria-expanded={menuCampos}
        onclick={() => (menuCampos = !menuCampos)}><Icone nome="campo" tamanho={14} /> {t('faixa.inserir_campo')}</button>
      {#if menuCampos}
        <span class="lista-campos" role="menu">
          {#each CAMPOS_DA_EDICAO as [nome, rotulo, texto] (nome)}
            <button type="button" role="menuitem" title={texto} onclick={() => porCampo(texto)}>{rotulo}</button>
          {/each}
          {#if faixa === "cabecalho"}
            <button type="button" role="menuitem" title={t('faixa.imagem_png_jpg_svg_ate')}
              onclick={escolherLogo}><Icone nome="imagem" tamanho={12} /> {novoLogo ? t('faixa.trocar_logo') : t('faixa.logo')}</button>
            {#if novoLogo}
              <button type="button" role="menuitem" onclick={() => { novoLugar = ultimo; menuCampos = false; }}>{t('faixa.logo_nesta_parte')}</button>
              <button type="button" role="menuitem" onclick={() => { novoLogo = null; menuCampos = false; }}>{t('faixa.tirar_logo')}</button>
            {/if}
          {:else}
            <button type="button" role="menuitem" disabled title={t('faixa.logo_fica_cabecalho')}>{t('faixa.logo')}</button>
          {/if}
        </span>
      {/if}
    </span>
    <button type="button" class="remover" title={t(`faixa.${primeira ? 'remover_dica_primeira' : 'remover_dica'}.${faixa}`)}
      onclick={() => { acabou = true; remover(); }}><Icone nome="remover-faixa" tamanho={14} /> {t(`faixa.remover.${faixa}`)}</button>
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
