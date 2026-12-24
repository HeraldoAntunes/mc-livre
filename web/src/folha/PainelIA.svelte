<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  o painel do menu IA. Três abas: permissões (interruptor, nível e
  pasta, gravados no config.json pelo motor), "Mudanças do agente" com Desfazer para cada cópia do histórico, e o
  registro do agente. Desligado de fábrica; o agente nunca muda nada daqui.
-->
<script lang="ts">
  import { textoDoErro } from "../erroSistema";
  import Icone from "../Icone.svelte";
  import {
    lerConfigIa, gravarConfigIa, lerMudancas, desfazerMudanca, lerRegistro, oQueFez, escolherPasta,
    type ConfigIa, type Mudancas, type LinhaRegistro,
  } from "../ia";

  type Aba = "config" | "mudancas" | "registro";
  let { aba = $bindable("config"), arquivoAberto = "", fechar, desfeito }: {
    aba?: Aba; arquivoAberto?: string; fechar: () => void; desfeito: (arquivo: string) => void;
  } = $props();

  let cfg: ConfigIa | null = $state(null);
  let permitido = $state(false);
  let nivel = $state(1);
  let pasta = $state("");
  let mudancas: Mudancas | null = $state(null);
  let soEste = $state(true);
  let registro: LinhaRegistro[] = $state([]);
  let aviso = $state("");

  function erro(e: unknown) { aviso = textoDoErro(e); }

  async function carregar() {
    aviso = "";
    try {
      if (aba === "config") {
        cfg = await lerConfigIa();
        permitido = cfg.permitido; nivel = cfg.nivel; pasta = cfg.pasta;
      } else if (aba === "mudancas") {
        mudancas = await lerMudancas(soEste && arquivoAberto ? arquivoAberto : undefined);
      } else {
        registro = (await lerRegistro()).registro;
      }
    } catch (e) { erro(e); }
  }

  async function gravar() {
    try {
      cfg = await gravarConfigIa(permitido, nivel, pasta);
      aviso = cfg.permitido ? `Gravado: agentes ligados no nível ${cfg.nivel}.` : "Gravado: agentes desligados.";
    } catch (e) { erro(e); }
  }

  async function escolher() {
    try {
      const p = await escolherPasta(pasta);
      if (p) { pasta = p; aviso = "Pasta escolhida. Clique em Gravar para valer."; }
    } catch (e) { erro(e); }
  }

  async function desfazer(arquivo: string, copia: string, hora: string) {
    try {
      await desfazerMudanca(arquivo, copia);
      aviso = `${arquivo} voltou para a cópia de ${hora}. A versão anterior ficou no histórico.`;
      desfeito(arquivo);
      await carregar();
    } catch (e) { erro(e); }
  }

  $effect(() => { aba; soEste; carregar(); });
</script>

