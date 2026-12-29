<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  cabeçalho e rodapé, dentro de Arquivo → Configurar página. Três partes em cada um
  (esquerda, centro, direita), botões que põem os campos no lugar do cursor, o autor (vazio de fábrica; o programa
  nunca preenche), o logo opcional, ligar e desligar, e "primeira página diferente". O texto aceita a formatação do
  texto (**negrito**, *itálico*, [texto]{sublinhado cor=#c00000 tamanho=9}). Regras em folha/cabecalho.ts.
-->
<script lang="ts">
  import { t } from "../textos.ts";
  import { CAMPOS, ROTULO_CAMPO, LUGARES, MAX_LOGO, MAX_PARTE, MAX_AUTOR, limparParte, limparAutor, tamanhoDoLogo,
    type CabecalhoRodape, type Lugar, type Partes } from "./cabecalho";
  import { validarImagem } from "./imagem";

  let { valor, autor, mudar, mudarAutor }: {
    valor: CabecalhoRodape;
    autor: string;
    mudar: (novo: CabecalhoRodape) => void;
    mudarAutor: (novo: string) => void;
  } = $props();

  let erroLogo = $state("");
  // o último campo de texto com foco: os botões dos campos escrevem nele, no lugar do cursor
  let ultimo: { el: HTMLInputElement; onde: string } | null = null;
  const NOME_LUGAR: Record<Lugar, string> = { esquerda: t('faixa.quadro.esquerda'), centro: t('faixa.quadro.centro'), direita: t('faixa.quadro.direita') };

  function trocarParte(primeira: boolean, faixa: "cabecalho" | "rodape", lugar: Lugar, texto: string) {
    const v = limparParte(texto);
    if (primeira) mudar({ ...valor, primeira: { ...valor.primeira, [faixa]: { ...valor.primeira[faixa], [lugar]: v } } });
    else mudar({ ...valor, [faixa]: { ...valor[faixa], [lugar]: v } as Partes });
  }

  function porCampo(campo: string) {
    if (!ultimo) return;
    const el = ultimo.el, ini = el.selectionStart ?? el.value.length, fim = el.selectionEnd ?? ini;
    const marca = `{${campo}}`;
    el.value = el.value.slice(0, ini) + marca + el.value.slice(fim);
    el.focus();
    el.setSelectionRange(ini + marca.length, ini + marca.length);
    el.dispatchEvent(new Event("change", { bubbles: true }));
  }

  async function escolherLogo(e: Event) {
    const arq = (e.target as HTMLInputElement).files?.[0];
    (e.target as HTMLInputElement).value = "";
    if (!arq) return;
    try {
      if (arq.size > MAX_LOGO) throw new Error(t('faixa.quadro.logo_ter_ate_256_kb'));
      const { url } = validarImagem(new Uint8Array(await arq.arrayBuffer()));
      if (tamanhoDoLogo(url) > MAX_LOGO) throw new Error(t('faixa.quadro.logo_ter_ate_256_kb'));
      erroLogo = "";
      mudar({ ...valor, logo: url });
    } catch (err) {
      erroLogo = err instanceof Error ? err.message : String(err);
    }
  }
</script>

{#snippet faixas(primeira: boolean)}
  {#each ["cabecalho", "rodape"] as const as faixa (faixa)}
    {@const partes = primeira ? valor.primeira[faixa] : valor[faixa]}
    {@const nome = t(`faixa.quadro.${primeira ? "nome_primeira" : "nome"}.${faixa}`)}
    <div class="faixa">
      <span class="nome">{nome}</span>
      {#each LUGARES as l (l)}
        <input type="text" value={partes[l]} maxlength={MAX_PARTE} aria-label="{nome}, {NOME_LUGAR[l]}"
          placeholder={NOME_LUGAR[l].toLowerCase()} class={l}
          onfocus={(e) => (ultimo = { el: e.currentTarget, onde: `${primeira}:${faixa}:${l}` })}
          onpointerup={(e) => (ultimo = { el: e.currentTarget, onde: `${primeira}:${faixa}:${l}` })}
          onkeyup={(e) => (ultimo = { el: e.currentTarget, onde: `${primeira}:${faixa}:${l}` })}
          onchange={(e) => trocarParte(primeira, faixa, l, e.currentTarget.value)} />
      {/each}
    </div>
  {/each}
{/snippet}

<fieldset class="cabecalho-rodape">
  <legend>{t('faixa.quadro.cabecalho_rodape')}</legend>
  <label class="marcar"><input type="checkbox" checked={valor.ligado} onchange={(e) => mudar({ ...valor, ligado: e.currentTarget.checked })} />
    {t('faixa.quadro.mostrar_cabecalho_rodape_tela_pdf')}</label>
  {#if valor.ligado}
    <label class="autor" title={t('faixa.quadro.usado_campo_fica_vazio_ate', { autor: '{autor}' })}>{t('faixa.quadro.autor')}
      <input type="text" value={autor} maxlength={MAX_AUTOR} placeholder={t('faixa.quadro.vazio')}
        onchange={(e) => mudarAutor(limparAutor(e.currentTarget.value))} /></label>
    <div class="campos" role="group" aria-label={t('faixa.quadro.campos_automaticos')}>
      <span>{t('faixa.quadro.texto')}</span>
      {#each CAMPOS as c (c)}
        <button type="button" onmousedown={(e) => e.preventDefault()} onclick={() => porCampo(c)} title={`{${c}}`}>{ROTULO_CAMPO[c]}</button>
      {/each}
    </div>
    {@render faixas(false)}
    <label class="marcar"><input type="checkbox" checked={valor.primeira_diferente}
      onchange={(e) => mudar({ ...valor, primeira_diferente: e.currentTarget.checked })} /> {t('faixa.quadro.primeira_pagina_diferente')}</label>
    {#if valor.primeira_diferente}{@render faixas(true)}{/if}
    <div class="logo">
      <span>{t('faixa.quadro.logo')}</span>
      {#if valor.logo}
        <img src={valor.logo} alt={t('faixa.logo_imagem')} />
        <select value={valor.logo_lugar} aria-label={t('faixa.quadro.lugar_logo')}
          onchange={(e) => mudar({ ...valor, logo_lugar: e.currentTarget.value as Lugar })}>
          {#each LUGARES as l (l)}<option value={l}>{NOME_LUGAR[l]}</option>{/each}
        </select>
        <button type="button" onclick={() => mudar({ ...valor, logo: null })}>{t('faixa.quadro.tirar')}</button>
      {/if}
      <label class="escolher">{valor.logo ? t('faixa.quadro.trocar') : t('faixa.quadro.escolher_imagem_png_jpg_svg')}
        <input type="file" accept=".png,.jpg,.jpeg,.svg" onchange={escolherLogo} /></label>
      {#if erroLogo}<span class="erro">{erroLogo}</span>{/if}
    </div>
    <small>{t('faixa.quadro.formatacao_negrito_italico_texto_escrever')}</small>
  {/if}
</fieldset>

<style>
  .cabecalho-rodape { border: 1px solid #d6d6d0; border-radius: 4px; display: flex; flex-direction: column; gap: .35rem; }
  .cabecalho-rodape legend { color: #2e5e48; }
  .marcar { display: flex; gap: .4rem; align-items: center; justify-content: flex-start !important; }
  .autor input { flex: 1; font: inherit; }
  .campos { display: flex; flex-wrap: wrap; gap: .25rem; align-items: center; font-size: .82rem; }
  .campos button { font: inherit; padding: 0 .4rem; }
  /* o centro é mais largo: o rodapé de fábrica, 第 {pagina} 页，共 {paginas} 页, tem de caber inteiro (testes/apoio/troca-no-navegador.mjs) */
  .faixa { display: grid; grid-template-columns: 9.5rem 1fr minmax(12.5rem, 1.4fr) 1fr; gap: .3rem; align-items: center; }
  .faixa .nome { font-size: .82rem; color: #4a4a46; }
  .faixa input { font: inherit; font-size: .82rem; min-width: 0; }
  .faixa input.centro { text-align: center; }
  .faixa input.direita { text-align: right; }
  .logo { display: flex; gap: .4rem; align-items: center; flex-wrap: wrap; }
  .logo img { height: 2rem; max-width: 6rem; object-fit: contain; border: 1px solid #e1e1dc; }
  .escolher input { display: none; }
  .escolher { cursor: pointer; text-decoration: underline; color: #2e5e48; font-size: .85rem; }
  .erro { color: #a33; font-size: .8rem; }
  small { color: #5a5a55; }
</style>
