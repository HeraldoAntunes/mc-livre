<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
barra de Procurar (Ctrl+F). Busca no modelo da folha (procurar.ts) e avisa a folha da região achada
  (`achar`); Enter vai para a próxima, Shift+Enter para a anterior, Esc fecha. Desenho nosso.
-->
<script lang="ts">
  import { t } from "../textos.ts";
  import { onMount } from "svelte";
  import { procurar, proximaAchada } from "./procurar";
  import type { Folha } from "./modelo";

  let { folha, achar, fechar }: { folha: Folha; achar: (id: string | null, todas: string[]) => void; fechar: () => void } = $props();
  let termo = $state("");
  let atual: string | null = $state(null);
  let campo: HTMLInputElement | undefined = $state();
  const achadas = $derived(procurar(folha, termo));
  const posicao = $derived(atual ? achadas.indexOf(atual) + 1 : 0);

  function ir(passo: 1 | -1) {
    atual = proximaAchada(achadas, atual, passo);
    achar(atual, achadas);
  }
  function mudou() {
    atual = achadas[0] ?? null;
    achar(atual, achadas);
  }
  onMount(() => campo?.focus());
</script>

<div class="barra" role="search" aria-label={t('procurar.procurar_folha')}>
  <input bind:this={campo} type="search" placeholder={t('procurar.procurar_folha')} aria-label={t('procurar.procurar')} bind:value={termo} oninput={mudou}
    onkeydown={(e) => {
      if (e.key === "Enter") { e.preventDefault(); ir(e.shiftKey ? -1 : 1); }
      else if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); fechar(); }
    }} />
  <span class="conta" aria-live="polite">{termo ? (achadas.length ? `${posicao} de ${achadas.length}` : t('procurar.nada_achado')) : ""}</span>
  <button title={t('procurar.anterior_shift_enter')} aria-label={t('procurar.anterior')} disabled={!achadas.length} onclick={() => ir(-1)}>↑</button>
  <button title={t('procurar.proxima_enter')} aria-label={t('procurar.proxima')} disabled={!achadas.length} onclick={() => ir(1)}>↓</button>
  <button title={t('procurar.fechar_esc')} aria-label={t('procurar.fechar')} onclick={fechar}>×</button>
</div>

<style>
  .barra { position: fixed; top: 3.2rem; right: 1.2rem; z-index: 40; display: flex; align-items: center; gap: .3rem;
    background: white; border: 1px solid #c9c9c4; border-radius: 4px; padding: .25rem .4rem; box-shadow: 0 1mm 3mm rgba(0, 0, 0, .15);
    font-size: .88rem; }
  input { font: inherit; width: 14rem; padding: .1rem .3rem; }
  .conta { color: #5a5a55; min-width: 5.5rem; font-size: .8rem; }
  button { font: inherit; border: 1px solid #d0d0ca; background: #f6f6f3; border-radius: 3px; min-width: 1.7rem; }
  @media print { .barra { display: none; } }
</style>
