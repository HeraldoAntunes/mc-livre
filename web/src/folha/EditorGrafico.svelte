<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  painel do gráfico em edição. Eixos (título, rótulos, limites, escala, grade) e, para cada curva e para os
  pontos, cor, traço, espessura, marcador e o nome na legenda (linha `nome:`). Cada mudança troca as linhas do texto da região (graficoLinhas.ts), e o
  motor confere. Quem prefere, escreve as linhas na caixa de baixo.
  cada traço escolhe o tipo (função, paramétrico, polar, pontos por vetores), e "Acrescentar" põe um traço novo
  do tipo escolhido, com um modelo que já calcula.
  o tipo "superfície z(x; y)" (e a curva 3D) troca os eixos do painel: rótulos x, y e z, malha e vista (azimute e
  elevação, que o giro pelo mouse também escreve), o corte na altura (z mín. e z máx.) e a escala de cada eixo.
  Depois: x mín., x máx., y mín. e y máx. também no 3D (cortam como o z).
  Falta 1.0: cada curva, polar ou curva 3D pode ter a sua variável (a linha `variavel:` logo abaixo dela); vazio, a
  do gráfico.
-->
<script lang="ts">
  import { t } from "../textos.ts";
  import { valorNaTela, valorNeutro, numeroEscrito, comPonto } from "../naTela.ts";
  import {
    lerChave, porChave, curvasDo, porEstilo, trocarTipo, acrescentarTraco, porVariavelDoTraco, TIPOS_TRACO, eh3D, mesmaEscalaLigada,
    type Alvo, type CampoEstilo, type TipoTraco,
  } from "./graficoLinhas";
  import { CORES } from "./grafico";
  import { nomeDaSerie } from "./desenhoGrafico";
  import { VISTA_PADRAO, textoDaVista } from "./grafico3d";
  import { tiposDoNivel, type NivelInterface } from "../nivel";

  // no nível básico, o 3D some da lista de tipos (nivel.ts, tiposDoNivel)
  let { texto, mudar, nivel = "completo" }: { texto: string; mudar: (novo: string) => void; nivel?: NivelInterface } = $props();
  const escalaIgual = $derived(mesmaEscalaLigada(texto));
  const curvas = $derived(curvasDo(texto));
  const tresD = $derived(eh3D(texto));
  // a vista escrita (ou a de fábrica), em graus, para os dois campos
  const vista = $derived.by(() => {
    const p = (lerChave(texto, "vista") ?? "").split(";").map((t) => Number(t.trim().replace(",", ".")));
    return p.length === 2 && p.every((n) => isFinite(n)) ? p : [...VISTA_PADRAO];
  });
  const vistaNaTela = (i: number) => numeroEscrito(String(vista[i]).replace(".", ","));
  function porVista(i: number, e: Event) {
    const campo = e.target as HTMLInputElement, valor = campo.value.trim();
    // onde o ponto é o decimal, a vírgula de 1,200 não vira 1.2: o que não serve sai, e o campo volta ao valor que vale
    const n = Number(comPonto() ? valor : valor.replace(",", "."));
    if (!isFinite(n)) { campo.value = vistaNaTela(i); return; }
    const nova = [...vista] as [number, number];
    nova[i] = n;
    chave("vista", textoDaVista(nova));
  }

  /** Os campos mostram e recebem a escrita do idioma; o texto do gráfico é o do arquivo. */
  const ler = (c: string) => valorNaTela(c, lerChave(texto, c));
  function digitou(c: string, v: string | null) { chave(c, v && valorNeutro(c, v)); }
  function chave(c: string, v: string | null) { mudar(porChave(texto, c, v)); }
  function estilo(a: Alvo, c: CampoEstilo, v: string | null) { mudar(porEstilo(texto, a, c, v)); }
  const v = (e: Event) => (e.target as HTMLInputElement | HTMLSelectElement).value;
  const corPadrao = (a: Alvo, i: number) => (a === "pontos" ? CORES[i % CORES.length] : CORES[(a as number) % CORES.length]);
  let novoTipo: TipoTraco = $state("funcao");
  // o marcador de fábrica: círculo nos pontos soltos e nos vetores sem linha (o motor manda modo "pontos")
  const soltos = (c: { alvo: Alvo; tipo: string; estilo: { traco?: string } }) =>
    c.alvo === "pontos" || (c.tipo === "vetores" && !c.estilo.traco);
  function tipo(a: Alvo, t: string) { if (typeof a === "number") mudar(trocarTipo(texto, a, t as TipoTraco)); }
  // falta 1.0: a variável só do traço (curva, polar e curva 3D); vazio volta para a do gráfico
  const COM_VARIAVEL = ["funcao", "parametrica", "polar", "curva3d"];
  const variavelGeral = $derived(lerChave(texto, "variavel") ?? "");
  function variavelDo(a: Alvo, valor: string) { if (typeof a === "number") mudar(porVariavelDoTraco(texto, a, valor)); }
