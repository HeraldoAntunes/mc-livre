<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  Sobre → Ver se há versão nova: mostra a versão em uso e abre a página de downloads no navegador. O programa não
  consulta, não baixa e não instala nada.
-->
<script lang="ts">
  import { t } from "../textos.ts";
  import { onMount } from "svelte";
  import { textoDoErro } from "../erroSistema";
  import { VERSAO, DOWNLOADS } from "../sobre";
  import { abrirPagina } from "../folha";

  let { fechar }: { fechar: () => void } = $props();
  let erro = $state("");
  let botao: HTMLButtonElement | undefined = $state();
  onMount(() => botao?.focus()); // quem usa o teclado já está no quadro

  async function abrir() {
    erro = "";
    try { await abrirPagina(DOWNLOADS); } catch (e) {
      erro = t('versao.nao_consegui_abrir_pagina_endereco', { erro: textoDoErro(e).replace(/\.$/, ""), DOWNLOADS });
    }
  }
</script>

<svelte:window onkeydown={(e) => { if (e.key === "Escape") fechar(); }} />

<div class="fundo" role="presentation" onclick={fechar}>
  <div class="caixa" role="dialog" tabindex="-1" aria-label={t('versao.ver_ha_versao_nova')}
    onclick={(e) => e.stopPropagation()} onkeydown={() => {}}>
    <h2>{t('versao.ver_ha_versao_nova')}</h2>
    <p>{t('versao.versao_programa_procura_versao_nova', { VERSAO })}</p>
    <p>{t('versao.houver_mais_nova')}</p>
    <button class="principal" bind:this={botao} onclick={abrir}>{t('versao.abrir_pagina_downloads')}</button>
    {#if erro}<p class="erro">{erro}</p>{/if}
    <div class="acoes"><button onclick={fechar}>{t('versao.fechar')}</button></div>
  </div>
</div>

<style>
  .fundo { position: fixed; inset: 0; background: rgba(0, 0, 0, .25); z-index: 50; display: flex; align-items: flex-start;
    justify-content: center; padding-top: 8vh; }
  .caixa { background: white; border-radius: 6px; padding: 1rem 1.4rem; width: min(34rem, 92vw); box-shadow: 0 2mm 6mm rgba(0, 0, 0, .25);
    font-size: .9rem; }
  h2 { font-size: 1.1rem; margin: 0 0 .4rem; }
  .erro { color: #a0281b; }
  .acoes { display: flex; justify-content: flex-end; margin-top: .6rem; }
  button { font: inherit; padding: .2rem .8rem; }
  .principal { background: #2e5e48; color: white; border: 1px solid #2e5e48; border-radius: 3px; }
</style>
