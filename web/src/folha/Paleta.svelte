<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  paleta de funções. Presa à direita da folha ou solta, flutuando dentro do programa (arrasta
  pelo título). Cada botão insere na fórmula onde está o cursor, sem tirar o foco dela. Desenho nosso.
  no estilo Profissional (`abas`), os mesmos grupos em abas por categoria (paleta.ts, ABAS_PALETA).
-->
<script lang="ts">
  import { t } from "../textos.ts";
  import dados from "../paleta.json";
  import { tick } from "svelte";
  import Icone from "../Icone.svelte";
  import { paletaDoNivel, type NivelInterface } from "../nivel";
  import { alternarGrupo, comTextos, dentroDaTela, porGrandeza, dicaDo, abasComGrupos, MOTIVO_EM_BREVE, type EstadoPaleta, type Grupo, type Botao } from "../paleta";

  let { estado = $bindable(), inserir, comando, fechar, avisar = () => {}, apertada = false, nivel = "completo", abas = false }: {
    estado: EstadoPaleta; inserir: (latex: string) => void; comando: (id: string) => void; fechar: () => void;
    avisar?: (texto: string) => void;
    /** a folha e a paleta presa não cabem lado a lado (paleta.ts, cabeAoLado): a paleta encosta na borda, recolhida */
    apertada?: boolean;
    /** no básico, sem os grupos e botões avançados (nivel.ts, paletaDoNivel) */
    nivel?: NivelInterface;
    /** estilo Profissional: os grupos em abas por categoria */
    abas?: boolean;
  } = $props();
  let recolhida = $state(true);
  const encostada = $derived(apertada && estado.presa);
  const GRUPOS = $derived(paletaDoNivel(comTextos((dados as { grupos: Grupo[] }).grupos), nivel));
  const ABAS = $derived(abasComGrupos(GRUPOS));
  let abaEscolhida = $state("geral");
  let grupos: HTMLDivElement | undefined = $state();
  export function mostrarGregas() {
    recolhida = false;
    abaEscolhida = "letras";
    tick().then(() => {
      const g = grupos?.querySelector('[data-grupo="gregas"]');
      if (g && grupos) grupos.scrollTop += g.getBoundingClientRect().top - grupos.getBoundingClientRect().top;
    });
  }
  const abaAtual = $derived(ABAS.find((a) => a.aba.id === abaEscolhida) ?? ABAS[0]);
  /** no modo de abas, só os grupos da aba atual (abertos); no outro, todos, com recolher */
  const VISIVEIS = $derived(abas ? (abaAtual?.grupos ?? []) : GRUPOS);

  function arrastar(e: PointerEvent) {
    if (estado.presa || (e.target as HTMLElement).closest("button")) return;
    e.preventDefault();
    const x0 = e.clientX - estado.x, y0 = e.clientY - estado.y;
    const alvo = e.currentTarget as HTMLElement;
    alvo.setPointerCapture(e.pointerId);
    const mover = (m: PointerEvent) => {
      const [x, y] = dentroDaTela(m.clientX - x0, m.clientY - y0, window.innerWidth, window.innerHeight);
      estado = { ...estado, x, y };
    };
    const soltar = () => { alvo.removeEventListener("pointermove", mover); alvo.removeEventListener("pointerup", soltar); };
    alvo.addEventListener("pointermove", mover);
    alvo.addEventListener("pointerup", soltar);
  }

  function clicar(b: Botao) {
    if (b.emBreve) { avisar(`${b.dica ?? b.rotulo}: ${MOTIVO_EM_BREVE}.`); return; } // apagado, mas explica
    if (b.comando) comando(b.comando);
    else inserir(b.latex);
  }
</script>

