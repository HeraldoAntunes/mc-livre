<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  A folha é a primeira tela. A prova curta do editor 2D da F1 só aparece com "?prova-do-editor"
  no endereço (primeiraTela.ts), para quem desenvolve; "Guardar" grava as fórmulas e as notas num arquivo do programa.
-->
<script lang="ts">
  import MathField from "./MathField.svelte";
  import Folha from "./folha/Folha.svelte";
  import { CONSTRUCOES } from "./prova";
  import { telaInicial } from "./primeiraTela";

  const comProva = telaInicial(typeof location === "undefined" ? "" : location.search) === "prova";
  let aba = $state<"prova" | "folha">(comProva ? "prova" : "folha");

  const saidas: Record<string, string> = $state({});
  let notas = $state("");
  let situacao = $state("");
  const campos: Record<string, MathField> = {};

  function proximo(i: number) {
    const seguinte = CONSTRUCOES[i + 1];
    if (seguinte) campos[seguinte.id]?.focus();
    else document.getElementById("notas")?.focus();
  }

  async function guardar() {
    const dados = {
      prova: "F1 editor 2D",
      mathlive: "0.111.4",
      quando: new Date().toISOString(),
      construcoes: CONSTRUCOES.map((c) => ({ id: c.id, teclas: c.teclas, latex: saidas[c.id] ?? "" })),
      notas,
    };
    const tauri = (window as any).__TAURI_INTERNALS__;
    if (!tauri) {
      situacao = "Fora da janela do MC Livre: nada foi gravado.";
      return;
    }
    try {
      const caminho = await tauri.invoke("guardar_prova", { texto: JSON.stringify(dados, null, 2) });
      situacao = `Guardado em ${caminho}`;
    } catch (e) {
      situacao = `Não consegui guardar: ${e}`;
    }
  }
</script>

{#if comProva}
<nav>
  <button class:ativa={aba === "prova"} onclick={() => (aba = "prova")}>Prova do editor</button>
  <button class:ativa={aba === "folha"} onclick={() => (aba = "folha")}>Folha</button>
</nav>
{/if}
{#if aba === "folha"}
<div class="folha"><Folha /></div>
{:else}
<main>
  <h1>MC Livre: prova do editor de fórmulas</h1>
  <p class="aviso">Experimente cada linha. Enter passa para a próxima. No fim, escreva o que estranhou e clique em Guardar.</p>
  <ol>
    {#each CONSTRUCOES as c, i (c.id)}
      <li>
        <div class="titulo">{c.titulo}</div>
        <div class="instrucao">{c.instrucao}</div>
        <MathField bind:this={campos[c.id]} id={c.id} editable={true} latex={saidas[c.id]} autofocus={i === 0}
          update={(e) => (saidas[c.id] = e.latex)} enter={() => proximo(i)} />
      </li>
    {/each}
  </ol>
  <label for="notas">O que estranhou</label>
  <textarea id="notas" rows="5" bind:value={notas}></textarea>
  <p><button id="guardar" onclick={guardar}>Guardar</button> <span class="situacao" data-teste="situacao">{situacao}</span></p>
</main>
{/if}

<style>
  main { max-width: 210mm; margin: 1rem auto; padding: 1rem 2rem; background: white; }
  h1 { font-size: 1.4rem; margin: 0 0 .5rem; }
  .aviso, .instrucao { color: #5a5a55; font-size: .9rem; }
  ol { padding-left: 1.5rem; }
  li { margin: .7rem 0; }
  .titulo { font-weight: 600; }
  textarea { width: 100%; font: inherit; }
  button { font: inherit; padding: .3rem 1.2rem; }
  .situacao { color: #3d6b3d; font-size: .9rem; }
  nav { display: flex; gap: .4rem; margin: .6rem auto 0; max-width: 210mm; }
  .folha { padding: .6rem 1rem 2rem; }
  @media print { nav { display: none; } .folha { padding: 0; } }
  nav button.ativa { font-weight: 600; border-color: #3d5a7a; }
</style>
