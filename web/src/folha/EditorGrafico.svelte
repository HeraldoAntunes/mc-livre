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
  import {
    lerChave, porChave, curvasDo, porEstilo, trocarTipo, acrescentarTraco, porVariavelDoTraco, TIPOS_TRACO, eh3D, mesmaEscalaLigada,
    type Alvo, type CampoEstilo, type TipoTraco,
  } from "./graficoLinhas";
  import { CORES } from "./grafico";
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
  function porVista(i: number, valor: string) {
    const n = Number(valor.trim().replace(",", "."));
    if (!isFinite(n)) return;
    const nova = [...vista] as [number, number];
    nova[i] = n;
    chave("vista", textoDaVista(nova));
  }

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

<div class="editor" role="group" aria-label="Eixos e estilo do gráfico">
  <fieldset>
    <legend>Eixos</legend>
    <label class="largo">Título <input value={lerChave(texto, "titulo") ?? ""} onchange={(e) => chave("titulo", v(e))} /></label>
    {#if !tresD}
    <!-- logo no começo: de fábrica, ligada no polar e na curva paramétrica -->
    <label class="largo" title="Um metro no eixo x tem o mesmo tamanho que um metro no eixo y. Vale com os limites automáticos; com x mín., x máx., y mín. ou y máx. escritos, mandam os limites."><input
      type="checkbox" checked={escalaIgual} onchange={(e) => chave("mesma_escala", (e.target as HTMLInputElement).checked ? "sim" : "nao")} />
      Mesma escala nos dois eixos (o círculo sai redondo)</label>
    {/if}
    <label>Rótulo x <input value={lerChave(texto, "rotulo_x") ?? ""} onchange={(e) => chave("rotulo_x", v(e))} placeholder="nome da variável" /></label>
    <label>Rótulo y <input value={lerChave(texto, "rotulo_y") ?? ""} onchange={(e) => chave("rotulo_y", v(e))} /></label>
    {#if tresD}
    <label>Rótulo z <input value={lerChave(texto, "rotulo_z") ?? ""} onchange={(e) => chave("rotulo_z", v(e))} placeholder="z" /></label>
    <label title="Pontos da malha em cada direção (2 a 80): um número, ou nx; ny">Malha <input class="num" value={lerChave(texto, "malha") ?? ""}
      onchange={(e) => chave("malha", v(e))} placeholder="31" /></label>
    <label title="Giro em volta do eixo z, em graus (arraste o gráfico para girar)">Azimute <input class="num" value={vista[0]}
      onchange={(e) => porVista(0, v(e))} /></label>
    <label title="Altura do olhar, de -90 a 90 graus">Elevação <input class="num" value={vista[1]}
      onchange={(e) => porVista(1, v(e))} /></label>
    <button type="button" title="Azimute e elevação de fábrica" onclick={() => chave("vista", null)}>Vista de fábrica</button>
    {#each ["x", "y"] as eixo (eixo)}
      <label title={`Corta a superfície e as curvas antes deste ${eixo} (vazio: automático)`}>{eixo} mín. <input class="num" value={lerChave(texto, `${eixo}_min`) ?? ""}
        onchange={(e) => chave(`${eixo}_min`, v(e) || null)} placeholder="auto" /></label>
      <label title={`Corta a superfície e as curvas depois deste ${eixo} (vazio: automático)`}>{eixo} máx. <input class="num" value={lerChave(texto, `${eixo}_max`) ?? ""}
        onchange={(e) => chave(`${eixo}_max`, v(e) || null)} placeholder="auto" /></label>
    {/each}
    <label title="Corta a superfície abaixo desta altura">z mín. <input class="num" value={lerChave(texto, "z_min") ?? ""}
      onchange={(e) => chave("z_min", v(e) || null)} placeholder="auto" /></label>
    <label title="Corta a superfície acima desta altura">z máx. <input class="num" value={lerChave(texto, "z_max") ?? ""}
      onchange={(e) => chave("z_max", v(e) || null)} placeholder="auto" /></label>
    {#each ["x", "y", "z"] as eixo (eixo)}
      <label>Escala {eixo}
        <select value={lerChave(texto, `escala_${eixo}`) ?? "linear"} onchange={(e) => chave(`escala_${eixo}`, v(e) === "linear" ? null : v(e))}>
          <option value="linear">linear</option><option value="log">logarítmica</option>
        </select>
      </label>
    {/each}
    {:else}
    <label>x mín. <input class="num" value={lerChave(texto, "x_min") ?? ""} onchange={(e) => chave("x_min", v(e))} placeholder="auto" /></label>
    <label>x máx. <input class="num" value={lerChave(texto, "x_max") ?? ""} onchange={(e) => chave("x_max", v(e))} placeholder="auto" /></label>
    <label>y mín. <input class="num" value={lerChave(texto, "y_min") ?? ""} onchange={(e) => chave("y_min", v(e))} placeholder="auto" /></label>
    <label>y máx. <input class="num" value={lerChave(texto, "y_max") ?? ""} onchange={(e) => chave("y_max", v(e))} placeholder="auto" /></label>
    <label>Escala x
      <select value={lerChave(texto, "escala_x") ?? "linear"} onchange={(e) => chave("escala_x", v(e) === "linear" ? null : v(e))}>
        <option value="linear">linear</option><option value="log">logarítmica</option>
      </select>
    </label>
    <label>Escala y
      <select value={lerChave(texto, "escala_y") ?? "linear"} onchange={(e) => chave("escala_y", v(e) === "linear" ? null : v(e))}>
        <option value="linear">linear</option><option value="log">logarítmica</option>
      </select>
    </label>
    {/if}
    <label><input type="checkbox" checked={lerChave(texto, "grade") !== "nao"}
      onchange={(e) => chave("grade", (e.target as HTMLInputElement).checked ? null : "nao")} /> Grade</label>
  </fieldset>
  <fieldset>
    <legend>Curvas</legend>
    {#each curvas as c, i (c.alvo)}
      <div class="curva">
        {#if c.tipo !== "pontos"}
          <select class="tipo" title="Tipo do traço" value={c.tipo} onchange={(e) => tipo(c.alvo, v(e))}>
            {#each tiposDoNivel(TIPOS_TRACO, nivel, c.tipo) as t (t.tipo)}<option value={t.tipo}>{t.nome}</option>{/each}
          </select>
        {/if}
        <span class="nome" title={c.nome}>{c.nome}</span>
        {#if COM_VARIAVEL.includes(c.tipo)}
          <input class="variavel" title="Variável só deste traço (vazio: a do gráfico)" aria-label="Variável do traço"
            placeholder={variavelGeral || (c.tipo === "polar" ? "θ" : "x")} value={c.variavel ?? ""}
            onchange={(e) => variavelDo(c.alvo, v(e))} />
        {/if}
        <input class="legenda" title="Nome na legenda (vazio: fora da legenda)" placeholder="nome na legenda"
          value={c.estilo.nome ?? ""} onchange={(e) => estilo(c.alvo, "nome", v(e))} />
        {#if c.tipo === "superficie"}
          <span class="nota3d" title="A superfície se pinta pela altura (barra de cores ao lado)">cor pela altura</span>
        {:else}
        <input type="color" title="Cor" value={c.estilo.cor?.startsWith("#") ? c.estilo.cor : corPadrao(c.alvo, i)}
          onchange={(e) => estilo(c.alvo, "cor", v(e))} />
        {/if}
        {#if c.tipo === "curva3d"}
          <select title="Espessura" value={c.estilo.espessura ?? ""} onchange={(e) => estilo(c.alvo, "espessura", v(e) || null)}>
            <option value="">normal</option><option value="1">fina</option><option value="3">grossa</option><option value="5">bem grossa</option>
          </select>
        {:else if c.tipo !== "superficie"}
        {#if c.tipo === "vetores"}
          <!-- pontos por vetores saem soltos; com um traço, ligados por uma linha -->
          <select title="Linha entre os pontos" value={c.estilo.traco ?? ""} onchange={(e) => estilo(c.alvo, "traco", v(e) || null)}>
            <option value="">sem linha</option><option value="continuo">contínuo</option><option value="tracejado">tracejado</option><option value="pontilhado">pontilhado</option>
          </select>
        {/if}
        {#if c.alvo !== "pontos"}
          {#if c.tipo !== "vetores"}
            <select title="Traço" value={c.estilo.traco ?? "continuo"} onchange={(e) => estilo(c.alvo, "traco", v(e) === "continuo" ? null : v(e))}>
              <option value="continuo">contínuo</option><option value="tracejado">tracejado</option><option value="pontilhado">pontilhado</option>
            </select>
          {/if}
          <select title="Espessura" value={c.estilo.espessura ?? ""} onchange={(e) => estilo(c.alvo, "espessura", v(e) || null)}>
            <option value="">normal</option><option value="1">fina</option><option value="3">grossa</option><option value="5">bem grossa</option>
          </select>
        {/if}
        <select title="Marcador" value={c.estilo.marcador ?? (soltos(c) ? "circulo" : "nenhum")}
          onchange={(e) => estilo(c.alvo, "marcador", v(e) === (soltos(c) ? "circulo" : "nenhum") ? null : v(e))}>
          <option value="nenhum">sem marcador</option><option value="circulo">círculo</option>
          <option value="quadrado">quadrado</option><option value="triangulo">triângulo</option>
        </select>
        {/if}
      </div>
    {/each}
    <div class="curva acrescentar">
      <select title="Tipo do traço novo" bind:value={novoTipo}>
        {#each tiposDoNivel(TIPOS_TRACO, nivel) as t (t.tipo)}<option value={t.tipo}>{t.nome}</option>{/each}
      </select>
      <button type="button" onclick={() => mudar(acrescentarTraco(texto, novoTipo))}>Acrescentar</button>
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
  label.largo input { flex: 1; }
  input, select { font: inherit; font-size: 3mm; }
  input.num { width: 14mm; }
  .curva { display: flex; flex-wrap: wrap; align-items: center; gap: 1mm; flex-basis: 100%; }
  select.tipo { width: 27mm; }
  .nota3d { color: #6a6a65; font-style: italic; }
  .curva.acrescentar { justify-content: flex-start; }
  .curva .nome { font-family: Consolas, monospace; min-width: 25mm; max-width: 40mm; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  input.legenda { width: 26mm; }
  input.variavel { width: 9mm; }
  input[type="color"] { width: 7mm; height: 5mm; padding: 0; border: 1px solid #c9c9c4; }
  @media print { .editor { display: none; } }
</style>
