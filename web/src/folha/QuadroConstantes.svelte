<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  quadro de constantes, em grade por área. Cada cartão mostra o símbolo grande, o nome curto e o valor
  com a unidade formatados em 2D (o motor manda o LaTeX), com a marca "exata" ou "CODATA 2022". O clique insere o
  símbolo na fórmula que estava aberta. Desenho nosso.
-->
<script lang="ts">
  import { t } from "../textos.ts";
  import { doMotor } from "../mensagens.ts";
  import MathField from "../MathField.svelte";
  import { onMount } from "svelte";
  import { textoDaIncerteza, numeroBr, type Constante } from "../folha";

  let { constantes, inserir, fechar }: {
    constantes: Constante[]; inserir: (latex: string) => void; fechar: () => void;
  } = $props();
  let busca = $state("");
  let dialogo: HTMLDialogElement;
  let pesquisa: HTMLInputElement;
  onMount(() => {
    dialogo.showModal();
    pesquisa.focus();
  });
  function encerrar(latex = "") {
    dialogo.close(); // restaura o foco da fórmula antes da inserção
    if (latex) inserir(latex);
    else fechar();
  }

  // a ordem das áreas (as do motor, mc_motor/unidades.py CONSTANTES_AREAS); área nova do motor entra no fim. À esquerda, o nome
  // que o motor manda, que não se traduz: é por ele que se agrupa
  const NOME_DA_AREA = new Map([['Matemáticas', t('constante.matematicas')], ['Física universal', t('constante.fisica_universal')],
    ['Eletromagnetismo', t('constante.eletromagnetismo')], ['Atômicas e nucleares', t('constante.atomicas_nucleares')],
    ['Físico-químicas', t('constante.fisico_quimicas')], ['Radiação térmica', t('constante.radiacao_termica')],
    ['Terra e engenharia', t('constante.terra_engenharia')], ['Astronomia', t('constante.astronomia')], ['Água e ar (convenções)', t('constante.agua_ar_convencoes')]]);
  const ORDEM = [...NOME_DA_AREA.keys()];
  const areaDe = (c: Constante) => c.area ?? ORDEM[0];
  const AREAS = $derived([...ORDEM, ...new Set(constantes.map(areaDe).filter((a) => !ORDEM.includes(a)))]);
  const filtradas = $derived(constantes.filter((c) => !busca.trim() ||
    `${c.nome} ${doMotor(c.descricao)}`.toLowerCase().includes(busca.trim().toLowerCase())));
</script>

<dialog class="fundo" bind:this={dialogo} aria-label={t('constante.constantes')}
  oncancel={(e) => { e.preventDefault(); encerrar(); }}
  onpointerdown={(e) => { if (e.target === dialogo) { e.preventDefault(); encerrar(); } }}>
  <div class="quadro">
    <header>
      <b>{t('constante.constantes')}</b>
      <input bind:this={pesquisa} placeholder={t('constante.procurar_nome_descricao')} bind:value={busca} aria-label={t('constante.procurar_constante')} />
      <span class="nota">{t('constante.clique_formula_fontes_si_exata')}</span>
      <button class="fechar" onclick={() => encerrar()} aria-label={t('constante.fechar')}>×</button>
    </header>
    {#each AREAS as area}
      {@const nela = filtradas.filter((c) => areaDe(c) === area)}
      {#if nela.length}
        <section>
          <h3>{NOME_DA_AREA.get(area) ?? area}</h3>
          <div class="grade">
            {#each nela as c (c.nome)}
              <button class="cartao" title={c.incerteza ? t('constante.incerteza_padrao', { descricao: doMotor(c.descricao), nome: c.nome, incerteza: numeroBr(c.incerteza) }) : `${doMotor(c.descricao)} (${c.nome})`} onclick={() => encerrar(c.latex)}>
                <span class="simbolo"><MathField latex={c.latex} /></span>
                <span class="nome">{doMotor(c.descricao)}</span>
                {#if c.valor_latex}<span class="valor"><MathField latex={c.valor_latex} /></span>{/if}
                {#if c.fonte}<span class="fonte" class:exata={c.fonte === "exata"} class:convencao={c.fonte === "convenção"}>{c.natureza === "medida" ? t('constante.fonte.medida', { fonte: doMotor(c.fonte) }) : doMotor(c.fonte)}</span>{/if}
                {#if textoDaIncerteza(c)}<span class="incerteza">{textoDaIncerteza(c)}</span>{/if}
              </button>
            {/each}
          </div>
        </section>
      {/if}
    {/each}
  </div>
</dialog>

<style>
  .fundo[open] { position: fixed; inset: 0; background: transparent; border: 0; margin: 0; padding: 5vh 0 0;
    box-sizing: border-box; width: 100vw; height: 100vh; max-width: none; max-height: none; color: inherit;
    display: flex; align-items: flex-start; justify-content: center; }
  .fundo::backdrop { background: rgba(0, 0, 0, .25); }
  .quadro { position: relative; background: #fbfbf9; border-radius: 6px; padding: .8rem 1.1rem 1.1rem; width: min(62rem, 94vw);
    max-height: 86vh; overflow: auto; box-shadow: 0 2mm 6mm rgba(0, 0, 0, .25); }
  header { display: flex; align-items: center; gap: .8rem; position: sticky; top: -.8rem; background: #fbfbf9; padding: .4rem 0; z-index: 1; }
  header input { font: inherit; padding: .15rem .4rem; width: 16rem; }
  .nota { color: #6a6a65; font-size: .82rem; }
  .fechar { margin-left: auto; font-size: 1.3rem; border: none; background: none; }
  h3 { font-size: .9rem; color: #2e5e48; margin: .8rem 0 .35rem; border-bottom: 1px solid #dfe6e1; padding-bottom: .15rem; }
  .grade { display: grid; grid-template-columns: repeat(auto-fill, minmax(13.5rem, 1fr)); gap: .45rem; }
  .cartao { display: grid; grid-template-columns: auto 1fr; grid-template-rows: auto auto auto auto; column-gap: .6rem;
    text-align: left; font: inherit; background: white; border: 1px solid #dcdcd6; border-radius: 5px; padding: .45rem .6rem;
    cursor: pointer; color: #1d1d1b; }
  .cartao:hover { border-color: #2e5e48; background: #f1f6f2; }
  .simbolo { grid-row: 1 / span 4; align-self: center; font-size: 1.5rem; min-width: 2.6rem; }
  .simbolo :global(math-field) { font-size: 28px; }
  .nome { font-size: .82rem; color: #3d3d3a; }
  .valor :global(math-field) { font-size: 15px; }
  .fonte { font-size: .7rem; color: #6a6a65; justify-self: start; border: 1px solid #d6d6d0; border-radius: 3px; padding: 0 .3rem; margin-top: .15rem; }
  .fonte.exata { color: #2e5e48; border-color: #b9d1c2; }
  .incerteza { grid-column: 2; font-size: .7rem; color: #6a6a65; }
  .fonte.convencao { color: #8a5a1a; border-color: #e3c977; background: #fff8e4; }
</style>
