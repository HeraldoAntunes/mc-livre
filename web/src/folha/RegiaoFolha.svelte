<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  F4 e pacote a uma região da folha, na posição em mm. Fora da edição, uma capa por cima
  seleciona e arrasta; clique duplo ou Enter/F2 editam. A fórmula fica limpa, sem contorno, e o resultado sai
  colado no "=", na mesma fonte; em edição aparece o lugar da unidade. A tela mede a região e avisa a folha.
-->
<script lang="ts">
  import { onMount, tick, untrack } from "svelte";
  import MathField from "../MathField.svelte";
  import type { Regiao } from "./modelo";
  import type { NivelInterface } from "../nivel";
  import { aviso, marcaDeConstantes, type Bloco } from "../folha";
  import { soInformativo } from "./mensagensPapel";
  import { desenharGrafico } from "./desenhoGrafico";
  import LeituraGrafico from "./LeituraGrafico.svelte";
  import { lerNoGrafico, type Leitura } from "./leituraGrafico";
  import { girar, textoDaVista, VISTA_PADRAO } from "./grafico3d";
  import { porChave } from "./graficoLinhas";
  import TextoRico from "./TextoRico.svelte";
  import EditorGrafico from "./EditorGrafico.svelte";
  import { urlSegura } from "./imagem";
  import { partesDaSubstituicao } from "./copiaImagem";
  import { CURSOR_ARRASTAR } from "./cursores";
  import Icone from "../Icone.svelte";
  import { PEDIR_MATRIZ, partirFila, type FilaFormula, type EntradaFormula } from "../teclasFormula";
  import { desenhoDoResultado, textoDasEscondidas } from "./resultado";
  import { ladoDoPainel, areaVisivel, type LadoDoPainel } from "./painelGrafico";
  import type { PedacoDaTabela } from "./tabelaPaginas";
  import { partes, comUnidadeDentro, type Campo } from "./campos";
  import { cru, textoCru } from "./textoCru";
  import { resumoDosDados, textoDoResumo, type VistaDosDados } from "./dadosNaFolha";

  interface Props {
    nivel?: NivelInterface; // o painel do gráfico esconde o 3D no básico
    regiao: Regiao;
    selecionada: boolean;
    editando: boolean;
    deslocamento: [number, number]; // arrasto em curso, mm
    resultado?: Bloco;
    desligada?: boolean; // o motor pula a região; ela fica em cinza
    pxPorMm: () => number;
    inserirAoAbrir?: { latex: string; fim: boolean } | null; // paleta, casos b, c e d: o que entra quando o editor abrir
    inseriu?: (id: string) => void;
    continuar?: string | null; // o que segue no texto que acabou de nascer de uma fórmula
    teclaInicial?: FilaFormula | null; // fila da entrada em edição, inclusive pelo clique duplo
    consumiu?: (id: string, resto: EntradaFormula | null) => void; // resto: a partir do primeiro Enter ("\n") ou Esc ("\u001b") rápido
    alca: (e: PointerEvent, id: string) => void;
    entrar: (id: string, focar?: () => void) => void;
    mudou: (id: string, conteudo: string, montadaDe?: string) => void;
    /** podeEncolher: falso para o gráfico fora da edição (memorial antigo, medido com o painel dentro, não encolhe ao abrir) */
    medida: (id: string, w: number, h: number, podeEncolher?: boolean) => void;
    saiu: (id: string) => void;
    enter: (id: string) => void;
    redimensionou: (id: string, w: number) => void;
    legendou: (id: string, legenda: string) => void;
    // a linha da seção (altura da faixa aberta, em mm, para o colchete), a seta e o título
    faixa?: number;
    alternar?: (id: string) => void;
    renomear?: (id: string, titulo: string) => void;
    presa?: boolean; // dentro de uma seção trancada
    // a tabela da faixa aberta inteira ("mostrar tudo")
    tabelaToda?: boolean;
    alternarTabela?: (id: string) => void;
    /** os dados de uma tabela: a coluna comprida aparece resumida (dadosNaFolha.ts) */
    dados?: VistaDosDados;
    alternarDados?: (id: string) => void;
    /** o campo do aluno e a folha trancada (campos.ts): do campo, só o valor se edita */
    campoAluno?: Campo | null;
    trancada?: boolean;
    escolherOpcao?: (id: string, nome: string | null) => void;
    /** o que foi escrito no campo livre; a volta diz a definição que ficou e, se o texto não serviu, o motivo */
    mudouCampo?: (id: string, valor: string, montadaDe?: string) => { conteudo: string; motivo: string | null } | null;
    /** a unidade deste campo é a que o aluno escreveu: fica dentro da caixa */
    unidadeDentro?: boolean;
    /** conta os Desfazer e Refazer: o editor aberto volta a mostrar o que está na folha */
    voltas?: number;
    /** falta para a 1.0: só no papel, um pedaço da tabela longa (tabelaPaginas.ts); o pedaço de continuação mostra só
     *  a tabela, sem a fórmula */
    pedaco?: PedacoDaTabela | null;
    /** os resultados das fórmulas em linha do texto, na ordem */
    resultadosDoTexto?: (Bloco | undefined)[];
  }
  let { nivel = "completo", regiao, selecionada, editando, deslocamento, resultado, desligada = false, pxPorMm, teclaInicial = null, continuar = null, inserirAoAbrir = null, inseriu, consumiu, alca, entrar, mudou,
    medida, saiu, enter, redimensionou, legendou, faixa = 0, alternar, renomear, presa = false, tabelaToda = false, alternarTabela, dados = null, alternarDados, campoAluno = null, trancada = false, escolherOpcao, mudouCampo, unidadeDentro = false, voltas = 0, pedaco = null, resultadosDoTexto = [] }: Props = $props();
  let titulo: HTMLInputElement | undefined = $state();

  let larguraViva: number | null = $state(null);
  function canto(e: PointerEvent) {
    e.preventDefault();
    e.stopPropagation();
    const x0 = e.clientX, w0 = regiao.w, k = pxPorMm();
    const alvo = e.target as HTMLElement;
    alvo.setPointerCapture(e.pointerId);
    const mover = (m: PointerEvent) => { larguraViva = Math.max(10, w0 + (m.clientX - x0) / k); };
    const soltar = () => {
      alvo.removeEventListener("pointermove", mover);
      alvo.removeEventListener("pointerup", soltar);
      if (larguraViva !== null) redimensionou(regiao.id, larguraViva);
      larguraViva = null;
    };
    alvo.addEventListener("pointermove", mover);
    alvo.addEventListener("pointerup", soltar);
  }

  // o giro do gráfico 3D pelo mouse, em edição. Enquanto arrasta, a vista viva só redesenha (sem recalcular); ao
  // soltar, a linha `vista: azimute; elevação` vai para o texto da região (e para o .mcl)
  let vistaViva: [number, number] | null = $state(null);
  const vistaDe = (g: { vista?: [number, number] } | undefined): [number, number] =>
    Array.isArray(g?.vista) && g.vista.length === 2 ? [g.vista[0], g.vista[1]] : [...VISTA_PADRAO];
  function girarGrafico(e: PointerEvent) {
    const g = resultado?.grafico as { tres_d?: boolean; vista?: [number, number] } | undefined;
    if (!editando || !g?.tres_d || e.button !== 0) return;
    e.preventDefault();
    e.stopPropagation();
    const alvo = e.currentTarget as HTMLElement;
    alvo.setPointerCapture(e.pointerId);
    const x0 = e.clientX, y0 = e.clientY, v0 = vistaDe(g);
    const mover = (m: PointerEvent) => { vistaViva = girar(v0, m.clientX - x0, m.clientY - y0); };
    const soltar = () => {
      alvo.removeEventListener("pointermove", mover);
      alvo.removeEventListener("pointerup", soltar);
      alvo.removeEventListener("pointercancel", soltar);
      if (vistaViva && textoDaVista(vistaViva) !== textoDaVista(v0)) {
        mudou(regiao.id, porChave(regiao.conteudo, "vista", textoDaVista(vistaViva)));
      } else vistaViva = null;
    };
    alvo.addEventListener("pointermove", mover);
    alvo.addEventListener("pointerup", soltar);
    alvo.addEventListener("pointercancel", soltar);
  }
  // a vista nova chegou do motor: a viva sai (o desenho já é o do texto)
  $effect(() => {
    const g = resultado?.grafico as { vista?: [number, number] } | undefined;
    if (vistaViva && g?.vista && textoDaVista(vistaDe(g)) === textoDaVista(vistaViva)) vistaViva = null;
  });

  let caixa: HTMLDivElement;
  // as coordenadas do gráfico com o mouse (leituraGrafico.ts); o desenho tem 480 × 320 e a folha pode estar ampliada
  let leitura: { l: Leitura; esquerda: number; topo: number } | null = $state(null);
  function lerCoordenadas(e: PointerEvent) {
    const svg = regiao.tipo === "grafico" && !e.buttons && resultado?.grafico ? caixa.querySelector(".grafico > svg") : null;
    if (!svg) { leitura = null; return; }
    const r = svg.getBoundingClientRect(), c = caixa.getBoundingClientRect(), k = r.width / 480;
    const l = k > 0 ? lerNoGrafico(resultado!.grafico, (e.clientX - r.left) / k, (e.clientY - r.top) / k) : null;
    leitura = l && { l, esquerda: (r.left - c.left) / k - caixa.clientLeft, topo: (r.top - c.top) / k - caixa.clientTop };
  }
  $effect(() => { void resultado?.grafico; void editando; leitura = null; });
  // falta para a 1.0: o quadro do painel do gráfico abre do lado que cabe na área visível (painelGrafico.ts)
  let painel: HTMLDivElement | undefined = $state();
  let ladoPainel: LadoDoPainel = $state("abaixo");
  $effect(() => {
    if (!editando || !painel) { ladoPainel = "abaixo"; return; }
    const el = painel;
    tick().then(() => {
      const g = caixa.getBoundingClientRect();
      const pg = caixa.closest(".pagina")?.getBoundingClientRect() ?? { top: 0, bottom: window.innerHeight };
      ladoPainel = ladoDoPainel(g, areaVisivel(pg, window.innerHeight), el.getBoundingClientRect().height);
      tick().then(() => el.scrollIntoView?.({ block: "nearest", inline: "nearest" }));
    });
  });
  let campo: MathField | undefined = $state();
  let texto: HTMLTextAreaElement | undefined = $state();
  let caixaTexto: HTMLDivElement | undefined = $state();

  onMount(() => {
    const obs = new ResizeObserver(() => {
      const r = caixa.getBoundingClientRect();
      const k = pxPorMm();
      if (k > 0) medida(regiao.id, r.width / k, r.height / k, regiao.tipo !== "grafico" || editando);
    });
    obs.observe(caixa);
    return () => obs.disconnect();
  });

  /** Entrar na edição: o foco vai para o editor da região (e, se veio de uma tecla no ponto, ela entra). */
  async function focarEditor() {
    const fila = teclaInicial, idDaEntrada = regiao.id;
    await tick();
    if (fila !== teclaInicial || regiao.id !== idDaEntrada) return;
    if (campo) {
      // o editor recém-criado pode ainda não aceitar o foco: tenta por alguns quadros (as teclas esperam na folha)
      for (let k = 0; k < 30; k++) {
        if (fila !== teclaInicial || regiao.id !== idDaEntrada) return;
        if (!editando) break; // a edição acabou antes (clique em outro lugar): as teclas guardadas ainda entram
        const mf0 = campo.getMathField();
        if (!mf0 || document.activeElement !== mf0) campo.focus();
        if (mf0 && document.activeElement === mf0) break;
        await new Promise((ok) => setTimeout(ok, 15)); // não rAF: em janela escondida ele para
      }
      if (fila !== teclaInicial || regiao.id !== idDaEntrada) return;
      const mf = campo.getMathField();
      // Abrir uma fórmula sem digitar não gera input nem uma etapa de Desfazer.
      if (fila && !fila.passos.length) consumiu?.(idDaEntrada, null);
      if (fila?.passos.length && mf) {
        // Enter ("\n") ou Esc ("\u001b") digitados antes de a fórmula abrir: o que vem antes entra aqui; a folha
        // cuida do resto (Enter: fórmula nova embaixo; Esc: sai da edição)
        // (prova no PC, : um Ctrl+M rápido também espera na fila e abre o quadro da matriz aqui)
        const { agora, matriz, resto } = partirFila(fila.passos);
        // pela mesma regra das teclas de verdade (teclasFormula.ts): `R.1:4.7` vira R₁ := 4,7
        if (agora.length) campo.digitar(agora);
        // o executeCommand não dispara o "input" do editor: avisa como digitação (guarda e abre o autocompletar)
        if (editando && agora.length) mf.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
        if (matriz && editando) campo.abrirMatriz();
        consumiu?.(regiao.id, resto);
      }
      if (!editando && document.activeElement === mf) mf.blur();
      if (inserirAoAbrir && mf && inserirAoAbrir.latex === PEDIR_MATRIZ) {
        if (inserirAoAbrir.fim) mf.executeCommand("moveToMathfieldEnd");
        campo.abrirMatriz(); // o quadro de linhas e colunas, já dentro da fórmula
        inseriu?.(regiao.id);
      } else if (inserirAoAbrir && mf) {
        if (inserirAoAbrir.fim) mf.executeCommand("moveToMathfieldEnd");
        mf.executeCommand(["insert", inserirAoAbrir.latex, { selectionMode: "placeholder" }]);
        mf.focus();
        mf.dispatchEvent(new Event("input", { bubbles: true, composed: true })); // guarda a mudança
        inseriu?.(regiao.id);
      }
    } else if (campoCru) campoCru.focus();
    else if (titulo) { titulo.focus(); titulo.select(); }
    else if (texto) texto.focus();
    else (caixaTexto?.querySelector("[contenteditable]") as HTMLElement | null)?.focus();
  }

  $effect(() => { if (editando) untrack(() => focarEditor()); });

  // o editor do valor fica montado também fora da edição, como o da fórmula: o MathLive avisa a última tecla depois do Enter
  const emPartes = $derived.by(() => {
    const p = campoAluno ? partes(regiao.conteudo) : null;
    return p && unidadeDentro ? comUnidadeDentro(p) : p;
  });
  // o texto que não serviu continua à vista, com o motivo, e a conta fica sem número até a correção
  let recusado: { texto: string; motivo: string; conteudo: string; volta: number } | null = $state(null);
  const aCorrigir = $derived(recusado?.conteudo === regiao.conteudo && recusado.volta === voltas ? recusado : null);
  function escreveuNoCampo(e: { latex: string; montadaDe?: string }) {
    const r = mudouCampo?.(regiao.id, e.latex, e.montadaDe);
    if (r) recusado = r.motivo ? { texto: e.latex, motivo: r.motivo, conteudo: r.conteudo, volta: voltas } : null;
  }
  const letras = $derived(regiao.tipo === "formula" ? textoCru(regiao.conteudo) : null);
  let campoCru: HTMLInputElement | undefined = $state();
  // corrigido, o texto vira fórmula ao sair do campo. Entra como a normalização do editor: sem passo novo no Desfazer
  $effect(() => {
    const lido = resultado?.lido;
    if (!editando && lido && letras !== null && lido.de === regiao.conteudo) untrack(() => mudou(regiao.id, lido.latex, regiao.conteudo));
  });
  const resumo = $derived(regiao.tipo === "formula" && dados === "recolhidos" && !editando ? resumoDosDados(regiao.conteudo) : null);
  const desenho = $derived(regiao.tipo === "formula" && !desligada ? desenhoDoResultado(resultado, regiao.conteudo, tabelaToda, pedaco?.fatia ?? null)
    : { latex: null, escondidas: 0 });
  const substituicao = $derived(regiao.tipo === "formula" && !desligada && !pedaco?.continuacao ? partesDaSubstituicao(resultado) : null);

  /** a pergunta ainda não tem unidade de resposta escrita depois do "=". */
  const semUnidade = $derived(regiao.tipo === "formula" && resultado?.tipo === "pergunta"
    && !/=\s*\\left\\lbrack/.test(regiao.conteudo));

  function porUnidade() {
    const mf = campo?.getMathField();
    if (!mf) return;
    mf.executeCommand("moveToMathfieldEnd");
    mf.executeCommand(["insert", "\\left\\lbrack \\mathrm{#?}\\right\\rbrack "]);
    mf.focus();
  }