<div class="fundo" role="presentation" onclick={fechar}>
  <div class="painel" role="dialog" aria-label="Agentes de IA" tabindex="-1" onclick={(e) => e.stopPropagation()}
    onkeydown={(e) => { if (e.key === "Escape") fechar(); }}>
    <header>
      <Icone nome="agente" tamanho={22} /> <b>Agentes de IA</b>
      <span class="abas">
        <button class:ativa={aba === "config"} onclick={() => (aba = "config")}>Permissões</button>
        <button class:ativa={aba === "mudancas"} onclick={() => (aba = "mudancas")}><Icone nome="mudancas-agente" /> Mudanças do agente</button>
        <button class:ativa={aba === "registro"} onclick={() => (aba = "registro")}>Registro</button>
      </span>
      <button class="fechar" onclick={fechar} aria-label="Fechar">×</button>
    </header>

    {#if aba === "config"}
      <label class="linha"><input type="checkbox" bind:checked={permitido} /> Permitir agentes de IA
        <small>(desligado de fábrica)</small></label>
      <label class="linha">Nível de permissão
        <select bind:value={nivel}>
          {#each cfg?.niveis ?? [] as n (n.nivel)}
            <option value={n.nivel}>{n.nivel}. {n.nome}{n.pronto ? "" : " (ainda não funciona)"}</option>
          {/each}
        </select>
      </label>
      <div class="linha coluna">Pasta dos memoriais (o agente só enxerga esta pasta)
        <span class="pasta">
          <input type="text" value={pasta} readonly placeholder="nenhuma pasta escolhida" aria-label="Pasta dos memoriais" />
          <button onclick={escolher}>Escolher pasta…</button>
        </span>
        <small>A caixa do Windows abre para você escolher. Pasta de rede não é aceita.</small>
      </div>
      <p><button onclick={gravar}>Gravar</button></p>
    {:else if aba === "mudancas"}
      <label class="linha"><input type="checkbox" bind:checked={soEste} disabled={!arquivoAberto} />
        Só este memorial{arquivoAberto ? ` (${arquivoAberto})` : ""}</label>
      {#if mudancas}
        {#if !mudancas.memoriais.length}
          <p>O agente não mudou {soEste && arquivoAberto ? "este memorial" : "nenhum memorial"} da pasta.</p>
        {/if}
        {#each mudancas.memoriais as m (m.arquivo)}
          <section>
            <h3>{m.arquivo}{m.existe ? "" : " (não está mais na pasta)"}</h3>
            <ul>
              {#each mudancas.registro.filter((r) => r.arquivo === m.arquivo).slice(0, 20) as r}
                <li>{r.hora}: {oQueFez(r.ferramenta)}{r.ids.length ? ` (${r.ids.join(", ")})` : ""}</li>
              {/each}
            </ul>
            {#if m.copias.length}
              <p class="desfazer">Voltar para a cópia de antes:</p>
              {#each m.copias as c (c.copia)}
                <button onclick={() => desfazer(m.arquivo, c.copia, c.hora)}><Icone nome="desfazer" /> Desfazer até {c.hora}</button>
              {/each}
            {/if}
          </section>
        {/each}
      {/if}
    {:else}
      <table>
        <thead><tr><th>Hora</th><th>O que fez</th><th>Memorial</th><th>Blocos</th></tr></thead>
        <tbody>
          {#each registro as r}
            <tr><td>{r.hora}</td><td>{oQueFez(r.ferramenta)}</td><td>{r.arquivo}</td><td>{r.ids.join(", ")}</td></tr>
          {/each}
        </tbody>
      </table>
      {#if !registro.length}<p>O registro está vazio.</p>{/if}
    {/if}
    {#if aviso}<p class="aviso" role="status">{aviso}</p>{/if}
  </div>
</div>

<style>
  .fundo { position: fixed; inset: 0; background: rgba(0, 0, 0, .25); z-index: 50; display: flex; align-items: flex-start;
    justify-content: center; padding-top: 8vh; }
  .painel { background: white; border-radius: 6px; padding: 1rem 1.2rem; width: min(46rem, 92vw); max-height: 80vh;
    overflow: auto; box-shadow: 0 2mm 6mm rgba(0, 0, 0, .25); font-size: .95rem; }
  header { display: flex; align-items: center; gap: .5rem; margin-bottom: .8rem; }
  .abas { display: flex; gap: .2rem; margin-left: 1rem; }
  .abas button { font: inherit; border: 1px solid #c9c9c4; background: #f4f4f2; padding: .2rem .6rem; border-radius: 3px; }
  .abas button.ativa { background: #2e5e48; color: white; border-color: #2e5e48; }
  .fechar { margin-left: auto; font-size: 1.3rem; border: none; background: none; }
  .linha { display: flex; gap: .5rem; align-items: center; margin: .5rem 0; }
  .coluna { flex-direction: column; align-items: stretch; }
  .coluna input { font: inherit; padding: .2rem .4rem; }
  .pasta { display: flex; gap: .4rem; }
  .pasta input { flex: 1; background: #f4f4f2; }
  .pasta button { font: inherit; white-space: nowrap; }
  small { color: #6a6a65; }
  section { border-top: 1px solid #e3e3df; padding: .4rem 0; }
  h3 { font-size: 1rem; margin: .3rem 0; }
  .desfazer { margin: .3rem 0; color: #5a5a55; }
  section button { display: inline-flex; gap: .3rem; align-items: center; margin: .15rem .3rem .15rem 0; font: inherit; }
  table { border-collapse: collapse; width: 100%; }
  td, th { border-bottom: 1px solid #e3e3df; padding: .2rem .4rem; text-align: left; font-size: .85rem; }
  .aviso { background: #fff6dc; border: 1px solid #e3c977; padding: .4rem .6rem; }
</style>
