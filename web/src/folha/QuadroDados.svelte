<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  Quadro "Tabela de dados": abrir um CSV ou colar as células da planilha, conferir a leitura e inserir como vetores ou matriz, com
  o ajuste de uma curva se a pessoa quiser (ajusteNaFolha.ts).
  A leitura e as regras moram em tabelaDados.ts; aqui fica só a tela. Nada sai do computador.
-->
<script lang="ts">
  import { onMount } from "svelte";
  import { decodificar, lerTabela, montarSaida, nomeDoSeparador, nomeLatex, unidadeParaMatriz, type Decimal, type Escolhas, type Leitura,
    type FormulaDeDados } from "./tabelaDados";
  import { MODELOS, conferirAjuste, type Modelo, type Serie } from "./ajusteNaFolha";
  import { escolherParaAbrir, lerDa } from "./caixaArquivo";
  import type { EstadoDoCatalogo } from "./catalogoDoMotor";
  import { textoDoErro } from "../erroSistema";
  import NOMES from "../nomes.json";

  let { textoInicial = "", unidades, estadoDasUnidades, pedirUnidades, existentes, inserir, fechar }: {
    textoInicial?: string;
    unidades: ReadonlySet<string>; estadoDasUnidades: EstadoDoCatalogo; // sem o catálogo do motor não há leitura: unidade nenhuma entra sem conferir
    pedirUnidades: () => void;
    existentes: (nomesLatex: string[]) => string[];
    inserir: (formulas: FormulaDeDados[], ajuste: { modelo: Modelo; x: Serie; y: Serie } | null) => void;
    fechar: () => void;
  } = $props();

  const FUNCOES: ReadonlySet<string> = new Set(NOMES.funcoes);
  const A_VISTA = 8;
  let texto = $state((() => textoInicial)());
  let origem = $state("");           // o arquivo aberto e a codificação dele
  let erroDoArquivo = $state("");
  let escolhas: Escolhas = $state({});
  let de = $state(""), ate = $state("");
  let usadas: (boolean | undefined)[] = $state([]);
  let nomes: (string | undefined)[] = $state([]), unidadesDadas: (string | undefined)[] = $state([]); // o que a pessoa mudou; o resto segue o título
  let como: "vetores" | "matriz" = $state("vetores");
  let nomeDaMatriz = $state("M"), unidadeEscolhida: string | undefined = $state(); // da matriz: o que a pessoa escreveu; sem isso, a das colunas
  let pular = $state(false);
  let modelo: Modelo | "" = $state(""), qualX = $state(0), qualY = $state(1); // o ajuste: as posições entre as colunas em uso
  let caixa: HTMLTextAreaElement | undefined = $state();

  onMount(() => { caixa?.focus(); if (estadoDasUnidades === "falhou") pedirUnidades(); });

  const linhaDe = (t: string): number | undefined => (/^\d{1,7}$/.test(t.trim()) && Number(t) > 0 ? Number(t) : undefined);
  const leitura: { l: Leitura | null; erro: string } = $derived.by(() => {
    if (estadoDasUnidades !== "pronto" || !texto.trim()) return { l: null, erro: "" };
    try {
      const d = linhaDe(de), a = linhaDe(ate);
      return { l: lerTabela(texto, { ...escolhas, ...(d ? { de: d } : {}), ...(a ? { ate: a } : {}) }, usadas, unidades), erro: "" };
    } catch (e) { return { l: null, erro: e instanceof Error ? e.message : String(e) }; }
  });
  const l = $derived(leitura.l);
  const colunas = $derived(l?.colunas.map((c, k) => ({ usar: c.usar, nome: (nomes[k] ?? c.nome).trim(),
    unidade: (unidadesDadas[k] ?? c.unidade).trim() })) ?? []);
  const daMatriz = $derived(unidadeParaMatriz(colunas)), unidadeDaMatriz = $derived(unidadeEscolhida ?? daMatriz.unidade);
  const saida = $derived(l ? montarSaida(l, { como, colunas, nomeDaMatriz: nomeDaMatriz.trim(), unidadeDaMatriz: unidadeDaMatriz.trim(), pularRuins: pular, funcoes: FUNCOES }) : null);
  const podeAjustar = $derived(!!saida && !saida.recusa && como === "vetores" && saida.formulas.length >= 2);
  const ajuste = $derived.by(() => {
    if (!podeAjustar || !modelo) return null;
    const x = saida!.formulas[qualX] ?? saida!.formulas[0], y = saida!.formulas[qualY] ?? saida!.formulas[1];
    return { modelo, x, y, ...conferirAjuste(modelo, x, y) };
  });
  const repetidos = $derived(saida && !saida.recusa ? existentes(saida.formulas.map((f) => nomeLatex(f.nome))).length : 0);

  function trocarTexto(novo: string, deOnde: string) {
    texto = novo; origem = deOnde; erroDoArquivo = "";
    escolhas = {}; usadas = []; modelo = ""; qualX = 0; qualY = 1; nomes = []; unidadesDadas = []; unidadeEscolhida = undefined; pular = false; de = ""; ate = "";
  }
  async function abrirArquivo() {
    try {
      const alca = await escolherParaAbrir("tabela");
      if (!alca) return;
      const { nome, bytes } = await lerDa(alca);
      const lido = decodificar(bytes);
      trocarTexto(lido.texto, `${nome} (${lido.codificacao})`);
    } catch (e) { erroDoArquivo = e instanceof Error && e.name === "TabelaRecusada" ? e.message : `Não consegui abrir o arquivo: ${textoDoErro(e)}`; }
  }
  function responder(sobre: string, valor: string) {
    if (sobre === "separador") escolhas = { ...escolhas, separador: valor as any };
    else if (sobre === "decimal") escolhas = { ...escolhas, decimal: valor as Decimal };
    else escolhas = { ...escolhas, [sobre]: valor === "sim" }; // titulos, unidade e total
  }
