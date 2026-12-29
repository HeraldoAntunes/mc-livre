<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
Arquivo → Recentes. Os últimos 10 memoriais abertos ou salvos (lista em arquivo.ts, lembrada). Clicar
  abre; o × tira da lista (o arquivo não é apagado).
-->
<script lang="ts">
  import { t } from "../textos.ts";
  import type { Recente } from "./arquivo";

  let { lista, abrir, esquecer, fechar }: {
    lista: Recente[]; abrir: (nome: string) => void; esquecer: (nome: string) => void; fechar: () => void;
  } = $props();
  const quando = (q: string) => { const d = new Date(q); return isNaN(+d) ? "" : d.toLocaleString(t.idioma, { dateStyle: "short", timeStyle: "short" }); };
</script>

<svelte:window onkeydown={(e) => { if (e.key === "Escape") fechar(); }} />

<div class="fundo" role="presentation" onclick={fechar}>
  <div class="caixa" role="dialog" tabindex="-1" aria-label={t('recentes.recentes')}
    onclick={(e) => e.stopPropagation()} onkeydown={() => {}}>
    <h2>{t('recentes.recentes')}</h2>
    {#if !lista.length}
      <p class="nota">{t('recentes.nenhum_memorial_aberto_salvo_ainda')}</p>
    {:else}
      <ul>
        {#each lista as r (r.nome)}
          <li>
            <button class="abrir" onclick={() => abrir(r.nome)}>{r.nome}<span class="quando">{quando(r.quando)}</span></button>
            <button class="tirar" title={t('recentes.tirar_lista_arquivo_fica')} aria-label={t('recentes.tirar_lista', { nome: r.nome })} onclick={() => esquecer(r.nome)}>×</button>
          </li>
        {/each}
      </ul>
    {/if}
    <div class="acoes"><button onclick={fechar}>{t('recentes.fechar')}</button></div>
  </div>
</div>

<style>
  .fundo { position: fixed; inset: 0; background: rgba(0, 0, 0, .25); z-index: 50; display: flex; align-items: flex-start;
    justify-content: center; padding-top: 8vh; }
  .caixa { background: white; border-radius: 6px; padding: 1rem 1.4rem; width: min(30rem, 92vw); box-shadow: 0 2mm 6mm rgba(0, 0, 0, .25); }
  h2 { font-size: 1.1rem; margin: 0 0 .5rem; }
  ul { list-style: none; margin: 0; padding: 0; }
  li { display: flex; gap: .3rem; margin: .15rem 0; }
  .abrir { flex: 1; display: flex; justify-content: space-between; gap: 1rem; font: inherit; text-align: left; border: 1px solid #e0e0da;
    background: #fafaf8; border-radius: 3px; padding: .3rem .6rem; }
  .abrir:hover { background: #eef1f5; }
  .quando { color: #7a7a75; font-size: .8rem; }
  .tirar { font: inherit; border: none; background: none; color: #8a8a85; }
  .nota { color: #5a5a55; }
  .acoes { display: flex; justify-content: flex-end; margin-top: .6rem; }
  button { font: inherit; }
</style>