{#if encostada && recolhida}
<button class="aba" onmousedown={(e) => e.preventDefault()} onclick={() => (recolhida = false)}
  title={t('paleta.abrir_paleta_janela_estreita_ela')} aria-label={t('paleta.abrir_paleta')}>
  <Icone nome="paleta" /> <span>{t('paleta.paleta')}</span>
</button>
{:else}
<aside class="paleta" class:solta={!estado.presa} class:encostada aria-label={t('paleta.paleta_funcoes')}
  style={estado.presa ? "" : `left: ${estado.x}px; top: ${estado.y}px;`}>
  <header role="toolbar" tabindex="-1" onpointerdown={arrastar} title={estado.presa ? "" : t('paleta.arraste_mudar_lugar')}>
    <Icone nome="paleta" /> <b>{t('paleta.paleta')}</b>
    <span class="acoes">
      {#if encostada}<button onmousedown={(e) => e.preventDefault()} onclick={() => (recolhida = true)}
        title={t('paleta.recolher_borda_janela')}>{t('paleta.recolher')}</button>{/if}
      <button onmousedown={(e) => e.preventDefault()} onclick={() => (estado = { ...estado, presa: !estado.presa })}
        title={estado.presa ? t('paleta.soltar_janela_flutuante') : t('paleta.prender_lado_folha')}>{estado.presa ? t('paleta.soltar') : t('paleta.prender')}</button>
      <button onmousedown={(e) => e.preventDefault()} onclick={fechar} title={t('paleta.fechar_ctrl_shift')} aria-label={t('paleta.fechar')}>×</button>
    </span>
  </header>
  {#if abas}
    <div class="abas" role="tablist" aria-label={t('paleta.categorias_paleta')}>
      {#each ABAS as a (a.aba.id)}
        <button role="tab" aria-selected={a === abaAtual} class:atual={a === abaAtual} onmousedown={(e) => e.preventDefault()}
          onclick={() => (abaEscolhida = a.aba.id)} title={a.grupos.map((g) => g.nome).join(", ")}>{a.aba.nome}</button>
      {/each}
    </div>
  {/if}
  <div class="grupos" bind:this={grupos} role={abas ? "tabpanel" : undefined}>
    {#each VISIVEIS as g (g.id)}
      {@const recolhido = !abas && estado.recolhidos.includes(g.id)}
      <section data-grupo={g.id}>
        {#if abas}<div class="titulo">{g.nome}</div>{:else}
        <button class="titulo" aria-expanded={!recolhido} onmousedown={(e) => e.preventDefault()}
          onclick={() => (estado = alternarGrupo(estado, g.id))}>{recolhido ? "▸" : "▾"} {g.nome}</button>{/if}
        {#if !recolhido}
          {#each porGrandeza(g) as linha}
            {#if linha.grandeza}<div class="grandeza">{linha.grandeza}</div>{/if}
            <div class="botoes">
              {#each linha.botoes as b (b.id)}
                <button class="botao" class:em-breve={b.emBreve} aria-disabled={b.emBreve} title={dicaDo(b)} aria-label={dicaDo(b)}
                  onmousedown={(e) => e.preventDefault()} onclick={() => clicar(b)}>
                  {#if b.icone}<Icone nome={b.icone} tamanho={16} />{:else}{b.rotulo}{/if}
                </button>
              {/each}
            </div>
          {/each}
        {/if}
      </section>
    {/each}
  </div>
</aside>
{/if}

<style>
  .paleta { width: 62mm; flex: none; align-self: flex-start; position: sticky; top: .5rem; max-height: calc(100vh - 1rem);
    display: flex; flex-direction: column; background: #fbfbf9; border: 1px solid #c9c9c4; border-radius: 6px;
    box-shadow: 0 .5mm 2mm rgba(0, 0, 0, .12); font-size: .85rem; }
  .paleta.solta { position: fixed; z-index: 40; max-height: 80vh; box-shadow: 0 1.5mm 5mm rgba(0, 0, 0, .25); }
  /* janela estreita (modo projetor numa janela pequena): presa na borda direita, por cima da folha, com rolagem */
  .paleta.encostada { position: fixed; z-index: 40; right: .3rem; top: 7.5rem; max-height: calc(100vh - 8rem);
    box-shadow: 0 1.5mm 5mm rgba(0, 0, 0, .25); }
  .aba { position: fixed; z-index: 40; right: 0; top: 7.5rem; writing-mode: vertical-rl; display: flex; align-items: center;
    gap: .3rem; padding: .5rem .25rem; font: inherit; font-size: .85rem; font-weight: 600; color: #2e5e48; background: #eef1ec;
    border: 1px solid #c9c9c4; border-right: none; border-radius: 6px 0 0 6px; cursor: pointer; }
  .aba:hover { background: #e3ece7; }
  header { display: flex; align-items: center; gap: .3rem; padding: .3rem .4rem; border-bottom: 1px solid #e3e3df;
    background: #eef1ec; border-radius: 6px 6px 0 0; user-select: none; }
  .solta header { cursor: move; }
  .acoes { margin-left: auto; display: flex; gap: .2rem; }
  .acoes button { font: inherit; font-size: .78rem; border: 1px solid #c9c9c4; background: white; border-radius: 3px; padding: 0 .35rem; }
  .grupos { overflow: auto; padding: .2rem .3rem .4rem; }
  .titulo { width: 100%; text-align: left; font: inherit; font-size: .8rem; font-weight: 600; border: none; background: none; padding: .25rem .1rem .1rem;
    color: #2e5e48; }
  .abas { display: flex; flex-wrap: wrap; gap: 2px; padding: .3rem .3rem 0; border-bottom: 1px solid #e3e3df; }
  .abas button { font: inherit; font-size: .76rem; padding: .15rem .4rem; border: 1px solid #dcdcd6; border-bottom: none;
    border-radius: 4px 4px 0 0; background: #f3f3f0; color: #4a4a46; cursor: pointer; }
  .abas button.atual { background: white; color: #2e5e48; font-weight: 600; border-color: #c4d6cb; }
  div.titulo { cursor: default; }
  .grandeza { font-size: .72rem; color: #6a6a65; margin: .2rem 0 .1rem .1rem; }
  /* grade densa de botões pequenos (cerca de 7 mm) */
  .botoes { display: flex; flex-wrap: wrap; gap: 2px; }
  .botao { min-width: 7mm; height: 7mm; padding: 0 3px; font: inherit; font-size: .82rem;
    font-family: "Cambria Math", Cambria, serif; border: 1px solid #dcdcd6; background: white; border-radius: 3px;
    display: inline-flex; align-items: center; justify-content: center; color: #1d1d1b; white-space: nowrap; }
  .botao:hover:not(.em-breve) { background: #e7efe9; border-color: #2e5e48; }
  .botao.em-breve { color: #b0b0aa; border-style: dashed; background: #f6f6f3; cursor: help; }
  @media print { .paleta, .aba { display: none; } }
</style>
