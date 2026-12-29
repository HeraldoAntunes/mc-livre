<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  a barra de menus. Lê os menus do estilo (src/menus.ts, menusDoEstilo, filtrados pelo nível); cada item mostra o
  ícone, o nome e o atalho. Item "em breve" aparece apagado. O clique não tira o foco da fórmula (assim Fração, Raiz e
  Σ entram nela). submenus (Alinhar e distribuir, Estilo da interface), que se abrem logo abaixo do item, dentro
  da lista (cabem em qualquer largura de janela), e teclado: setas, Enter e Esc; ao fechar pelo Esc, o foco volta
  para onde estava.
-->
<script lang="ts">
  import { t } from "../textos.ts";
  import { MENUS, type Menu, type ItemMenu } from "../menus";
  import Icone from "../Icone.svelte";

  // `menus` vem do estilo e do nível da interface (menus.ts e nivel.ts); sem ele, os da Clássica
  let { executar, marcados = {}, menus = MENUS }: { executar: (id: string) => void; marcados?: Record<string, boolean>; menus?: Menu[] } = $props();
  let aberto: string | null = $state(null);
  let sub: string | null = $state(null); // o submenu aberto dentro do menu aberto
  let barra: HTMLElement | undefined = $state();
  let focoAntes: HTMLElement | null = null;

  function posicionarLista(lista: HTMLElement, largura: number, altura: number) {
    const origem = lista.parentElement!.getBoundingClientRect();
    const inicio = Math.max(4, Math.min(origem.left, largura - lista.offsetWidth - 4));
    lista.style.left = (inicio - origem.left) + "px";
    lista.style.maxHeight = Math.max(0, altura - origem.bottom - 4) + "px";
  }

  function conterLista(lista: HTMLElement) {
    const ajustar = () => posicionarLista(lista, document.documentElement.clientWidth, document.documentElement.clientHeight);
    ajustar();
    const obs = new ResizeObserver(ajustar);
    obs.observe(lista);
    window.addEventListener("resize", ajustar);
    return { destroy() { obs.disconnect(); window.removeEventListener("resize", ajustar); } };
  }

  function escolher(id: string) {
    fechar(false);
    executar(id);
  }

  function fechar(voltarFoco: boolean) {
    aberto = null;
    sub = null;
    if (voltarFoco && focoAntes?.isConnected) focoAntes.focus();
    focoAntes = null;
  }

  function abrir(nome: string, peloTeclado = false) {
    if (!aberto) focoAntes = document.activeElement as HTMLElement | null;
    aberto = nome;
    sub = null;
    if (peloTeclado) setTimeout(() => focarItem(0), 0);
  }

  /** os botões da lista aberta (os do menu, ou os do submenu) */
  function botoesDaLista(dentroDoSub: boolean): HTMLButtonElement[] {
    const seletor = dentroDoSub ? ".lista.sub > button:not(:disabled)" : ".lista:not(.sub) > button:not(:disabled)";
    return [...(barra?.querySelectorAll<HTMLButtonElement>(seletor) ?? [])];
  }

  function focarItem(k: number, dentroDoSub = false) {
    const bs = botoesDaLista(dentroDoSub);
    if (bs.length) bs[(k + bs.length) % bs.length].focus();
  }

  function itemPorId(id: string): ItemMenu | null {
    return menus.find((m) => m.nome === aberto)?.itens.find((x) => x.id === id) ?? null;
  }

  function voltarAoItem(id: string) {
    sub = null;
    setTimeout(() => barra?.querySelector<HTMLButtonElement>(`.lista:not(.sub) > button[data-id="${id}"]`)?.focus(), 0);
  }

  function teclado(e: KeyboardEvent) {
    if (!aberto) return;
    const ativo = document.activeElement as HTMLElement | null;
    const noSub = !!ativo?.closest(".lista.sub");
    const k = botoesDaLista(noSub).indexOf(ativo as HTMLButtonElement);
    const nomes = menus.map((m) => m.nome);
    const i = nomes.indexOf(aberto);
    const parar = () => { e.preventDefault(); e.stopPropagation(); };
    if (e.key === "Escape") { parar(); if (noSub && sub) voltarAoItem(sub); else fechar(true); return; }
    if (e.key === "ArrowDown") { parar(); focarItem(k + 1, noSub); return; }
    if (e.key === "ArrowUp") { parar(); focarItem(k < 0 ? -1 : k - 1, noSub); return; }
    if (e.key === "ArrowRight") {
      parar();
      const item = ativo?.dataset?.id ? itemPorId(ativo.dataset.id) : null;
      if (item?.submenu && !noSub) { sub = item.id; setTimeout(() => focarItem(0, true), 0); return; }
      abrir(nomes[(i + 1) % nomes.length], true);
      return;
    }
    if (e.key === "ArrowLeft") {
      parar();
      if (noSub && sub) { voltarAoItem(sub); return; }
      abrir(nomes[(i - 1 + nomes.length) % nomes.length], true);
    }
  }
