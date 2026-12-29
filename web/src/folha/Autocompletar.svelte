<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  a lista do autocompletar, embaixo do cursor, com a ficha da linha escolhida ao lado. Não recebe foco:
  as teclas continuam na fórmula, e a folha (Folha.svelte) cuida de setas, Tab, Enter e Esc. Desenho nosso.
-->
<script lang="ts">
  import { t } from "../textos.ts";
  import { doMotor } from "../mensagens.ts";
  import MathField from "../MathField.svelte";
  import { ROTULO_TIPO, type ItemCatalogo } from "../autocompletar";

  let { itens, indice, x, y, escolher, aceitar }: {
    itens: ItemCatalogo[]; indice: number; x: number; y: number;
    escolher: (i: number) => void; aceitar: (i: number) => void;
  } = $props();
  const atual = $derived(itens[indice]);
  let caixa: HTMLDivElement;
  let lista: HTMLUListElement;

  function ajustarLista(painel: HTMLElement, opcoes: HTMLElement, linha: Element, px: number, py: number) {
    painel.style.left = Math.max(4, Math.min(px, window.innerWidth - painel.offsetWidth - 4)) + "px";
    painel.style.top = Math.max(4, Math.min(py, window.innerHeight - painel.offsetHeight - 4)) + "px";
    const item = linha.getBoundingClientRect(), area = opcoes.getBoundingClientRect();
    if (item.top < area.top) opcoes.scrollTop += item.top - area.top;
    else if (item.bottom > area.bottom) opcoes.scrollTop += item.bottom - area.bottom;
  }

  $effect(() => {
    const linha = atual && lista.children[indice];
    if (!linha) return;
    const ajustar = () => ajustarLista(caixa, lista, linha, x, y);
    ajustar();
    const obs = new ResizeObserver(ajustar);
    obs.observe(caixa);
    window.addEventListener("resize", ajustar);
    return () => { obs.disconnect(); window.removeEventListener("resize", ajustar); };
  });
  const LETRA = { variavel: "v", funcao: "f", constante: "c", unidade: "u" } as const;
</script>

<div class="auto" bind:this={caixa} role="listbox" aria-label={t('autocompletar.sugestoes')} tabindex="-1"
  onmousedown={(e) => e.preventDefault()}>
  <ul bind:this={lista}>
    {#each itens as it, i (it.tipo + it.nome)}
      <li class:atual={i === indice} role="option" aria-selected={i === indice}
        onmouseenter={() => escolher(i)} onclick={() => aceitar(i)} onkeydown={() => {}}>
        <span class="marca {it.tipo}" title={ROTULO_TIPO[it.tipo]}>{LETRA[it.tipo]}</span>
        <span class="nome">{it.nome}</span>
      </li>
    {/each}
  </ul>
  {#if atual}
    <div class="ficha">
      <div class="titulo"><b>{atual.titulo}</b> <span class="tipo">{ROTULO_TIPO[atual.tipo]}</span></div>
      {#if atual.descricao}<div class="descricao">{doMotor(atual.descricao)}</div>{/if}
      {#if atual.definicao}<div class="definicao"><MathField latex={atual.definicao} /></div>{/if}
      {#if atual.selo}<div class="selo-calculo" class:conferido={atual.selo === "conferido"}>{doMotor(atual.selo)}</div>{/if}
      {#if atual.aviso}<div class="descricao">{atual.aviso}</div>{/if}
      {#if atual.uso}<div class="uso"><code>{atual.uso}</code></div>{/if}
      <div class="dica">{t('autocompletar.tab_enter_insere_esc_fecha')}</div>
    </div>
  {/if}
</div>

<style>
  .auto { position: fixed; z-index: 60; display: flex; align-items: flex-start; gap: 4px; font-size: .85rem;
    max-width: calc(100vw - 8px); }
  ul { list-style: none; margin: 0; padding: 2px 0; background: white; border: 1px solid #c9c9c4; border-radius: 4px;
    box-shadow: 0 1mm 3mm rgba(0, 0, 0, .15); min-width: 9rem; max-height: min(16rem, 100vh - 16px); overflow: auto; }
  li { display: flex; align-items: center; gap: .4rem; padding: .12rem .5rem; cursor: pointer; white-space: nowrap; }
  li.atual { background: #e4eee8; }
  .marca { width: 1.05rem; height: 1.05rem; border-radius: 3px; color: white; font-size: .7rem; font-weight: 700;
    display: inline-flex; align-items: center; justify-content: center; font-family: "Segoe UI", sans-serif; }
  .marca.variavel { background: #5a6b7d; }
  .marca.funcao { background: #2e5e48; }
  .marca.constante { background: #8a5a2b; }
  .marca.unidade { background: #3d6fb6; }
  .nome { font-family: "Cambria Math", Cambria, serif; }
  .ficha { background: #fffdf6; border: 1px solid #d8cfae; border-radius: 4px; padding: .4rem .6rem; max-width: 20rem;
    box-sizing: border-box; min-width: 0; max-height: calc(100vh - 8px); overflow: auto; overflow-wrap: anywhere;
    box-shadow: 0 1mm 3mm rgba(0, 0, 0, .12); }
  .tipo { color: #6a6a65; font-size: .75rem; margin-left: .3rem; }
  .descricao { color: #3d3d3a; margin-top: .1rem; }
  .definicao { margin-top: .25rem; }
  .definicao :global(math-field) { font-size: 16px; }
  .uso code { font-size: .8rem; }
  .dica { color: #8a8a85; font-size: .72rem; margin-top: .3rem; }
</style>