</script>

<div class="regiao" class:selecionada class:editando class:desligada class:de-quebra={regiao.tipo === "quebra"} class:de-secao={regiao.tipo === "secao"} class:presa bind:this={caixa} data-id={regiao.id}
  style="left: {regiao.x + deslocamento[0]}mm; top: {regiao.y + deslocamento[1]}mm; --cursor-arrastar: {CURSOR_ARRASTAR};"
  onpointermove={lerCoordenadas} onpointerleave={() => (leitura = null)}
  onfocusout={(e) => { if (!caixa.contains(e.relatedTarget as Node)) saiu(regiao.id); }}>
  {#if regiao.tipo === "formula"}
    <span class="linha-formula">
      {#if pedaco?.continuacao}
        <!-- no papel, a continuação da tabela longa: a fórmula fica invisível, só para a tabela sair na mesma coluna -->
        <span class="so-lugar" aria-hidden="true"><MathField latex={regiao.conteudo} /></span>
      {:else if emPartes && campoAluno?.tipo === "lista"}
        <MathField latex={emPartes.nome} />
        <select class="campo-lista" aria-label="Escolha uma opção" value={emPartes.valor ? campoAluno.escolha ?? "" : ""} onpointerdown={(e) => e.stopPropagation()}
          onchange={(e) => { const s = e.target as HTMLSelectElement; escolherOpcao?.(regiao.id, s.value || null); s.blur(); }}>
          <option value="">escolha</option>{#each campoAluno.opcoes as o (o.nome)}<option value={o.nome}>{o.nome}</option>{/each}</select>
        {#if emPartes.valor}<MathField latex={emPartes.valor + emPartes.unidade} />{/if}
      {:else if emPartes}
        <MathField latex={emPartes.nome} />
        <span class="campo-livre" class:vazio={!emPartes.valor} class:recusado={aCorrigir}>
          <MathField bind:this={campo} editable={true} latex={aCorrigir?.texto ?? emPartes.valor} enter={() => enter(regiao.id)}
            {voltas} update={escreveuNoCampo} />
        </span>
        {#if emPartes.unidade}<MathField latex={emPartes.unidade} />{/if}
      {:else if letras !== null}
        <!-- o texto que o motor não lê (textoCru.ts): um campo de letras, e não o editor de fórmulas -->
        <input class="texto-cru" bind:this={campoCru} value={letras} readonly={!editando} spellcheck="false" autocomplete="off" aria-label="Texto da fórmula" size={Math.max(6, letras.length + 1)}
          oninput={(e) => mudou(regiao.id, cru((e.target as HTMLInputElement).value))} onblur={() => { if (letras !== null && !letras.trim()) mudou(regiao.id, ""); }}
          onkeydown={(e) => { if (e.key === "Enter") { e.preventDefault(); enter(regiao.id); } }} />
      {:else if resumo}
        <MathField latex={resumo.latex} />
      {:else}
      <MathField bind:this={campo} editable={true} latex={regiao.conteudo} {voltas}
        update={(e) => mudou(regiao.id, e.latex, e.montadaDe)} enter={() => enter(regiao.id)} />
      {/if}
      {#if dados && !editando && (resumo || dados === "abertos")}
        <button class="mostrar-tudo dos-dados" onmousedown={(e) => e.preventDefault()} onpointerdown={(e) => e.stopPropagation()}
          onclick={() => alternarDados?.(regiao.id)}
          title={resumo ? "Mostrar todos os valores" : "Mostrar só os três primeiros valores e o último"}>{resumo ? textoDoResumo(resumo.escondidas) : "mostrar menos"}</button>
        {#if resumo}<span class="so-papel">{textoDoResumo(resumo.escondidas)}</span>{/if}
      {/if}
      {#if substituicao}
        <!-- a mesma conta com os valores no lugar das variáveis, na mesma fonte, antes do resultado -->
        <span class="substituicao"><MathField latex={substituicao.meio} /></span>
        <span class="resultado"><MathField latex={substituicao.valor} /></span>
      {:else if desenho.latex}
        <!-- matriz, tabela da faixa, complexo, ±, → e texto (folha/resultado.ts) -->
        <span class="resultado" class:tabela={!!resultado?.tabela}><MathField latex={desenho.latex} />
          {#if desenho.escondidas > 0 || tabelaToda}
            <button class="mostrar-tudo" onmousedown={(e) => e.preventDefault()} onpointerdown={(e) => e.stopPropagation()}
              onclick={() => alternarTabela?.(regiao.id)}
              title={tabelaToda ? "Mostrar só as primeiras 50 linhas" : "Mostrar todas as linhas da tabela"}>{tabelaToda
                ? "mostrar menos" : `mostrar tudo (${textoDasEscondidas(desenho.escondidas)})`}</button>
            {#if desenho.escondidas > 0}<span class="so-papel">{textoDasEscondidas(desenho.escondidas)}</span>{/if}
          {/if}
        </span>
      {/if}
      {#if editando && semUnidade}
        <button class="lugar-unidade" title="Escrever a unidade da resposta" onmousedown={(e) => e.preventDefault()}
          onclick={porUnidade}>unidade</button>
      {/if}
    </span>
    {#if resultado?.selo}
      <span class="selo-calculo" class:conferido={resultado.selo === "conferido"}>{resultado.selo}</span>
    {/if}
    {#if regiao.legenda}<span class="legenda">{regiao.legenda}</span>{/if}
    {#if aCorrigir}<span class="nota nota-do-campo" role="status">{aCorrigir.motivo}</span>
    {:else if aviso(resultado)}<span class="nota" class:informativa={soInformativo(resultado)}>{aviso(resultado)}</span>{/if}
    {#if marcaDeConstantes(resultado)}<span class="constante" title={marcaDeConstantes(resultado)}>◆</span>{/if}
  {:else if regiao.tipo === "quebra"}
    <!-- quebra de página manual; discreta na tela e fora do papel (o que vem abaixo começa na página seguinte) -->
    <div class="quebra" style="width: {regiao.w}mm" title="Quebra de página: o que vem abaixo começa na página seguinte (Delete apaga)">
      <span>quebra de página</span>
    </div>
  {:else if regiao.tipo === "secao"}
    <!-- a linha da seção. A seta recolhe e expande; clique duplo no título edita; o colchete marca a faixa aberta -->
    <div class="secao" style="width: {regiao.w}mm">
      <button class="seta" title={regiao.fechada ? "Abrir a seção" : "Fechar a seção"} aria-expanded={!regiao.fechada}
        aria-label={regiao.fechada ? "Abrir a seção" : "Fechar a seção"}
        onpointerdown={(e) => e.stopPropagation()} onclick={() => alternar?.(regiao.id)}>
        <Icone nome={regiao.fechada ? "seta-fechada" : "seta-aberta"} tamanho={14} /></button>
      {#if editando && !regiao.trancada}
        <input class="titulo" bind:this={titulo} value={regiao.conteudo} maxlength="200" aria-label="Título da seção"
          onchange={(e) => renomear?.(regiao.id, (e.target as HTMLInputElement).value)}
          onkeydown={(e) => { if (e.key === "Enter") { e.preventDefault(); (e.target as HTMLInputElement).blur(); } }} />
      {:else}
        <span class="titulo">{regiao.conteudo}</span>
      {/if}
      {#if regiao.trancada}<span class="cadeado" title="Seção trancada: o que está dentro não se edita"><Icone nome="cadeado" tamanho={12} /></span>{/if}
      <span class="linha"></span>
    </div>
    {#if !regiao.fechada && faixa > 0}<div class="colchete" style="height: {faixa}mm"></div>{/if}
  {:else if regiao.tipo === "imagem"}
    <figure class="imagem">
      <img src={urlSegura(regiao.conteudo)} alt={regiao.legenda || "imagem"} draggable="false"
        style="width: {larguraViva ?? regiao.w}mm" />
      <button class="canto" title="Arraste para mudar o tamanho" aria-label="Mudar o tamanho" onpointerdown={canto}></button>
      <figcaption>
        <input placeholder="legenda" readonly={trancada} value={regiao.legenda ?? ""} maxlength="200"
          onchange={(e) => legendou(regiao.id, (e.target as HTMLInputElement).value)} />
      </figcaption>
    </figure>
  {:else if regiao.tipo === "grafico"}
    <div class="grafico">
      {#if resultado?.grafico}
        {#if resultado.grafico.tres_d}
          <!-- em edição, arrastar gira (azimute e elevação) -->
          <div class="giro" class:girando={editando} role="img" aria-label="Gráfico 3D; em edição, arraste para girar"
            title={editando ? "Arraste para girar" : undefined} onpointerdown={girarGrafico}>
            {@html desenharGrafico(vistaViva ? { ...resultado.grafico, vista: vistaViva } : resultado.grafico, 480, 320)}
          </div>
        {:else}
          {@html desenharGrafico(resultado.grafico, 480, 320)}
        {/if}
      {:else}
        <div class="vazio">{aviso(resultado) || "calculando o gráfico…"}</div>
      {/if}
      {#if aviso(resultado) && resultado?.grafico}<span class="nota">{aviso(resultado)}</span>{/if}
      {#if resultado?.selo}<span class="selo-calculo">{resultado.selo}</span>{/if}
      {#if editando}
        <!-- prova no PC: o painel flutua por baixo do gráfico, por cima do que vem abaixo, e não entra
             na medida da região: editar não empurra a região de baixo para a outra página -->
        <div class="painel-grafico" class:acima={ladoPainel === "acima"} bind:this={painel}>
          <EditorGrafico texto={regiao.conteudo} mudar={(novo) => mudou(regiao.id, novo)} {nivel} />
          <textarea bind:this={texto} rows="6" value={regiao.conteudo} spellcheck="false" aria-label="Linhas do gráfico"
            oninput={(e) => mudou(regiao.id, (e.target as HTMLTextAreaElement).value)}></textarea>
        </div>
      {/if}
    </div>
  {:else}
    <div class="texto" bind:this={caixaTexto}>
      <TextoRico {voltas} conteudo={regiao.conteudo} focar={editando} {continuar} mudou={(m) => mudou(regiao.id, m)} resultados={resultadosDoTexto as any} />
    </div>
  {/if}
  {#if leitura}<LeituraGrafico leitura={leitura.l} esquerda={leitura.esquerda} topo={leitura.topo} />{/if}
  {#if !editando}
    <!-- fora da edição, o clique seleciona e arrasta; o clique duplo edita -->
    <div class="capa" role="button" tabindex="-1" aria-label="Selecionar, arrastar; clique duplo edita"
      class:de-campo={trancada && campoAluno?.tipo === "livre"}
      onpointerdown={(e) => { if (trancada && campoAluno?.tipo === "livre") { e.preventDefault(); e.stopPropagation(); entrar(regiao.id); } else alca(e, regiao.id); }} ondblclick={() => entrar(regiao.id, () => campo?.focus())}></div>
  {/if}
</div>

<style>
  .regiao { position: absolute; display: flex; align-items: center; gap: 1mm; padding: 0.5mm 1mm;
    min-height: 6mm; border: 1px solid transparent; border-radius: 2px; }
  /* sem caixa nem fundo. Selecionada: só um tracejado fino em volta; em edição: nada além do cursor */
  .regiao.selecionada { outline: 1px dashed rgba(46, 94, 72, 0.5); outline-offset: 0; }
  .regiao.editando { background: rgba(255, 255, 255, 0.85); }
  .capa { position: absolute; inset: 0; cursor: var(--cursor-arrastar); background: transparent; }
  .capa.de-campo { cursor: text; }
  .texto-cru { font: 4mm Consolas, "Courier New", monospace; color: #7a2e29; background: none; border: none; border-bottom: 1px dashed #b3403a; padding: 0; max-width: 100%; }
  .editando .texto-cru { background: #fff; outline: 1px solid #2e5e48; }
  /* o campo do aluno: a caixa do valor e a lista de opções; no papel, sem a moldura */
  .campo-livre { display: inline-block; min-width: 14mm; min-height: 6mm; padding: 0 1mm; border: 1px solid #7fa391; border-radius: 2px; background: #f2f8f4; }
  .campo-livre.vazio { background: #fff9e6; border-color: #cfae55; }
  .campo-livre.recusado { background: #fdeeee; border-color: #b3403a; }
  .nota-do-campo { color: #a02c26; }
  .campo-lista { position: relative; z-index: 2; align-self: center; font: inherit; font-size: 3.8mm; margin: 0 1.5mm; border: 1px solid #7fa391; border-radius: 2px; background: #f2f8f4; }
  .linha-formula { display: inline-flex; align-items: baseline; }
  .regiao:has(> .selo-calculo:not(.conferido)) { flex-direction: column; align-items: flex-start; gap: .5mm; }
  .regiao:has(> .selo-calculo) .nota { max-width: 92mm; }
  .so-lugar { visibility: hidden; }
  .resultado, .substituicao { margin-left: 0.15em; }
  .resultado.tabela { display: inline-flex; flex-direction: column; align-items: flex-start; align-self: flex-start; }
  .mostrar-tudo { position: relative; z-index: 2; font-size: 2.6mm; color: #2e5e48; background: none; border: 1px dashed #9ab5a6;
    border-radius: 2px; padding: 0 1mm; margin-top: 1mm; cursor: pointer; }
  .mostrar-tudo.dos-dados { align-self: center; margin: 0 0 0 1.5mm; }
  .so-papel { display: none; font-size: 3mm; color: #5a5a55; }
  /* região desligada, em cinza (o cálculo pula ela); sai igual no papel */
  .regiao.desligada { opacity: 0.45; filter: grayscale(1); }
  .lugar-unidade { margin-left: 1.5mm; align-self: center; font-size: 2.6mm; color: #5a6b7d; background: none;
    border: 1px dashed #9aa6b2; border-radius: 2px; padding: 0 1mm; height: 5mm; cursor: pointer; }
  .legenda { color: #5a5a55; font-size: 3.2mm; font-style: italic; margin-left: 2mm; }
  .nota { color: #8a5a1a; font-size: 3mm; }
  .constante { color: #7a8aa0; font-size: 2.5mm; cursor: help; }
  .regiao.de-quebra { padding: 0; min-height: 0; }
  /* a linha da seção, discreta; o colchete à esquerda marca até onde vai a seção aberta */
  .regiao.de-secao { padding: 0; min-height: 0; }
  .secao { height: 7mm; display: flex; align-items: center; gap: 1.5mm; position: relative; }
  .secao .seta { position: relative; z-index: 2; width: 6mm; height: 6mm; padding: 0; display: inline-flex; align-items: center;
    justify-content: center; border: 1px solid transparent; border-radius: 2px; background: none; color: #2e5e48; cursor: pointer; }
  .secao .seta:hover { background: #e7efe9; border-color: #c4d6cb; }
  .secao .titulo { font-size: 4mm; font-weight: 600; color: #2e5e48; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    max-width: 120mm; font-family: inherit; }
  .secao input.titulo { position: relative; z-index: 2; border: 1px solid #c4d6cb; background: white; padding: 0 1mm; }
  .secao .cadeado { color: #7d8894; display: inline-flex; }
  .secao .linha { flex: 1; border-top: 0.3mm solid #c4d6cb; }
  /* prova no PC: o traço ficava em 2,5 mm e cortava a primeira letra da fórmula que começa no mesmo x da
     seção; agora fica fora, à esquerda da seção, e o pé chega só até onde ela começa */
  .colchete { position: absolute; left: -2mm; top: 7mm; width: 1.7mm; border-left: 0.3mm solid #c4d6cb;
    border-bottom: 0.3mm solid #c4d6cb; pointer-events: none; }
  .regiao.presa .capa { cursor: not-allowed; }
  .quebra { height: 4mm; position: relative; }
  .quebra::before { content: ""; position: absolute; left: 0; right: 0; top: 2mm; border-top: 0.3mm dashed #a9b3bd; }
  .quebra span { position: absolute; right: 2mm; top: 0.4mm; font-size: 2.4mm; line-height: 3mm; color: #7d8894;
    background: white; padding: 0 1mm; }
  .imagem { margin: 0; position: relative; display: flex; flex-direction: column; align-items: center; }
  .imagem img { display: block; height: auto; }
  .imagem .canto { position: absolute; right: -1mm; bottom: 6mm; width: 3mm; height: 3mm; padding: 0; border: 1px solid #3d5a7a;
    background: white; cursor: nwse-resize; display: none; }
  .regiao.editando .imagem .canto { display: block; }
  .imagem figcaption input { border: none; background: transparent; text-align: center; font: inherit; font-size: 3mm; width: 100%; }
  .imagem figcaption input:placeholder-shown { opacity: .5; }
  .grafico { display: flex; flex-direction: column; gap: 1mm; }
  .grafico .giro { line-height: 0; }
  .grafico .giro.girando { cursor: grab; touch-action: none; }
  .grafico .giro.girando:active { cursor: grabbing; }
  .grafico .vazio { width: 120mm; height: 60mm; display: flex; align-items: center; justify-content: center; color: #8a8a85;
    border: 1px dashed #c9c9c4; }
  /* fora do fluxo: o ResizeObserver da região mede só o gráfico (a região não cresce com o painel) */
  .painel-grafico { position: absolute; left: 0; top: 100%; z-index: 40; margin-top: 1mm; display: flex; flex-direction: column;
    gap: 1mm; padding: 1.5mm; background: white; border: 1px solid #c9c9c4; border-radius: 2px;
    box-shadow: 0 1mm 4mm rgba(0, 0, 0, .18); }
  /* perto do fim da página ou da janela, o quadro abre por cima do gráfico (painelGrafico.ts) */
  .painel-grafico.acima { top: auto; bottom: 100%; margin-top: 0; margin-bottom: 1mm; }
  .grafico textarea { font-family: Consolas, monospace; font-size: 3mm; width: 120mm; }
  textarea { font: inherit; border: 1px solid #d6d6d0; resize: vertical; background: white; min-width: 55mm; }
  @media print {
    .regiao[style*="--escala-papel:"] {
      zoom: var(--escala-papel);
      left: calc(var(--papel-x) / var(--escala-papel)) !important;
      top: calc(var(--papel-y) / var(--escala-papel)) !important;
    }
    .regiao, .regiao.selecionada, .regiao.editando { border-color: transparent !important; background: none !important;
      outline: none !important; }
    .capa, .lugar-unidade, .constante, .imagem .canto, .mostrar-tudo, .painel-grafico { display: none !important; }
    .campo-livre { border: none; border-bottom: 0.3mm solid #1d1d1b; border-radius: 0; background: none; }
    .campo-lista { appearance: none; border: none; background: none; }
    .so-papel { display: block; }
    .regiao.de-quebra { display: none !important; }
    .secao .seta { border-color: transparent !important; background: none !important; }
    .secao .cadeado { display: none; }
    .imagem figcaption input:placeholder-shown { display: none; }
  }
</style>
