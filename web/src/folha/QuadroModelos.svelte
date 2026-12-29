<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  Arquivo → Modelos prontos (modelos.ts): escolher um abre um memorial novo com ele.
-->
<script lang="ts">
  import { t } from "../textos.ts";
  import { onMount } from "svelte";
  import Icone from "../Icone.svelte";
  import { MODELOS_PRONTOS } from "../modelos";

  const TEXTOS = import.meta.glob("../../modelos/*.mcl", { query: "?raw", import: "default", eager: true }) as Record<string, string>;
  let { abrir, fechar }: { abrir: (texto: string, titulo: string) => void; fechar: () => void } = $props();
  let lista: HTMLUListElement | undefined = $state();
  onMount(() => lista?.querySelector("button")?.focus());
</script>

<svelte:window onkeydown={(e) => { if (e.key === "Escape") { e.preventDefault(); fechar(); } }} />

<div class="fundo" role="presentation" onclick={(e) => { if (e.target === e.currentTarget) fechar(); }}>
  <div class="caixa" role="dialog" tabindex="-1" aria-label={t('modelos.modelos_prontos')}>
    <h2>{t('modelos.modelos_prontos')}</h2>
    <p>{t('modelos.folhas_exemplo_dados_inventados_abrem')}</p>
    <ul bind:this={lista}>
      {#each MODELOS_PRONTOS as m (m.id)}
        <li><button onclick={() => abrir(TEXTOS[`../../modelos/${m.id}.mcl`], m.titulo)}>
          <Icone nome={m.icone} tamanho={24} /><span><b>{m.titulo}</b><small>{m.descricao}</small></span></button></li>
      {/each}
    </ul>
    <div class="acoes"><button onclick={fechar}>{t('modelos.fechar')}</button></div>
  </div>
</div>

<style>
  .fundo { position: fixed; inset: 0; background: rgba(0, 0, 0, .25); z-index: 50; display: flex; align-items: flex-start; justify-content: center; padding-top: 8vh; }
  .caixa { background: white; border-radius: 6px; padding: 1rem 1.4rem; width: min(34rem, 92vw); max-height: 84vh; overflow-y: auto; box-sizing: border-box;
    box-shadow: 0 2mm 6mm rgba(0, 0, 0, .25); font-size: .9rem; }
  h2 { font-size: 1.1rem; margin: 0 0 .3rem; }
  p { margin: 0 0 .6rem; color: #5a5a55; }
  ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: .4rem; }
  li button { width: 100%; display: flex; align-items: center; gap: .8rem; text-align: left; border: 1px solid #d5dbd7; background: #fafaf8; border-radius: 4px;
    padding: .55rem .8rem; color: #2e5e48; cursor: pointer; }
  li button:hover, li button:focus-visible { background: #e7efe9; border-color: #7fa391; }
  li span { display: flex; flex-direction: column; }
  li b { color: #1f3d30; }
  li small { color: #4a4a46; font-size: .84rem; }
  .acoes { display: flex; justify-content: flex-end; margin-top: .7rem; }
  button { font: inherit; }
</style>
