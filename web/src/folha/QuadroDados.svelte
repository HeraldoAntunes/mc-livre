<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  Quadro "Tabela de dados": abrir um CSV ou uma planilha do Excel (.xlsx), ou colar as células da planilha, conferir a leitura e inserir como vetores ou matriz, com
  o ajuste de uma curva se a pessoa quiser (ajusteNaFolha.ts).
  A leitura e as regras moram em tabelaDados.ts; aqui fica só a tela. Nada sai do computador.
-->
<script lang="ts">
  import { t } from "../textos.ts";
  import { numeroEscrito } from "../naTela.ts";
  import { onMount } from "svelte";
  import { decodificar, lerTabela, montarSaida, nomeDoSeparador, nomeLatex, unidadeParaMatriz, type Decimal, type Escolhas, type Leitura,
    type FormulaDeDados } from "./tabelaDados";
  import { MODELOS, conferirAjuste, type Modelo, type Serie } from "./ajusteNaFolha";
  import { abrirPlanilha, type Planilha, type TabelaDaAba } from "./planilhaXlsx";
  import { lerFaixa, recortar, faixaInteira, letraDaColuna, numeroDaColuna } from "./faixaPlanilha";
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
  // a planilha do Excel aberta: a aba, a faixa e o que o leitor estranhou. O texto da aba passa pela mesma leitura do que se cola
  let planilha: Planilha | null = $state.raw(null), aba = $state(0), faixa = $state(""), semEscondidas = $state(false);
  let lida: TabelaDaAba | null = $state.raw(null), erroDaAba = $state(""), abrindo = $state(false), pedido = 0;

  onMount(() => { caixa?.focus(); if (estadoDasUnidades === "falhou") pedirUnidades(); });

  const recorte: { texto: string; primeiraColuna: string; escolhas: Escolhas; erro: string } = $derived.by(() => {
    const nada = { texto: "", primeiraColuna: "", escolhas: {}, erro: "" };
    if (!planilha) return { ...nada, texto };
    if (lida?.texto == null) return nada;
    try {
      const r = recortar(lida.texto, lida.primeiraColuna, lerFaixa(faixa));
      return { texto: r.texto, primeiraColuna: r.primeiraColuna, escolhas: { ...lida.escolhas, separador: r.colunas > 1 ? "\t" : "nenhum" }, erro: "" };
    } catch (e) { return { ...nada, erro: e instanceof Error ? e.message : String(e) }; }
  });
  const linhaDe = (t: string): number | undefined => (/^\d{1,7}$/.test(t.trim()) && Number(t) > 0 ? Number(t) : undefined);
  // um limite que não se lê não pode ser ignorado: a tabela inteira entraria no lugar do pedaço pedido
  const linhaRuim = $derived([de, ate].find((t) => t.trim() !== "" && linhaDe(t) === undefined)?.trim() ?? null);
  const leitura: { l: Leitura | null; erro: string } = $derived.by(() => {
    if (recorte.erro) return { l: null, erro: recorte.erro };
    if (estadoDasUnidades !== "pronto" || !recorte.texto.trim()) return { l: null, erro: "" };
    try {
      const d = linhaDe(de), a = linhaDe(ate);
      return { l: lerTabela(recorte.texto, { ...escolhas, ...recorte.escolhas, ...(d ? { de: d } : {}), ...(a ? { ate: a } : {}) }, usadas, unidades), erro: "" };
    } catch (e) { return { l: null, erro: e instanceof Error ? e.message : String(e) }; }
  });
  const l = $derived(leitura.l);
  const colunas = $derived(l?.colunas.map((c, k) => ({ usar: c.usar, nome: (nomes[k] ?? c.nome).trim(),
    unidade: (unidadesDadas[k] ?? c.unidade).trim() })) ?? []);
  const daMatriz = $derived(unidadeParaMatriz(colunas)), unidadeDaMatriz = $derived(unidadeEscolhida ?? daMatriz.unidade);
  const saida = $derived(l ? montarSaida(l, { como, colunas, nomeDaMatriz: nomeDaMatriz.trim(), unidadeDaMatriz: unidadeDaMatriz.trim(), pularRuins: pular, funcoes: FUNCOES, unidades }) : null);
  const podeAjustar = $derived(!!saida && !saida.recusa && como === "vetores" && saida.formulas.length >= 2);
  const ajuste = $derived.by(() => {
    if (!podeAjustar || !modelo) return null;
    const x = saida!.formulas[qualX] ?? saida!.formulas[0], y = saida!.formulas[qualY] ?? saida!.formulas[1];
    return { modelo, x, y, ...conferirAjuste(modelo, x, y) };
  });
  const repetidos = $derived(saida && !saida.recusa ? existentes(saida.formulas.map((f) => nomeLatex(f.nome))).length : 0);

  function trocarTexto(novo: string, deOnde: string) {
    texto = novo; origem = deOnde; erroDoArquivo = ""; planilha = null; lida = null; erroDaAba = ""; pedido++;
    esquecerRespostas();
  }
  function esquecerRespostas() {
    escolhas = {}; usadas = []; modelo = ""; qualX = 0; qualY = 1; nomes = []; unidadesDadas = []; unidadeEscolhida = undefined; pular = false; de = ""; ate = "";
  }
  async function abrirArquivo() {
    try {
      const alca = await escolherParaAbrir("tabela");
      if (!alca) return;
      const { nome, bytes } = await lerDa(alca);
      if (/\.(xlsx|xlsm|xlsb|xls|ods)$/i.test(nome) || (bytes[0] === 0x50 && bytes[1] === 0x4b) || (bytes[0] === 0xd0 && bytes[1] === 0xcf)) {
        abrindo = true;
        const p = await abrirPlanilha(bytes); // recusou: a tabela de antes continua no quadro, com o motivo em cima
        trocarTexto("", nome);
        planilha = p; faixa = ""; semEscondidas = false;
        await lerAba(Math.max(0, p.abas.findIndex((x) => !x.escondida)));
        return;
      }
      const lido = decodificar(bytes);
      trocarTexto(lido.texto, `${nome} (${lido.codificacao})`);
    } catch (e) { erroDoArquivo = e instanceof Error && e.name === "TabelaRecusada" ? e.message : t('dados.nao_consegui_abrir_arquivo', { e: textoDoErro(e) }); }
    finally { abrindo = false; }
  }
  /** Lê uma aba. Uma leitura mais nova, ou outro arquivo, deixa esta para trás. */
  async function lerAba(qual: number, decimal: Decimal | undefined = undefined) {
    const este = ++pedido;
    if (qual !== aba) faixa = "";
    aba = qual; lida = null; erroDaAba = ""; esquecerRespostas();
    try {
      const r = await planilha!.lerAba(qual, decimal, semEscondidas);
      if (este === pedido) lida = r;
    } catch (e) { if (este === pedido) erroDaAba = e instanceof Error ? e.message : String(e); }
  }
  function responder(sobre: string, valor: string) {
    if (sobre === "separador") escolhas = { ...escolhas, separador: valor as any };
    else if (sobre === "decimal") escolhas = { ...escolhas, decimal: valor as Decimal };
    else escolhas = { ...escolhas, [sobre]: valor === "sim" }; // titulos, unidade e total
  }
