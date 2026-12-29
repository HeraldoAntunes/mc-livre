<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  F4 e pacote a uma região da folha, na posição em mm. Fora da edição, uma capa por cima
  seleciona e arrasta; clique duplo ou Enter/F2 editam. A fórmula fica limpa, sem contorno, e o resultado sai
  colado no "=", na mesma fonte; em edição aparece o lugar da unidade. A tela mede a região e avisa a folha.
-->
<script lang="ts">
  import { t } from "../textos.ts";
  import { doMotor } from "../mensagens.ts";
  import { unidadesDaConta, unidadesDoGrafico, unidadeRelida } from "../unidade.ts";
  import { formulaNaTela, linearNaTela, linearNeutro, graficoNaTela, graficoNeutro, avisoDaVirgulaNaRegiao, nomeOcupado } from "../naTela.ts";
  import { onMount, tick, untrack } from "svelte";
  import { latexParaTexto } from "./procurar.ts";
  import { comBarra, contaNoTexto, anguloSemGrau, pareceConta } from "./dicasDaTela.ts";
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
  import type { Anotado } from "../contaPresa.ts";
  import { comElevados } from "../elevadosDoHtml.ts";
  import { PEDIR_MATRIZ, MATRIZ_NA_FILA, FilaFormula, partirFila, letraDoExpoente, classeDoNome, type EntradaFormula } from "../teclasFormula";
  import { desenhoDoResultado, emLinhas, textoDasEscondidas } from "./resultado";
  import { ladoDoPainel, areaVisivel, type LadoDoPainel } from "./painelGrafico";
  import type { PedacoDaTabela } from "./tabelaPaginas";
  import { partes, comUnidadeDentro, type Campo } from "./campos";
  import { cru, textoCru, aplicarNoTexto } from "./textoCru";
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
    retomarFormula?: (id: string) => FilaFormula | null;
    teclaInicial?: FilaFormula | null; // fila da entrada em edição, inclusive pelo clique duplo
    consumiu?: (id: string, resto: EntradaFormula | null, semFoco?: boolean) => void; // resto: a partir do primeiro Enter ("\n") ou Esc ("\u001b") rápido
    alca: (e: PointerEvent, id: string) => void;
    entrar: (id: string, focar?: () => void) => void;
    mudou: (id: string, conteudo: string, montadaDe?: string) => void;
    /** podeEncolher: falso para o gráfico fora da edição (memorial antigo, medido com o painel dentro, não encolhe ao abrir) */
    medida: (id: string, w: number, h: number, podeEncolher?: boolean) => void;
    saiu: (id: string) => void;
    enter: (id: string) => void;
    usou?: string | null;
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
    noPapel?: boolean; // no papel a tabela não rola: sai inteira, em pedaços
    /** os resultados das fórmulas em linha do texto, na ordem */
    resultadosDoTexto?: (Bloco | undefined)[];
    /** o que ficou preso nesta linha (contaPresa.ts); quem guarda é a folha */
    anotados?: Anotado<any>[];
  }
  let { nivel = "completo", noPapel = false, regiao, selecionada, editando, deslocamento, resultado, desligada = false, pxPorMm, teclaInicial = null, retomarFormula, continuar = null, inserirAoAbrir = null, usou = null, inseriu, consumiu, alca, entrar, mudou,
    medida, saiu, enter, redimensionou, legendou, faixa = 0, alternar, renomear, presa = false, tabelaToda = false, alternarTabela, dados = null, alternarDados, campoAluno = null, trancada = false, escolherOpcao, mudouCampo, unidadeDentro = false, voltas = 0, pedaco = null, resultadosDoTexto = [], anotados = [] }: Props = $props();
  let titulo: HTMLInputElement | undefined = $state();

  // A tabela (e a matriz, e a resposta em letras) que não cabe ao lado da conta vai para baixo dela: a coluna dos resultados ficava fora da página, sem aviso. As larguras são as de cada parte, e não a da região: a
  // resposta não muda por a tabela ter mudado de lugar. E a tabela maior que a página rola dentro da região, em vez de passar por trás do rodapé e por cima da página seguinte.
  let abaixoDaConta = $state(false), quebrada = $state(false), umaLinha = { latex: "", largura: 0 }, teto = $state(0); // teto, em mm; 0: a tabela cabe
  const emBloco = $derived(regiao.tipo === "formula" && !!(resultado?.tabela || (resultado as { dimensao?: unknown } | undefined)?.dimensao || resultado?.tipo_valor === "simbolico"));
  const embaixo = $derived(emBloco && (pedaco?.embaixo ?? abaixoDaConta));
  function acomodar() {
    if (!caixa || noPapel || pedaco) return;
    const linha = caixa.querySelector<HTMLElement>(".linha-formula"), rolo = linha?.querySelector<HTMLElement>(".rolo"), pagina = caixa.closest<HTMLElement>(".pagina"), k = pxPorMm();
    const quadro = rolo?.querySelector("math-field")?.getBoundingClientRect();
    if (!linha || !rolo || !pagina || !quadro?.width || !(k > 0)) { abaixoDaConta = quebrada = false; teto = 0; return; }
    const papel = pagina.getBoundingClientRect(), margem = parseFloat(getComputedStyle(pagina).getPropertyValue("--margem")) || 0, eu = caixa.getBoundingClientRect();
    const conta = [...linha.children].filter((e) => !e.contains(rolo)).reduce((s, e) => s + e.getBoundingClientRect().width, 0);
    if (!quebrada || umaLinha.latex !== desenho.latex) { if (quebrada) { quebrada = false; return; } umaLinha = { latex: desenho.latex ?? "", largura: quadro.width }; } // a largura numa linha só
    const passa = (larg: number) => papel.left + regiao.x * k + larg + 2 * k > papel.right - margem * k;
    abaixoDaConta = passa(conta + umaLinha.largura);
    quebrada = resultado?.tipo_valor === "simbolico" && passa(umaLinha.largura);
    const outras = Math.max(0, Math.min(80, (eu.height - rolo.getBoundingClientRect().height) / k)), mm = papel.height / k, inteira = mm - 2 * margem - outras;
    // a que cabe numa página passa inteira para a seguinte (passarDaPagina); a que não cabe em nenhuma fica onde está e rola no que sobra dela, se sobra lugar para umas linhas
    const sobra = mm - margem - regiao.y - outras, livre = Math.floor((sobra >= 60 ? sobra : inteira) * 10) / 10 - 0.2;
    teto = quadro.height / k > inteira ? livre : 0;
  }
  $effect(() => { void regiao.x; void regiao.y; void regiao.conteudo; void desenho.latex; void noPapel; void abaixoDaConta; void quebrada; tick().then(acomodar); });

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
      if (emBloco) acomodar();
      const r = caixa.getBoundingClientRect();
      const k = pxPorMm();
      // a recusa do campo do aluno some quando ele corrige: ela não pode deixar a folha com outro tamanho nem outro lugar
      if (k > 0 && !aCorrigir) medida(regiao.id, r.width / k, r.height / k, regiao.tipo !== "grafico" || editando);
    });
    obs.observe(caixa);
    return () => obs.disconnect();
  });

  let desmontada = false, esperandoFoco: object | null = null;
  $effect(() => () => { desmontada = true; });

  /** Na saída por Tab o MathLive procura o próximo controle a partir do
   *  foco do navegador. Durante a espera ele pode partir do body. Usar a
   *  própria fórmula como origem, sem saltar um botão ou outro controle. */
  function formulaVizinha(mf: HTMLElement, passo: number): string | null {
    const ordem = Array.from(document.querySelectorAll<HTMLElement>(
      'input, select, textarea, button, a[href], [tabindex], [contenteditable="true"]'));
    const inicio = ordem.indexOf(mf);
    if (inicio < 0) return null;
    for (let i = inicio + passo; i >= 0 && i < ordem.length; i += passo) {
      const el = ordem[i];
      if (el.tabIndex < 0 || el.matches(':disabled') || !el.getClientRects().length ||
          getComputedStyle(el).visibility === 'hidden') continue;
      return el.matches('.linha-formula math-field.editable') ? el.closest<HTMLElement>('.regiao')?.dataset.id ?? null : null;
    }
    return null;
  }

  /** Entrar na edição: o foco vai para o editor da região (e, se veio de uma tecla no ponto, ela entra). O editor recém-criado pode demorar a aceitar o foco: até ele chegar de verdade, as teclas entram na fila da folha, e a fila
   *  só se fecha com o foco no editor ou com o fim da edição. Se demorar, o que está guardado já vai para a fórmula, na ordem, sem esperar o foco: aparece na tela, e salvar não espera por ele. */
  async function focarEditor(fila = teclaInicial) {
    const idDaEntrada = regiao.id;
    await tick();
    const vale = () => fila === teclaInicial && regiao.id === idDaEntrada && !desmontada;
    if (!vale()) return;
    if (campo || campoCru) {
      const editor = () => (campo?.getMathField() ?? campoCru) as any;
      const semFoco = () => document.activeElement !== editor();
      const antes = document.activeElement, dono = antes === fila?.focoDeOutro ? null : antes; // um botão da paleta, a linha de antes
      let outro: Element | null = null; // quem a pessoa escolheu enquanto o foco não vinha: a busca, uma pergunta, um botão
      /** Entrega o que está guardado. `false`: houve Enter ou Esc, e a fila se fechou. */
      const entregar = (): boolean => {
        const mf = campo?.getMathField();
        // Enter ("\n") ou Esc ("\u001b") digitados antes de a fórmula abrir: o que vem antes entra aqui; a folha
        // cuida do resto (Enter: fórmula nova embaixo; Esc: sai da edição)
        // (prova no PC, : um Ctrl+M rápido também espera na fila e abre o quadro da matriz aqui)
        const { agora, matriz, resto } = partirFila(fila!.tirar()), saiSemFoco = semFoco();
        if (campo && mf) {
          // pela mesma regra das teclas de verdade (teclasFormula.ts): `R.1:4.7` vira R₁ := 4,7
          const ultimo = agora.at(-1);
          const tab = saiSemFoco && typeof ultimo === "object" && "comando" in ultimo &&
            (ultimo.comando === "moveToNextGroup" || ultimo.comando === "moveToPreviousGroup");
          let destino: string | null = null;
          const aoSair = (evento: Event) => {
            if (!tab) return;
            destino = formulaVizinha(mf, ultimo.comando === "moveToNextGroup" ? 1 : -1);
            if (destino && destino !== idDaEntrada) evento.preventDefault();
          };
          // Só há troca de região se o editor avisar que saiu. Dentro de
          // frações, expoentes e matrizes, Tab ainda é do próprio MathLive.
          if (tab) mf.addEventListener?.("move-out", aoSair);
          try { if (agora.length) campo.digitar(agora); }
          finally { if (tab) mf.removeEventListener?.("move-out", aoSair); }
          // o executeCommand não dispara o "input" do editor: avisa como digitação (guarda e abre o autocompletar)
          if (editando && agora.length) mf.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
          if (destino && destino !== idDaEntrada && editando) {
            campo.terminarSemFoco();
            consumiu?.(idDaEntrada, null);
            entrar(destino);
            return false;
          }
          if (matriz && editando) campo.abrirMatriz();
          // O primeiro Esc dentro de uma estrutura sai dela, como na edição com foco.
          if (resto?.length === 1 && resto[0] === "\u001b" && editando &&
              !mf.dispatchEvent(new CustomEvent("mclivre-esc", { cancelable: true }))) return vale();
          if (resto && saiSemFoco) campo.terminarSemFoco();
        } else if (campoCru && agora.length) {
          const continuar = fila!.entregouNoTexto;
          const r = aplicarNoTexto(campoCru.value, agora, continuar ? campoCru.selectionEnd ?? undefined : undefined,
            continuar ? campoCru.selectionStart ?? undefined : undefined);
          fila!.entregouNoTexto = true;
          if (campoCru.value !== r.texto) {
            campoCru.value = r.texto;
            mudou(idDaEntrada, cru(linearNeutro(r.texto)));
          }
          campoCru.setSelectionRange(r.inicio ?? r.cursor, r.cursor);
        }
        if (!resto) return vale(); // a linha que virou texto já não tem fila; o Enter e o que veio depois dele seguem adiante assim mesmo
        FilaFormula.focoDeOutro = outro;
        try { consumiu?.(idDaEntrada, resto, saiSemFoco); } finally { FilaFormula.focoDeOutro = null; }
        return false;
      };
      let aberta = true;
      const vez = esperandoFoco = {}, pararDeEsperar = () => { if (esperandoFoco === vez) esperandoFoco = null; };
      // O temporizador só tenta obter foco. Não deixar uma troca de linha
      // aguardando por ele: o próximo clique ou tecla já deve ter seu destino.
      if (fila) fila.entregarFim = () => {
        if (vale() && editando && esperandoFoco === vez && !entregar()) {
          aberta = false;
          pararDeEsperar();
        }
      };
      for (let k = 0; ; k++) {
        if (!aberta || !vale()) { pararDeEsperar(); return; }
        if (!editando || !editor()) break; // a edição acabou antes (clique em outro lugar): as teclas guardadas ainda entram
        const a = document.activeElement;
        if (!semFoco()) break;
        const aqui = !!a && caixa.contains(a); // o quadro da matriz, aberto pela fila
        const deOutraLinha = !!a && !aqui && a.tagName === "MATH-FIELD" && !!a.closest(".regiao");
        if (a && a !== document.body && a !== dono && !aqui && !deOutraLinha) { outro = a; break; }
        if (deOutraLinha) (a as HTMLElement).blur(); // o MathLive às vezes segura o foco na linha de antes, e as teclas desta iriam para lá
        if (!aqui || a === dono) editor().focus();
        if (!semFoco()) break;
        if (k >= 30 && !fila) break;
        if (fila?.passos.length && (k >= 30 || fila.passos.includes(MATRIZ_NA_FILA) || fila.passos.includes("\n") || fila.passos.includes("\u001b")) && !entregar()) { aberta = false; break; }
        await new Promise((ok) => setTimeout(ok, k < 30 ? 15 : 50)); // não rAF: em janela escondida ele para
      }
      pararDeEsperar();
      if (aberta && !vale()) return;
      if (aberta && fila) {
        // Abrir uma fórmula sem digitar não gera input nem uma etapa de Desfazer.
        const tinha = fila.entregou || fila.passos.length > 0;
        if (!fila.passos.length || entregar()) {
          if (tinha && semFoco() && (outro || !editando)) campo?.terminarSemFoco();
          consumiu?.(idDaEntrada, null);
        }
      }
      const mf = campo?.getMathField();
      if (!editando && mf && document.activeElement === mf) mf.blur();
      if (inserirAoAbrir && mf && inserirAoAbrir.latex === PEDIR_MATRIZ) {
        if (inserirAoAbrir.fim) mf.executeCommand("moveToMathfieldEnd");
        campo!.abrirMatriz(); // o quadro de linhas e colunas, já dentro da fórmula
        inseriu?.(regiao.id);
      } else if (inserirAoAbrir && mf) {
        if (inserirAoAbrir.fim) mf.executeCommand("moveToMathfieldEnd");
        mf.executeCommand(["insert", formulaNaTela(inserirAoAbrir.latex), { selectionMode: "placeholder" }]);
        mf.focus();
        mf.dispatchEvent(new Event("input", { bubbles: true, composed: true })); // guarda a mudança
        inseriu?.(regiao.id);
      } else if (outro && editando && regiao.id === idDaEntrada) saiu(idDaEntrada); // o foco já é de outro lugar: a edição desta linha acabou, como quando ele sai dela
    }
    else if (titulo) { titulo.focus(); titulo.select(); }
    else if (texto) texto.focus();
    else (caixaTexto?.querySelector("[contenteditable]") as HTMLElement | null)?.focus();
  }

  // Se o diálogo some antes de o MathLive recuperar o foco, o focusout
  // chega sem destino. Reabrir a fila da linha antes de remover o diálogo.
  function aoFecharMatriz() {
    if (!editando || desmontada || esperandoFoco) return;
    const fila = retomarFormula?.(regiao.id);
    if (!fila) return;
    esperandoFoco = {};
    void focarEditor(fila);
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
  /** Enquanto se digita num campo de letras, vale o que está escrito nele, e não a volta da forma neutra. */
  let rascunho: { conteudo: string; texto: string } | null = $state(null);
  let linhasDeAntes = $state(""); // as do gráfico antes de a pessoa mexer: essas não mudam de leitura
  function escrever(texto: string, conteudo: string) { rascunho = { conteudo, texto }; mudou(regiao.id, conteudo); }
  const letras = $derived.by(() => {
    const cruas = regiao.tipo === "formula" ? textoCru(regiao.conteudo) : null;
    return cruas === null ? null : rascunho?.conteudo === regiao.conteudo ? rascunho.texto : linearNaTela(cruas);
  });
  const linhasDoGrafico = $derived(rascunho?.conteudo === regiao.conteudo ? rascunho.texto : graficoNaTela(regiao.conteudo));
  const relida = $derived(regiao.tipo === "grafico" && rascunho?.conteudo === regiao.conteudo ? unidadeRelida(graficoNeutro(rascunho.texto), linhasDeAntes) : null);
  const ocupado = $derived(regiao.tipo === "formula" && resultado?.erro ? nomeOcupado(regiao.conteudo) : null);
  /** x:=1/2+1/3 e Enter: o +1/3 ficou embaixo da fração. Só avisa, e o aviso fica enquanto a conta continuar presa, seja quem for que mude a linha (contaPresa.ts). A conta não muda. */
  let preso: string | null = $state(null);
  $effect(() => {
    void regiao.conteudo; void campo; void resultado;
    if (editando || regiao.tipo !== "formula") return;
    let vale = true;
    tick().then(() => { // depois de o editor receber o que mudou
      if (!vale) return;
      const p = campo?.presoAgora?.(resultado?.unidades_sob_fracao ?? []) ?? null;
      preso = p && t(`regiao.preso.${p.onde}`, { trecho: latexParaTexto(comBarra(p.trecho)) });
    });
    return () => { vale = false; };
  });
  /** C5, C7 e C10: nada disto mexe na conta nem no selo, e nada sai no papel. */
  const dica = $derived.by(() => {
    if (noPapel || editando && regiao.tipo !== "texto") return null; // no texto, a dica vem com a pessoa ainda digitando: é ali que as contas de baixo entram
    if (regiao.tipo === "texto") { const nome = contaNoTexto(regiao.conteudo); return nome === null ? null : nome ? t('regiao.conta_no_texto', { nome }) : t('regiao.conta_no_texto_sem_nome'); }
    const certo = regiao.tipo === "formula" && resultado?.valor ? anguloSemGrau(regiao.conteudo) : null;
    return certo ? t('regiao.em_radiano', { certo: linearNaTela(certo) }) : null;
  });
  const semLeitura = $derived(!editando && !noPapel && regiao.tipo === "formula" && (resultado as any)?.leitura && pareceConta(regiao.conteudo) ? aviso((resultado as any).leitura) : null);
  const virgula = $derived(avisoDaVirgulaNaRegiao(regiao.tipo, regiao.conteudo, resultado?.lido));
  let campoCru: HTMLInputElement | undefined = $state();
  /** No campo de letras, o acento circunflexo do teclado também é o expoente: 2^a, e não 2â. Entre aspas é texto, e a letra fica. */
  function colarNoCru(e: ClipboardEvent) {
    const texto = comElevados(e.clipboardData?.getData("text/html") ?? "", e.clipboardData?.getData("text/plain") ?? "");
    if (texto === null) return;
    e.preventDefault();
    document.execCommand("insertText", false, texto.replace(/[\r\n]+/g, " "));
  }
  let acentoDoCru: { antes: string; letra: string } | null = null;
  function acentoNoCru(e: InputEvent) {
    const c = e.target as HTMLInputElement, antes = c.value.slice(0, c.selectionStart ?? 0);
    const volta = acentoDoCru;
    acentoDoCru = null;
    if (volta && e.inputType === "insertText" && /^\p{L}/u.test(e.data ?? "") && antes === volta.antes && c.selectionStart === c.selectionEnd) { // c^a e m: era câmara
      e.preventDefault();
      c.setSelectionRange(antes.length - 2, antes.length);
      document.execCommand("insertText", false, volta.letra + e.data);
      return;
    }
    const letra = e.inputType === "insertText" && e.data && antes.split('"').length % 2 ? letraDoExpoente(e.data, antes) : null;
    if (!letra) return;
    e.preventDefault();
    document.execCommand("insertText", false, `^${letra}`); // assim o Ctrl+Z do campo continua valendo
    if (classeDoNome(antes) === "letra") acentoDoCru = { antes: `${antes}^${letra}`, letra: e.data! };
  }
  // corrigido, o texto vira fórmula ao sair do campo, e a integral escrita por extenso ganha o desenho que teria ao reabrir. Entra como a normalização do editor: sem passo novo no Desfazer
  $effect(() => {
    const lido = resultado?.lido;
    if (!editando && !presa && !trancada && !campoAluno && lido && lido.de === regiao.conteudo) untrack(() => { campo?.vouReescrever?.(); mudou(regiao.id, lido.latex, regiao.conteudo); });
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

<div class="regiao" class:sem-leitura={!!semLeitura} title={semLeitura} class:selecionada class:editando class:desligada class:de-quebra={regiao.tipo === "quebra"} class:de-secao={regiao.tipo === "secao"} class:presa bind:this={caixa} data-id={regiao.id}
  style="left: {regiao.x + deslocamento[0]}mm; top: {regiao.y + deslocamento[1]}mm; --cursor-arrastar: {CURSOR_ARRASTAR};"
  onpointermove={lerCoordenadas} onpointerleave={() => (leitura = null)}
  onfocusout={(e) => { if (esperandoFoco && !e.relatedTarget) return; /* o quadro da matriz se fechou, e o editor ainda não aceitou o foco */ if (!caixa.contains(e.relatedTarget as Node)) saiu(regiao.id); }}>
  {#if regiao.tipo === "formula"}
    <span class="linha-formula" class:embaixo>
      {#if pedaco?.continuacao}
        <!-- no papel, a continuação da tabela longa: a fórmula fica invisível, só para a tabela sair na mesma coluna -->
        <span class="so-lugar" class:sem-lugar={embaixo} aria-hidden="true"><MathField latex={regiao.conteudo} /></span>
      {:else if emPartes && campoAluno?.tipo === "lista"}
        <MathField latex={emPartes.nome} />
        <select class="campo-lista" aria-label={t('regiao.escolha_opcao')} value={emPartes.valor ? campoAluno.escolha ?? "" : ""} onpointerdown={(e) => e.stopPropagation()}
          onchange={(e) => { const s = e.target as HTMLSelectElement; escolherOpcao?.(regiao.id, s.value || null); s.blur(); }}>
          <option value="">{t('regiao.escolha')}</option>{#each campoAluno.opcoes as o (o.nome)}<option value={o.nome}>{o.nome}</option>{/each}</select>
        {#if emPartes.valor}<MathField latex={emPartes.valor + emPartes.unidade} />{/if}
      {:else if emPartes}
        <MathField latex={emPartes.nome} />
        <span class="campo-livre" class:vazio={!emPartes.valor} class:recusado={aCorrigir}>
          <MathField bind:this={campo} editable={true} {aoFecharMatriz} latex={aCorrigir?.texto ?? emPartes.valor} enter={() => enter(regiao.id)}
            {voltas} {anotados} update={escreveuNoCampo} />
        </span>
        {#if emPartes.unidade}<MathField latex={emPartes.unidade} />{/if}
      {:else if letras !== null}
        <!-- o texto que o motor não lê (textoCru.ts): um campo de letras, e não o editor de fórmulas -->
        <input class="texto-cru" onpaste={colarNoCru} bind:this={campoCru} value={letras} readonly={!editando} spellcheck="false" autocomplete="off" aria-label={t('regiao.texto_formula')} size={Math.max(6, letras.length + 1)}
          onbeforeinput={acentoNoCru} oninput={(e) => { const v = (e.target as HTMLInputElement).value; escrever(v, cru(unidadesDaConta(linearNeutro(v)))); }} onblur={() => { if (letras !== null && !letras.trim()) mudou(regiao.id, ""); }}
          onkeydown={(e) => { if (e.key === "Enter") { e.preventDefault(); enter(regiao.id); } }} />
      {:else if resumo}
        <MathField latex={resumo.latex} />
      {:else}
      <MathField bind:this={campo} editable={true} {aoFecharMatriz} latex={regiao.conteudo} {voltas} {anotados}
        update={(e) => mudou(regiao.id, e.latex, e.montadaDe)} enter={() => enter(regiao.id)} />
      {/if}
      {#if dados && !editando && (resumo || dados === "abertos")}
        <button class="mostrar-tudo dos-dados" onmousedown={(e) => e.preventDefault()} onpointerdown={(e) => e.stopPropagation()}
          onclick={() => alternarDados?.(regiao.id)}
          title={resumo ? t('regiao.mostrar_todos_valores') : t('regiao.mostrar_so_tres_primeiros_valores')}>{resumo ? textoDoResumo(resumo.escondidas) : t('regiao.mostrar_menos')}</button>
        {#if resumo}<span class="so-papel">{textoDoResumo(resumo.escondidas)}</span>{/if}
      {/if}
      {#if substituicao}
        <!-- a mesma conta com os valores no lugar das variáveis, na mesma fonte, antes do resultado -->
        <span class="substituicao"><MathField latex={substituicao.meio} /></span>
        <span class="resultado"><MathField latex={substituicao.valor} calculado /></span>
      {:else if desenho.latex}
        <!-- matriz, tabela da faixa, complexo, ±, → e texto (folha/resultado.ts) -->
        <span class="resultado" class:tabela={!!resultado?.tabela}>
          {#if emBloco}
            <!-- svelte-ignore a11y_no_static_element_interactions -->
            <span class="rolo" class:rola={teto > 0 && !noPapel} style:max-height={teto > 0 && !noPapel ? `${teto}mm` : null} ondblclick={() => { if (teto > 0 && !editando) entrar(regiao.id, () => campo?.focus()); }}
              onpointerdown={(e) => { if (teto <= 0 || editando) return; const s = e.currentTarget as HTMLElement; if (e.clientX > s.getBoundingClientRect().right - (s.offsetWidth - s.clientWidth) - 1) e.stopPropagation(); else alca(e, regiao.id); }}><MathField latex={quebrada ? emLinhas(desenho.latex) : desenho.latex} calculado /></span>
          {:else}<MathField latex={desenho.latex} calculado />{/if}
          {#if desenho.escondidas > 0 || tabelaToda}
            <button class="mostrar-tudo" onmousedown={(e) => e.preventDefault()} onpointerdown={(e) => e.stopPropagation()}
              onclick={() => alternarTabela?.(regiao.id)}
              title={tabelaToda ? t('regiao.mostrar_so_primeiras_50_linhas') : t('regiao.mostrar_todas_linhas_tabela')}>{tabelaToda
                ? t('regiao.mostrar_menos') : t('regiao.mostrar_tudo', { escondidas: textoDasEscondidas(desenho.escondidas) })}</button>
            {#if desenho.escondidas > 0}<span class="so-papel">{textoDasEscondidas(desenho.escondidas)}</span>{/if}
          {/if}
        </span>
      {/if}
      {#if editando && semUnidade}
        <button class="lugar-unidade" title={t('regiao.escrever_unidade_resposta')} onmousedown={(e) => e.preventDefault()}
          onclick={porUnidade}>{t('regiao.unidade')}</button>
      {/if}
    </span>
    {#if resultado?.selo}
      <span class="selo-calculo" class:conferido={resultado.selo === "conferido"}>{doMotor(resultado.selo)}</span>
    {/if}
    {#if regiao.legenda}<span class="legenda">{regiao.legenda}</span>{/if}
    {#if aCorrigir}<span class="nota nota-do-campo" role="status">{aCorrigir.motivo}</span>
    {:else if ocupado}<span class="nota">{ocupado}</span>
    {:else if virgula?.recusa}<span class="nota">{virgula.texto}</span>
    {:else if aviso(resultado)}<span class="nota" class:informativa={soInformativo(resultado)}>{aviso(resultado)}</span>{/if}
    {#if virgula && !virgula.recusa}<span class="nota informativa" role="status">{virgula.texto}</span>{/if}
    {#if dica}<span class="nota informativa so-tela" role="status">{dica}</span>{/if}
    {#if usou && !editando && !noPapel}<span class="nota informativa so-tela" role="status">{usou}</span>{/if}
    {#if preso && !editando && !noPapel}<span class="nota informativa so-tela" role="status">{preso}</span>{/if}
    {#if marcaDeConstantes(resultado)}<span class="constante" title={marcaDeConstantes(resultado)}>◆</span>{/if}
  {:else if regiao.tipo === "quebra"}
    <!-- quebra de página manual; discreta na tela e fora do papel (o que vem abaixo começa na página seguinte) -->
    <div class="quebra" style="width: {regiao.w}mm" title={t('regiao.quebra_pagina_vem_abaixo_comeca')}>
      <span>{t('regiao.quebra_pagina')}</span>
    </div>
  {:else if regiao.tipo === "secao"}
    <!-- a linha da seção. A seta recolhe e expande; clique duplo no título edita; o colchete marca a faixa aberta -->
    <div class="secao" style="width: {regiao.w}mm">
      <button class="seta" title={regiao.fechada ? t('regiao.abrir_secao') : t('regiao.fechar_secao')} aria-expanded={!regiao.fechada}
        aria-label={regiao.fechada ? t('regiao.abrir_secao') : t('regiao.fechar_secao')}
        onpointerdown={(e) => e.stopPropagation()} onclick={() => alternar?.(regiao.id)}>
        <Icone nome={regiao.fechada ? "seta-fechada" : "seta-aberta"} tamanho={14} /></button>
      {#if editando && !regiao.trancada}
        <input class="titulo" bind:this={titulo} value={regiao.conteudo} maxlength="200" aria-label={t('regiao.titulo_secao')}
          onchange={(e) => renomear?.(regiao.id, (e.target as HTMLInputElement).value)}
          onkeydown={(e) => { if (e.key === "Enter") { e.preventDefault(); (e.target as HTMLInputElement).blur(); } }} />
      {:else}
        <span class="titulo">{regiao.conteudo}</span>
      {/if}
      {#if regiao.trancada}<span class="cadeado" title={t('regiao.secao_trancada_dentro_edita')}><Icone nome="cadeado" tamanho={12} /></span>{/if}
      <span class="linha"></span>
    </div>
    {#if !regiao.fechada && faixa > 0}<div class="colchete" style="height: {faixa}mm"></div>{/if}
  {:else if regiao.tipo === "imagem"}
    <figure class="imagem">
      <img src={urlSegura(regiao.conteudo)} alt={regiao.legenda || "imagem"} draggable="false"
        style="width: {larguraViva ?? regiao.w}mm" />
      <button class="canto" title={t('regiao.arraste_mudar_tamanho')} aria-label={t('regiao.mudar_tamanho')} onpointerdown={canto}></button>
      <figcaption>
        <input placeholder={t('regiao.legenda')} readonly={trancada} value={regiao.legenda ?? ""} maxlength="200"
          onchange={(e) => legendou(regiao.id, (e.target as HTMLInputElement).value)} />
      </figcaption>
    </figure>
  {:else if regiao.tipo === "grafico"}
    <div class="grafico">
      {#if resultado?.grafico}
        {#if resultado.grafico.tres_d}
          <!-- em edição, arrastar gira (azimute e elevação) -->
          <div class="giro" class:girando={editando} role="img" aria-label={t('regiao.grafico_3_edicao_arraste_girar')}
            title={editando ? t('regiao.arraste_girar') : undefined} onpointerdown={girarGrafico}>
            {@html desenharGrafico(vistaViva ? { ...resultado.grafico, vista: vistaViva } : resultado.grafico, 480, 320)}
          </div>
        {:else}
          {@html desenharGrafico(resultado.grafico, 480, 320)}
        {/if}
      {:else}
        <div class="vazio">{(virgula?.recusa && virgula.texto) || aviso(resultado) || t('regiao.calculando_grafico')}</div>
      {/if}
      {#if aviso(resultado) && resultado?.grafico}<span class="nota">{aviso(resultado)}</span>{/if}
      {#if virgula && (!virgula.recusa || resultado?.grafico)}<span class="nota informativa" role="status">{virgula.texto}</span>{/if}
      {#if relida}<span class="nota informativa" role="status">{t('regiao.unidade_relida', { escrita: relida.escrita, agora: relida.agora, antes: relida.antes })}</span>{/if}
      {#if resultado?.selo}<span class="selo-calculo">{doMotor(resultado.selo)}</span>{/if}
      {#if editando}
        <!-- prova no PC: o painel flutua por baixo do gráfico, por cima do que vem abaixo, e não entra
             na medida da região: editar não empurra a região de baixo para a outra página -->
        <div class="painel-grafico" class:acima={ladoPainel === "acima"} bind:this={painel}>
          <EditorGrafico texto={regiao.conteudo} mudar={(novo) => mudou(regiao.id, novo)} {nivel} />
          <textarea bind:this={texto} rows="6" value={linhasDoGrafico} spellcheck="false" aria-label={t('regiao.linhas_grafico')}
            oninput={(e) => { const v = (e.target as HTMLTextAreaElement).value; if (rascunho?.conteudo !== regiao.conteudo) linhasDeAntes = regiao.conteudo; escrever(v, unidadesDoGrafico(graficoNeutro(v), linhasDeAntes)); }}></textarea>
        </div>
      {/if}
    </div>
  {:else}
    <div class="texto" bind:this={caixaTexto}>
      <TextoRico {voltas} conteudo={regiao.conteudo} focar={editando} {continuar} mudou={(m) => mudou(regiao.id, m)} resultados={resultadosDoTexto as any} />
      {#if dica}<span class="nota informativa so-tela" role="status">{dica}</span>{/if}
    </div>
  {/if}
  {#if leitura}<LeituraGrafico leitura={leitura.l} esquerda={leitura.esquerda} topo={leitura.topo} />{/if}
  {#if !editando}
    <!-- fora da edição, o clique seleciona e arrasta; o clique duplo edita -->
    <div class="capa" role="button" tabindex="-1" aria-label={t('regiao.selecionar_arrastar_clique_duplo_edita')}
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
  .nota-do-campo { color: #a02c26; position: relative; z-index: 3; background: white; }
  .campo-lista { position: relative; z-index: 2; align-self: center; font: inherit; font-size: 3.8mm; margin: 0 1.5mm; border: 1px solid #7fa391; border-radius: 2px; background: #f2f8f4; }
  .linha-formula { display: inline-flex; align-items: baseline; }
  .regiao:has(> .selo-calculo:not(.conferido)) { flex-direction: column; align-items: flex-start; gap: .5mm; }
  .regiao:has(> .selo-calculo) .nota { max-width: 92mm; }
  .linha-formula.embaixo { flex-direction: column; align-items: flex-start; }
  .linha-formula.embaixo > .resultado { margin-left: 1mm; align-self: flex-start; }
  .rolo { display: inline-block; }
  .rolo.rola { position: relative; z-index: 2; overflow-y: auto; overflow-x: hidden; padding-right: 1mm; border-bottom: 1px dashed #9ab5a6; }
  .so-lugar { visibility: hidden; }
  .so-lugar.sem-lugar { display: none; }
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
  .regiao:has(.nota) { margin-right: var(--margem, 0); } /* o aviso quebra na margem da folha: a impressora comum não imprime até a borda */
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
  .sem-leitura :global(math-field) { text-decoration: none; border-bottom: 1.5px dotted #b07a12; }
  @media print {
    .so-tela { display: none !important; }
    .sem-leitura :global(math-field) { border-bottom: none !important; }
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
