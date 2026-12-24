<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  Sobre → Ver se há versão nova: mostra a versão em uso e abre a página de downloads no navegador. O programa não
  consulta, não baixa e não instala nada.
-->
<script lang="ts">
  import { textoDoErro } from "../erroSistema";
  import { VERSAO, DOWNLOADS } from "../sobre";
  import { abrirPagina } from "../folha";

  let { fechar }: { fechar: () => void } = $props();
  let erro = $state("");

  async function abrir() {
    erro = "";
    try { await abrirPagina(DOWNLOADS); } catch (e) {
      erro = `Não consegui abrir a página: ${textoDoErro(e).replace(/\.$/, "")}. O endereço é ${DOWNLOADS}`;
    }
  }
</script>

<svelte:window onkeydown={(e) => { if (e.key === "Escape") fechar(); }} />

<div class="fundo" role="presentation" onclick={fechar}>
  <div class="caixa" role="dialog" tabindex="-1" aria-label="Ver se há versão nova"
    onclick={(e) => e.stopPropagation()} onkeydown={() => {}}>
    <h2>Ver se há versão nova</h2>
    <p>Esta é a versão {VERSAO}. O programa não procura versão nova sozinho: o botão abre a página de downloads no navegador.</p>
    <p>Se houver uma mais nova, baixe o zip de instalar, feche o MC Livre e instale por cima. Os seus memoriais ficam.</p>
    <button class="principal" onclick={abrir}>Abrir a página de downloads</button>
    {#if erro}<p class="erro">{erro}</p>{/if}
    <div class="acoes"><button onclick={fechar}>Fechar</button></div>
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