</script>

<svelte:window onkeydown={(e) => { if (e.key === "Escape") { e.preventDefault(); fechar(); } }} />

<div class="fundo" role="presentation">
  <div class="caixa" role="dialog" tabindex="-1" aria-label={t('dados.tabela_dados')}>
    <h2>{t('dados.tabela_dados')}</h2>
    <p class="dica">{t('dados.copie_celulas_planilha_cole_aqui')}</p>
    <div class="linha"><button onclick={abrirArquivo} disabled={abrindo}>{t('dados.abrir_arquivo_csv')}</button>
      {#if origem}<span class="dica">{origem}</span>{/if}</div>
    {#if planilha}
      <div class="linha">
        <label>{t('dados.aba')} <select value={aba} onchange={(e) => lerAba(Number((e.target as HTMLSelectElement).value))}>
          {#each planilha.abas as x, k (k)}<option value={k}>{x.escondida ? t('dados.aba_escondida', { aba: x.nome }) : x.nome}</option>{/each}</select></label>
        <label>{t('dados.faixa')} <input class="faixa" bind:value={faixa} spellcheck="false" oninput={esquecerRespostas} placeholder={lida?.texto ? faixaInteira(lida.texto, lida.primeiraColuna) : ""} /></label>
        {#if lida && (lida.escondidas.linhas || lida.escondidas.colunas)}
          <label><input type="checkbox" bind:checked={semEscondidas} onchange={() => lerAba(aba)} /> {t('dados.sem_escondidas')}</label>{/if}
        <button onclick={() => trocarTexto("", "")}>{t('dados.colar_em_vez')}</button>
      </div>
      {#each planilha.avisos as a (a)}<p class="aviso">{a}</p>{/each}
      {#if erroDaAba}<p class="erro" role="alert">{erroDaAba}</p>{:else if !lida}<p class="aviso" role="status">{t('dados.lendo_planilha')}</p>{/if}
      {#each lida?.avisos ?? [] as a (a)}<p class="aviso">{a}</p>{/each}
      {#if lida?.pergunta}
        <fieldset class="pergunta"><legend>{lida.pergunta.texto}</legend>
          {#each lida.pergunta.opcoes as o (o.valor)}<label><input type="radio" name="pergunta-da-aba" onchange={() => lerAba(aba, o.valor as Decimal)} /> {o.rotulo}</label>{/each}
        </fieldset>
      {/if}
    {:else}<textarea bind:this={caixa} rows="4" spellcheck="false" aria-label={t('dados.celulas_coladas_planilha')} value={texto}
      oninput={(e) => trocarTexto((e.target as HTMLTextAreaElement).value, "")}></textarea>{/if}
    {#if estadoDasUnidades === "carregando"}<p class="aviso esperando" role="status">{t('dados.carregando_unidades_tabela_aparece_seguida')}</p>
    {:else if estadoDasUnidades === "falhou"}<p class="erro" role="alert">{t('dados.nao_consegui_carregar_unidades_sem')} <button onclick={pedirUnidades}>{t('dados.tentar_novo')}</button></p>{/if}
    {#if erroDoArquivo}<p class="erro" role="alert">{erroDoArquivo}</p>{/if}
    {#if leitura.erro}<p class="erro" role="alert">{leitura.erro}</p>{/if}
    {#if l}
      {#each l.perguntas as p (p.sobre)}
        <fieldset class="pergunta"><legend>{p.texto}</legend>
          {#each p.opcoes as o (o.valor)}<label><input type="radio" name={`pergunta-${p.sobre}`} onchange={() => responder(p.sobre, o.valor)} /> {o.rotulo}</label>{/each}
        </fieldset>
      {/each}
      <div class="linha escolhas">
        {#if !planilha}<label>{t('dados.entre_colunas')}
          <select value={escolhas.separador ?? ""} onchange={(e) => { const v = (e.target as HTMLSelectElement).value; escolhas = { ...escolhas, separador: (v || undefined) as any }; usadas = []; }}>
            <option value="">{t('dados.separador.automatico', { separador: nomeDoSeparador(l.separador) })}</option><option value={"\t"}>{t('dados.separador.tabulacao')}</option><option value=";">{t('dados.separador.ponto_e_virgula')}</option>
            <option value=",">{t('dados.separador.virgula')}</option><option value=" ">{t('dados.separador.espaco')}</option><option value="nenhum">{t('dados.separador.uma_coluna')}</option></select></label>
        <label>{t('dados.decimal')}
          <select value={escolhas.decimal ?? ""} onchange={(e) => { escolhas = { ...escolhas, decimal: ((e.target as HTMLSelectElement).value || undefined) as Decimal | undefined }; }}>
            <option value="">{!l.decimal || escolhas.decimal ? t('dados.decimal.automatico') : l.decimal === "," ? t('dados.decimal.automatico_virgula') : t('dados.decimal.automatico_ponto')}</option><option value=",">{t('dados.decimal.virgula')}</option><option value=".">{t('dados.decimal.ponto')}</option></select></label>
{/if}
        <label><input type="checkbox" checked={l.titulos} onchange={(e) => { escolhas = { ...escolhas, titulos: (e.target as HTMLInputElement).checked }; }} /> {t('dados.primeira_linha_titulo')}</label>
        {#if !planilha}<label>{t('dados.linhas')} <input class="curta" bind:value={de} inputmode="numeric" placeholder="1" /> {t('dados.ate')} <input class="curta" bind:value={ate} inputmode="numeric" placeholder={t('dados.fim')} /></label>{/if}
      </div>
      {#if linhaRuim}<p class="erro" role="alert">{t('dados.linhas_inteiras', { texto: linhaRuim })}</p>{/if}
      <div class="tabela"><table>
        <thead>
          <tr><th></th>{#each colunas as c, k (k)}<th><label><input type="checkbox" checked={c.usar} aria-label={t('dados.usar_coluna', { k: k + 1 })}
            onchange={(e) => { const n = l.colunas.map((q, i) => usadas[i] ?? q.usar); n[k] = (e.target as HTMLInputElement).checked; usadas = n; }} /> {#if planilha}<b>{letraDaColuna(numeroDaColuna(recorte.primeiraColuna) + k)}</b>{/if} {l.colunas[k].titulo || t('dados.nome_da_coluna', { k: k + 1 })}</label></th>{/each}</tr>
          {#if como === "vetores"}
            <tr><th>{t('dados.nome')}</th>{#each colunas as c, k (k)}<th><input value={c.nome} disabled={!c.usar} aria-label={t('dados.nome_coluna', { k: k + 1 })} oninput={(e) => { nomes[k] = (e.target as HTMLInputElement).value; }} /></th>{/each}</tr>
            <tr><th>{t('dados.unidade')}</th>{#each colunas as c, k (k)}<th><input value={c.unidade} disabled={!c.usar} placeholder={t('dados.sem')} aria-label={t('dados.unidade_coluna', { k: k + 1 })} oninput={(e) => { unidadesDadas[k] = (e.target as HTMLInputElement).value; }} /></th>{/each}</tr>
          {/if}
        </thead>
        <tbody>
          {#each l.linhas.slice(0, A_VISTA) as r (r.linha)}
            <tr><th title={t('dados.linha_do_arquivo')}>{r.linha}</th>{#each r.celulas as c, k (k)}<td class:fora={!colunas[k]?.usar} class:ruim={colunas[k]?.usar && !!c.motivo} title={c.motivo ?? c.texto}>{l.perguntas.some((p) => p.sobre === "decimal") ? c.texto : (c.numero && numeroEscrito(c.numero)) ?? (c.texto || t('dados.vazia'))}</td>{/each}</tr>
          {/each}
        </tbody></table></div>
      <p class="dica">{l.linhas.length > A_VISTA ? t('dados.resumo_cortado', { n: l.linhas.length, vistas: A_VISTA }) : t('dados.resumo', { n: l.linhas.length })}</p>
      {#each l.avisos as a (a)}<p class="aviso">{a}</p>{/each}
      {#if saida?.problemas.length}
        <label class="pular"><input type="checkbox" bind:checked={pular} /> {t('dados.pular_linhas_celula_numero')}</label>
        {#if pular && saida.puladas.length}<p class="aviso">{t('dados.puladas', { n: saida.puladas.length, lista: saida.puladas.slice(0, 12).join(", ") + (saida.puladas.length > 12 ? "…" : "") })}</p>{/if}
      {/if}
      <div class="linha">
        <label><input type="radio" name="como" value="vetores" bind:group={como} /> {t('dados.vetor_coluna')}</label>
        <label><input type="radio" name="como" value="matriz" bind:group={como} /> {t('dados.matriz_so')}</label>
        {#if como === "matriz"}<label>{t('dados.nome')} <input class="curta" bind:value={nomeDaMatriz} /></label><label>{t('dados.unidade')} <input class="curta" value={unidadeDaMatriz} placeholder={t('dados.sem')} oninput={(e) => { unidadeEscolhida = (e.target as HTMLInputElement).value; }} /></label>{/if}
      </div>
      {#if como === "matriz" && daMatriz.aviso && !unidadeDaMatriz.trim()}<p class="aviso">{daMatriz.aviso}</p>{/if}
      {#if podeAjustar}
        <div class="linha">
          <label>{t('dados.ajustar_curva')} <select bind:value={modelo}><option value="">{t('dados.nao')}</option>{#each MODELOS as m (m.id)}<option value={m.id}>{m.rotulo}</option>{/each}</select></label>
          {#if modelo}
            <label>x <select bind:value={qualX}>{#each saida!.formulas as f, k (k)}<option value={k}>{f.nome}</option>{/each}</select></label>
            <label>y <select bind:value={qualY}>{#each saida!.formulas as f, k (k)}<option value={k}>{f.nome}</option>{/each}</select></label>
          {/if}
        </div>
        {#if ajuste?.recusa}<p class="erro" role="status">{ajuste.recusa}</p>
        {:else if ajuste}<p class="dica">{t('dados.entram_folha_coeficientes_grafico_pontos')}{#if modelo === "exponencial"} {t('dados.ajuste_reta_ln_como_planilhas')}{/if}</p>{/if}
        {#if ajuste?.aviso}<p class="aviso">{ajuste.aviso}</p>{/if}
      {/if}
      {#if saida?.recusa}<p class="erro" role="status">{saida.recusa}</p>
      {:else if repetidos}<p class="aviso">{t('dados.nome_ja_existe', { n: repetidos })}</p>{/if}
    {/if}
    <div class="acoes">
      <button class="principal" disabled={!saida || !!saida.recusa || !!ajuste?.recusa || !!linhaRuim}
        onclick={() => { if (saida && !saida.recusa && !ajuste?.recusa) inserir(saida.formulas, ajuste ? { modelo: ajuste.modelo, x: ajuste.x, y: ajuste.y } : null); }}>{t('dados.inserir_folha')}</button>
      <button onclick={fechar}>{t('dados.cancelar')}</button>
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
  .faixa { width: 7.5rem; font: inherit; }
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
