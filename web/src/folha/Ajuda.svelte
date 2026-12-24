<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
 telas de Ajuda. Guia de uso, lido de docs/GUIA-DE-USO.md (o mesmo texto do repositório);
  Funções prontas e Unidades, com a mesma lista que o agente recebe (listar_funcoes e listar_unidades), com busca.
  As regras moram em src/ajuda.ts (testadas sem janela).
-->
<script lang="ts">
  import { onMount } from "svelte";
  import guia from "../../../docs/GUIA-DE-USO.md?raw";
  import { markdownSimples, indiceDoGuia, gruposDeFuncoes, filtrarFuncoes, unidadesPorDimensao, prefixos, type TelaAjuda } from "../ajuda";
  import { listarAjuda } from "../folha";

  let { tipo = $bindable(), fechar }: { tipo: TelaAjuda; fechar: () => void } = $props();

  let dados: { funcoes: any; unidades: any } | null = $state(null);
  let falha = $state("");
  let busca = $state("");
  const html = markdownSimples(guia);
  const indice = indiceDoGuia(guia);
  const grupos = $derived(dados ? filtrarFuncoes(gruposDeFuncoes(dados.funcoes), busca) : []);
  const unidades = $derived(dados ? unidadesPorDimensao(dados.unidades, busca) : []);
  const pref = $derived(dados ? prefixos(dados.unidades) : []);
  const TITULOS: Record<TelaAjuda, string> = { guia: "Guia de uso", funcoes: "Funções prontas", unidades: "Unidades" };

  onMount(() => {
    listarAjuda().then((d) => { dados = d; }).catch(() => { falha = "A lista vem do motor de cálculo, que só está ligado na janela do MC Livre."; });
  });
</script>

<svelte:window onkeydown={(e) => { if (e.key === "Escape") fechar(); }} />

<div class="fundo" role="presentation" onclick={fechar}>
  <div class="caixa" role="dialog" tabindex="-1" aria-label={TITULOS[tipo]}
    onclick={(e) => e.stopPropagation()} onkeydown={() => {}}>
    <button class="fechar" onclick={fechar} aria-label="Fechar">×</button>
    <nav class="abas" aria-label="Ajuda">
      {#each Object.entries(TITULOS) as [t, nome] (t)}
        <button class:atual={tipo === t} onclick={() => { tipo = t as TelaAjuda; busca = ""; }}>{nome}</button>
      {/each}
    </nav>
    {#if tipo === "guia"}
      <div class="guia">
        <ul class="indice">
          {#each indice as s (s.id)}<li><a href={"#" + s.id} onclick={(e) => { e.preventDefault(); document.getElementById(s.id)?.scrollIntoView(); }}>{s.titulo}</a></li>{/each}
        </ul>
        <!-- texto do próprio projeto, passado por markdownSimples (tudo escapado; sem ligação, imagem nem HTML) -->
        <div class="texto">{@html html}</div>
      </div>
    {:else}
      <input class="busca" type="search" placeholder="Procurar" aria-label="Procurar na lista" bind:value={busca} />
      {#if falha}<p class="nota">{falha}</p>{:else if !dados}<p class="nota">Carregando…</p>{/if}
      {#if tipo === "funcoes"}
        {#each grupos as g (g.grupo)}
          <section>
            <h3>{g.grupo}</h3>
            <table><tbody>
              {#each g.funcoes as f (f.nome)}
                <tr><td class="nome">{f.nome}{#if f.apelidos.length}<span class="apelidos"> ({f.apelidos.join(", ")})</span>{/if}</td>
                  <td><code>{f.uso}</code></td><td class="exemplo">{f.exemplo}</td></tr>
              {/each}
            </tbody></table>
          </section>
        {/each}
        {#if dados}<p class="nota">{dados.funcoes?.regras ?? ""}</p>{/if}
      {:else}
        {#if dados}<p class="nota">{dados.unidades?.como_escrever ?? ""}</p>{/if}
        {#each unidades as g (g.dimensao)}
          <section>
            <h3>{g.dimensao}</h3>
            <p class="unidades">{#each g.unidades as u (u.nome)}<span title={u.aceita_prefixo ? "aceita prefixo" : "sem prefixo"}>{u.nome}{u.aceita_prefixo ? "" : "°"}</span>{/each}</p>
          </section>
        {/each}
        {#if pref.length && !busca}
          <section><h3>Prefixos</h3><p class="unidades">{#each pref as p (p.simbolo)}<span>{p.simbolo} = {p.fator}</span>{/each}</p></section>
          <p class="nota">Unidade com ° não aceita prefixo.</p>
        {/if}
      {/if}
    {/if}
  </div>
</div>

<style>
  .fundo { position: fixed; inset: 0; background: rgba(0, 0, 0, .25); z-index: 50; display: flex; align-items: flex-start;
    justify-content: center; padding-top: 5vh; }
  .caixa { position: relative; background: white; border-radius: 6px; padding: .8rem 1.4rem 1rem; width: min(60rem, 94vw);
    max-height: 86vh; overflow: auto; box-shadow: 0 2mm 6mm rgba(0, 0, 0, .25); }
  .fechar { position: absolute; right: .6rem; top: .4rem; font-size: 1.3rem; border: none; background: none; }
  .abas { display: flex; gap: .3rem; margin-bottom: .6rem; }
  .abas button { font: inherit; border: 1px solid #d0d0ca; background: #f6f6f3; border-radius: 3px; padding: .2rem .7rem; }
  .abas button.atual { background: #e4eee8; border-color: #2e5e48; }
  .guia { display: grid; grid-template-columns: 13rem 1fr; gap: 1rem; }
  .indice { list-style: none; padding: 0; margin: 0; font-size: .85rem; position: sticky; top: 0; align-self: start; }
  .indice li { margin: .2rem 0; }
  .texto { font-size: .92rem; line-height: 1.45; }
  .texto :global(table) { border-collapse: collapse; margin: .4rem 0; }
  .texto :global(td), .texto :global(th) { border: 1px solid #e0e0da; padding: .15rem .5rem; }
  .texto :global(blockquote) { color: #5a5a55; margin: .4rem 0; padding-left: .6rem; border-left: 3px solid #d8cfae; }
  .busca { font: inherit; width: 18rem; padding: .2rem .4rem; margin-bottom: .4rem; }
  h3 { font-size: .95rem; margin: .7rem 0 .2rem; color: #2e5e48; }
  table { border-collapse: collapse; font-size: .86rem; }
  td { padding: .1rem .8rem .1rem 0; vertical-align: top; }
  .nome { font-family: "Cambria Math", Cambria, serif; white-space: nowrap; }
  .apelidos { color: #6a6a65; font-family: "Segoe UI", sans-serif; font-size: .8rem; }
  .exemplo { color: #3d3d3a; }
  .unidades { display: flex; flex-wrap: wrap; gap: .2rem .8rem; margin: 0; font-family: "Cambria Math", Cambria, serif; }
  .nota { color: #5a5a55; font-size: .85rem; }
</style>