</script>

<svelte:window onkeydown={(e) => { if (e.key === "Escape") { e.preventDefault(); fechar(); } }} />

<div class="fundo" role="presentation">
  <div class="caixa" role="dialog" tabindex="-1" aria-label="Tabela de dados">
    <h2>Tabela de dados</h2>
    <p class="dica">Copie as células na planilha e cole aqui, ou abra um arquivo CSV. Nada sai do computador.</p>
    <div class="linha"><button onclick={abrirArquivo}>Abrir arquivo CSV…</button>
      {#if origem}<span class="dica">{origem}</span>{/if}</div>
    <textarea bind:this={caixa} rows="4" spellcheck="false" aria-label="Células coladas da planilha" value={texto}
      oninput={(e) => trocarTexto((e.target as HTMLTextAreaElement).value, "")}></textarea>
    {#if estadoDasUnidades === "carregando"}<p class="aviso esperando" role="status">Carregando as unidades. A tabela aparece em seguida.</p>
    {:else if estadoDasUnidades === "falhou"}<p class="erro" role="alert">Não consegui carregar as unidades, e sem elas o programa não confere a tabela. <button onclick={pedirUnidades}>Tentar de novo</button></p>{/if}
    {#if erroDoArquivo}<p class="erro" role="alert">{erroDoArquivo}</p>{/if}
    {#if leitura.erro}<p class="erro" role="alert">{leitura.erro}</p>{/if}
    {#if l}
      {#each l.perguntas as p (p.sobre)}
        <fieldset class="pergunta"><legend>{p.texto}</legend>
          {#each p.opcoes as o (o.valor)}<label><input type="radio" name={`pergunta-${p.sobre}`} onchange={() => responder(p.sobre, o.valor)} /> {o.rotulo}</label>{/each}
        </fieldset>
      {/each}
      <div class="linha escolhas">
        <label>Entre as colunas
          <select value={escolhas.separador ?? ""} onchange={(e) => { const v = (e.target as HTMLSelectElement).value; escolhas = { ...escolhas, separador: (v || undefined) as any }; usadas = []; }}>
            <option value="">automático: {nomeDoSeparador(l.separador)}</option><option value={"\t"}>tabulação</option><option value=";">ponto e vírgula</option>
            <option value=",">vírgula</option><option value=" ">espaço</option><option value="nenhum">uma coluna só</option></select></label>
        <label>Decimal
          <select value={escolhas.decimal ?? ""} onchange={(e) => { escolhas = { ...escolhas, decimal: ((e.target as HTMLSelectElement).value || undefined) as Decimal | undefined }; }}>
            <option value="">automático{l.decimal && !escolhas.decimal ? (l.decimal === "," ? ": vírgula" : ": ponto") : ""}</option><option value=",">vírgula (2,5)</option><option value=".">ponto (2.5)</option></select></label>
        <label><input type="checkbox" checked={l.titulos} onchange={(e) => { escolhas = { ...escolhas, titulos: (e.target as HTMLInputElement).checked }; }} /> A primeira linha é título</label>
        <label>Linhas de <input class="curta" bind:value={de} inputmode="numeric" placeholder="1" /> até <input class="curta" bind:value={ate} inputmode="numeric" placeholder="fim" /></label>
      </div>
      <div class="tabela"><table>
        <thead>
          <tr><th></th>{#each colunas as c, k (k)}<th><label><input type="checkbox" checked={c.usar} aria-label={`Usar a coluna ${k + 1}`}
            onchange={(e) => { const n = l.colunas.map((q, i) => usadas[i] ?? q.usar); n[k] = (e.target as HTMLInputElement).checked; usadas = n; }} /> {l.colunas[k].titulo || `coluna ${k + 1}`}</label></th>{/each}</tr>
          {#if como === "vetores"}
            <tr><th>nome</th>{#each colunas as c, k (k)}<th><input value={c.nome} disabled={!c.usar} aria-label={`Nome da coluna ${k + 1}`} oninput={(e) => { nomes[k] = (e.target as HTMLInputElement).value; }} /></th>{/each}</tr>
            <tr><th>unidade</th>{#each colunas as c, k (k)}<th><input value={c.unidade} disabled={!c.usar} placeholder="sem" aria-label={`Unidade da coluna ${k + 1}`} oninput={(e) => { unidadesDadas[k] = (e.target as HTMLInputElement).value; }} /></th>{/each}</tr>
          {/if}
        </thead>
        <tbody>
          {#each l.linhas.slice(0, A_VISTA) as r (r.linha)}
            <tr><th title="linha do arquivo">{r.linha}</th>{#each r.celulas as c, k (k)}<td class:fora={!colunas[k]?.usar} class:ruim={colunas[k]?.usar && !!c.motivo} title={c.motivo ?? c.texto}>{l.perguntas.some((p) => p.sobre === "decimal") ? c.texto : c.numero ?? (c.texto || "vazia")}</td>{/each}</tr>
          {/each}
        </tbody></table></div>
      <p class="dica">{l.linhas.length} {l.linhas.length === 1 ? "linha" : "linhas"} de dados{l.linhas.length > A_VISTA ? `; aqui aparecem as ${A_VISTA} primeiras` : ""}. O número da esquerda é a linha do arquivo.</p>
      {#each l.avisos as a (a)}<p class="aviso">{a}</p>{/each}
      {#if saida?.problemas.length}
        <label class="pular"><input type="checkbox" bind:checked={pular} /> Pular as linhas em que uma célula não é número</label>
        {#if pular && saida.puladas.length}<p class="aviso">{saida.puladas.length === 1 ? "1 linha pulada" : `${saida.puladas.length} linhas puladas`}: {saida.puladas.slice(0, 12).join(", ")}{saida.puladas.length > 12 ? "…" : ""}.</p>{/if}
      {/if}
      <div class="linha">
        <label><input type="radio" name="como" value="vetores" bind:group={como} /> Um vetor por coluna</label>
        <label><input type="radio" name="como" value="matriz" bind:group={como} /> Uma matriz só</label>
        {#if como === "matriz"}<label>nome <input class="curta" bind:value={nomeDaMatriz} /></label><label>unidade <input class="curta" value={unidadeDaMatriz} placeholder="sem" oninput={(e) => { unidadeEscolhida = (e.target as HTMLInputElement).value; }} /></label>{/if}
      </div>
      {#if como === "matriz" && daMatriz.aviso && !unidadeDaMatriz.trim()}<p class="aviso">{daMatriz.aviso}</p>{/if}
      {#if podeAjustar}
        <div class="linha">
          <label>Ajustar uma curva <select bind:value={modelo}><option value="">não</option>{#each MODELOS as m (m.id)}<option value={m.id}>{m.rotulo}</option>{/each}</select></label>
          {#if modelo}
            <label>x <select bind:value={qualX}>{#each saida!.formulas as f, k (k)}<option value={k}>{f.nome}</option>{/each}</select></label>
            <label>y <select bind:value={qualY}>{#each saida!.formulas as f, k (k)}<option value={k}>{f.nome}</option>{/each}</select></label>
          {/if}
        </div>
        {#if ajuste?.recusa}<p class="erro" role="status">{ajuste.recusa}</p>
        {:else if ajuste}<p class="dica">Entram na folha os coeficientes, o R² e o gráfico com os pontos e a curva.{#if modelo === "exponencial"} O ajuste é a reta de ln(y), como nas planilhas: o R² é o dessa reta, e não o da curva.{/if}</p>{/if}
        {#if ajuste?.aviso}<p class="aviso">{ajuste.aviso}</p>{/if}
      {/if}
      {#if saida?.recusa}<p class="erro" role="status">{saida.recusa}</p>
      {:else if repetidos}<p class="aviso">{repetidos === 1 ? "Um dos nomes já existe" : "Alguns nomes já existem"} na folha. Abaixo deste ponto vale o valor novo.</p>{/if}
    {/if}
    <div class="acoes">
      <button class="principal" disabled={!saida || !!saida.recusa || !!ajuste?.recusa}
        onclick={() => { if (saida && !saida.recusa && !ajuste?.recusa) inserir(saida.formulas, ajuste ? { modelo: ajuste.modelo, x: ajuste.x, y: ajuste.y } : null); }}>Inserir na folha</button>
      <button onclick={fechar}>Cancelar</button>
    </div>
  </div>
</div>

<style>
  .fundo { position: fixed; inset: 0; background: rgba(0, 0, 0, .25); z-index: 50; display: flex; align-items: flex-start; justify-content: center; padding-top: 5vh; }
  .caixa { background: white; border-radius: 6px; padding: 1rem 1.4rem; width: min(46rem, 94vw); max-height: 88vh; overflow-y: auto; box-sizing: border-box;
    box-shadow: 0 2mm 6mm rgba(0, 0, 0, .25); font-size: .9rem; }
  h2 { font-size: 1.1rem; margin: 0 0 .3rem; }
  p { margin: .3rem 0; }
  .dica { color: #5a5a55; font-size: .82rem; }
  .linha { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem 1rem; margin: .4rem 0; }
  label { display: inline-flex; align-items: center; gap: .3rem; }
  textarea { width: 100%; box-sizing: border-box; font: .82rem Consolas, monospace; resize: vertical; white-space: pre; }
  .curta { width: 4.5rem; font: inherit; }
  .pergunta { background: #fff6dc; border: 1px solid #e3c977; border-radius: 4px; display: flex; flex-direction: column; gap: .2rem; margin: .4rem 0; }
  .pergunta legend { font-weight: 600; background: #fff6dc; padding: 0 .3rem; }
  .tabela { overflow-x: auto; margin: .4rem 0; }
  table { border-collapse: collapse; }
  td, th { border: 1px solid #d9ddd9; padding: .1rem .5rem; text-align: right; font-weight: normal; white-space: nowrap; }
  thead th { text-align: left; background: #f7f7f4; }
  tbody th { color: #7a7a75; font-size: .78rem; }
  td { font-family: "Cambria Math", Cambria, serif; }
  td.fora { color: #a9a9a4; }
  td.ruim { background: #fdecea; color: #8a2318; }
  thead input:not([type="checkbox"]) { width: 6rem; font: inherit; }
  .aviso { color: #6b4e0a; font-size: .85rem; }
  .erro { color: #8a2318; }
  .acoes { display: flex; gap: .5rem; justify-content: flex-end; margin-top: .6rem; }
  button { font: inherit; padding: .2rem .8rem; }
  .principal { background: #2e5e48; color: white; border: 1px solid #2e5e48; border-radius: 3px; }
  .principal:disabled { opacity: .45; }
</style>