</script>

<div class="editor" role="group" aria-label={t('grafico.painel.eixos_estilo_grafico')}>
  <fieldset>
    <legend>{t('grafico.painel.eixos')}</legend>
    <label class="largo">{t('grafico.painel.titulo')} <input value={ler("titulo")} onchange={(e) => digitou("titulo", v(e))} /></label>
    {#if !tresD}
    <!-- logo no começo: de fábrica, ligada no polar e na curva paramétrica -->
    <label class="largo" title={t('grafico.painel.metro_eixo_mesmo_tamanho_metro')}><input
      type="checkbox" checked={escalaIgual} onchange={(e) => chave("mesma_escala", (e.target as HTMLInputElement).checked ? "sim" : "nao")} />
      {t('grafico.painel.mesma_escala_dois_eixos_circulo')}</label>
    {/if}
    <label>{t('grafico.painel.rotulo')} <input value={ler("rotulo_x")} onchange={(e) => digitou("rotulo_x", v(e))} placeholder={t('grafico.painel.nome_variavel')} /></label>
    <label>{t('grafico.painel.rotulo_2')} <input value={ler("rotulo_y")} onchange={(e) => digitou("rotulo_y", v(e))} /></label>
    {#if tresD}
    <label>{t('grafico.painel.rotulo_3')} <input value={ler("rotulo_z")} onchange={(e) => digitou("rotulo_z", v(e))} placeholder="z" /></label>
    <label title={t('grafico.painel.pontos_malha_cada_direcao_2')}>{t('grafico.painel.malha')} <input class="num" value={ler("malha")}
      onchange={(e) => digitou("malha", v(e))} placeholder="31" /></label>
    <label title={t('grafico.painel.giro_volta_eixo_graus_arraste')}>{t('grafico.painel.azimute')} <input class="num" value={vistaNaTela(0)}
      onchange={(e) => porVista(0, e)} /></label>
    <label title={t('grafico.painel.altura_olhar_90_90_graus')}>{t('grafico.painel.elevacao')} <input class="num" value={vistaNaTela(1)}
      onchange={(e) => porVista(1, e)} /></label>
    <button type="button" title={t('grafico.painel.azimute_elevacao_fabrica')} onclick={() => chave("vista", null)}>{t('grafico.painel.vista_fabrica')}</button>
    {#each ["x", "y"] as eixo (eixo)}
      <label title={t('grafico.painel.corta_superficie_curvas_antes_deste', { eixo })}>{t('grafico.painel.min', { eixo })} <input class="num" value={ler(`${eixo}_min`)}
        onchange={(e) => digitou(`${eixo}_min`, v(e) || null)} placeholder={t('grafico.painel.auto')} /></label>
      <label title={t('grafico.painel.corta_superficie_curvas_depois_deste', { eixo })}>{t('grafico.painel.max', { eixo })} <input class="num" value={ler(`${eixo}_max`)}
        onchange={(e) => digitou(`${eixo}_max`, v(e) || null)} placeholder={t('grafico.painel.auto')} /></label>
    {/each}
    <label title={t('grafico.painel.corta_superficie_abaixo_desta_altura')}>{t('grafico.painel.min_2')} <input class="num" value={ler("z_min")}
      onchange={(e) => digitou("z_min", v(e) || null)} placeholder={t('grafico.painel.auto')} /></label>
    <label title={t('grafico.painel.corta_superficie_acima_desta_altura')}>{t('grafico.painel.max_2')} <input class="num" value={ler("z_max")}
      onchange={(e) => digitou("z_max", v(e) || null)} placeholder={t('grafico.painel.auto')} /></label>
    {#each ["x", "y", "z"] as eixo (eixo)}
      <label>{t('grafico.painel.escala', { eixo })}
        <select value={lerChave(texto, `escala_${eixo}`) ?? "linear"} onchange={(e) => chave(`escala_${eixo}`, v(e) === "linear" ? null : v(e))}>
          <option value="linear">{t('grafico.painel.linear')}</option><option value="log">{t('grafico.painel.logaritmica')}</option>
        </select>
      </label>
    {/each}
    {:else}
    <label>{t('grafico.painel.min_3')} <input class="num" value={ler("x_min")} onchange={(e) => digitou("x_min", v(e))} placeholder={t('grafico.painel.auto')} /></label>
    <label>{t('grafico.painel.max_3')} <input class="num" value={ler("x_max")} onchange={(e) => digitou("x_max", v(e))} placeholder={t('grafico.painel.auto')} /></label>
    <label>{t('grafico.painel.min_4')} <input class="num" value={ler("y_min")} onchange={(e) => digitou("y_min", v(e))} placeholder={t('grafico.painel.auto')} /></label>
    <label>{t('grafico.painel.max_4')} <input class="num" value={ler("y_max")} onchange={(e) => digitou("y_max", v(e))} placeholder={t('grafico.painel.auto')} /></label>
    <label>{t('grafico.painel.escala_2')}
      <select value={lerChave(texto, "escala_x") ?? "linear"} onchange={(e) => chave("escala_x", v(e) === "linear" ? null : v(e))}>
        <option value="linear">{t('grafico.painel.linear')}</option><option value="log">{t('grafico.painel.logaritmica')}</option>
      </select>
    </label>
    <label>{t('grafico.painel.escala_3')}
      <select value={lerChave(texto, "escala_y") ?? "linear"} onchange={(e) => chave("escala_y", v(e) === "linear" ? null : v(e))}>
        <option value="linear">{t('grafico.painel.linear')}</option><option value="log">{t('grafico.painel.logaritmica')}</option>
      </select>
    </label>
    {/if}
    <label><input type="checkbox" checked={lerChave(texto, "grade") !== "nao"}
      onchange={(e) => chave("grade", (e.target as HTMLInputElement).checked ? null : "nao")} /> {t('grafico.painel.grade')}</label>
  </fieldset>
  <fieldset>
    <legend>{t('grafico.painel.curvas')}</legend>
    {#each curvas as c, i (c.alvo)}
      <div class="curva">
        {#if c.tipo !== "pontos"}
          <select class="tipo" title={t('grafico.painel.tipo_traco')} value={c.tipo} onchange={(e) => tipo(c.alvo, v(e))}>
            {#each tiposDoNivel(TIPOS_TRACO, nivel, c.tipo) as t (t.tipo)}<option value={t.tipo}>{t.nome}</option>{/each}
          </select>
        {/if}
        <span class="nome" title={nomeDaSerie(c)}>{nomeDaSerie(c)}</span>
        {#if COM_VARIAVEL.includes(c.tipo)}
          <input class="variavel" title={t('grafico.painel.variavel_so_deste_traco_vazio')} aria-label={t('grafico.painel.variavel_traco')}
            placeholder={variavelGeral || (c.tipo === "polar" ? "θ" : "x")} value={c.variavel ?? ""}
            onchange={(e) => variavelDo(c.alvo, v(e))} />
        {/if}
        <input class="legenda" title={t('grafico.painel.nome_legenda_vazio_fora_legenda')} placeholder={t('grafico.painel.nome_legenda')}
          value={c.estilo.nome ?? ""} onchange={(e) => estilo(c.alvo, "nome", v(e))} />
        {#if c.tipo === "superficie"}
          <span class="nota3d" title={t('grafico.painel.superficie_pinta_pela_altura_barra')}>{t('grafico.painel.cor_pela_altura')}</span>
        {:else}
        <input type="color" title={t('grafico.painel.cor')} value={c.estilo.cor?.startsWith("#") ? c.estilo.cor : corPadrao(c.alvo, i)}
          onchange={(e) => estilo(c.alvo, "cor", v(e))} />
        {/if}
        {#if c.tipo === "curva3d"}
          <select title={t('grafico.painel.espessura')} value={c.estilo.espessura ?? ""} onchange={(e) => estilo(c.alvo, "espessura", v(e) || null)}>
            <option value="">{t('grafico.painel.normal')}</option><option value="1">{t('grafico.painel.fina')}</option><option value="3">{t('grafico.painel.grossa')}</option><option value="5">{t('grafico.painel.bem_grossa')}</option>
          </select>
        {:else if c.tipo !== "superficie"}
        {#if c.tipo === "vetores"}
          <!-- pontos por vetores saem soltos; com um traço, ligados por uma linha -->
          <select title={t('grafico.painel.linha_entre_pontos')} value={c.estilo.traco ?? ""} onchange={(e) => estilo(c.alvo, "traco", v(e) || null)}>
            <option value="">{t('grafico.painel.sem_linha')}</option><option value="continuo">{t('grafico.painel.continuo')}</option><option value="tracejado">{t('grafico.painel.tracejado')}</option><option value="pontilhado">{t('grafico.painel.pontilhado')}</option>
          </select>
        {/if}
        {#if c.alvo !== "pontos"}
          {#if c.tipo !== "vetores"}
            <select title={t('grafico.painel.traco')} value={c.estilo.traco ?? "continuo"} onchange={(e) => estilo(c.alvo, "traco", v(e) === "continuo" ? null : v(e))}>
              <option value="continuo">{t('grafico.painel.continuo')}</option><option value="tracejado">{t('grafico.painel.tracejado')}</option><option value="pontilhado">{t('grafico.painel.pontilhado')}</option>
            </select>
          {/if}
          <select title={t('grafico.painel.espessura')} value={c.estilo.espessura ?? ""} onchange={(e) => estilo(c.alvo, "espessura", v(e) || null)}>
            <option value="">{t('grafico.painel.normal')}</option><option value="1">{t('grafico.painel.fina')}</option><option value="3">{t('grafico.painel.grossa')}</option><option value="5">{t('grafico.painel.bem_grossa')}</option>
          </select>
        {/if}
        <select title={t('grafico.painel.marcador')} value={c.estilo.marcador ?? (soltos(c) ? "circulo" : "nenhum")}
          onchange={(e) => estilo(c.alvo, "marcador", v(e) === (soltos(c) ? "circulo" : "nenhum") ? null : v(e))}>
          <option value="nenhum">{t('grafico.painel.sem_marcador')}</option><option value="circulo">{t('grafico.painel.circulo')}</option>
          <option value="quadrado">{t('grafico.painel.quadrado')}</option><option value="triangulo">{t('grafico.painel.triangulo')}</option>
        </select>
        {/if}
      </div>
    {/each}
    <div class="curva acrescentar">
      <select title={t('grafico.painel.tipo_traco_novo')} bind:value={novoTipo}>
        {#each tiposDoNivel(TIPOS_TRACO, nivel) as t (t.tipo)}<option value={t.tipo}>{t.nome}</option>{/each}
      </select>
      <button type="button" onclick={() => mudar(acrescentarTraco(texto, novoTipo))}>{t('grafico.painel.acrescentar')}</button>
    </div>
  </fieldset>
</div>

<style>
  .editor { display: flex; flex-direction: column; gap: 1mm; font-size: 3mm; width: 120mm; }
  /* min-width: 0 e a linha da curva que quebra: tudo cabe nos 120 mm do quadro do painel (prova no PC) */
  fieldset { border: 1px solid #d6d6d0; border-radius: 2px; padding: 1mm 1.5mm; display: flex; flex-wrap: wrap; gap: 1mm 2mm; margin: 0;
    min-width: 0; }
  legend { color: #2e5e48; font-weight: 600; padding: 0 1mm; }
  label { display: inline-flex; align-items: center; gap: 1mm; }
  label.largo { flex-basis: 100%; }
  label.largo input:not([type="checkbox"]) { flex: 1; }
  input, select { font: inherit; font-size: 3mm; }
  input.num { width: 14mm; }
  .curva { display: flex; flex-wrap: wrap; align-items: center; gap: 1mm; flex-basis: 100%; }
  select.tipo { width: 27mm; }
  .nota3d { color: #6a6a65; font-style: italic; }
  .curva.acrescentar { justify-content: flex-start; }
  .curva .nome { font-family: Consolas, monospace; min-width: 25mm; max-width: 40mm; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  input.legenda { width: 32mm; } /* cabe `nombre en la leyenda` */
  input.variavel { width: 9mm; }
  input[type="color"] { width: 7mm; height: 5mm; padding: 0; border: 1px solid #c9c9c4; }
  @media print { .editor { display: none; } }
</style>
