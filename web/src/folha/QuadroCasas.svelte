<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  quadro "Casas decimais e notação", para a região selecionada ou para a folha toda. Mostra a prévia
  com números de exemplo; o resultado de verdade sai do motor (regras em src/folha/numeros.ts e docs/FORMATO.md 3.1).
-->
<script lang="ts">
  import { NOTACOES, PADRAO, CASAS_MIN, CASAS_MAX, lerCasas, previa, FORMAS_COMPLEXO, UNIDADES_ANGULO, lerComplexo, lerAngulo,
    FORMAS_SIMBOLICO, lerSimbolico, type OpcoesNumero, type Notacao, type FormaComplexo, type UnidadeAngulo, type FormaSimbolico } from "./numeros";

  let { alvo, inicial, aplicar, fechar }: {
    alvo: "regiao" | "folha";
    inicial: OpcoesNumero | null;          // null: a região segue a folha
    aplicar: (op: OpcoesNumero | null) => void;
    fechar: () => void;
  } = $props();

  // o quadro começa com a escolha que já existe e é editado à parte (só vale ao clicar Aplicar)
  const comeco = (() => inicial ?? PADRAO)();
  let notacao: Notacao = $state(comeco.notacao);
  let casasTexto = $state(comeco.casas === null ? "" : String(comeco.casas));
  const casas = $derived(lerCasas(casasTexto));
  const casasRuim = $derived(casasTexto.trim() !== "" && casas === null);
  const EXEMPLOS = [1234.5678, 2.5, 0.000047, 4700, -12.345];
  // a forma do complexo e o ângulo da forma polar
  let complexo: FormaComplexo = $state(lerComplexo(comeco.complexo));
  let angulo: UnidadeAngulo = $state(lerAngulo(comeco.angulo));
  // o → em fração exata ou em decimal; só da região (na folha toda não aparece)
  let simbolico: FormaSimbolico = $state(lerSimbolico(comeco.simbolico));
  const op = $derived(alvo === "regiao" ? { casas, notacao, complexo, angulo, simbolico } : { casas, notacao, complexo, angulo });
</script>

<svelte:window onkeydown={(e) => { if (e.key === "Escape") fechar(); }} />

<div class="fundo" role="presentation" onclick={fechar}>
  <div class="caixa" role="dialog" tabindex="-1" aria-label="Casas decimais e notação"
    onclick={(e) => e.stopPropagation()} onkeydown={() => {}}>
    <h2>Casas decimais e notação</h2>
    <p class="alvo">{alvo === "regiao" ? "Vale para a região selecionada." : "Vale para a folha toda (cada região pode escolher outra coisa)."}</p>
    <fieldset>
      <legend>Notação</legend>
      {#each NOTACOES as n (n.id)}
        <label title={n.dica}><input type="radio" name="notacao" value={n.id} bind:group={notacao} /> {n.rotulo}
          <span class="dica">{n.dica}</span></label>
      {/each}
    </fieldset>
    <label class="casas">Casas decimais
      <input type="text" inputmode="numeric" bind:value={casasTexto} placeholder="auto" aria-invalid={casasRuim} />
      <span class="dica">{casasRuim ? `de ${CASAS_MIN} a ${CASAS_MAX}` : "vazio: o programa escolhe; negativo arredonda dezenas e centenas"}</span>
    </label>
    <fieldset class="complexo">
      <legend>Números complexos</legend>
      {#each FORMAS_COMPLEXO as f (f.id)}
        <label title={f.dica}><input type="radio" name="complexo" value={f.id} bind:group={complexo} /> {f.rotulo}
          <span class="dica">{f.dica}</span></label>
      {/each}
      <div class="angulo" title="O ângulo da forma polar (e do gráfico polar sem unidade)">Ângulo:
        {#each UNIDADES_ANGULO as u (u.id)}
          <label><input type="radio" name="angulo" value={u.id} bind:group={angulo} /> {u.rotulo}</label>
        {/each}
      </div>
    </fieldset>
    {#if alvo === "regiao"}
      <fieldset class="simbolico">
        <legend>Resultado simbólico (→)</legend>
        {#each FORMAS_SIMBOLICO as f (f.id)}
          <label title={f.dica}><input type="radio" name="simbolico" value={f.id} bind:group={simbolico} /> {f.rotulo}
            <span class="dica">{f.dica}</span></label>
        {/each}
      </fieldset>
    {/if}
    <table class="previa" aria-label="Prévia">
      <tbody>
        {#each EXEMPLOS as v (v)}<tr><td>{String(v).replace(".", ",")}</td><td>→</td><td>{previa(v, op)}</td></tr>{/each}
      </tbody>
    </table>
    <p class="nota">Empate arredondado para longe do zero (2,5 vira 3).</p>
    <div class="acoes">
      {#if alvo === "regiao"}<button onclick={() => aplicar(null)}>Seguir a folha</button>{/if}
      <button class="principal" disabled={casasRuim} onclick={() => aplicar(op)}>Aplicar</button>
      <button onclick={fechar}>Cancelar</button>
    </div>
  </div>
</div>

<style>
  .fundo { position: fixed; inset: 0; background: rgba(0, 0, 0, .25); z-index: 50; display: flex; align-items: flex-start;
    justify-content: center; padding-top: 8vh; }
  .caixa { background: white; border-radius: 6px; padding: 1rem 1.4rem; width: min(34rem, 92vw);
    box-shadow: 0 2mm 6mm rgba(0, 0, 0, .25); font-size: .9rem; }
  h2 { font-size: 1.1rem; margin: 0 0 .3rem; }
  .alvo { color: #5a5a55; margin: 0 0 .5rem; }
  fieldset { border: 1px solid #d6d6d0; border-radius: 3px; display: flex; flex-direction: column; gap: .2rem; }
  label { display: flex; align-items: baseline; gap: .4rem; }
  .dica { color: #7a7a75; font-size: .78rem; }
  .casas { margin: .6rem 0; }
  .complexo, .simbolico { margin-bottom: .5rem; }
  .angulo { display: flex; gap: .8rem; align-items: baseline; }
  .casas input { width: 5rem; font: inherit; }
  .casas input[aria-invalid="true"] { border-color: #c0392b; }
  .previa td { padding: .05rem .5rem; font-family: "Cambria Math", Cambria, serif; }
  .nota { color: #7a7a75; font-size: .8rem; }
  .acoes { display: flex; gap: .5rem; justify-content: flex-end; }
  button { font: inherit; padding: .2rem .8rem; }
  .principal { background: #2e5e48; color: white; border: 1px solid #2e5e48; border-radius: 3px; }
</style>
