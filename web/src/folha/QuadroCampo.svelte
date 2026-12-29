<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  Quadro "Campo do aluno": a definição selecionada vira um valor para preencher ou uma lista de opções. As regras moram em campos.ts.
-->
<script lang="ts">
  import { t } from "../textos.ts";
  import { numeroEscrito } from "../naTela.ts";
  import { conferirLista, NAO_E_SEGURANCA, type Campo, type Opcao } from "./campos";

  let { atual, unidades, aplicar, fechar }: {
    atual: Campo | null;
    unidades: ReadonlySet<string>; // as do catálogo do motor
    aplicar: (campo: Pick<Campo, "tipo" | "opcoes"> | null, emBranco: boolean) => void;
    fechar: () => void;
  } = $props();

  const inicio = (() => atual)();
  let tipo: "livre" | "lista" = $state(inicio?.tipo ?? "livre");
  let emBranco = $state(!inicio);
  const linha = (): Opcao => ({ nome: "", valor: "", unidade: "" });
  let opcoes: Opcao[] = $state(inicio?.opcoes.length ? inicio.opcoes.map((o) => ({ ...o, valor: numeroEscrito(o.valor) })) : [linha(), linha()]);
  const lista = $derived(conferirLista(opcoes, unidades));
  const erro = $derived(tipo === "lista" ? lista.erro : null);
</script>

<svelte:window onkeydown={(e) => { if (e.key === "Escape") { e.preventDefault(); fechar(); } }} />

<div class="fundo" role="presentation">
  <div class="caixa" role="dialog" tabindex="-1" aria-label={t('campos.campo_aluno')}>
    <h2>{t('campos.campo_aluno')}</h2>
    <label><input type="radio" name="tipo" value="livre" bind:group={tipo} /> {t('campos.aluno_escreve_valor')}
      <span class="dica">{t('campos.unidade_formula_continua_la')}</span></label>
    <label><input type="radio" name="tipo" value="lista" bind:group={tipo} /> {t('campos.aluno_escolhe_numa_lista')}
      <span class="dica">{t('campos.conta_usa_valor_ligado_nome')}</span></label>
    {#if tipo === "lista"}
      <table><thead><tr><th>{t('campos.nome')}</th><th>{t('campos.valor')}</th><th>{t('campos.unidade')}</th><th></th></tr></thead>
        <tbody>
          {#each opcoes as o, k (k)}
            <tr><td><input bind:value={o.nome} aria-label={t('campos.nome_opcao', { k: k + 1 })} placeholder={k === 0 ? t('campos.aco') : k === 1 ? t('campos.aluminio') : ""} /></td>
              <td><input class="curta" bind:value={o.valor} aria-label={t('campos.valor_opcao', { k: k + 1 })} placeholder={k === 0 ? "7850" : k === 1 ? "2700" : ""} /></td>
              <td><input class="curta" bind:value={o.unidade} aria-label={t('campos.unidade_opcao', { k: k + 1 })} placeholder={k < 2 ? "kg/m^3" : ""} /></td>
              <td><button title={t('campos.tirar_opcao')} aria-label={t('campos.tirar_opcao_2', { k: k + 1 })} onclick={() => (opcoes = opcoes.filter((_, i) => i !== k))}>×</button></td></tr>
          {/each}
        </tbody></table>
      <div><button onclick={() => (opcoes = [...opcoes, linha()])}>{t('campos.opcao')}</button></div>
    {/if}
    <label><input type="checkbox" bind:checked={emBranco} /> {t('campos.deixar_branco_aluno')}</label>
    {#if erro}<p class="erro" role="status">{erro}</p>{/if}
    <p class="dica">{t('campos.depois_marcar_campos_use_inserir', { NAO_E_SEGURANCA })}</p>
    <div class="acoes">
      {#if inicio}<button onclick={() => aplicar(null, false)}>{t('campos.deixar_campo')}</button>{/if}
      <button class="principal" disabled={!!erro} onclick={() => aplicar({ tipo, opcoes: tipo === "lista" ? lista.opcoes : [] }, emBranco)}>{t('campos.aplicar')}</button>
      <button onclick={fechar}>{t('campos.cancelar')}</button>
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
