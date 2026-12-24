<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  Quadro "Campo do aluno": a definição selecionada vira um valor para preencher ou uma lista de opções. As regras moram em campos.ts.
-->
<script lang="ts">
  import { conferirLista, NAO_E_SEGURANCA, type Campo, type Opcao } from "./campos";

  let { atual, aplicar, fechar }: {
    atual: Campo | null;
    aplicar: (campo: Pick<Campo, "tipo" | "opcoes"> | null, emBranco: boolean) => void;
    fechar: () => void;
  } = $props();

  const inicio = (() => atual)();
  let tipo: "livre" | "lista" = $state(inicio?.tipo ?? "livre");
  let emBranco = $state(!inicio);
  const linha = (): Opcao => ({ nome: "", valor: "", unidade: "" });
  let opcoes: Opcao[] = $state(inicio?.opcoes.length ? inicio.opcoes.map((o) => ({ ...o })) : [linha(), linha()]);
  const lista = $derived(conferirLista(opcoes));
  const erro = $derived(tipo === "lista" ? lista.erro : null);
</script>

<svelte:window onkeydown={(e) => { if (e.key === "Escape") { e.preventDefault(); fechar(); } }} />

<div class="fundo" role="presentation">
  <div class="caixa" role="dialog" tabindex="-1" aria-label="Campo do aluno">
    <h2>Campo do aluno</h2>
    <label><input type="radio" name="tipo" value="livre" bind:group={tipo} /> O aluno escreve o valor
      <span class="dica">a unidade que já está na fórmula continua lá</span></label>
    <label><input type="radio" name="tipo" value="lista" bind:group={tipo} /> O aluno escolhe numa lista
      <span class="dica">a conta usa o valor ligado ao nome</span></label>
    {#if tipo === "lista"}
      <table><thead><tr><th>nome</th><th>valor</th><th>unidade</th><th></th></tr></thead>
        <tbody>
          {#each opcoes as o, k (k)}
            <tr><td><input bind:value={o.nome} aria-label={`Nome da opção ${k + 1}`} placeholder={k === 0 ? "aço" : k === 1 ? "alumínio" : ""} /></td>
              <td><input class="curta" bind:value={o.valor} aria-label={`Valor da opção ${k + 1}`} placeholder={k === 0 ? "7850" : k === 1 ? "2700" : ""} /></td>
              <td><input class="curta" bind:value={o.unidade} aria-label={`Unidade da opção ${k + 1}`} placeholder={k < 2 ? "kg/m^3" : ""} /></td>
              <td><button title="Tirar esta opção" aria-label={`Tirar a opção ${k + 1}`} onclick={() => (opcoes = opcoes.filter((_, i) => i !== k))}>×</button></td></tr>
          {/each}
        </tbody></table>
      <div><button onclick={() => (opcoes = [...opcoes, linha()])}>Mais uma opção</button></div>
    {/if}
    <label><input type="checkbox" bind:checked={emBranco} /> Deixar em branco para o aluno</label>
    {#if erro}<p class="erro" role="status">{erro}</p>{/if}
    <p class="dica">Depois de marcar os campos, use Inserir → Trancar tudo, menos os campos. {NAO_E_SEGURANCA}</p>
    <div class="acoes">
      {#if inicio}<button onclick={() => aplicar(null, false)}>Deixar de ser campo</button>{/if}
      <button class="principal" disabled={!!erro} onclick={() => aplicar({ tipo, opcoes: tipo === "lista" ? lista.opcoes : [] }, emBranco)}>Aplicar</button>
      <button onclick={fechar}>Cancelar</button>
    </div>
  </div>
</div>

<style>
  .fundo { position: fixed; inset: 0; background: rgba(0, 0, 0, .25); z-index: 50; display: flex; align-items: flex-start; justify-content: center; padding-top: 8vh; }
  .caixa { background: white; border-radius: 6px; padding: 1rem 1.4rem; width: min(34rem, 92vw); max-height: 84vh; overflow-y: auto; box-sizing: border-box;
    box-shadow: 0 2mm 6mm rgba(0, 0, 0, .25); font-size: .9rem; display: flex; flex-direction: column; gap: .5rem; }
  h2 { font-size: 1.1rem; margin: 0; }
  p { margin: 0; }
  label { display: flex; align-items: baseline; gap: .4rem; }
  .dica { color: #5a5a55; font-size: .8rem; }
  .erro { color: #8a2318; }
  th { text-align: left; font-weight: normal; color: #5a5a55; font-size: .8rem; }
  input:not([type]) { font: inherit; width: 11rem; }
  input.curta:not([type]) { width: 6.5rem; }
  .acoes { display: flex; gap: .5rem; justify-content: flex-end; }
  button { font: inherit; padding: .2rem .8rem; }
  .principal { background: #2e5e48; color: white; border: 1px solid #2e5e48; border-radius: 3px; }
  .principal:disabled { opacity: .45; }
</style>