</script>

<svelte:window onclick={() => { aberto = null; sub = null; }} onkeydowncapture={teclado} />

<nav class="menus" aria-label={t('menu.menus')} bind:this={barra}>
  {#each menus as m (m.nome)}
    <span class="menu">
      <button class="titulo" class:aberto={aberto === m.nome} aria-haspopup="menu" aria-expanded={aberto === m.nome}
        onmousedown={(e) => e.preventDefault()}
        onclick={(e) => { e.stopPropagation(); if (aberto === m.nome) fechar(false); else abrir(m.nome); }}
        onkeydown={(e) => { if (!aberto && (e.key === "Enter" || e.key === " " || e.key === "ArrowDown")) { e.preventDefault(); e.stopPropagation(); abrir(m.nome, true); } }}
        onmouseenter={() => { if (aberto && aberto !== m.nome) { aberto = m.nome; sub = null; } }}>{m.nome}</button>
      {#if aberto === m.nome}
        <span class="lista" role="menu" use:conterLista>
          {#each m.itens as i (i.id)}
            {#if i.separarAntes}<span class="separador" role="separator"></span>{/if}
            {#if i.submenu}
              <button role="menuitem" aria-haspopup="menu" aria-expanded={sub === i.id} data-id={i.id} class:aberto={sub === i.id}
                onmousedown={(e) => e.preventDefault()}
                onclick={(e) => { e.stopPropagation(); sub = sub === i.id ? null : i.id; }}>
                <span class="lugar-icone">{#if i.icone}<Icone nome={i.icone} />{/if}</span>
                <span class="rotulo">{i.rotulo}</span>
                <span class="atalho">{sub === i.id ? "▾" : "›"}</span>
              </button>
              {#if sub === i.id}
                <span class="lista sub" role="menu" aria-label={i.rotulo}>
                  {#each i.submenu as s (s.id)}
                    {#if s.separarAntes}<span class="separador" role="separator"></span>{/if}
                    <button role="menuitem" disabled={s.emBreve} data-id={s.id}
                      onmousedown={(e) => e.preventDefault()} onclick={(e) => { e.stopPropagation(); escolher(s.id); }}>
                      <span class="lugar-icone">{#if s.icone}<Icone nome={s.icone} />{/if}</span>
                      <span class="rotulo">{s.rotulo}{#if marcados[s.id]} ✓{/if}</span>
                      <span class="atalho">{s.atalho ?? ""}</span>
                    </button>
                  {/each}
                </span>
              {/if}
            {:else}
              <button role="menuitem" disabled={i.emBreve} title={i.emBreve ? t('menu.breve') : ""} data-id={i.id}
                onmousedown={(e) => e.preventDefault()} onclick={(e) => { e.stopPropagation(); escolher(i.id); }}>
                <span class="lugar-icone">{#if i.icone}<Icone nome={i.icone} />{/if}</span>
                <span class="rotulo">{i.rotulo}{#if marcados[i.id]} ✓{/if}{#if i.emBreve}<em>&nbsp;{t('menu.breve_2')}</em>{/if}</span>
                <span class="atalho">{i.atalho ?? ""}</span>
              </button>
            {/if}
          {/each}
        </span>
      {/if}
    </span>
  {/each}
</nav>

<style>
  .menus { display: flex; flex-wrap: wrap; gap: .1rem; border-bottom: 1px solid #d6d6d0; margin-bottom: .4rem; font-size: .9rem; }
  .menu { position: relative; }
  .titulo { font: inherit; border: none; background: none; padding: .25rem .6rem; border-radius: 3px; }
  .titulo:hover, .titulo.aberto, .titulo:focus-visible { background: #e4e8ee; }
  .lista { position: absolute; top: 100%; left: 0; z-index: 45; display: flex; flex-direction: column;
    box-sizing: border-box; min-width: min(19rem, 100vw - 8px); max-width: calc(100vw - 8px);
    max-height: calc(100vh - 3rem); overflow-y: auto;
    background: white; border: 1px solid #c9c9c4; box-shadow: 0 1mm 3mm rgba(0, 0, 0, .15); padding: .2rem 0; }
  .lista.sub { position: static; min-width: 0; max-height: none; box-shadow: none; border: none; border-left: 3px solid #cfe3d6;
    margin: 0 0 .2rem 1.6rem; padding: 0; overflow: visible; }
  .lista button { display: grid; grid-template-columns: 1.6rem 1fr auto; align-items: center; gap: .3rem; font: inherit;
    text-align: left; border: none; background: none; padding: .3rem .7rem; color: inherit; }
  .lista button:hover:not(:disabled), .lista button:focus-visible, .lista button.aberto { background: #eef1f5; outline: none; }
  .lista button:disabled { color: #9a9a95; }
  .atalho { color: #6a6a65; font-size: .8rem; padding-left: 1.5rem; }
  .separador { border-top: 1px solid #e3e3df; margin: .2rem 0; }
  @media print { .menus { display: none; } }
</style>
