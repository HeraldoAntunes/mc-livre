<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  Telas de Ajuda: "Atalhos do teclado" (lida da mesma tabela dos menus) e "Sobre", com versão, licença, endereços
  do repositório e os créditos das bibliotecas livres (dados em src/sobre.ts; licenças em THIRD-PARTY-NOTICES.md).
-->
<script lang="ts">
  import { secoesDeAtalhos } from "../menus";
  import Icone from "../Icone.svelte";
  import icone from "../assets/icone-programa.svg";
  import { VERSAO, versaoDeTeste, AUTOR, LICENCA, AVISO_MARCAS, AVISO_IA, PRIVACIDADE, CREDITO_EP, CREDITOS, AVISOS_TERCEIROS,
    ONDE_ESTAO_AS_LICENCAS, enderecos, citacao } from "../sobre";
  import { PUBLICACAO } from "../versaoNova";
  type Tela = "atalhos" | "sobre" | "licencas";
  let { tipo = $bindable(), fechar, versaoNova = () => {}, abrir = () => {} }: { tipo: Tela; fechar: () => void;
    versaoNova?: () => void; abrir?: (url: string) => void } = $props();
  const TITULOS: Record<Tela, string> = { atalhos: "Atalhos do teclado", sobre: "Sobre", licencas: "Licenças" };
</script>

<div class="fundo" role="presentation" onclick={fechar}>
  <div class="caixa" role="dialog" tabindex="-1" aria-label={TITULOS[tipo]}
    onclick={(e) => e.stopPropagation()} onkeydown={(e) => { if (e.key === "Escape") fechar(); }}>
    <button class="fechar" onclick={fechar} aria-label="Fechar">×</button>
    {#if tipo === "atalhos"}
      <h2>Atalhos do teclado</h2>
      <p>Dentro de uma fórmula, as teclas do editor vêm primeiro: lá, <kbd>Ctrl+G</kbd> troca a letra pela grega e
        <kbd>Ctrl+=</kbd> põe o ≡; fora dela, são Gráfico e Aumentar. A fórmula nova nasce clicando na folha e
        digitando; o <kbd>Ctrl+M</kbd> cria uma matriz.</p>
      <div class="colunas">
        {#each secoesDeAtalhos() as sec (sec.titulo)}
          <section>
            <h3>{sec.titulo}</h3>
            {#each sec.linhas as l (l.tecla)}
              <div class="linha"><span>{#if l.icone}<Icone nome={l.icone} tamanho={16} />{/if} {l.rotulo}</span><kbd>{l.tecla}</kbd></div>
            {/each}
          </section>
        {/each}
      </div>
    {:else if tipo === "licencas"}
      <h2>Licenças</h2>
      <p>O MC Livre é software livre, licença MIT. {LICENCA.split(". ").slice(1).join(". ")}</p>
      <h3>Componentes de terceiros</h3>
      <table><tbody>
        {#each CREDITOS as [nome, licenca, uso]}
          <tr><td>{nome}</td><td>{licenca}</td><td>{uso}</td></tr>
        {/each}
      </tbody></table>
      <p class="nota">{CREDITO_EP}</p>
      <p class="nota">{ONDE_ESTAO_AS_LICENCAS}</p>
      <p class="nota">Avisos de terceiros no GitHub:
        {#if PUBLICACAO.repositorioExiste}<button class="link" onclick={() => abrir(AVISOS_TERCEIROS)}>THIRD-PARTY-NOTICES.md</button>
        {:else}<span class="breve">em breve</span>{/if}</p>
      <p class="nota">{AVISO_MARCAS}</p>
    {:else}
      <div class="cab">
        <img src={icone} alt="" width="56" height="56">
        <div><h2>MC Livre</h2><p class="versao">Versão {VERSAO}{versaoDeTeste() ? " · versão de teste" : ""}</p></div>
      </div>
      <p>Memória de Cálculo Livre: folha que calcula sozinha, de cima para baixo, com fórmulas em notação matemática,
        unidades, gráfico, PDF e cópia como imagem. Programa livre e gratuito, sem internet.</p>
      <dl>
        <dt>Autor</dt><dd>© 2026 {AUTOR}</dd>
        <dt>Licença</dt><dd>{LICENCA}</dd>
        {#each enderecos() as e (e.rotulo)}
          <dt>{e.rotulo}</dt>
          <dd>{#if e.url}<button class="link" onclick={() => abrir(e.url ?? "")}>{e.texto}</button>{:else}<span class="breve">{e.texto}</span>{/if}</dd>
        {/each}
        <dt>Atualizações</dt><dd>Esta é a versão {VERSAO}. <button onclick={versaoNova}>Ver se há versão nova</button></dd>
        <dt>Privacidade</dt><dd>{PRIVACIDADE}</dd>
        <dt>Como foi feito</dt><dd>{AVISO_IA}</dd>
        <dt>Créditos</dt><dd>{CREDITO_EP} Bibliotecas: {CREDITOS.slice(1).map((c) => c[0]).join(", ")}.
          <button class="link" onclick={() => (tipo = "licencas")}>Ver as licenças</button></dd>
        <dt>Como citar</dt><dd class="citar">{citacao()}</dd>
      </dl>
      <p class="nota">{AVISO_MARCAS}</p>
    {/if}
  </div>
</div>

<style>
  .fundo { position: fixed; inset: 0; background: rgba(0, 0, 0, .25); z-index: 50; display: flex; align-items: flex-start;
    justify-content: center; padding-top: 6vh; }
  .caixa { position: relative; background: white; border-radius: 6px; padding: 1rem 1.4rem; width: min(52rem, 92vw);
    max-height: 84vh; overflow: auto; box-shadow: 0 2mm 6mm rgba(0, 0, 0, .25); }
  .fechar { position: absolute; right: .6rem; top: .4rem; font-size: 1.3rem; border: none; background: none; }
  .colunas { display: grid; grid-template-columns: repeat(auto-fill, minmax(15rem, 1fr)); gap: .4rem 1.4rem; }
  h3 { font-size: .95rem; margin: .5rem 0 .2rem; }
  .linha { display: flex; justify-content: space-between; gap: .6rem; font-size: .88rem; padding: .1rem 0; }
  kbd { font-family: inherit; background: #f0f0ec; border: 1px solid #d0d0ca; border-radius: 3px; padding: 0 .35rem; }
  td { padding: .15rem .6rem .15rem 0; font-size: .88rem; }
  .nota { color: #5a5a55; font-size: .85rem; }
  .versao { color: #5a5a55; margin: 0; }
  .cab { display: flex; gap: .8rem; align-items: center; }
  .cab h2 { margin: 0; }
  dl { display: grid; grid-template-columns: 9.5rem 1fr; gap: .35rem .8rem; font-size: .9rem; }
  dt { color: #5a5a55; }
  dd { margin: 0; }
  .breve { color: #8a8a84; font-style: italic; }
  .link { border: none; background: none; padding: 0; color: #2e5e48; text-decoration: underline; cursor: pointer; font: inherit; }
  .citar { font-family: Consolas, monospace; font-size: .82rem; }
</style>
