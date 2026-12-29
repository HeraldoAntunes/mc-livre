<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  a folha livre. Páginas com grade; clicar num lugar vazio cria uma fórmula
  (ou um texto, com Ctrl+T antes); a alça seleciona e arrasta; Delete apaga; Ctrl+C e Ctrl+V copiam e colam;
  Ctrl+Z e Ctrl+Y desfazem e refazem; F9 recalcula. Toda a regra mora em modelo.ts (testada sem janela).
-->
<script lang="ts">
  import { t } from "../textos.ts";
  import { onMount, tick, untrack, flushSync } from "svelte";
  import RegiaoFolha from "./RegiaoFolha.svelte";
  import {
    tamanhoPagina, numeroDePaginas, criarRegiao, regiaoNoPonto, mover, medir, separarCobertas, apagar, copiar, colar,
    mudarConteudo, mudarLegenda, redimensionar, GRAFICO_NOVO, GRAFICO_3D_NOVO, type Folha, type Regiao, type TipoRegiao, type NomePapel, type Orientacao,
    regioesNoRetangulo, pontoDeInsercao, moverPonto, linhaAbaixo, lugarDaNova, pontoDepoisDaMedida, passarDaPagina, mudarTipo, alinhar, proximoLugarLivre, mesmaFolha, type Ponto, type ModoAlinhar, pontoDoMouse, ALGARISMO, CAIXA_MINIMA, type PesDasLinhas,
    inserirQuebra, respeitarQuebras,
    criarSecao, foraDaOrdem, ordemDeLeitura, alternarSecao, todasAsSecoes, renomearSecao, trancarSecao, escondidas, presa, comConteudo, faixaDaSecao,
    conteudoDaSecao,
    ordemDeCalculo, itensDoMotor,
  } from "./modelo";
  import { passouLimiar, selecaoDoLaco, pontoDoClique, type PaginaNaTela } from "./laco";
  import { palavraComEspaco, textoDaFormula, converterNaAbertura } from "../textoLivre";
  import { Historico } from "./historico";
  import { novoDocId, marcaSomenteLeitura, Recuperacao, comPrazo, copiasGuardadas, ESPERA_RECUPERACAO_MS, PRAZO_FECHAR_MS, PRAZO_GRAVAR_MS,
    type CopiaGuardada, nomeParaSalvar, estadoDoDocumento, ROTULO_DO_ESTADO, ICONE_DO_ESTADO } from "./documento";
  import {
    calcular, CalculoCancelado, ContaDaTela, ErroDoMotor, RegioesDemais, avisoDeSaida, cancelarCalculo, lerResposta, simplificar, listarConstantes, listarCatalogo, gerarPdf, type Constante, paraTexto, deTexto, gravarRecuperacao, lerRecuperacao, descartarRecuperacao,
    deTextoComMarca,
    mudarTitulo, nomeNaTela, SEM_NOME, type Bloco, naJanela, copiarImagemPelaJanela, avisoDaCopia, abrirPagina,
  } from "../folha";
  import { ISSUES } from "../sobre";
  import { escolherParaAbrir, escolherParaSalvar, lerDa, gravarNa, daJanela } from "./caixaArquivo";
  import { folhaParaArquivo, arquivoParaFolha, lerRecentes, lembrarRecente, esquecerRecente, guardarAlca, lerAlca, CHAVE_RECENTES } from "./arquivo";
  import { regraDePagina, dataBr, paginasImpressas, nomeDoPdf, ajustarFormulasNoPapel, desenhado } from "./impressao";
  import { validarImagem, tamanhoDoPngMm, conferirTamanhoNoArquivo } from "./imagem";
  import { montarSvg, rasterizar, nomeDaImagem, type Fundo, type Ppp } from "./copiaImagem";
  // cabeçalho e rodapé
  import QuadroCabecalho from "./QuadroCabecalho.svelte";
  import EdicaoFaixa from "./EdicaoFaixa.svelte";
  import { confirmarCampos, vigiarCampos } from "./confirmar.ts";
  import { deFabrica, faixasDaPagina, htmlDosTrechos, LUGARES, ALTURA_LOGO_MM, type Faixa, type CabecalhoRodape, type Lugar,
    type Partes, type QualFaixa, usaPrimeira, partesDaFaixa, faixaVazia, removerFaixa, ligarParaEditar,
    dicaDaFaixa, menuDaFaixa, fimDaEdicao } from "./cabecalho";
  import Menus from "./Menus.svelte";
  import PainelIA from "./PainelIA.svelte";
  import Informacao from "./Informacao.svelte";
  import Icone from "../Icone.svelte";
  import { idiomasDoMenu, experimental, type Idioma } from "../idioma.ts";
  import { funcoesDaFolha as funcoesNaTela, funcoesDefinidas, formulaNaTela, formulaNeutra, valorDoEditor, sugestaoNaTela, linearNaTela } from "../naTela.ts";
  import { guardarIdioma } from "../idiomaDaTela.ts";
  import { doMotor } from "../mensagens.ts";
  import { presosDaCopia, textoDaCopia } from "../copiaDoResultado.ts";
  import { CHAVE_NOTACAO, NOTACAO, type Notacao } from "../notacao.ts";
  import { CHAVE_VOLTA, escreverVolta, pegarVolta, segurarEntrada, type PresoNaVolta, type Volta } from "./trocaDeIdioma.ts";
  import { copiarAnotados, type Anotado } from "../contaPresa.ts";
  import { idiomaDoComando, notacaoDoComando, marcasDaNotacao, atalhoDoEvento, comandoDoAtalho, comandoNoPonto, LATEX_DERIVADA, LATEX_INTEGRAL, menusDoEstilo, itemDoEstilo, BARRAS } from "../menus";
  import { conteudoVazio } from "./textoCru";
  import { PEDIR_MATRIZ, MATRIZ_NA_FILA, fimDaUnidade, teclaNaFormula, FilaFormula, operacaoNaEntrada, type EntradaFormula } from "../teclasFormula";
  import { caractereDepoisDaMorta, comAltGr, papelDaTecla, semAltGr } from "../teclado";
  // quadros e telas novas (a ligação fina com as regiões é)
  import Ajuda from "./Ajuda.svelte";
  import QuadroCasas from "./QuadroCasas.svelte";
  import QuadroDados from "./QuadroDados.svelte";
  import { pareceTabela, type FormulaDeDados } from "./tabelaDados";
  import { usouVariavel } from "./unidadeSemColchete";
  import { pedidoDoCatalogo, type EstadoDoCatalogo } from "./catalogoDoMotor";
  import QuadroCampo from "./QuadroCampo.svelte";
  import { campoDaRegiao, marcarCampo, escolher, partes, folhaTrancada, comTrava, soMudaCampos, campoSeguinte, porNoCampo, comUnidadeDentro, juntar, PARADOS_NA_TRAVA, AVISO_TRANCADA, NAO_E_SEGURANCA } from "./campos";
  import { inserirAjuste, regioesDoAjuste, type Modelo, type Serie } from "./ajusteNaFolha";
  import { inserirDados, vistaDosDados, alternarDados, resumoDosDados, textoDoResumo, nomesQueJaExistem } from "./dadosNaFolha";
  import BarraProcurar from "./BarraProcurar.svelte";
  import { secaoParaAbrir } from "./procurar";
  import Recentes from "./Recentes.svelte";
  import QuadroModelos from "./QuadroModelos.svelte";
  import QuadroVersaoNova from "./QuadroVersaoNova.svelte";
  import { opcoesDaFolha, comOpcoesDaFolha, opcoesDaRegiao, comOpcoesDaRegiao, opcoesDoPedido, folhaDoPedido, folhaNova,
    substituirDaFolha, comSubstituirDaFolha, alternarSubstituir, alternarDesligada, regiaoDesligada, tabelaToda, alternarTabelaToda } from "./numeros";
  import { partirTabelas, type MedidaDaTabela, type PedacoDaTabela } from "./tabelaPaginas";
  import { desenhoDoResultado, linhasDaTabela, resultadosQueSeguem } from "./resultado";
  import { avisoAntesDoPapel, CLASSE_DO_PAPEL, comMensagensDoPapel, marcasOcultas, mensagensDoPapel, NIVEIS_DE_MENSAGENS,
    type BlocoComMarcas } from "./mensagensPapel";
  import { formulasDoTexto, idDaFormulaNoTexto } from "./texto";
  import { aplicarProjetor } from "../exibir";
  import { guardarRetorno, zoomDaAula, etapasDaFolha, irParaEtapa, regioesReveladas, resultadoNaAula, pedidoDaAula, regiaoDeVolta,
    selecaoDeVolta, lugarDe, teclaNaAula, COMANDOS_NA_AULA, SAEM_DA_AULA_ANTES, CLASSE_AULA, type PontoDeRetorno, type EstadoDaAula } from "./aula";
  import { lerRegua, gravarRegua, caminhoDaRegua, lerGrade, CHAVE_GRADE, numerosDaRegua, faixaNaRegua, CHAVE_REGUA, ESPESSURA_REGUA } from "./regua";
  import { lerNivel, lerCompactas, gravarCompactas, alternarNivel, aplicarInterface, menusDoNivel, CHAVE_NIVEL, CHAVE_COMPACTAS,
    lerEstilo, estiloDoComando, marcasDoEstilo, aplicarEstilo, NOME_DO_ESTILO, CHAVE_ESTILO, estiloInicial, CHAVE_ESTILO_FABRICA } from "../nivel";
  import type { TelaAjuda } from "../ajuda";
  import { lerMudancas, avisoAoAbrir, lerConfigIa } from "../ia";
  import { umaVolta, avisoDaMudanca, recusaNaVolta, reescritaSemEntrada, type PedidoDoAgente, type Atendente,
    type EstadoDaFolha } from "./agenteAberto";
  import Paleta from "./Paleta.svelte";
  import QuadroConstantes from "./QuadroConstantes.svelte";
  import Autocompletar from "./Autocompletar.svelte";
  import { aposNumero, podeCompletar, fimDoNome, unidadeInteira, palavraAntesDoCursor, textoAntesDoCursor, itensDaLista, listaAindaVale, teclaNaLista, argumentosDaLinha, variaveisDaFolha, funcoesDaFolha, type ItemCatalogo, type ModoLista } from "../autocompletar";
  import { textoDoErro } from "../erroSistema";
  import { lerEstado, CHAVE as CHAVE_PALETA, destinoDaPaleta, cabeAoLado, type EstadoPaleta } from "../paleta";


  const soltarEntrada = segurarEntrada(globalThis.sessionStorage, window); // antes de qualquer outro ouvinte
  const hist = new Historico<Folha>(folhaNova(), mesmaFolha); // folha nova com a substituição ligada
  let folha: Folha = $state(hist.atual);
  let selecao: string[] = $state([]);
  // pacote a a região em edição, o ponto de inserção, o retângulo de seleção e a tecla que criou a fórmula
  let editId: string | null = $state(null);
  let ponto: Ponto | null = $state(null);
  // laço (retângulo de seleção) em px da tela: nasce em qualquer ponto da área de trabalho; vira laço ao passar do
  // limiar (laco.ts); antes disso, é clique
  let retangulo: { x0: number; y0: number; x1: number; y1: number; ativo: boolean } | null = $state(null);
  // As instâncias identificam a edição, inclusive quando um novo documento reutiliza o mesmo id.
  let filas: Record<string, FilaFormula> = $state({});
  // Há fila? Pelo valor, e não por Object.hasOwn: depois de `filas = { ...filas }`, o proxy do Svelte continua dizendo que a chave
  // apagada existe. Ler os passos dela dava erro no meio da tecla, e o Esc não saía mais da edição.
  function semFila(id: string) { if (filas[id] instanceof FilaFormula) { filas[id].concluir(); delete filas[id]; } }

  /** O que está digitado num campo que só entrega ao perder o foco entra na folha (confirmar.ts). Com a folha emprestada ao papel, não. */
  function confirmarEdicao() { if (!noPapel) confirmarCampos(window, flushSync); }

  /** `aMais`: o pedido de salvar continua esperando depois do prazo curto, com o aviso de gravação pendente. */
  async function aguardarEntrada(aMais = 0) {
    // Um Enter na fila pode abrir outra fórmula com o restante das teclas.
    const doc = docId;
    while (doc === docId) {
      const pendentes = Object.values(filas).filter(f => f.passos.length);
      if (!pendentes.length) return;
      const chegaram = Promise.all(pendentes.map(f => f.concluida));
      let prontas = await comPrazo(chegaram, PRAZO_FECHAR_MS);
      if (!prontas && aMais && doc === docId) {
        situacao = t('folha.gravacao_pendente_esperando_formula_receber');
        prontas = await comPrazo(chegaram, aMais);
      }
      if (!prontas) {
        situacao = t('folha.nao_formula_ainda_recebeu_teclas');
        throw new Error(situacao);
      }
    }
    throw new Error(t('folha.memorial_mudou_durante_edicao'));
  }
  // a fórmula que virou texto, e o que segue nele
  let continuar: { id: string; texto: string } | null = $state(null);
  let convertendo: string | null = null;
  // paleta e menu Fórmula, casos b, c e d: o que entra na fórmula quando o editor dela abrir
  let pendente: { id: string; latex: string; fim: boolean } | null = $state(null);
  let arrasto: { ids: string[]; x0: number; y0: number; dx: number; dy: number } | null = $state(null);
  let resultados: Record<string, Bloco> = $state({});
  // fórmulas com a tabela da faixa aberta inteira ("mostrar tudo"; vale na tela, no PDF e na
  // imagem). Falta para a 1.0: a escolha fica gravada no .mcl (`tabela: toda`, numeros.ts)
  const tabelasTodas = $derived(folha.regioes.filter((r) => r.tipo === "formula" && tabelaToda(folha, r.id)).map((r) => r.id));
  // falta para a 1.0: no papel, a tabela longa sai em pedaços (tabelaPaginas.ts); fora do papel, vazio
  let pedacos: Record<string, PedacoDaTabela> = $state({});
  let noPapel = false;
  let situacao = $state("");
  let guardadas: ReturnType<typeof copiar> = [];
  let presosGuardados: Anotado<any>[][] = []; // o que estava preso em cada uma das guardadas, na mesma ordem: só na memória, nunca na folha nem no arquivo
  let ultimoPonto: [number, number, number] = [1, 20, 20];
  /** a última região criada por comando neste documento: a próxima sem ponto entra logo abaixo dela */
  let ultimaCriada: { doc: string; id: string } | null = null;
  let paginas: HTMLDivElement[] = $state([]);
  let pedido = 0;
  let espera: ReturnType<typeof setTimeout> | undefined;
  /** Achado 14: o cálculo passou de MOSTRAR_CANCELAR_MS e a barra mostra "Calculando… Cancelar". */
  const MOSTRAR_CANCELAR_MS = 1000;
  let calculandoLongo = $state(false);
  // estado do documento à vista (Profissional): o cálculo em andamento e a última falha do motor ou do salvar
  let calculando = $state(false);
  let erroCalculo = $state(false);
  let erroSalvar = $state(false);
  let mensagemSalvar = $state('');
  let esperaRecuperacao: ReturnType<typeof setTimeout> | undefined;
  let alcaArquivo: any = $state.raw(null); // o arquivo aberto ou salvo (folha/caixaArquivo.ts: caminho na janela)
  let nomeArquivo = $state(SEM_NOME);
  // o documento da sessão (B01 e B05, folha/documento.ts): a revisão sobe a cada mudança da folha; a salva é a do
  // último Salvar (ou da abertura). Diferentes: há mudança não salva, e a cópia de recuperação deste documento vale.
  let docId = novoDocId();
  /** O que ficou preso num expoente ou numa fração, por linha deste documento. Fica aqui porque a linha que muda de página, ou a seção que se fecha, refaz o editor. Folha aberta de um arquivo começa sem nada. */
  let presosDoDoc = { doc: "", linhas: new Map<string, Anotado<any>[]>() };
  function presosDe(id: string): Anotado<any>[] {
    if (presosDoDoc.doc !== docId) presosDoDoc = { doc: docId, linhas: new Map() };
    let deles = presosDoDoc.linhas.get(id);
    if (!deles) presosDoDoc.linhas.set(id, deles = []);
    return deles;
  }
  let revisao = $state(0);
  let revisaoSalva = $state(0);
  // arquivo de uma versão mais nova do formato: aberto só para leitura (o motivo, ou null)
  let somenteLeitura: string | null = $state(null);
  // (o aberto só para leitura nunca tem o que salvar: o aviso fica na tela o tempo todo)
  const naoSalva = $derived(!somenteLeitura &&
    (revisao !== revisaoSalva || Object.values(filas).some(f => f.passos.length > 0)));
  const estadoDoc = $derived(estadoDoDocumento({ somenteLeitura: !!somenteLeitura, naoSalva, calculando, erro: erroCalculo || erroSalvar }));
  // as cópias de recuperação que a janela ofereceu ao abrir (a primeira aparece na faixa)
  let recuperaveis: CopiaGuardada[] = $state([]);
  const recuperavel = $derived(recuperaveis[0] ?? null);
  let falhaDaCopia = ""; // o último aviso de falha da cópia de recuperação (vai para a pergunta de sair, reauditoria, achado 4)
  let detalheDaCopia = ""; // o texto e o código do Windows, só no detalhe recolhido da pergunta (prova da rc.1, achado 3)
  const rec = new Recuperacao({ gravar: gravarRecuperacao, descartar: descartarRecuperacao }, (m, d) => { situacao = m; falhaDaCopia = m; detalheDaCopia = d; });
  // a pergunta antes de trocar de documento com mudança não salva
  let perguntaPapel: { texto: string; responder: (continuar: boolean) => void } | null = $state(null);
  let pergunta: { texto: string; responder: (r: "salvar" | "descartar" | "cancelar") => void } | null = $state(null);
  // a pergunta de sair quando a cópia de recuperação falhou ou demorou (reauditoria, achado 4)
  let perguntaSair: { texto: string; detalhe: string; responder: (r: "tentar" | "salvar_como" | "sair" | "ficar") => void } | null = $state(null);
  let constantes: Constante[] = $state([]);
  let mostrarConstantes = $state(false);
  let ultimoCampo: any = null; // a última fórmula com foco: o quadro de constantes insere nela
  // autocompletar
  let catalogo: ItemCatalogo[] = $state.raw([]);
  let estadoDoCatalogo: EstadoDoCatalogo = $state("carregando");
  const unidadesDoCatalogo: ReadonlySet<string> = $derived(new Set(catalogo.filter((c) => c.tipo === "unidade").map((c) => c.nome)));
  let listaPedida: { campo: any; modo: ModoLista; antes: string } | null = null; // Ctrl+Espaço antes de o catálogo chegar: a lista abre quando ele chega
  const pedirCatalogo = pedidoDoCatalogo<ItemCatalogo>(listarCatalogo, (estado, lista) => {
    estadoDoCatalogo = estado;
    if (!lista) return;
    catalogo = lista;
    const aberta = ac ?? listaPedida;
    listaPedida = null;
    if (aberta?.campo?.isConnected && document.activeElement === aberta.campo && (aberta === ac || listaAindaVale((aberta as { antes: string }).antes, textoAntes(aberta.campo)))) mostrarLista(aberta.campo, aberta.modo);
  });
  let ac: { itens: ItemCatalogo[]; indice: number; x: number; y: number; palavra: string; campo: any; lugar: string; modo: ModoLista; andou: boolean } | null = $state(null); // andou: com a seta para cima ou para baixo
  // copiar como imagem. As escolhas ficam para o próximo Ctrl+Shift+C.
  let ppp: Ppp = $state(300);
  let fundo: Fundo = $state("branco");
  let mostrarImagem = $state(false);
  // Configurar página (papel, orientação, empurrar) e os nomes nos botões da barra (lembrados)
  let mostrarPagina = $state(false);
  let rotulos = $state(globalThis.localStorage?.getItem("mclivre.rotulos") === "sim");
  $effect(() => { try { localStorage.setItem("mclivre.rotulos", rotulos ? "sim" : "nao"); } catch { /* sem armazenamento */ } });
  $effect(() => { mudarTitulo(naoSalva ? `${nomeNaTela(nomeArquivo)} *` : nomeArquivo); }); // o * marca mudança não salva
  // menus, painel IA, Ajuda, zoom e grade
  let painelIa: "config" | "mudancas" | "registro" | null = $state(null);
  let informacao: "atalhos" | "sobre" | "licencas" | null = $state(null);
  let avisoAgente = $state("");
  // o agente de IA no memorial aberto (agenteAberto.ts). O selo mostra o nível 4 e pausa o agente.
  let agenteNivel4 = $state(false);
  let agentePausado = $state(false);
  let agenteOcupado = $state(""); // texto da faixa enquanto a folha gera um PDF para o agente
  // PDF e imagem com o MC Livre fechado (janela/src/exportar.rs): esta janela, fora da tela, só atende um pedido de
  // exportar do agente e fecha; não lê nem grava a cópia de recuperação (ela é do professor)
  let soExportar = false;
  const caminhoAberto = $derived(daJanela(alcaArquivo) ? alcaArquivo.caminho : null);
  $effect(() => {
    const c = caminhoAberto;
    if (naJanela()) (globalThis as any).__TAURI_INTERNALS__.invoke("agente_anunciar", { caminho: c }).catch(() => {});
  });
  let zoom = $state(1);
  let larguraJanela = $state(globalThis.innerWidth ?? 1400); // a paleta presa cabe ao lado da folha? (paleta.ts)
  let mostrarGrade = $state(lerGrade(globalThis.localStorage?.getItem(CHAVE_GRADE) ?? null));
  $effect(() => { try { localStorage.setItem(CHAVE_GRADE, mostrarGrade ? 'sim' : 'nao'); } catch { /* sem armazenamento */ } });
  // paleta de funções, lembrada entre uma sessão e outra
  let paleta: EstadoPaleta = $state(lerEstado(globalThis.localStorage?.getItem(CHAVE_PALETA) ?? null));
  let painelPaleta: ReturnType<typeof Paleta> | undefined = $state();
  // Ajuda, casas e notação, Procurar, Recentes, versão nova e modo projetor (lembrados os dois últimos)
  let ajuda: TelaAjuda | null = $state(null);
  let quadroCasas: { alvo: "regiao" | "folha"; id: string | null } | null = $state(null);
  /** o quadro da tabela de dados, com o texto que já veio colado */
  let quadroDados: { texto: string } | null = $state(null);
  let quadroCampo: string | null = $state(null); // a definição que vira campo do aluno
  /** Campos que nasceram sem unidade na fórmula: a unidade escrita neles é do aluno, e ele pode trocá-la. Vale enquanto a trava e o memorial são os
   *  mesmos; depois, a unidade que está na fórmula é a de quem montou a folha. */
  let unidadesDoAluno: string[] = $state([]);
  let voltas = $state(0); // reler o modelo após Desfazer, Refazer ou uma edição recusada
  /** só os campos do aluno mudam (campos.ts) */
  const trancada = $derived(folhaTrancada(folha));
  /** a pessoa foi a outro programa depois de copiar aqui: o Ctrl+V olha primeiro o que ela trouxe de lá */
  let saiuDepoisDeCopiar = false;
  let procurando = $state(false);
  let recentes = $state(lerRecentes(globalThis.localStorage?.getItem(CHAVE_RECENTES) ?? null));
  $effect(() => { try { localStorage.setItem(CHAVE_RECENTES, JSON.stringify(recentes)); } catch { /* sem armazenamento */ } });
  let mostrarRecentes = $state(false);
  let mostrarModelos = $state(false);
  let mostrarVersao = $state(false);
  // o modo projetor virou o Modo aula (folha/aula.ts): começa sempre fora e não é lembrado (a chave antiga do
  // projetor fica onde estava, só para a escolha do estilo de fábrica). A classe `projetor` (letra maior, contraste)
  // vale durante a aula, junto com a `aula`.
  let aula: EstadoDaAula | null = $state(null);
  let retornoAula: PontoDeRetorno | null = null;
  // o cálculo à parte da aula (substituição ligada): só a tela da aula lê; exportar e salvar nunca
  let resultadosAula: Record<string, Bloco> = $state({});
  let chaveAula: string | null = null;
  // a folha emprestada ao papel (PDF, impressão, PDF do agente): a tela mostra os resultados de sempre
  let imprimindo = $state(false);
  const projetor = $derived(aula !== null);
  const etapasAula = $derived(aula ? etapasDaFolha(folha) : []);
  const reveladas = $derived(aula ? regioesReveladas(folha, aula.etapa) : new Set<string>());
  $effect(() => { aplicarProjetor(projetor); globalThis.document?.documentElement.classList.toggle(CLASSE_AULA, projetor); });
  $effect(() => { try { localStorage.setItem(CHAVE_PALETA, JSON.stringify(paleta)); } catch { /* sem armazenamento */ } });
  // nível básico ou completo e barras compactas (nivel.ts), lembrados
  let nivel = $state(lerNivel(globalThis.localStorage?.getItem(CHAVE_NIVEL) ?? null));
  let compactas = $state(lerCompactas(globalThis.localStorage?.getItem(CHAVE_COMPACTAS) ?? null));
  $effect(() => {
    aplicarInterface(nivel, compactas);
    try { localStorage.setItem(CHAVE_NIVEL, nivel); localStorage.setItem(CHAVE_COMPACTAS, gravarCompactas(compactas)); } catch { /* sem armazenamento */ }
  });
  // o estilo da interface (Clássica ou Profissional), independente do nível e das barras compactas. Só a
  // escolha feita em Exibir → Estilo da interface se grava (no executar); trocar o estilo não toca na folha.
  // De fábrica: Profissional em instalação nova, Clássica para quem já usava (nivel.ts, estiloInicial). Lido antes de
  // qualquer efeito gravar as preferências desta versão.
  const inicioDoEstilo = (() => {
    try {
      const ls = globalThis.localStorage;
      return estiloInicial((k) => ls?.getItem(k) ?? null, ls ? Object.keys(ls) : []);
    } catch { return { estilo: lerEstilo(null), fabrica: lerEstilo(null), gravarFabrica: false }; }
  })();
  if (inicioDoEstilo.gravarFabrica) { try { localStorage.setItem(CHAVE_ESTILO_FABRICA, inicioDoEstilo.fabrica); } catch { /* sem armazenamento */ } }
  let estilo = $state(inicioDoEstilo.estilo);
  $effect(() => { aplicarEstilo(estilo); });
  const menusVisiveis = $derived(menusDoNivel(menusDoEstilo(estilo), nivel));
  // Exibir → Régua (regua.ts), lembrada
  let regua = $state(lerRegua(globalThis.localStorage?.getItem(CHAVE_REGUA) ?? null));
  $effect(() => { try { localStorage.setItem(CHAVE_REGUA, gravarRegua(regua)); } catch { /* sem armazenamento */ } });

  // o nome de uma função da folha não se traduz, nem vira o de uma função pronta (sintaxe.ts)
  const definidas = $derived([...funcoesDefinidas(folha.regioes.filter((r) => r.tipo === "formula").map((r) => r.conteudo))].sort().join(" "));
  $effect.pre(() => { funcoesNaTela.set(new Set(definidas ? definidas.split(" ") : [])); });

  // o que está dentro das seções fechadas não aparece na tela
  const ocultas = $derived(escondidas(folha));
  const visiveis = $derived(folha.regioes.filter((r) => !ocultas.has(r.id)));
  const largura = $derived(tamanhoPagina(folha)[0]);
  const altura = $derived(tamanhoPagina(folha)[1]);
  const total = $derived(numeroDePaginas(folha) + 1); // sempre uma página em branco no fim
  const impressas = $derived(paginasImpressas(folha.regioes.length ? numeroDePaginas(folha) : 0));
  const hoje = dataBr(new Date());
  // o cabeçalho e o rodapé de cada página ({titulo} sem título escrito mostra o nome do arquivo, como antes)
  const cabRod = $derived(folha.cabecalhoRodape ?? deFabrica());
  // o PDF do agente de outro memorial (pdfDe) põe aqui o nome do arquivo dele; senão, o da tela
  let nomeDoPapel: string | null = $state(null);
  const nomeDosCampos = $derived(nomeDoPapel ?? nomeNaTela(nomeArquivo));
  const valoresDosCampos = $derived({ titulo: folha.titulo || nomeDosCampos, arquivo: nomeDosCampos, data: hoje, paginas: impressas,
    autor: folha.autor ?? "" });
  function faixasDe(pagina: number) { return faixasDaPagina(cabRod, pagina, valoresDosCampos); }

  // ---- o cabeçalho e o rodapé editados na própria página (EdicaoFaixa.svelte; regras em cabecalho.ts) ----
  const FAIXAS: QualFaixa[] = ["cabecalho", "rodape"];
  let edicaoFaixa = $state<{ pagina: number; faixa: QualFaixa; primeira: boolean; base: CabecalhoRodape; lugar: Lugar } | null>(null);
  let menuFaixa = $state<{ x: number; y: number; pagina: number; faixa: QualFaixa } | null>(null);

  /** Clique duplo (ou "Editar" do menu): abre a edição no lugar; com a primeira página diferente, vale a da página
   *  clicada. Desligado, liga só na hora de gravar, e só se algo for escrito. */
  function editarFaixa(pagina: number, faixa: QualFaixa, lugar: Lugar = "esquerda") {
    if (trancada) { situacao = AVISO_TRANCADA; return; }
    menuFaixa = null;
    soltarFoco();
    editId = null;
    selecao = [];
    ponto = null;
    const base = ligarParaEditar(cabRod, faixa);
    edicaoFaixa = { pagina, faixa, primeira: usaPrimeira(base, pagina), base, lugar };
  }

  /** Esc, Enter ou clique fora: tudo o que mudou entra de uma vez (uma entrada no Ctrl+Z); nada mudou, nada entra. */
  function terminarFaixa(partes: Partes, logo: string | null, logoLugar: Lugar, segue = false) {
    const e = edicaoFaixa;
    if (!e) return;
    if (!segue) edicaoFaixa = null;
    const novo = fimDaEdicao(cabRod, e.base, e.faixa, e.primeira, partes, logo, logoLugar);
    if (novo) aplicar({ ...folha, cabecalhoRodape: novo });
  }

  /** "Remover cabeçalho" e "Remover rodapé" (na edição e no menu): um passo no Ctrl+Z. */
  function removerDaPagina(pagina: number, faixa: QualFaixa) {
    edicaoFaixa = null;
    menuFaixa = null;
    if (faixaVazia(cabRod, faixa, pagina)) return;
    aplicar({ ...folha, cabecalhoRodape: removerFaixa(cabRod, faixa, usaPrimeira(cabRod, pagina)) });
  }

  function acaoDoMenuFaixa(acao: string, m: { pagina: number; faixa: QualFaixa }) {
    menuFaixa = null;
    if (acao === "editar") editarFaixa(m.pagina, m.faixa);
    else if (acao === "remover") removerDaPagina(m.pagina, m.faixa);
    else if (acao === "configurar") { edicaoFaixa = null; mostrarPagina = true; }
  }

  /** A parte (esquerda, centro, direita) pelo ponto do clique na faixa. */
  function lugarNoClique(e: MouseEvent): Lugar {
    const r = (e.currentTarget as HTMLElement).getBoundingClientRect();
    const f = r.width ? (e.clientX - r.left) / r.width : 0;
    return f < 1 / 3 ? "esquerda" : f < 2 / 3 ? "centro" : "direita";
  }

  function pxPorMm(): number {
    const p = paginas[0];
    return p ? p.getBoundingClientRect().width / largura : 0;
  }

  /** `daTrava`: o que vale também com a folha trancada (destrancar, abrir uma seção, mostrar tudo, o lote do agente). */
  function aplicar(nova: Folha, chave: string | null = null, daTrava = false) {
    // a folha da tela está emprestada ao papel ou ao PDF do agente: uma mudança feita nela iria para o documento com o
    // conteúdo da folha emprestada (B06). As teclas ficam presas nesse tempo (teclaAntes); isto é a última trava.
    if (noPapel) { situacao = t('folha.folha_ocupada_pdf_tente_novo'); return; }
    if (nova === folha && chave?.startsWith("conteudo:")) {
      voltas++; // o editor já mostrou a tecla. Repor o conteúdo ainda válido, sem criar histórico.
      avisarMudancaDeOrdem();
      return;
    }
    if (!daTrava && folhaTrancada(folha) && !soMudaCampos(folha, nova)) { situacao = AVISO_TRANCADA; return; }
    // o Desfazer devolve o contador de ids: a linha nova pode ter o id de uma que se desfez, e não herda o aviso dela
    for (let k = folha.proximo; k < nova.proximo; k++) presosDoDoc.linhas.delete(`r${k}`);
    folha = hist.fazer(respeitarQuebras(nova), chave); // nada fica abaixo de uma quebra de página
    folhaMudou();
  }

  /** A folha do documento mudou (edição, Desfazer, Refazer, lote do agente): revisão nova, cálculo e cópia. */
  function folhaMudou() {
    revisao++;
    avisoDoIdioma = "";
    agendarCalculo();
    clearTimeout(esperaRecuperacao);
    esperaRecuperacao = setTimeout(guardarCopia, ESPERA_RECUPERACAO_MS);
  }

  /** Grava agora a cópia de recuperação da folha do documento (B05). A folha é a do histórico, nunca a emprestada
   *  ao papel ou ao PDF do agente. `repassarFalha`: a promessa falha junto com a gravação (o fechar, reauditoria, achado 4). */
  function guardarCopia(repassarFalha = false): Promise<void> {
    clearTimeout(esperaRecuperacao);
    if (soExportar || !naJanela()) return rec.esperar();
    if (Object.values(filas).some(f => f.passos.length)) {
      const pronta = aguardarEntrada().then(() => guardarCopia(repassarFalha));
      return repassarFalha ? pronta : pronta.catch(() => {});
    }
    if (somenteLeitura || revisao === revisaoSalva) return rec.esperar();
    const f = hist.atual;
    const vez = rec.gravar(docId, alcaArquivo ? nomeArquivo : "", revisao, () => paraTexto(folhaParaArquivo(f)));
    // a falha já aparece na situação; só o fechar (reauditoria, achado 4) espera saber dela
    return repassarFalha ? vez : vez.catch(() => {});
  }

  /** Folha aberta com uma conta por cima da outra: depois do primeiro cálculo, com os tamanhos já medidos, a de baixo na leitura desce. No arquivo, só se a pessoa salvar. */
  let separarAoAbrir = false;
  async function separarDepoisDeMedir() {
    separarAoAbrir = false;
    const doc = docId;
    await tick(); await desenhado(); await new Promise((ok) => setTimeout(ok, 50));
    if (docId !== doc || noPapel) return;
    const nova = separarCobertas(folha);
    if (nova !== folha) trocarSemEntrada(nova);
  }

  function trocarSemEntrada(nova: Folha) {
    folha = hist.substituir(respeitarQuebras(nova));
    agendarCalculo();
  }

  function agendarCalculo() {
    clearTimeout(espera);
    espera = setTimeout(recalcular, 400);
  }

  /** Imagem nova a partir dos bytes de um arquivo (botão, colar ou arrastar), no ponto pedido. */
  async function inserirImagem(arquivo: Blob, pagina: number, x: number, y: number) {
    try {
      const bytes = new Uint8Array(await arquivo.arrayBuffer());
      const { url } = validarImagem(bytes);
      conferirTamanhoNoArquivo(folha, url); // B03: avisa antes, a folha não muda
      const [nova, id] = criarRegiao(folha, "imagem", pagina, x, y, url, tamanhoDoPngMm(bytes)); // PNG: pelos ppp dele
      if (!id) { avisarMudancaDeOrdem(); return; }
      aplicar(nova);
      selecao = [id];
      situacao = "";
    } catch (e) {
      situacao = t('folha.imagem_recusada', { e: textoDoErro(e) });
    }
  }

  async function escolherImagem() {
    try {
      const alca = await escolherParaAbrir("imagem");
      if (!alca) return;
      const { bytes } = await lerDa(alca);
      await inserirImagem(new Blob([bytes]), ultimoPonto[0], ultimoPonto[1], ultimoPonto[2]);
    } catch (e) {
      if (!cancelado(e)) situacao = t('folha.nao_consegui_abrir_imagem', { e: textoDoErro(e) });
    }
  }

  function colarImagem(e: ClipboardEvent) {
    if (mostrarConstantes) return;
    if (editando()) return; // dentro de um campo, o campo cuida
    const arquivo = [...(e.clipboardData?.files ?? [])].find((f) => f.type.startsWith("image/"));
    if (!arquivo) {
      if (aula || noPapel || quadroAberto() || painelIa || informacao) return;
      const texto = e.clipboardData?.getData("text/plain") ?? "";
      if (trancada) { if (texto) situacao = AVISO_TRANCADA; return; }
      if (pareceTabela(texto)) { e.preventDefault(); quadroDados = { texto }; }
      else if (saiuDepoisDeCopiar && guardadas.length) { e.preventDefault(); executar("colar"); }
      return;
    }
    e.preventDefault();
    inserirImagem(arquivo, ultimoPonto[0], ultimoPonto[1], ultimoPonto[2]);
  }

  /** As fórmulas da tabela de dados entram no ponto de inserção, num passo só do Desfazer. */
  function porDados(formulas: FormulaDeDados[], ajuste: { modelo: Modelo; x: Serie; y: Serie } | null) {
    const ultima = ultimaCriada?.doc === docId ? ultimaCriada.id : null;
    const [pagina, x, y] = lugarDaNova(folha, ponto, selecao, ultima);
    // sem ponto, abaixo do que está selecionado e alinhado com o que está mais à esquerda: sobra largura para as colunas
    const esquerda = ponto ? x : Math.min(x, ...folha.regioes.filter((r) => selecao.includes(r.id)).map((r) => r.x));
    const por = (onde: Ponto): [Folha, string[]] => {
      const [nova, ids] = inserirDados(folha, onde, formulas);
      if (!ajuste || !ids.length) return [nova, ids];
      const [com, mais] = inserirAjuste(nova, regioesDoAjuste(nova, ajuste.modelo, ajuste.x, ajuste.y), ids);
      return mais.length ? [com, [...ids, ...mais]] : [folha, []];
    };
    let [nova, ids] = por([pagina, esquerda, y]);
    if (!ids.length || foraDaOrdem(folha, nova, ids)) [nova, ids] = por(proximoLugarLivre(folha)); // no meio de uma seção trancada: para não perder a tabela, vai para o fim da folha
    if (!ids.length) { avisarMudancaDeOrdem(); return; }
    aplicar(nova);
    ultimaCriada = { doc: docId, id: ids[ids.length - 1] };
    selecao = ids;
    ponto = null;
    quadroDados = null;
    situacao = "";
  }

  function soltarArquivo(e: DragEvent, pagina: number) {
    const arquivo = [...(e.dataTransfer?.files ?? [])].find((f) => f.type.startsWith("image/"));
    if (!arquivo) return;
    e.preventDefault();
    const [x, y] = pontoMm(e, pagina);
    inserirImagem(arquivo, pagina, x, y);
  }

  function cancelado(e: unknown): boolean {
    return e instanceof DOMException && e.name === "AbortError";
  }

  /** Prova 14j: uma folha inteira nova (abrir, recuperar, novo) chega sem os resultados da folha de antes. Os ids se
   *  repetem de um memorial para outro (b1, b2...), e o resultado velho (uma tabela longa, por exemplo) aparecia na
   *  região nova com o mesmo id até o cálculo voltar; a medida dessa altura empurrava as regiões de baixo, às vezes
   *  para outra página. O `pedido` sobe para um cálculo da folha velha que ainda vinha não cair na nova. */
  function semResultadosVelhos() {
    pedido++;
    resultados = {};
    chaveCalculada = null;
  }

  /** O caminho único da troca de documento (abrir, novo, recuperar; auditoria B01): folha, histórico, resultados,
   *  destino, nome, marca de leitura e cópia de recuperação mudam juntos. O Ctrl+Z nunca volta ao memorial de antes,
   *  e o Ctrl+S nunca grava uma folha no destino de outra. Quem chama já perguntou (`podeTrocar`). */
  /** "Não salvar" na pergunta: o documento e a revisão que a pessoa mandou descartar (só isso libera a cópia de uma
   *  revisão que não foi salva). */
  let descarteAutorizado: { doc: string; rev: number } | null = null;

  function trocarDocumento(nova: Folha, destino: { alca: any; nome: string; doc?: string; somenteLeitura?: string | null }) {
    separarAoAbrir = true;
    const docAntes = docId, revAntes = revisao;
    const ate = descarteAutorizado?.doc === docAntes ? Math.max(descarteAutorizado.rev, revisaoSalva) : revisaoSalva;
    // última defesa: uma revisão que não foi salva nem descartada pela pessoa vai para a cópia antes de sair da tela
    if (revAntes > ate && destino.doc !== docAntes) guardarCopia();
    clearTimeout(espera);
    clearTimeout(esperaRecuperacao);
    semResultadosVelhos();
    soltarFoco();
    editId = null; selecao = []; ponto = null; pendente = null; filas = {}; continuar = null; arrasto = null; retangulo = null;
    edicaoFaixa = null; menuFaixa = null;
    folha = hist.reiniciar(respeitarQuebras(nova));
    // a cópia do documento de antes sai só até a revisão de fato salva, ou até a que a pessoa mandou não salvar
    // (reauditoria, achado 3): uma edição feita depois disso continua na cópia de recuperação
    descarteAutorizado = null;
    if (destino.doc !== docAntes) rec.descartar(docAntes, Math.min(ate, revAntes));
    if (erroSalvar) situacao = "";
    erroSalvar = false;
    docId = destino.doc ?? novoDocId();
    unidadesDoAluno = [];
    revisao++;
    revisaoSalva = destino.doc ? -1 : revisao; // a recuperada começa não salva (a cópia dela continua até salvar)
    alcaArquivo = destino.alca;
    nomeArquivo = destino.nome;
    somenteLeitura = destino.somenteLeitura ?? null;
    agendarCalculo();
  }

  /** Antes de trocar de documento com mudança não salva: Salvar, Não salvar ou Cancelar (B05). */
  async function podeTrocar(): Promise<boolean> {
    confirmarEdicao();
    if (Object.keys(filas).length) {
      try { await aguardarEntrada(); } catch { return false; }
    }
    if (!naoSalva) return true;
    const r = await new Promise<"salvar" | "descartar" | "cancelar">((responder) => {
      pergunta = { texto: alcaArquivo ? t('folha.nao_salva.com_nome', { arquivo: nomeArquivo }) : t('folha.nao_salva.sem_nome'), responder };
    });
    pergunta = null;
    if (r === "cancelar") return false;
    if (r === "salvar") {
      if (!(await salvar())) return false;
      // reauditoria, achado 3: uma edição feita enquanto o Salvar da pergunta gravava não está no arquivo. A troca para,
      // e a edição fica na tela (e na cópia de recuperação)
      if (naoSalva) {
        situacao = t('folha.memorial_mudou_enquanto_era_salvo');
        return false;
      }
      return true;
    }
    descarteAutorizado = { doc: docId, rev: revisao };
    return true;
  }

  async function novo() {
    if (!(await podeTrocar())) return;
    trocarDocumento(folhaNova(folha.papel, folha.orientacao), { alca: null, nome: SEM_NOME });
  }

  /** Recentes: o arquivo aberto ou salvo vai para o topo da lista, com a alça guardada para reabrir. */
  /** Arquivo → Modelos prontos: um memorial novo, sem nome e sem arquivo, com a folha do modelo. */
  async function abrirModelo(texto: string) {
    mostrarModelos = false;
    try {
      const lida = arquivoParaFolha(await deTexto(texto)); // primeiro lê: se falhar, a folha de agora fica
      if (!(await podeTrocar())) return;
      trocarDocumento(lida, { alca: null, nome: SEM_NOME });
      situacao = "";
    } catch (e) { situacao = t('folha.nao_consegui_abrir_modelo', { e: textoDoErro(e) }); }
  }

  function lembrar(alca: any, nome: string) {
    recentes = lembrarRecente(recentes, nome, new Date().toISOString());
    guardarAlca(nome, alca);
  }

  async function abrirRecente(nome: string) {
    mostrarRecentes = false;
    const alca = await lerAlca(nome);
    if (alca && (daJanela(alca) || (await alca.requestPermission?.({ mode: "readwrite" }).catch(() => "denied")) !== "denied")) return abrir(alca);
    situacao = t('folha.nao_achei_novo_abra_pelo', { nome });
    abrir();
  }

  /** A folha com que o Windows chamou o programa ("Abrir com"). Se não dá para abrir, a mensagem diz qual e por quê. */
  async function abrirDoComando(pedida: { caminho?: string; nome?: string; erro?: string } | null) {
    if (pedida?.erro) situacao = t('folha.nao_consegui_abrir', { e: pedida.erro });
    else if (daJanela(pedida)) await abrir(pedida);
  }

  async function abrir(alcaDada: any = null) {
    try {
      const alca = alcaDada ?? await escolherParaAbrir("mcl");
      if (!alca) return;
      // primeiro lê e confere o arquivo novo; se falhar ou o professor cancelar, a folha de agora fica inteira.
      // O contador é pego antes da primeira leitura: uma gravação que termine durante ela (ou durante a conversão)
      // invalida os bytes lidos (auditoria 3, achado 1)
      let gravacoesAntes = gravacoes;
      let arquivo = await lerDa(alca);
      let { folha: lidaDoMotor, resposta } = await deTextoComMarca(new TextDecoder().decode(arquivo.bytes));
      if (!(await podeTrocar())) return; // mudança não salva: perguntar antes
      // a troca foi autorizada para este documento nesta revisão; uma edição depois disso cancela a troca
      const autorizado = { doc: docId, rev: revisao };
      // o Salvar da pergunta (ou uma gravação anterior, talvez neste mesmo arquivo, por outro caminho ou por Salvar
      // como) pode ter terminado depois da leitura: espera a fila e relê os bytes de agora; se falhar, a folha fica
      for (let tentativa = 0; ; tentativa++) {
        await filaDeGravacao;
        if (gravacoes === gravacoesAntes) break;
        if (tentativa >= 3) throw new Error(t('folha.arquivo_mudou_varias_vezes_durante'));
        gravacoesAntes = gravacoes;
        arquivo = await lerDa(alca);
        ({ folha: lidaDoMotor, resposta } = await deTextoComMarca(new TextDecoder().decode(arquivo.bytes)));
      }
      // auditoria 3, achado 2: uma edição feita durante a releitura não está em arquivo nem na cópia; a troca para
      if (docId !== autorizado.doc || revisao !== autorizado.rev) {
        situacao = t('folha.memorial_mudou_enquanto_outro_abria');
        return;
      }
      const lida = arquivoParaFolha(lidaDoMotor);
      trocarDocumento(converterNaAbertura(lida), // também no arquivo antigo
        { alca, nome: arquivo.nome, somenteLeitura: marcaSomenteLeitura(resposta) });
      lembrar(alca, arquivo.nome);
      situacao = somenteLeitura ?? "";
      avisoAgente = "";
      lerMudancas(arquivo.nome).then((m) => { avisoAgente = avisoAoAbrir(m, arquivo.nome); }).catch(() => {});
    } catch (e) {
      if (!cancelado(e)) situacao = t('folha.nao_consegui_abrir', { e: textoDoErro(e) });
    }
  }

  /** Grava a folha do documento no destino. A revisão salva é a de quando o texto foi feito: uma edição durante a
   *  gravação continua não salva (e a cópia dela fica). As gravações vão em série (a mais nova termina por último), e
   *  cada uma leva o documento que a pediu: a resposta atrasada de A nunca muda o destino nem a revisão de B (reauditoria, achado 2). */
  let gravacoes = 0; // quantas gravações terminaram (o abrir relê o arquivo se alguma terminou durante a pergunta)
  let filaDeGravacao: Promise<unknown> = Promise.resolve();
  function gravarEmSerie(alca: any, docPedido: string): Promise<void> {
    const vez = filaDeGravacao.then(() => gravarEm(alca, docPedido));
    filaDeGravacao = vez.catch(() => {});
    return vez;
  }

  async function gravarEm(alca: any, docPedido: string) {
    if (docId === docPedido) confirmarEdicao();
    if (Object.keys(filas).length) await aguardarEntrada(PRAZO_GRAVAR_MS);
    const rev = revisao, doc = docId;
    if (doc !== docPedido) throw new Error(t('folha.memorial_mudou_antes_gravacao')); // outro documento entrou na tela
    // aberto só para leitura: a marca vai junto e o motor recusa (nunca regrava a versão mais nova como 1)
    const texto = await paraTexto({ ...folhaParaArquivo(hist.atual), ...(somenteLeitura ? { somente_leitura: true } : {}) });
    if (doc !== docId) throw new Error(t('folha.memorial_mudou_durante_gravacao')); // outro documento entrou na tela
    const nome = await gravarNa(alca, texto);
    gravacoes++;
    lembrar(alca, nome);
    if (doc !== docId) { // gravou no arquivo de A, mas a tela já é de B: B fica com o destino e a revisão dele
      await rec.descartar(doc, rev);
      return;
    }
    nomeArquivo = nome;
    alcaArquivo = alca;
    revisaoSalva = rev;
    erroSalvar = false;
    situacao = t('folha.salvo', { nomeArquivo });
    await rec.descartar(doc, rev);
  }

  /** true quando gravou. */
  async function salvarComo(): Promise<boolean> {
    if (somenteLeitura) { situacao = somenteLeitura; return false; } // arquivo de versão mais nova: não regrava
    confirmarEdicao(); // o título da folha dá o nome sugerido
    const doc = docId; // O destino e a mensagem pertencem ao documento que abriu a caixa.
    try {
      const sugerido = nomeParaSalvar(folha.titulo, recuperado?.doc === docId ? recuperado.nome : null);
      const alca = await escolherParaSalvar("mcl", sugerido);
      if (!alca) return false;
      await gravarEmSerie(alca, doc);
      return true;
    } catch (e) {
      if (doc === docId && !cancelado(e)) {
        erroSalvar = true;
        mensagemSalvar = situacao = t('folha.nao_consegui_salvar', { e: textoDoErro(e) });
      }
      return false;
    }
  }

  /** true quando gravou. Arquivo aberto só para leitura: Salvar e Salvar como ficam desligados (o motor nunca
   *  regrava a versão mais nova do formato como versão 1). */
  async function salvar(): Promise<boolean> {
    if (somenteLeitura) { situacao = somenteLeitura; return false; }
    if (!alcaArquivo) return salvarComo();
    const doc = docId;
    try {
      await gravarEmSerie(alcaArquivo, docId);
      return true;
    } catch (e) {
      if (doc === docId) {
        erroSalvar = true;
        mensagemSalvar = situacao = t('folha.nao_consegui_salvar', { e: textoDoErro(e) });
      }
      return false;
    }
  }

  /** A cópia guardada volta como documento novo, sem destino: o primeiro Ctrl+S pede Salvar como (B01). A cópia
   *  continua no disco, com o mesmo documento, até salvar ou descartar. */
  let recuperado: { doc: string; nome: string } | null = null; // o arquivo de onde veio a cópia: o Salvar sugere o nome dele
  async function recuperar() {
    const c = recuperavel;
    if (!c) return;
    try {
      const lida = arquivoParaFolha(await deTexto(c.texto));
      if (!(await podeTrocar())) return;
      recuperaveis = recuperaveis.slice(1);
      const nome = c.nome && c.nome !== SEM_NOME ? t('folha.nome_recuperado', { nome: c.nome }) : t('folha.sem_nome_recuperado');
      // o documento `antiga` (arquivo único de antes) ganha documento novo: a cópia velha sai
      const doc = c.doc === "antiga" ? undefined : c.doc;
      trocarDocumento(converterNaAbertura(lida), { alca: null, nome, doc });
      if (!doc) { revisaoSalva = -1; rec.descartar("antiga", Infinity); guardarCopia(); }
      recuperado = c.nome && c.nome !== SEM_NOME ? { doc: docId, nome: c.nome.replace(t('folha.nome_recuperado', { nome: '' }), '') } : null; // recuperada duas vezes, o nome já trazia a marca
      situacao = c.nome && c.nome !== SEM_NOME ? t('folha.recuperado.com_nome', { nome: c.nome }) : t('folha.recuperado.sem_nome');
    } catch (e) {
      situacao = t('folha.nao_consegui_recuperar', { e: textoDoErro(e) });
      recuperaveis = recuperaveis.slice(1);
    }
  }

  async function descartar() {
    const c = recuperavel;
    recuperaveis = recuperaveis.slice(1);
    if (c) rec.descartar(c.doc, Infinity);
  }

  /** Antes de sair (X da janela ou Arquivo → Sair): guarda a cópia da última edição, com prazo, e fecha (B05).
   *  reauditoria, achado 4: a janela só sai com a cópia gravada (ou sem nada a guardar) ou com o "Sair mesmo assim" da
   *  pessoa. Se a cópia falha ou passa do prazo, a página avisa a janela que está cuidando (o prazo do Rust para de
   *  valer) e pergunta: Tentar de novo, Salvar como, Sair mesmo assim ou Não sair. */
  let saindo = false;
  async function sairGuardando() {
    if (saindo) return; // outro X durante a gravação ou a pergunta: a pergunta já está na tela
    saindo = true;
    const invocar = (c: string, a: unknown = undefined): Promise<any> => (globalThis as any).__TAURI_INTERNALS__?.invoke(c, a);
    try {
      try { await invocar("fechar_pagina", { cuidando: true }); } catch { /* janela antiga: segue o prazo dela */ }
      for (;;) {
        confirmarEdicao();
        const rev = revisao;
        falhaDaCopia = "";
        detalheDaCopia = "";
        const gravou = await comPrazo(guardarCopia(true), PRAZO_FECHAR_MS);
        if (gravou && revisao === rev) break; // a cópia da última edição está no disco (ou não havia o que guardar)
        if (gravou) continue;                 // edição nova durante a gravação: guarda de novo
        const r = await new Promise<"tentar" | "salvar_como" | "sair" | "ficar">((responder) => {
          perguntaSair = { texto: falhaDaCopia ? `${falhaDaCopia}.` : t('folha.copia_recuperacao_demorando_gravar'),
            detalhe: falhaDaCopia ? detalheDaCopia : "", responder };
        });
        perguntaSair = null;
        if (r === "sair") break; // a pessoa escolheu sair sem a cópia
        if (r === "ficar") {
          try { await invocar("fechar_pagina", { cuidando: false }); } catch { /* a janela já fechando */ }
          return;
        }
        if (r === "salvar_como") await salvarComo(); // salvou: a volta seguinte não tem o que guardar
      }
      try { await invocar("sair"); } catch { /* a janela já fechando */ }
    } finally {
      saindo = false;
    }
  }

  /** Exibir → Idioma: guarda a folha inteira na cópia de recuperação (também a salva), guarda a escolha e carrega a página
   *  de novo; `voltarDoIdioma` a põe de volta. Se algo falha antes disso, a tela e o idioma ficam como estavam. */
  // a tradução sem revisão de falante nativo avisa até a pessoa fechar, uma vez em cada língua (também quando veio do Windows)
  const CHAVE_EXPERIMENTAL = "mclivre-aviso-experimental";
  let avisoExperimental = $state(!!experimental(t.idioma) && globalThis.localStorage?.getItem(CHAVE_EXPERIMENTAL) !== t.idioma);
  function fecharExperimental() {
    avisoExperimental = false;
    try { localStorage.setItem(CHAVE_EXPERIMENTAL, t.idioma); } catch { /* sem armazenamento */ }
  }
  let trocandoIdioma = false;
  let avisoDoIdioma = $state(""); // à parte da situação, que cada conta terminada limpa; sai na próxima edição
  /** Exibir → Números: a escolha vale ao abrir a página, e a folha volta pelo mesmo caminho da troca de idioma. */
  const guardarNotacao = (n: Notacao) => localStorage.setItem(CHAVE_NOTACAO, JSON.stringify(n));
  async function trocarIdioma(id: Idioma, notacao: Notacao | null = null) {
    if ((id === t.idioma && !notacao) || trocandoIdioma) return;
    if (noPapel || agenteOcupado || pergunta || perguntaPapel || saindo) { situacao = t('folha.idioma_espere'); return; }
    trocandoIdioma = true;
    let copiou = false;
    try {
      if (aula) await sairDaAula();
      confirmarEdicao();
      soltarFoco();
      await tick();
      await aguardarEntrada();
      await filaDeGravacao;
      if (!naJanela() && !(await podeTrocar())) return; // no navegador não há cópia de recuperação
      const comCopia = naJanela() && !somenteLeitura && (folha.regioes.length > 0 || naoSalva || !!alcaArquivo);
      if (comCopia) { // a conta em andamento seguraria o motor, que escreve a cópia
        clearTimeout(espera);
        clearTimeout(esperaRecuperacao);
        pedido++;
        cancelarCalculo().catch(() => {});
      }
      for (;;) {
        const rev = revisao;
        if (comCopia) {
          const texto = await paraTexto(folhaParaArquivo(hist.atual));
          await rec.esperar();
          await gravarRecuperacao(docId, alcaArquivo ? nomeArquivo : "", texto);
          copiou = true;
        }
        if (notacao) guardarNotacao(notacao); else await guardarIdioma(id);
        if (revisao === rev) break; // uma edição no meio do caminho: guarda de novo
      }
      sessionStorage.setItem(CHAVE_VOLTA, escreverVolta({ doc: comCopia ? docId : null, nome: nomeArquivo, alca: alcaArquivo, salva: revisao === revisaoSalva,
        zoom, grade: mostrarGrade, notacao: !!notacao, rolagem: [window.scrollX, window.scrollY],
        presos: folha.regioes.flatMap((r) => presosDe(r.id).filter((x) => x.ativo).map((x): PresoNaVolta => [r.id, x.preso.onde, formulaNeutra(x.preso.trecho), x.escrita])) }));
      location.reload();
    } catch (e) {
      if (notacao) { try { guardarNotacao(NOTACAO); } catch { /* sem armazenamento */ } } else guardarIdioma(t.idioma).catch(() => {});
      if (copiou && !naoSalva) rec.descartar(docId, revisao);
      agendarCalculo();
      avisoDoIdioma = t('folha.nao_consegui_trocar_idioma', { e: textoDoErro(e) });
    } finally { trocandoIdioma = false; }
  }

  /** A folha de antes da troca de idioma volta à tela, com o arquivo e o estado de salva. Devolve as cópias que ainda se
   *  oferecem: se a volta falha, a desta folha continua entre elas. */
  async function voltarDoIdioma(volta: Volta, copias: CopiaGuardada[]): Promise<CopiaGuardada[]> {
    zoom = volta.zoom;
    mostrarGrade = volta.grade;
    const trocado = volta.notacao ? t('folha.notacao_trocada') : t('folha.idioma_trocado', { idioma: idiomasDoMenu(true).find((i) => i.id === t.idioma)!.nome });
    const copia = volta.doc ? copias.find((c) => c.doc === volta.doc) : undefined;
    try {
      if (copia) {
        const lida = arquivoParaFolha(await deTexto(copia.texto));
        if (revisao > 0) return copias; // a pessoa já começou outra coisa: a cópia fica na faixa
        trocarDocumento(lida, { alca: volta.alca, nome: volta.nome, doc: copia.doc });
        for (const [id, onde, trecho, escrita] of volta.presos ?? []) presosDe(id).push({ preso: { onde, trecho: formulaNaTela(trecho) }, escrita, ativo: true, conteudo: lida.regioes.find((r) => r.id === id)?.conteudo });
        if (volta.salva) { revisaoSalva = revisao; rec.descartar(copia.doc, revisao); }
        avisoDoIdioma = trocado;
        tick().then(() => window.scrollTo(volta.rolagem[0], volta.rolagem[1]));
      } else if (volta.alca) await abrir(volta.alca); // só para leitura: o arquivo não mudou na tela
      else if (volta.doc) throw new Error(t('folha.sem_motivo'));
      else avisoDoIdioma = trocado;
      return copias.filter((c) => c !== copia);
    } catch (e) {
      avisoDoIdioma = t('folha.idioma_folha_nao_voltou', { e: textoDoErro(e) });
      return copias;
    }
  }

  /** O pedido de cálculo da folha, em texto: os `resultados` valem para a folha cujo pedido é `chaveCalculada`. */
  function chaveDoCalculo(f: Folha): string { return JSON.stringify([regioesDoCalculo(f), folhaDoPedido(f)]); }
  let chaveCalculada: string | null = null;
  const contaDaTela = new ContaDaTela();
  let regioesDemais = false; // o último cálculo foi recusado por passar de LIMITE_REGIOES

  /** A folha do documento mudou o que se calcula desde o pedido de chave `chave`. A edição só agenda a conta nova para
   *  daqui a 400 ms (agendarCalculo), e o `pedido` só sobe quando ela começa: sem isto, a resposta da folha de antes
   *  que chegava nesse intervalo entrava como atual (sexta auditoria, D04). Uma mudança só de aparência mantém a
   *  chave e não descarta a conta. A comparação é com a folha do histórico, nunca com a emprestada ao papel. */
  function mudouDesde(chave: string): boolean { return chaveDoCalculo(hist.atual) !== chave; }

  /** "ok": os resultados são desta folha; "superado": outro cálculo veio depois; "erro": o motor falhou. */
  async function recalcular(): Promise<"ok" | "superado" | "erro"> {
    const meu = ++pedido;
    const regioes = regioesDoCalculo(folha), opcoes = folhaDoPedido(folha);
    const chave = JSON.stringify([regioes, opcoes]);
    const mostrar = setTimeout(() => { if (meu === pedido) calculandoLongo = true; }, MOSTRAR_CANCELAR_MS);
    calculando = true;
    try {
      // opção D: uma edição nova cancela a conta da folha anterior que ainda está no motor
      const resposta = await contaDaTela.calcular(chave, regioes, opcoes);
      if (meu !== pedido || mudouDesde(chave)) return "superado";
      resultados = lerResposta(resposta);
      if (separarAoAbrir) void separarDepoisDeMedir();
      chaveCalculada = chave;
      erroCalculo = false;
      situacao = ""; // o erro do pedido inteiro (erro_arquivo) já veio como ErroDoMotor (reauditoria, achado 7)
      return "ok";
    } catch (e) {
      if (meu !== pedido || mudouDesde(chave)) return "superado";
      // cancelado: a folha e os resultados ficam como estavam (os de antes desta conta); a próxima edição calcula
      erroCalculo = !(e instanceof CalculoCancelado);
      situacao = e instanceof CalculoCancelado
        ? t('folha.calculo_cancelado_folha_ficou_como')
        : e instanceof RegioesDemais ? `${e.message}.`
        : e instanceof ErroDoMotor ? t('folha.nao_consegui_calcular', { message: e.message }) : String(e);
      regioesDemais = e instanceof RegioesDemais;
      return "erro";
    } finally {
      clearTimeout(mostrar);
      if (meu === pedido) { calculandoLongo = false; calculando = false; }
    }
  }

  /** Botão "Cancelar" da barra: o motor encerra o trabalhador; a resposta "cancelado" chega pelo recalcular. */
  async function cancelarCalculoLongo() {
    clearTimeout(espera);
    try { await cancelarCalculo(); } catch { /* a conta já terminou */ }
  }

  /** Auditoria B02: copiar, salvar imagem, PDF e imprimir usam o cálculo da folha de agora, nunca o resultado de
   *  antes da última edição (a edição só agenda o cálculo para daqui a 400 ms). Sem esperar os 400 ms: calcula já,
   *  espera a resposta e a tela pintar; outra edição no meio manda calcular de novo. O motor falhou: lança, e a
   *  saída não sai com o resultado velho. */
  async function calculoEmDia(): Promise<void> {
    confirmarEdicao();
    if (Object.keys(filas).length) await aguardarEntrada();
    for (let vez = 0; vez < 5; vez++) {
      if (chaveDoCalculo(folha) === chaveCalculada) { await tick(); return; }
      clearTimeout(espera);
      if ((await recalcular()) === "erro") {
        if (regioesDemais) throw new RegioesDemais(); // o aviso diz o limite (prova da rc.1, achado 4)
        throw new Error(t('folha.nao_calculo_terminou', { situacao }));
      }
    }
    throw new Error(t('folha.folha_mudou_durante_calculo_tente'));
  }

  /** A mesma escrita e opções chegam ao motor com a folha aberta ou salva. */
  function regioesDoCalculo(folha: Folha): any[] {
    return itensDoMotor(folha, (r) => opcoesDoPedido(folha, r.id));
  }

  function pontoMm(e: MouseEvent, pagina: number): [number, number] {
    const caixa = paginas[pagina - 1].getBoundingClientRect();
    const k = caixa.width / largura;
    return [(e.clientX - caixa.left) / k, (e.clientY - caixa.top) / k];
  }

  /** As páginas como estão na tela agora (posição em px e px por mm), para o laço e o clique. */
  function paginasNaTela(): PaginaNaTela[] {
    return paginas.filter(Boolean).map((el, i) => {
      const c = el.getBoundingClientRect();
      return { pagina: i + 1, caixa: { left: c.left, top: c.top, width: c.width, height: c.height }, pxPorMm: c.width / largura };
    });
  }

  /** e o retorno de 14/12: apertar em qualquer vazio da área de trabalho (na folha ou no cinza em volta)
   *  começa um laço; soltar antes do limiar é clique (na folha, põe o ponto verde). Numa região, a capa dela cuida
   *  (move a região); na paleta, nos quadros e nos controles, nada muda. A captura do ponteiro segura o arrasto
   *  quando ele sai da folha ou passa sobre uma região. */
  function apertarNaArea(e: PointerEvent) {
    if (e.button !== 0 || aula) return;
    const alvo = e.target as HTMLElement;
    if (alvo.closest(".regiao, .paleta, button, input, select, textarea, [contenteditable], math-field, .zona-faixa, .edicao-faixa")) return;
    e.preventDefault(); // sem seleção de texto do navegador durante o arrasto
    soltarFoco();
    editId = null;
    retangulo = { x0: e.clientX, y0: e.clientY, x1: e.clientX, y1: e.clientY, ativo: false };
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
  }

  /** Onde fica a linha de texto de cada fórmula à vista, do topo da caixa ao pé das letras (o MathLive marca o pé com uma escora). */
  function pesDasLinhas(): PesDasLinhas {
    const k = pxPorMm(), pes: PesDasLinhas = {};
    for (const r of folha.regioes) {
      const caixa = r.tipo === "formula" ? document.querySelector(`.pagina .regiao[data-id="${CSS.escape(r.id)}"]`) : null;
      const escora = caixa?.querySelector("math-field")?.shadowRoot?.querySelector(".ML__strut")?.getBoundingClientRect();
      if (escora?.height) pes[r.id] = (escora.bottom - caixa!.getBoundingClientRect().top) / k;
    }
    return pes;
  }

  /** Clique duplo no vazio: põe o ponto e já abre a fórmula ali. */
  function cliqueDuploNaPagina(e: MouseEvent, pagina: number) {
    if (aula || e.target !== paginas[pagina - 1]) return;
    const [x, y] = pontoMm(e, pagina);
    if (regiaoNoPonto(folha, pagina, x, y)) return;
    ponto = pontoDoMouse(folha, pagina, x, y, pesDasLinhas());
    criarNoPonto("formula");
  }

  /** Cria uma região no ponto de inserção (ou no último clique) e entra na edição dela. */
  function criarNoPonto(tipo: TipoRegiao, tecla: EntradaFormula | null = null, conteudo: string | null = null): string {
    if (trancada) { situacao = AVISO_TRANCADA; ponto = null; return ""; }
    // sem ponto, a nova segue a ordem de criação (lugarDaNova, modelo.ts), nunca o último clique já usado
    const ultima = ultimaCriada?.doc === docId ? ultimaCriada.id : null;
    const [pagina, x, y] = lugarDaNova(folha, ponto, editId ? [editId] : selecao, ultima);
    const [nova, id] = criarRegiao(folha, tipo, pagina, x, y, conteudo ?? (tipo === "grafico" ? GRAFICO_NOVO : ""),
      tipo === "formula" ? CAIXA_MINIMA : null, false); // nasce onde o traço pisca, e só ocupa o que já tem escrito
    if (lugarRuim(nova, [id])) return "";
    aplicar(nova, `conteudo:${id}`); // criar e escrever: um passo só no Desfazer
    ultimaCriada = { doc: docId, id };
    selecao = []; // a região em edição não leva marca de seleção
    ponto = null;
    if (tipo === "formula") filas[id] = new FilaFormula(tecla ?? "");
    editId = id;
    return id;
  }

  function entrar(id: string, focar: (() => void) | null = null) {
    const r = folha.regioes.find((q) => q.id === id);
    if (presa(folha, r) || (r?.tipo === "secao" && r.trancada)) { situacao = t('folha.secao_trancada_destranque_pelo_menu'); selecao = [id]; return; }
    if (trancada && campoDaRegiao(folha, id)?.tipo !== "livre") { situacao = AVISO_TRANCADA; selecao = [id]; return; }
    if (trancada) situacao = "";
    else if (campoDaRegiao(folha, id)?.tipo === "lista") { selecao = [id]; quadroCampo = id; return; } // a fórmula da lista se muda pelas opções
    hist.cortar(); // entrar de novo numa região abre passo novo no Desfazer
    selecao = [];
    ponto = null;
    if (r?.tipo === "formula" && editId !== id && !(filas[id] instanceof FilaFormula)) {
      filas[id] = new FilaFormula();
    }
    editId = id;
    focar?.(); // o campo já está montado no duplo clique
  }

  /** Um Esc rápido estava na fila da fórmula nova: sai da edição como o Esc faria (a região fica selecionada; um
   *  segundo Esc limpa). Fórmula que ficou vazia some, como ao sair dela. */
  function sairDaFila(id: string, limpar: boolean) {
    soltarFoco();
    editId = null;
    const r = folha.regioes.find((q) => q.id === id);
    if (r && conteudoVazio(r.conteudo)) { sumirVazia(id); selecao = []; return; }
    selecao = r && !limpar ? [id] : [];
  }

  /** Enter no fim da fórmula: fecha a edição e põe o ponto na linha de baixo. */
  function enterNaFormula(id: string) {
    soltarFoco();
    editId = null;
    selecao = [];
    if (trancada) { // de campo em campo; no último, sai da edição
      const seguinte = campoSeguinte(folha, ordemDeCalculo(folha.regioes), id);
      if (seguinte) entrar(seguinte);
      return;
    }
    ponto = linhaAbaixo(folha, id);
  }

  function alca(e: PointerEvent, id: string) {
    e.preventDefault();
    soltarFoco();
    if (editId !== id) editId = null;
    ponto = null;
    // Ctrl+clique (ou Shift+clique) põe ou tira a região da seleção
    if (e.shiftKey || e.ctrlKey || e.metaKey) selecao = selecao.includes(id) ? selecao.filter((s) => s !== id) : [...selecao, id];
    else if (!selecao.includes(id)) selecao = [id];
    arrasto = { ids: comConteudo(folha, selecao), x0: e.clientX, y0: e.clientY, dx: 0, dy: 0 }; // a seção leva o conteúdo
    (e.target as HTMLElement).setPointerCapture(e.pointerId);
  }

  function moverPonteiro(e: PointerEvent) {
    if (retangulo) {
      const ativo = retangulo.ativo || passouLimiar(retangulo.x0, retangulo.y0, e.clientX, e.clientY);
      retangulo = { ...retangulo, x1: e.clientX, y1: e.clientY, ativo };
      if (ativo) { ponto = null; selecao = selecaoDoLaco(folha, retangulo.x0, retangulo.y0, e.clientX, e.clientY, paginasNaTela()); }
      return;
    }
    if (!arrasto) return;
    const k = pxPorMm();
    arrasto.dx = (e.clientX - arrasto.x0) / k;
    arrasto.dy = (e.clientY - arrasto.y0) / k;
  }

  function apagarSelecao() {
    const nova = apagar(folha, selecao);
    if (nova === folha) { avisarMudancaDeOrdem(); return; }
    aplicar(nova);
    selecao = [];
  }

  function avisarMudancaDeOrdem() {
    situacao = t('folha.deslocamento_mudaria_ordem');
  }

  /** A conta ficaria no meio de uma seção, calculada fora da ordem em que aparece? A folha não muda, e a mensagem diz o que fazer. */
  function lugarRuim(nova: Folha, ids: string[]): boolean {
    if (!ids.length || !ids[0]) { avisarMudancaDeOrdem(); return true; }
    const recusa = t('folha.lugar_no_meio_da_secao'), ruim = foraDaOrdem(folha, nova, comConteudo(nova, ids));
    if (ruim) situacao = recusa;
    else if (situacao === recusa) situacao = ""; // achou o lugar: a mensagem já não vale
    return ruim;
  }

  function moverRegioes(ids: string[], dx: number, dy: number, chave: string | null = null, encaixe = true) {
    const nova = mover(folha, ids, dx, dy, encaixe);
    if (!lugarRuim(nova, ids)) aplicar(nova, chave);
  }

  function soltar() {
    if (retangulo) {
      const { x0, y0, x1, y1, ativo } = retangulo;
      retangulo = null;
      if (ativo) {
        selecao = selecaoDoLaco(folha, x0, y0, x1, y1, paginasNaTela());
        ponto = null;
      } else {
        selecao = [];
        const onde = pontoDoClique(x0, y0, paginasNaTela());
        if (onde) {
          ultimoPonto = onde;
          ponto = pontoDoMouse(folha, ...onde, pesDasLinhas());
        } else ponto = null; // clique no cinza: só limpa
      }
      return;
    }
    if (!arrasto) return;
    const { ids, dx, dy } = arrasto;
    arrasto = null;
    if (Math.abs(dx) > 0.5 || Math.abs(dy) > 0.5) moverRegioes(ids, dx, dy);
  }

  // Na montagem o MathLive informa também o texto que lhe foi entregue. Teclas, colagem e comandos
  // não levam essa marca, mesmo quando a edição é entregue depois da troca de campo.
  function mudou(id: string, conteudo: string, montadaDe: string | undefined = undefined) {
    if (noPapel) return; // a folha do papel (ou a emprestada para o PDF do agente) é uma cópia: nada no Desfazer
    // Desfazer remonta o campo. O aviso com o mesmo conteúdo não é edição e deve preservar Refazer.
    const regiao = folha.regioes.find((r) => r.id === id);
    if (!regiao || regiao.conteudo === conteudo) return;
    if (montadaDe !== undefined) {
      if (regiao.tipo === "formula" && reescritaSemEntrada(regiao.conteudo, montadaDe)) {
        trocarSemEntrada(mudarConteudo(folha, id, conteudo));
      }
      return; // uma normalização que chegou depois de uma edição já perdeu a validade
    }
    // a pessoa começou a apagar: se a linha ficar vazia e sumir, é esta folha que o Desfazer devolve
    if (conteudo.length < regiao.conteudo.length) { if (!apagando || apagando.id !== id) apagando = { id, doc: docId, folha }; }
    else apagando = null;
    aplicar(mudarConteudo(folha, id, conteudo), `conteudo:${id}`);
  }
  let apagando: { id: string; doc: string; folha: Folha } | null = null;

  /** A região vazia some ao sair dela. O que havia nela vira um passo do Desfazer: antes, o Ctrl+Z não a devolvia, e o seguinte levava a linha de cima. */
  function sumirVazia(id: string) {
    const antes = apagando?.id === id && apagando.doc === docId ? apagando.folha : null;
    apagando = null;
    if (!antes) { trocarSemEntrada(apagar(folha, [id])); return; }
    const sem = apagar(folha, [id]);
    trocarSemEntrada(antes);
    hist.cortar();
    aplicar(sem);
  }

  /** `5 m` com m definido acima: a conta usa a variável. O que a tela diz está em unidadeSemColchete.ts. */
  const comUnidade = (b: any): string | null => (b?.valor ? `${b.valor}${b.unidade ? ` [${b.unidade}]` : ""}` : null);
  const lidasAcima = $derived.by(() => {
    const valores = new Map<string, string | null>(), acima = new Map<string, Map<string, string | null>>();
    for (const id of ordemDeLeitura(folha)) {
      const r = folha.regioes.find((q) => q.id === id);
      if (r?.tipo !== "formula") continue;
      if (r.conteudo.includes("\\:")) acima.set(id, new Map(valores));
      const nome = /^\s*(\\Omega|[A-Za-zµμΩ]+)\s*:=/.exec(r.conteudo)?.[1];
      if (nome) valores.set(nome === "\\Omega" ? "Ω" : nome, comUnidade(resultados[id]));
    }
    return acima;
  });
  function variavelNoLugarDaUnidade(r: Regiao) {
    const acima = lidasAcima.get(r.id);
    const u = acima && resultados[r.id]?.valor ? usouVariavel(r.conteudo, unidadesDoCatalogo, (n) => acima.get(n) ?? null) : null;
    if (!u) return null;
    // o catálogo diz a grandeza em português; sem tradução, a frase vai sem ela
    const grandeza = catalogo.find((c) => c.tipo === "unidade" && c.nome === u.nome)?.descricao ?? "", unidade = doMotor(grandeza);
    return t(unidade && (t.idioma === "pt-BR" || unidade !== grandeza) ? 'regiao.usou_variavel' : 'regiao.usou_variavel_sem_grandeza', { nome: u.nome, valor: linearNaTela(u.valor), unidade, certo: linearNaTela(`${u.numero} [${u.nome}]`) });
  }

  /** o que o aluno escreveu no campo livre (campos.ts, porNoCampo). */
  function mudouCampo(id: string, valor: string, montadaDe: string | undefined = undefined): { conteudo: string; motivo: string | null } | null {
    const r = folha.regioes.find((q) => q.id === id), p = r && partes(r.conteudo);
    if (noPapel || !p || campoDaRegiao(folha, id)?.tipo !== "livre") return null;
    const doAluno = !p.unidade || unidadesDoAluno.includes(id), q = doAluno ? comUnidadeDentro(p) : p, novo = porNoCampo(q, valor);
    if (montadaDe !== undefined) { if (!novo.motivo) mudou(id, novo.conteudo, juntar(q, montadaDe)); return null; }
    if (doAluno && !unidadesDoAluno.includes(id)) unidadesDoAluno = [...unidadesDoAluno, id];
    // porNoCampo já conferiu o nome e a unidade; com a unidade do aluno, a trava não sabe de quem ela é
    if (r!.conteudo !== novo.conteudo) aplicar(mudarConteudo(folha, id, novo.conteudo), `conteudo:${id}`, doAluno);
    return novo;
  }

  /** Prova 14j: a folha emprestada do PDF do agente (pdfDe) é medida na tela antes de imprimir, sem Desfazer. */
  let medirEmprestada = false;
  function medida(id: string, w: number, h: number, podeEncolher = true) {
    // a tabela e a matriz que chegam no pé da página passam para a seguinte; a conta que se está digitando fica onde está
    const passar = (f: Folha) => (id !== editId && ((resultados[id] as any)?.tabela || (resultados[id] as any)?.dimensao) ? passarDaPagina(f, id) : f);
    if (medirEmprestada) { folha = passar(medir(folha, id, w, h, podeEncolher)); return; }
    if (noPapel) return; // a folha do papel é uma cópia: medir nela mexeria no Desfazer
    const nova = passar(medir(folha, id, w, h, podeEncolher));
    if (nova === folha) return;
    const antes = folha;
    trocarSemEntrada(nova);
    if (ponto) ponto = pontoDepoisDaMedida(antes, folha, ponto); // a linha seguinte não nasce por cima do que cresceu
  }

  /** a fórmula que é só palavras vira região de texto, no mesmo lugar; quem digitava segue digitando. */
  function virarTexto(id: string, texto: string, seguir: string | null) {
    convertendo = id;
    ac = null;
    semFila(id);
    const nova = mudarTipo(folha, id, "texto", texto);
    if (nova === folha) { voltas++; avisarMudancaDeOrdem(); convertendo = null; return; }
    aplicar(nova);
    continuar = seguir === null ? null : { id, texto: seguir };
    editId = seguir === null ? null : id;
    setTimeout(() => { convertendo = null; continuar = null; }, 300);
  }

  function saiu(id: string) {
    if (mostrarConstantes && editId === id) return;
    if (convertendo === id) return;
    const formula = folha.regioes.find((q) => q.id === id && q.tipo === "formula");
    const texto = formula ? textoDaFormula(formula.conteudo) : null;
    if (texto) { virarTexto(id, texto, null); return; }
    if (editId === id) editId = null;
    ac = null;
    if (filas[id] instanceof FilaFormula && filas[id].passos.length) return; // consumir antes de descartar uma região vazia
    semFila(id);
    const r = folha.regioes.find((q) => q.id === id);
    if (r && conteudoVazio(r.conteudo)) sumirVazia(id);
  }

  /** O foco está num editor de fórmula de uma região que NÃO está em edição (o MathLive às vezes segura o foco
   *  depois do Esc): para os atalhos, vale como se nada estivesse em edição. */
  function focoPreso(): boolean {
    const a = document.activeElement as HTMLElement | null;
    if (a?.tagName !== "MATH-FIELD") return false;
    const id = (a.closest(".regiao") as HTMLElement | null)?.dataset.id;
    return !!id && id !== editId;
  }

  function editando(): boolean {
    if (focoPreso()) return false;
    const a = document.activeElement;
    return !!a && (a.tagName === "MATH-FIELD" || a.tagName === "TEXTAREA" || a.tagName === "INPUT" ||
      a.tagName === "SELECT" || (a as HTMLElement).isContentEditable);
  }

  /** Fração, raiz, Σ, botões da paleta (retorno de 14/12, print 14). (a) fórmula em edição: no cursor dela, sem tirar
   *  o foco; (b) ponto de inserção: fórmula nova ali; (c) uma fórmula selecionada: entra nela e insere no fim;
   *  (d) nada disso: fórmula nova no próximo lugar livre. `doQuadro`: o quadro de constantes tirou o foco da fórmula
   *  aberta, e vale a última fórmula usada. Regra em paleta.ts (destinoDaPaleta), testada sem janela. */
  function naFormula(latex: string, doQuadro = false): boolean {
    let campo = document.activeElement as any;
    const emEdicao = campo?.tagName === "MATH-FIELD" && !!campo.closest?.(".regiao");
    if (!emEdicao && doQuadro && ultimoCampo?.isConnected) { campo = ultimoCampo; campo.focus(); }
    const destino = destinoDaPaleta({
      formulaEmEdicao: campo?.tagName === "MATH-FIELD" && !!campo.closest?.(".regiao"),
      ponto: !!ponto,
      selecao: selecao.map((id) => ({ id, tipo: folha.regioes.find((r) => r.id === id)?.tipo ?? "" })),
    });
    if (trancada && destino.caso !== "a") { situacao = AVISO_TRANCADA; return true; }
    situacao = "";
    if (destino.caso === "a") {
      campo.executeCommand(["insert", formulaNaTela(latex), { selectionMode: "placeholder" }]);
      campo.focus(); // sem isto, a tecla seguinte ao clique num botão se perdia
      campo.dispatchEvent(new Event("input", { bubbles: true, composed: true })); // guarda a mudança
    } else if (destino.caso === "c") {
      pendente = { id: destino.id, latex, fim: true };
      entrar(destino.id);
    } else {
      if (destino.caso === "d") ponto = proximoLugarLivre(folha);
      const id = criarNoPonto("formula");
      pendente = { id, latex, fim: false };
    }
    return true;
  }

  /** Menu Fórmula → Resultado simbólico (→): a seta no fim da fórmula em edição, pela mesma regra do Ctrl+. */
  function setaNaFormula(): boolean {
    const mf = (document.activeElement as any)?.tagName === "MATH-FIELD" ? document.activeElement as any
      : (ultimoCampo?.isConnected ? ultimoCampo : null);
    if (!mf || !mf.closest?.(".regiao")) { situacao = t('folha.escolha_formula_clique_nela'); return true; }
    mf.focus();
    teclaNaFormula({
      executeCommand: (c) => mf.executeCommand(c),
      antes: () => String(mf.getValue(0, mf.position, "latex") ?? ""),
      depois: () => "",
    }, { key: ".", ctrlKey: true }, { indice: false });
    mf.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
    return true;
  }

  /** alinha as regiões selecionadas (um passo só no Desfazer). */
  function alinharSelecao(modo: ModoAlinhar): boolean {
    const minimo = modo.startsWith("distribuir") ? 3 : 2;
    if (selecao.length < minimo) { situacao = t('folha.selecione_regioes_ctrl_clique_arraste', { minimo }); return true; }
    const nova = alinhar(folha, [...selecao], modo);
    if (nova !== folha) aplicar(nova);
    situacao = "";
    return true;
  }

  /** Tira o foco do editor. O MathLive ignora o blur pedido no meio de uma tecla dele (Esc, Enter): o foco ficava
   *  no editor depois de sair da edição, e o Ctrl+Z ia para ele, não para a folha (retorno de 14/12). Por isso, de
   *  novo logo depois da tecla, se o foco ainda estiver numa região que não está em edição. */
  function soltarFoco() {
    const el = document.activeElement as HTMLElement | null;
    el?.blur();
    setTimeout(() => {
      const ainda = document.activeElement as HTMLElement | null;
      const regiao = (ainda?.closest?.(".regiao") as HTMLElement | null)?.dataset.id;
      if (ainda && regiao && regiao !== editId) ainda.blur();
    }, 0);
  }

  function depoisDoHistorico(antes: Folha) {
    // o Ctrl+Z que volta a outro memorial (logo depois de abrir) não mostra os resultados do de agora nos mesmos ids
    const seguem = resultadosQueSeguem(resultados, antes.regioes, folha.regioes);
    if (seguem.tirou) { pedido++; resultados = seguem.resultados; }
    const existe = new Set(folha.regioes.map((r) => r.id));
    selecao = selecao.filter((id) => existe.has(id));
    if (editId && !existe.has(editId)) editId = null;
    for (const id of Object.keys(filas)) if (!existe.has(id)) semFila(id); // a linha deixou de existir: ninguém mais vai receber as teclas dela
    const nome = (f: Folha, id: string) => partes(f.regioes.find((r) => r.id === id)?.conteudo ?? "")?.nome;
    unidadesDoAluno = folhaTrancada(antes) === folhaTrancada(folha) ? unidadesDoAluno.filter((id) => nome(antes, id) && nome(antes, id) === nome(folha, id)) : [];
    voltas++;
    folhaMudou();
  }
  function desfazer() { if (noPapel) return; const antes = folha; folha = hist.desfazer(); depoisDoHistorico(antes); }
  function refazer() { if (noPapel) return; const antes = folha; folha = hist.refazer(); depoisDoHistorico(antes); }

  // retorno de 14/12: Ctrl+Z numa fórmula aberta é do editor; se nada mudou nela desde que abriu, vale o da folha
  let inicioEdicao: { id: string; conteudo: string } | null = null;
  $effect(() => {
    const id = editId;
    // só a troca de editId dispara: o conteúdo é lido sem acompanhar a folha (senão cada letra zeraria o início)
    inicioEdicao = id ? { id, conteudo: untrack(() => folha.regioes.find((r) => r.id === id)?.conteudo ?? "") } : null;
  });

  // ---------- Modo aula (folha/aula.ts) ----------

  /** Entra na aula: termina a edição em andamento (o que foi digitado já está na folha), guarda o ponto de retorno
   *  uma vez só e amplia a folha. Nada disso entra no Desfazer nem no arquivo. */
  function entrarNaAula() {
    if (aula) return;
    if (pergunta) { situacao = t('folha.responda_pergunta_antes_entrar_aula'); return; }
    const lugar = lugarDe(folha, editId, selecao);
    retornoAula = guardarRetorno({ estilo, zoom, rolagem: [window.scrollX, window.scrollY], selecao, editId, lugar }, retornoAula);
    soltarFoco();
    editId = null;
    selecao = [];
    ponto = null;
    ac = null;
    procurando = false;
    zoom = zoomDaAula(zoom);
    aula = { etapa: 0, mostrar: false };
    situacao = "";
    tick().then(() => irEtapa(0));
  }

  /** Sai da aula: fecha primeiro os quadros abertos e volta ao ponto de retorno (estilo, zoom, rolagem, seleção e a
   *  região em edição; se ela sumiu, a mais próxima). */
  async function sairDaAula() {
    if (!aula) return;
    ajuda = null; informacao = null; quadroCasas = null; mostrarRecentes = false; mostrarVersao = false;
    const r = retornoAula;
    aula = null;
    retornoAula = null;
    resultadosAula = {};
    chaveAula = null;
    if (!r) return;
    estilo = r.estilo === "profissional" ? "profissional" : "classica";
    zoom = r.zoom;
    await tick();
    window.scrollTo(r.rolagem[0], r.rolagem[1]);
    const volta = r.editId ? regiaoDeVolta(folha, r.editId, r.lugar) : null;
    if (volta && volta === r.editId) entrar(volta);
    else selecao = volta ? [volta] : selecaoDeVolta(folha, r.selecao, r.lugar);
  }

  /** Vai para a etapa k (a seção k do autor), no alto da tela; sem seções, nada a fazer. */
  function irEtapa(k: number) {
    if (!aula) return;
    const total = etapasAula.length;
    aula = { ...aula, etapa: irParaEtapa(k, 0, total) };
    const alvo = etapasAula[aula.etapa];
    if (alvo) tick().then(() => {
      [...document.querySelectorAll<HTMLElement>(".regiao")].find((el) => el.dataset.id === alvo.id)
        ?.scrollIntoView({ block: "start", inline: "nearest", behavior: "smooth" });
    });
    if (aula.mostrar) calcularAula();
  }

  /** Liga e desliga "Mostrar substituição" na aula (só a tela; a folha não muda). */
  function alternarSubstituicaoNaAula() {
    if (!aula) return;
    aula = { ...aula, mostrar: !aula.mostrar };
    if (aula.mostrar) calcularAula();
  }

  /** O cálculo à parte da aula, com a substituição ligada (refeito só se a folha mudou). */
  async function calcularAula() {
    const { regioes, opcoes } = pedidoDaAula(regioesDoCalculo(folha), folhaDoPedido(folha));
    const chave = JSON.stringify([regioes, opcoes]);
    if (chave === chaveAula) return;
    try {
      const res = lerResposta(await calcular(regioes, opcoes));
      if (aula) { resultadosAula = res; chaveAula = chave; }
    } catch (e) {
      situacao = t('folha.nao_consegui_mostrar_substituicao', { e: textoDoErro(e) });
    }
  }

  /** O resultado que a tela mostra na região (na aula, com a substituição por etapa; no papel, sempre o de sempre). */
  function resultadoNaTela(id: string): Bloco | undefined {
    if (!aula || imprimindo) return resultados[id];
    return resultadoNaAula(resultados[id], resultadosAula[id], aula.mostrar, reveladas.has(id));
  }

  /** Um comando dos menus ou do teclado (src/menus.ts). Devolve false quando não houve o que fazer, para a tecla
   * seguir o caminho normal (por exemplo, Ctrl+V com uma imagem copiada de outro programa). */
  function executar(id: string): boolean {
    if (aula && SAEM_DA_AULA_ANTES.has(id)) { sairDaAula().then(() => executar(id)); return true; }
    if (trancada && PARADOS_NA_TRAVA.has(id)) { situacao = AVISO_TRANCADA; return true; }
    const outroIdioma = idiomaDoComando(id);
    if (outroIdioma) { trocarIdioma(outroIdioma); return true; }
    const notacao = notacaoDoComando(id);
    if (notacao) { if (notacao.decimal !== NOTACAO.decimal || notacao.milhar !== NOTACAO.milhar) trocarIdioma(t.idioma, notacao); return true; }
    switch (id) {
      case "novo": case "fechar": novo(); return true;
      case "abrir": abrir(); return true;
      case "salvar": salvar(); return true;
      case "salvar_como": salvarComo(); return true;
      case "exportar_pdf": exportarPdf(); return true;
      case "salvar_imagem": mostrarImagem = true; return true;
      case "configurar_pagina": mostrarPagina = true; return true;
      case "rotulos_barra": rotulos = !rotulos; return true;
      case "imprimir": imprimir(); return true;
      case "sair": sairGuardando(); return true;
      case "desfazer": desfazer(); return true;
      case "refazer": refazer(); return true;
      case "copiar": case "recortar":
        if (!selecao.length) return false;
        guardadas = copiar(folha, selecao);
        presosGuardados = guardadas.map((r) => copiarAnotados(presosDe(r.id)));
        saiuDepoisDeCopiar = false;
        if (id === "recortar") apagarSelecao();
        return true;
      case "colar": {
        if (!guardadas.length) return false;
        const [pg, px, py] = ponto ?? ultimoPonto; // cola no ponto de inserção, mantendo as posições relativas
        const [nova, ids] = colar(folha, guardadas, pg, px, py);
        if (lugarRuim(nova, ids)) return true;
        aplicar(nova);
        ids.forEach((novo, k) => presosDe(novo).push(...copiarAnotados(presosGuardados[k]))); // a conta presa continua presa na linha colada, e o aviso vai junto
        selecao = ids;
        return true;
      }
      case "copiar_imagem": copiarComoImagem(); return true;
      case "selecionar_tudo": selecao = visiveis.map((r) => r.id); return true;
      case "apagar":
        if (!selecao.length) return false;
        apagarSelecao(); return true;
      case "alinhar_esquerda": return alinharSelecao("esquerda");
      case "alinhar_direita": return alinharSelecao("direita");
      case "alinhar_topo": return alinharSelecao("topo");
      case "alinhar_base": return alinharSelecao("base");
      case "centralizar_h": return alinharSelecao("centro_h");
      case "centralizar_v": return alinharSelecao("centro_v");
      case "distribuir_v": return alinharSelecao("distribuir_v");
      case "distribuir_h": return alinharSelecao("distribuir_h");
      case "inserir_formula": criarNoPonto("formula"); return true;
      case "inserir_texto": criarNoPonto("texto"); return true;
      case "inserir_imagem": if (ponto) ultimoPonto = ponto; escolherImagem(); return true;
      case "inserir_grafico": criarNoPonto("grafico"); return true;
      case "inserir_grafico3d": criarNoPonto("grafico", null, GRAFICO_3D_NOVO); return true; // botão 3D da paleta
      case "tabela_dados": soltarFoco(); editId = null; quadroDados = { texto: "" }; return true;
      case "quebra_pagina": quebrarPagina(); return true;
      case "inserir_secao": inserirSecao(); return true;
      case "trancar_secao": {
        const sid = secaoEscolhida();
        if (!sid) { situacao = t('folha.escolha_secao_clique_linha_dela'); return true; }
        aplicar(trancarSecao(folha, sid));
        situacao = "";
        return true;
      }
      case "campo_aluno": {
        const alvo = editId ?? (selecao.length === 1 ? selecao[0] : null), r = folha.regioes.find((q) => q.id === alvo);
        if (r?.tipo !== "formula" || !partes(r.conteudo)) { situacao = t('folha.escolha_definicao_como_2_kg'); return true; }
        soltarFoco();
        editId = null;
        selecao = [r.id];
        quadroCampo = r.id;
        return true;
      }
      case "so_campos": {
        if (!trancada && !folha.regioes.some((r) => campoDaRegiao(folha, r.id))) { situacao = t('folha.marque_antes_menos_campo_inserir'); return true; }
        soltarFoco();
        editId = null;
        selecao = [];
        ponto = null;
        aplicar(comTrava(folha, !trancada), null, true);
        unidadesDoAluno = [];
        situacao = "";
        return true;
      }
      case "mostrar_substituicao": return mudarAsEscolhidas(["formula"], alternarSubstituir, t('folha.escolha_formula_mostrar_substituicao'));
      case "desligar_regiao": return mudarAsEscolhidas(["formula", "grafico"], alternarDesligada, t('folha.escolha_formula_grafico_ligar_desligar'));
      case "fracao": return naFormula("\\frac{#@}{#?}");
      case "potencia": return naFormula("#@^{#?}");
      case "subscrito": return naFormula("#@_{#?}");
      case "raiz": return naFormula("\\sqrt{#@}");
      case "somatorio": return naFormula("\\sum_{#?}^{#?}#?");
      case "produtorio": return naFormula("\\prod_{#?}^{#?}#?");
      case "unidade": return naFormula("\\left\\lbrack \\mathrm{#?}\\right\\rbrack ");
      case "matriz": { // o quadro de linhas e colunas na fórmula (em edição ou nova)
        const mf = document.activeElement as HTMLElement | null;
        if (mf?.tagName === "MATH-FIELD" && mf.closest(".regiao")) { mf.dispatchEvent(new CustomEvent("mclivre-abrir-matriz")); return true; }
        return naFormula(PEDIR_MATRIZ);
      }
      case "simbolico": return setaNaFormula();
      case "simplificar": simplificarAtual(); return true;
      case "recalcular": recalcular(); return true;
      case "grade": mostrarGrade = !mostrarGrade; return true;
      case "regua": regua = !regua; return true;
      case "aumentar": zoom = Math.min(3, Math.round((zoom + 0.1) * 10) / 10); return true;
      case "diminuir": zoom = Math.max(0.5, Math.round((zoom - 0.1) * 10) / 10); return true;
      case "tamanho_normal": zoom = 1; return true;
      case "paleta": paleta = { ...paleta, aberta: !paleta.aberta }; return true;
      case "constantes": ac = null; mostrarConstantes = true; return true;
      case "tela_cheia":
        if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen();
        return true;
      case "ia_permitir": case "ia_nivel": case "ia_pasta": painelIa = "config"; return true;
      case "ia_mudancas": painelIa = "mudancas"; return true;
      case "ia_registro": painelIa = "registro"; return true;
      case "atalhos": informacao = "atalhos"; return true;
      // abrem os quadros e as telas; o resto da ligação é da etapa 4
      case "recentes": mostrarRecentes = true; return true;
      case "modelos": mostrarModelos = true; return true;
      case "procurar":
        procurando = true;
        tick().then(() => (document.querySelector('[role="search"] input') as HTMLInputElement | null)?.focus());
        return true;
      case "gregas":
        paleta = { ...paleta, aberta: true, recolhidos: paleta.recolhidos.filter((g) => !g.startsWith("gregas")) };
        tick().then(() => painelPaleta?.mostrarGregas());
        return true;
      case "derivada": return naFormula(LATEX_DERIVADA);
      case "integral": return naFormula(LATEX_INTEGRAL);
      case "resolver": return naFormula("\\operatorname{resolver}\\left(#0;#?;#?\\right)");
      case "isolar": return naFormula("\\operatorname{isolar}\\left(#0;#?\\right)\\to");
      case "casas": abrirCasas(); return true;
      case "nivel_interface": nivel = alternarNivel(nivel); return true;
      case "estilo_classica": case "estilo_profissional": {
        const e = estiloDoComando(id)!;
        estilo = e;
        try { localStorage.setItem(CHAVE_ESTILO, e); } catch { /* sem armazenamento */ }
        situacao = t('folha.estilo_interface_folha_mudou', { e: NOME_DO_ESTILO[e] });
        return true;
      }
      case "compactas": compactas = !compactas; return true;
      case "projetor": if (aula) sairDaAula(); else entrarNaAula(); return true;
      case "guia": ajuda = "guia"; return true;
      case "funcoes": ajuda = "funcoes"; return true;
      case "versao_nova": informacao = null; mostrarVersao = true; return true;
      case "relatar":
        abrirPagina(ISSUES).catch((e) => { situacao = t('folha.nao_consegui_abrir_pagina', { e: textoDoErro(e) }); });
        return true;
      case "licencas": informacao = "licencas"; return true;
      case "sobre": informacao = "sobre"; return true;
    }
    return false;
  }

  /** a região em edição, ou as selecionadas dos tipos pedidos, mudam (um passo só no Desfazer). */
  function mudarAsEscolhidas(tipos: TipoRegiao[], mudar: (f: Folha, id: string) => Folha, semNada: string): boolean {
    const ids = (editId ? [editId] : selecao).filter((id) => tipos.includes(folha.regioes.find((r) => r.id === id)?.tipo as TipoRegiao));
    if (!ids.length) { situacao = semNada; return true; }
    aplicar(ids.reduce((f, id) => mudar(f, id), folha));
    situacao = "";
    return true;
  }

  /** quebra de página no ponto de inserção; sem ponto, logo abaixo da região em edição ou
   *  selecionada; sem nada, no último clique. O ponto vai para o topo da página nova. */
  function quebrarPagina() {
    const alvo = editId ?? (selecao.length === 1 ? selecao[0] : null);
    const onde = ponto ?? (alvo ? linhaAbaixo(folha, alvo) : null) ?? ultimoPonto;
    soltarFoco();
    editId = null;
    const [nova, id] = inserirQuebra(folha, onde[0], onde[2]);
    if (!id) { avisarMudancaDeOrdem(); return; }
    aplicar(nova);
    selecao = [];
    ponto = pontoDeInsercao(folha, onde[0] + 1, folha.margem, folha.margem);
    situacao = "";
  }

  /** a seção selecionada, ou a de quem está selecionado ou em edição. */
  function secaoEscolhida(): string | null {
    for (const id of editId ? [editId] : selecao) {
      const r = folha.regioes.find((q) => q.id === id);
      if (r?.tipo === "secao") return r.id;
      if (r?.secao && folha.regioes.some((q) => q.id === r.secao && q.tipo === "secao")) return r.secao;
    }
    return null;
  }

  /** das regiões selecionadas; sem seleção, vazia no ponto de inserção (ou no último clique).
   *  Um passo só no Desfazer; a seção nova fica selecionada. */
  function inserirSecao() {
    const ids = editId ? [editId] : [...selecao];
    soltarFoco();
    editId = null;
    const [nova, sid] = criarSecao(folha, ids, ponto ?? ultimoPonto);
    if (!sid) { situacao = t('folha.secao_mudaria_a_ordem'); return; }
    aplicar(nova);
    selecao = [sid];
    ponto = null;
    situacao = "";
  }

  async function alternar(sid: string) {
    // A seção fechada desmonta os editores. A última tecla precisa entrar
    // no documento antes de a região que receberia a fila desaparecer.
    const doc = docId;
    if (Object.values(filas).some(f => f.passos.length)) {
      try { await aguardarEntrada(); } catch { return; }
      if (doc !== docId || !folha.regioes.some(r => r.id === sid && r.tipo === "secao")) return;
    }
    soltarFoco();
    for (const r of conteudoDaSecao(folha, sid)) {
      if (editId === r.id) editId = null;
      semFila(r.id);
    }
    aplicar(alternarSecao(folha, sid), null, true);
    selecao = selecao.filter((id) => !escondidas(folha).has(id));
  }

  /** PDF e impressão com as seções como estão na tela, todas abertas ou todas fechadas (Configurar página). Troca a
   *  folha da tela só durante a impressão, sem entrada no Desfazer, e volta. */
  function secoesDoPapel(): string { return String((folha.extras as any)?.cabecalho_extra?.secoes_pdf ?? ""); }
  function comSecoesDoPapel(f: Folha, valor: string): Folha {
    const extras = (f.extras ?? {}) as Record<string, any>;
    const cab = { ...(extras.cabecalho_extra ?? {}) };
    if (valor === "abertas" || valor === "fechadas") cab.secoes_pdf = valor; else delete cab.secoes_pdf;
    return { ...f, extras: { ...extras, cabecalho_extra: cab } };
  }
  function comSecoesDaEscolha(): Folha {
    const modo = secoesDoPapel();
    return (modo === "abertas" || modo === "fechadas") && folha.regioes.some((r) => r.tipo === "secao")
      ? todasAsSecoes(folha, modo === "fechadas") : folha;
  }
  /** As marcas que a escolha de Configurar página tira do papel: só as das regiões que vão para ele. */
  function marcasForaDoPapel() {
    const f = comSecoesDaEscolha(), fora = escondidas(f);
    const ids = f.regioes.filter((r) => !fora.has(r.id) && !regiaoDesligada(f, r.id)).flatMap((r) => r.tipo === "texto"
      ? formulasDoTexto(r.conteudo).map((_, k) => idDaFormulaNoTexto(r.id, k + 1)) : [r.id]);
    return marcasOcultas(ids.map((id) => resultados[id] as BlocoComMarcas | undefined), mensagensDoPapel(folha));
  }
  /** Antes de um papel sem mensagens com algo importante escondido, diz quanto e deixa desistir. */
  async function podeSairSemMarcas(): Promise<boolean> {
    const texto = avisoAntesDoPapel(marcasForaDoPapel());
    if (!texto) return true;
    const resposta = await new Promise<boolean>((responder) => { perguntaPapel = { texto, responder }; });
    perguntaPapel = null;
    return resposta;
  }
  /** A linha da tabela e o que há acima dela, medidos na tela (tabelaPaginas.ts). */
  function medidaDaTabela(id: string, linhas: number): MedidaDaTabela | undefined {
    const el = [...document.querySelectorAll<HTMLElement>(".pagina .regiao")].find((e) => e.dataset.id === id), rolo = el?.querySelector<HTMLElement>(".resultado.tabela .rolo"), k = pxPorMm();
    const campo = rolo?.querySelector("math-field")?.getBoundingClientRect(), b = resultados[id] as any;
    if (!el || !rolo || !campo?.height || !(k > 0)) return undefined;
    const reticencias = desenhoDoResultado(b, "", tabelaToda(folha, id)).escondidas > 0 ? 1 : 0, valores = linhas + reticencias;
    // o editor não diz a altura de cada linha: a distância entre os topos delas, na primeira coluna
    const topos = [...(rolo.querySelector("math-field")?.shadowRoot?.querySelector('[class*="col-align"] .ML__vlist')?.children ?? [])].slice(1, linhas + 1).map((e) => e.getBoundingClientRect().top); // sem a linha dos três pontinhos, mais alta
    const linha = Math.max(0, ...topos.slice(1).map((y, i) => y - topos[i])) / k || campo.height / k / (valores + 1);
    return { linha, titulo: Math.max(linha, (campo.height / k) - valores * linha) + 1.5, acima: Math.max(0, (rolo.getBoundingClientRect().top - el.getBoundingClientRect().top) / k), embaixo: !!el.querySelector(".linha-formula.embaixo") };
  }
  async function comoNoPapel<T>(fazer: () => Promise<T> | T): Promise<T> {
    const antes = folha;
    const papel = comSecoesDaEscolha();
    const classe = CLASSE_DO_PAPEL[mensagensDoPapel(folha)];
    // falta para a 1.0: a tabela da faixa que passa do fim da página continua na seguinte (tabelaPaginas.ts)
    const linhas: Record<string, number> = {};
    for (const r of papel.regioes) if (r.tipo === "formula") linhas[r.id] = linhasDaTabela(resultados[r.id] as any, tabelaToda(papel, r.id));
    const partida = partirTabelas(papel, linhas, Object.fromEntries(Object.entries(linhas).filter(([, n]) => n > 0).map(([id, n]) => [id, medidaDaTabela(id, n)])));
    const jaNoPapel = noPapel; // o PDF do agente (pdfDe) já trocou a folha: ao voltar, continua no papel
    noPapel = true;
    imprimindo = true;
    folha = partida.folha;
    pedacos = partida.pedacos;
    if (classe) document.documentElement.classList.add(classe);
    try {
      await tick();
      await document.fonts.ready;
      await desenhado();
      return await ajustarFormulasNoPapel(paginas.slice(0, impressas), fazer, { lateral: folha.margem / largura, base: folha.margem / altura });
    } finally {
      if (classe) document.documentElement.classList.remove(classe);
      folha = jaNoPapel ? antes : hist.atual;
      pedacos = {};
      await tick();
      noPapel = jaNoPapel;
      imprimindo = jaNoPapel;
    }
  }

  /** Procurar dentro de seção fechada (falta para a 1.0): ao achar, a seção abre (um passo no Desfazer). */
  function abrirAchada(id: string) {
    const sid = secaoParaAbrir(folha, id);
    if (sid) aplicar(alternarSecao(folha, sid), null, true);
  }

  /** Procurar: a região achada vem para o meio da tela (a barra só selecionava). */
  function rolarAte(id: string) {
    tick().then(() => {
      const el = [...document.querySelectorAll<HTMLElement>(".regiao")].find((r) => r.dataset.id === id);
      el?.scrollIntoView({ block: "center", inline: "nearest", behavior: "smooth" });
    });
  }

  /** com uma região selecionada, as casas dela; sem nenhuma, as da folha. */
  function abrirCasas() {
    const id = selecao.length === 1 ? selecao[0] : editId;
    const r = id ? folha.regioes.find((x) => x.id === id) : null;
    quadroCasas = r && r.tipo === "formula" ? { alvo: "regiao", id: r.id } : { alvo: "folha", id: null };
  }

  /** Um quadro do lote aberto: Esc e as teclas da folha ficam com ele. */
  function quadroAberto(): boolean {
    return !!(ajuda || quadroCasas || quadroCampo || quadroDados || mostrarRecentes || mostrarModelos || mostrarVersao || mostrarConstantes || perguntaPapel);
  }

  /** barra montada do catálogo: dicas e nomes que a barra diz de outro jeito, e o que não tira o foco da fórmula. */
  const DICA_DA_BARRA: Record<string, string> = {
    inserir_imagem: t('folha.imagem_ctrl_cole_arraste_pagina'),
    constantes: t('folha.constantes_area'),
    paleta: t('folha.paleta_operadores_funcoes_unidades_constantes'),
    distribuir_v: t('folha.distribuir_vertical_3'), distribuir_h: t('folha.distribuir_horizontal_3'),
    exportar_pdf: t('folha.exportar_pdf_ctrl_shift'), projetor: t('folha.modo_aula_folha_ampliada_secoes'),
  };
  const NOME_NA_BARRA: Record<string, string> = { exportar_pdf: "PDF", projetor: t('folha.modo_aula'), inserir_formula: t('folha.formula'), paleta: t('folha.paleta') };
  const SEM_TIRAR_O_FOCO = new Set(["constantes", "paleta", "recalcular", "alinhar_esquerda", "alinhar_direita", "alinhar_topo",
    "alinhar_base", "centralizar_h", "centralizar_v", "distribuir_v", "distribuir_h"]);
  /** o botão da barra desligado agora (Salvar só para leitura, Desfazer sem passo, Distribuir com menos de três) */
  function desligadoNaBarra(id: string, d: { salvar: boolean; desfazer: boolean; refazer: boolean; distribuir: boolean }): boolean {
    if (id === "salvar") return d.salvar;
    if (id === "desfazer") return d.desfazer;
    if (id === "refazer") return d.refazer;
    return id.startsWith("distribuir") && d.distribuir;
  }

  const SETAS: Record<string, [number, number]> = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };

  function aoReceberFoco(e: FocusEvent) {
    const alvo = e.target as HTMLElement | null;
    if (alvo?.tagName === "MATH-FIELD") ultimoCampo = alvo;
    // Ao abrir a matriz pelo atalho, menu ou fila, Esc, Tab e as setas já são do quadro.
    if ((ac || listaPedida) && alvo?.closest?.(".quadro-matriz")) {
      ac = null;
      listaPedida = null;
    }
  }

  /** a cada letra digitada numa fórmula, a lista do que combina (já na primeira letra). */
  function digitouNaFormula(e: Event) {
    const mf = e.target as any;
    if (mf?.tagName !== "MATH-FIELD" || !mf.closest?.(".regiao")) return;
    if (mf.closest(".editor-formula")) return; // a fórmula em linha é do texto (TextoRico.svelte)
    const idTexto = (mf.closest(".regiao") as HTMLElement).dataset.id;
    if (idTexto && !campoDaRegiao(folha, idTexto) && folha.regioes.some((r) => r.id === idTexto && r.tipo === "formula")) {
      const v = String(mf.value ?? "");
      const palavra = palavraComEspaco(v);
      const lida = palavra ? null : textoDaFormula(v), frase = lida && /^\d+ \S+$/.test(lida) && !/(\\:|\\,|\\;|\\ |~)$/.test(v) ? null : lida; // 2 sq ainda pode ser 2 sqrt(9)
      if (palavra || frase) {
        virarTexto(idTexto, (palavra ?? frase)!, palavra || /(\\:|\\,|\\;|\\ |~)$/.test(v) ? " " : "");
        return;
      }
    }
    if (document.activeElement !== mf) { ac = null; return; } // o Enter já terminou a linha: a lista aberta ali recebia o clique seguinte e punha tan() na conta
    mostrarLista(mf, ac?.campo === mf && ac.modo === "funcoes" ? "funcoes" : "normal");
  }

  /** O que está escrito antes do cursor; se o editor reclamar, nada. */
  function textoAntes(mf: any): string {
    try { return textoAntesDoCursor(mf); } catch { return ""; }
  }
  const lugarDoCursor = (mf: any): string => JSON.stringify(mf.selection?.ranges ?? mf.position);

  /** abre (ou atualiza) a lista do autocompletar na fórmula; Ctrl+E e Ctrl+Espaço chegam pelo evento
   *  `mclivre-lista` do editor (MathField.svelte). */
  function mostrarLista(mf: any, modo: ModoLista) {
    let antes = "";
    try { antes = textoAntesDoCursor(mf); } catch { ac = null; return; }
    if (mf._mathfield?.model?.selectionIsCollapsed === false) { ac = null; return; }
    const palavra = palavraAntesDoCursor(antes);
    const id = (mf.closest(".regiao") as HTMLElement).dataset.id ?? null;
    const valores: Record<string, string | null | undefined> = {};
    for (const [k, b] of Object.entries(resultados)) valores[k] = b.valor_latex;
    const argumentos = argumentosDaLinha(formulaNeutra(String(mf.value ?? ""))), daLinha = new Set(argumentos.map((a) => a.nome));
    const inteira = palavra + fimDoNome(mf).resto;
    const busca = palavra && unidadeInteira(inteira) ? inteira : palavra;
    const itens = itensDaLista([...argumentos, ...[...variaveisDaFolha(folha.regioes, valores, id, resultados), ...funcoesDaFolha(folha.regioes, id)].filter((i) => !daLinha.has(i.nome)), ...catalogo.map(sugestaoNaTela)], busca, modo, fimDaUnidade(mf) !== null, aposNumero(antes, palavra, mf));
    if (!itens.length) { ac = null; return; }
    const caixa = mf.getBoundingClientRect();
    const p = (mf.caretPoint as { x: number; y: number } | null) ?? { x: caixa.left, y: caixa.bottom };
    ac = { itens, indice: 0, x: p.x, y: Math.max(p.y, caixa.bottom) + 4, palavra, campo: mf, lugar: lugarDoCursor(mf), modo, andou: false };
  }

  function pedidoDeLista(e: Event) {
    const mf = e.target as any;
    if (mf?.tagName === "MATH-FIELD" && mf.closest?.(".regiao") && !mf.closest(".editor-formula")) {
      const modo = (e as CustomEvent).detail?.modo ?? "tudo";
      if (estadoDoCatalogo !== "pronto") { listaPedida = { campo: mf, modo, antes: textoAntes(mf) }; pedirCatalogo(); }
      mostrarLista(mf, modo);
    }
  }

  function aceitarSugestao(i: number, automatica = false) {
    if (!ac) return;
    const { campo, palavra, itens, lugar } = ac;
    const item = itens[i];
    ac = null;
    listaPedida = null;
    if (!item || !campo?.isConnected) return;
    campo.focus();
    // só troca as letras que a lista viu: com o cursor em outro lugar, um trecho selecionado ou outra palavra antes dele, nada muda
    if (lugarDoCursor(campo) !== lugar || palavraAntesDoCursor(textoAntes(campo)) !== palavra) return;
    if (item.tipo === "unidade") {
      const { fim, resto } = fimDoNome(campo), dentro = fimDaUnidade(campo) !== null;
      // Uma troca só: não apagar o símbolo letra por letra nem perder o sufixo de k|Pa.
      const escrito = palavra + resto;
      const permitido = !automatica || podeCompletar(item, escrito) && (!unidadeInteira(escrito) || item.nome === escrito);
      if (permitido && (!dentro || item.nome !== palavra + resto && !(automatica && resto))) {
        campo.selection = { ranges: [[campo.position - palavra.length, fim]] };
        const texto = dentro ? item.inserir.replace(/^\\left\\lbrack\s*|\s*\\right\\rbrack\s*$/g, "") : item.inserir;
        campo.executeCommand(["insert", texto, { selectionMode: "after" }]);
      }
      if (dentro) campo.dispatchEvent(new Event("mclivre-sair-unidade"));
    } else {
      const { fim, resto } = fimDoNome(campo);
      if (automatica && resto) { campo.position = fim; return; }
      if (resto) campo.position = fim;
      for (let k = 0; k < palavra.length + resto.length; k++) campo.executeCommand("deleteBackward");
      campo.executeCommand(["insert", formulaNaTela(item.inserir), { selectionMode: "placeholder" }]);
    }
    const id = (campo.closest(".regiao") as HTMLElement | null)?.dataset.id;
    if (!id) return;
    // o executeCommand não dispara o "input"; no campo do aluno, o editor tem só o valor, e quem junta o nome e a unidade é a região
    if (campoDaRegiao(folha, id)) { campo.dispatchEvent(new Event("input", { bubbles: true, composed: true })); ac = null; }
    else mudou(id, valorDoEditor(campo));
  }

  function entradaDaFormula(target: EventTarget | null) {
    if (pergunta || painelIa || informacao || quadroAberto() || mostrarConstantes || noPapel || aula) return false;
    const alvo = target as HTMLElement | null;
    // No intervalo entre linhas o evento pode ainda ter o endereço do campo
    // que está fechando. Aplicar a mesma decisão no keydown, keypress e paste.
    return alvo === document.body || (alvo?.tagName === "MATH-FIELD" &&
      ((!!editId && alvo.closest<HTMLElement>(".regiao")?.dataset.id === editId) ||
       (alvo === document.activeElement && focoPreso())));
  }

  function colarNaEntrada(e: ClipboardEvent) {
    if (!editId || !(filas[editId] instanceof FilaFormula) || !entradaDaFormula(e.target)) return;
    const texto = textoDaCopia(e.clipboardData);
    if (!texto) return;
    // Guardar os dados do evento, nunca reler o conteúdo da área de transferência mais tarde.
    const fila = filas[editId];
    presosDe(editId).push(...presosDaCopia(e.clipboardData));
    fila.passos.push({ colar: texto });
    if (fila.passos.length === 1) filas = { ...filas };
    e.preventDefault();
    e.stopPropagation();
  }

  /** Esc vem antes do editor (fase de captura): sai da edição e deixa a região selecionada; outro Esc limpa. */
  function teclaAntes(e: KeyboardEvent) {
    if (mostrarConstantes) return;
    // durante o PDF (do professor ou do agente) a folha da tela é emprestada: nenhuma tecla mexe nela (B06)
    if (noPapel) { e.preventDefault(); e.stopPropagation(); return; }
    // na aula: Esc sai, setas e Page Up/Down andam pelas etapas, S mostra a substituição; um quadro aberto
    // (Ajuda, Sobre) fica com as teclas dele, e o Esc fecha primeiro o quadro
    if (aula && !painelIa && !informacao && !quadroAberto() && !pergunta) {
      const acao = teclaNaAula(e);
      if (acao) {
        e.preventDefault(); e.stopPropagation();
        if (acao === "sair") sairDaAula();
        else if (acao === "substituicao") alternarSubstituicaoNaAula();
        else irEtapa((aula?.etapa ?? 0) + (acao === "proxima" ? 1 : -1));
        return;
      }
    }
    if (menuFaixa && e.key === "Escape") { menuFaixa = null; e.preventDefault(); e.stopPropagation(); return; }
    if (editId && filas[editId] instanceof FilaFormula) {
      if (e.isComposing || !entradaDaFormula(e.target)) return;
      const fila = filas[editId];
      if (papelDaTecla(e) !== "normal") return; // o texto chega no keypress (caractereAntes)
      const passo = operacaoNaEntrada(semAltGr(e), fila.entregou || fila.passos.length > 0);
      if (passo !== null) fila.passos.push(passo);
      else if (comandoDoAtalho(atalhoDoEvento(e), false) === "matriz") fila.passos.push(MATRIZ_NA_FILA);
      else return; // os demais atalhos continuam com a folha ou com o editor
      // Os passos internos não são reativos. Sinalizar apenas a primeira entrada pendente.
      if (fila.passos.length === 1) filas = { ...filas };
      e.preventDefault();
      e.stopPropagation();
      if (passo === "\n" || passo === "\u001b" || e.key === "Tab") fila.entregarFim?.();
      return;
    }
    // A região já foi fechada, mas o foco ainda não saiu. Não deixar
    // o editor antigo engolir o primeiro caractere da próxima entrada.
    if (!editId && (ponto || selecao.length === 1) && e.target === document.activeElement && focoPreso() &&
        !e.isComposing && (comAltGr(e) || (!e.ctrlKey && !e.metaKey && !e.altKey)) &&
        e.key.length === 1 && e.key !== " " && entradaDaFormula(e.target)) {
      tecla(e);
      if (e.defaultPrevented) { e.stopPropagation(); return; }
    }
    // retorno de 14/12: com o foco preso num editor fora da edição, Ctrl+Z, Ctrl+Y e Ctrl+Shift+Z são da folha
    if (focoPreso() && (e.ctrlKey || e.metaKey) && !e.altKey && ["z", "y"].includes(e.key.toLowerCase())) {
      e.preventDefault();
      e.stopPropagation();
      soltarFoco();
      if (e.key.toLowerCase() === "y" || e.shiftKey) refazer(); else desfazer();
      return;
    }
    if ((e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && e.key.toLowerCase() === "z") {
      const mf = document.activeElement as any;
      const id = mf?.tagName === "MATH-FIELD" ? (mf.closest?.(".regiao") as HTMLElement | null)?.dataset.id : undefined;
      if (id && inicioEdicao?.id === id && String(mf.value ?? "") === inicioEdicao.conteudo) {
        e.preventDefault();
        e.stopPropagation();
        soltarFoco();
        editId = null;
        desfazer();
        return;
      }
    }
    // O evento da última letra pode chegar antes da atualização da lista. Tab deve usar o campo atual.
    if (e.key === "Tab" && !e.shiftKey && !e.ctrlKey && !e.altKey && !e.metaKey && !ac?.andou) {
      const mf = document.activeElement as any;
      if (mf?.tagName === "MATH-FIELD" && mf.closest(".regiao") && !mf.closest(".editor-formula")) {
        const antes = textoAntes(mf), palavra = palavraAntesDoCursor(antes), { resto } = fimDoNome(mf);
        const completa = palavra && unidadeInteira(palavra + resto);
        if (fimDaUnidade(mf) !== null && (completa || resto)) {
          ac = null; listaPedida = null;
          return; // o próprio MathField sai do colchete, inclusive sem lista
        }
        if (palavra && ac?.campo === mf) mostrarLista(mf, ac.modo);
        else if (completa && aposNumero(antes, palavra, mf)) {
          // Sem lista, só antecipar um símbolo completo, nunca uma função ou constante sugerida.
          mostrarLista(mf, "normal");
          if (ac?.itens[0]?.tipo !== "unidade") ac = null;
        }
      }
    }
    // com a lista aberta, setas escolhem, Tab insere, Enter só insere o que se escolheu com a seta, Esc fecha; espaço, operador e seta para o lado fecham sem inserir
    if (ac) {
      const n = ac.itens.length;
      const parar = () => { e.preventDefault(); e.stopPropagation(); };
      if (e.key === "Escape") { parar(); ac = null; listaPedida = null; return; }
      const faz = e.ctrlKey || e.metaKey || e.altKey ? null : teclaNaLista(e.key, ac.andou);
      if (faz === "descer" || faz === "subir") { parar(); ac = { ...ac, indice: (ac.indice + (faz === "descer" ? 1 : n - 1)) % n, andou: true }; return; }
      if (faz === "inserir") { parar(); aceitarSugestao(ac.andou ? ac.indice : 0, !ac.andou); return; }
      if (faz === "fechar") { ac = null; listaPedida = null; } // e a tecla segue o caminho dela: o Enter termina a fórmula
    }
    if (e.key !== "Escape" || painelIa || informacao || quadroAberto()) return;
    if ((e.target as HTMLElement | null)?.closest?.('[role="search"]')) return; // o Esc da barra de Procurar é dela
    if ((e.target as HTMLElement | null)?.closest?.(".quadro-matriz")) return; // o Esc do quadro da matriz é dele
    if (editId || editando()) {
      // dentro de um expoente, de uma fração ou de uma raiz, o primeiro Esc só sai dali
      if (document.activeElement?.tagName === "MATH-FIELD" && !document.activeElement.dispatchEvent(new CustomEvent("mclivre-esc", { cancelable: true }))) {
        e.preventDefault();
        e.stopPropagation();
        return;
      }
      const id = editId;
      soltarFoco();
      editId = null;
      if (id && folha.regioes.some((r) => r.id === id)) selecao = [id];
      e.preventDefault();
      e.stopPropagation();
    } else if (selecao.length || ponto) {
      selecao = [];
      ponto = null;
    }
  }

  /** O que uma tecla morta escreveu sem editor aberto: vai para a fila da fórmula que está abrindo, ou começa uma no ponto. */
  function caractereAntes(e: KeyboardEvent) {
    const texto = caractereDepoisDaMorta(e);
    if (texto === null) return;
    if (editId && filas[editId] instanceof FilaFormula) {
      if (!entradaDaFormula(e.target)) return;
      filas[editId].passos.push(texto);
      if (filas[editId].passos.length === 1) filas = { ...filas };
    } else if (podeComecarNoPonto()) comecarNoPonto(texto);
    else if (editId || !entradaDaFormula(e.target) || !retomarSelecionada(texto)) return;
    e.preventDefault();
    e.stopPropagation();
  }

  // Depois do Esc, o texto continua no fim da fórmula. Um espaço sozinho
  // não inicia a edição. O caractere composto chega inteiro no keypress.
  function retomarSelecionada(texto: string): boolean {
    if (selecao.length !== 1 || ponto || mostrarConstantes || texto === " ") return false;
    const r = folha.regioes.find((q) => q.id === selecao[0]);
    if (r?.tipo !== "formula") return false;
    entrar(r.id);
    if (editId === r.id && filas[r.id] instanceof FilaFormula) {
      filas[r.id].passos.push(texto);
      filas = { ...filas };
    }
    return true;
  }

  function podeComecarNoPonto(): boolean {
    return Boolean(ponto) && !mostrarConstantes && !aula && !noPapel && !editando() && !painelIa && !informacao && !quadroAberto();
  }

  /** no ponto de inserção, `"` cria um texto e `@` um gráfico (tabela ATALHOS_PONTO de menus.ts); o resto começa uma fórmula */
  function comecarNoPonto(texto: string) {
    const comando = comandoNoPonto(texto);
    if (comando) executar(comando);
    else if (texto !== " ") criarNoPonto("formula", texto);
  }

  function tecla(e: KeyboardEvent) {
    if (mostrarConstantes || papelDaTecla(e) !== "normal") return;
    if (editId && filas[editId] && (e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "v") return;
    const atalho = atalhoDoEvento(e);
    if (atalho === "Alt+F4") return; // o Windows fecha a janela
    const id = comandoDoAtalho(atalho, editando(), (document.activeElement as HTMLElement | null)?.tagName === "MATH-FIELD");
    // na aula, só os comandos que não mudam a folha (aula.ts, COMANDOS_NA_AULA); o resto não faz nada
    if (aula) { if (id && COMANDOS_NA_AULA.has(id) && executar(id)) e.preventDefault(); return; }
    if (informacao) { if (id && id !== "copiar" && id !== "selecionar_tudo") e.preventDefault(); return; } // Sobre, Atalhos e Licenças: nada abre por trás; copiar o texto deles, pode
    if (id === "colar" && saiuDepoisDeCopiar) return; // o evento de colar decide (colarImagem)
    if (id && executar(id)) { e.preventDefault(); return; }
    if (editando() || painelIa || informacao || quadroAberto()) return;
    const ctrl = e.ctrlKey || e.metaKey;
    if ((comAltGr(e) || !ctrl && !e.altKey) && e.key.length === 1 && retomarSelecionada(e.key)) {
      e.preventDefault();
      return;
    }
    // setas movem a seleção ou, sem seleção, o ponto de inserção
    if (e.key in SETAS && !e.altKey) {
      const [sx, sy] = SETAS[e.key];
      const passo = e.shiftKey ? 1 : folha.grade * (ctrl ? 5 : 1);
      if (selecao.length) moverRegioes(selecao, sx * passo, sy * passo, "teclado:mover", !e.shiftKey);
      else if (ponto) ponto = moverPonto(folha, ponto, sx * passo, sy * passo, !e.shiftKey, pesDasLinhas());
      else return;
      e.preventDefault();
      return;
    }
    // Enter ou F2 editam a região selecionada
    if ((e.key === "Enter" || e.key === "F2") && selecao.length === 1 && !ctrl) { e.preventDefault(); entrar(selecao[0]); return; }
    // começar a digitar no ponto de inserção cria a região ali, com a tecla digitada (o AltGr do teclado de Portugal não é atalho)
    if (ponto && e.key.length === 1 && (comAltGr(e) || !ctrl && !e.altKey) && e.key !== " ") {
      e.preventDefault();
      comecarNoPonto(e.key);
    }
  }

  /** Ctrl+rodinha amplia e reduz em volta do ponteiro; a rodinha sozinha rola a página. */
  function rodinha(e: WheelEvent) {
    if (!(e.ctrlKey || e.metaKey)) return;
    e.preventDefault();
    const antes = zoom;
    const novo = Math.min(3, Math.max(0.5, Math.round((zoom + (e.deltaY < 0 ? 0.1 : -0.1)) * 10) / 10));
    if (novo === antes) return;
    const px = window.scrollX + e.clientX, py = window.scrollY + e.clientY;
    zoom = novo;
    tick().then(() => window.scrollTo(px * novo / antes - e.clientX, py * novo / antes - e.clientY));
  }

  async function simplificarAtual() {
    const el = (document.activeElement as HTMLElement | null)?.closest("[data-id]") as HTMLElement | null;
    const id = el?.dataset.id ?? (selecao.length === 1 ? selecao[0] : null);
    const r = folha.regioes.find((q) => q.id === id);
    if (!r || r.tipo !== "formula" || !r.conteudo.trim()) { situacao = t('folha.escolha_formula_simplificar'); return; }
    soltarFoco();
    // Enquanto o motor responde, a pessoa pode editar, desfazer ou trocar de documento.
    const origem = docId, versao = revisao;
    const atual = () => docId === origem && revisao === versao && !noPapel
      && folha.regioes.some((q) => q.id === r.id && q.tipo === "formula" && q.conteudo === r.conteudo);
    try {
      const latex = await simplificar(r.conteudo, folha.regioes.filter((q) => q.tipo === "formula").map((q) => q.conteudo));
      if (!atual()) return;
      aplicar(mudarConteudo(folha, r.id, latex));
      situacao = "";
    } catch (e) {
      if (atual()) situacao = textoDoErro(e);
    }
  }

  async function exportarPdf() {
    try {
      await calculoEmDia();
      if (!await podeSairSemMarcas()) { situacao = t('folha.pdf_cancelado'); return; }
      // o agente pode ter mudado a folha durante a pergunta
      await calculoEmDia();
      const bytes = await comoNoPapel(() => gerarPdf(largura, altura));
      const alca = await escolherParaSalvar("pdf", nomeDoPdf(folha.titulo, nomeNaTela(nomeArquivo)));
      if (!alca) return;
      await gravarNa(alca, new Uint8Array(bytes));
      situacao = t('folha.pdf_salvo');
    } catch (e) {
      if (!cancelado(e)) situacao = avisoDeSaida(t('folha.nao_consegui_gerar_pdf'), e);
    }
  }

  /** O SVG das regiões selecionadas, ou da folha toda se nada estiver selecionado. */
  function imagemAtual() {
    // só o que está na tela; uma seção aberta selecionada leva o seu conteúdo
    const ids = selecao.length ? comConteudo(folha, selecao).filter((id) => !ocultas.has(id)) : [];
    return imagemDe(folha, resultados, fundo, ids, nomeArquivo);
  }

  /** A imagem de uma folha qualquer (a da tela, ou a que o agente mandou), sem mexer na tela. */
  function imagemDe(f: Folha, res: Record<string, Bloco>, comFundo: Fundo, ids: string[], arquivo: string) {
    const fora = escondidas(f);
    // a coluna comprida de dados sai resumida, como na tela, e diz quantas linhas não aparecem
    const vis = f.regioes.filter((r) => !fora.has(r.id)).map((r) => {
      const resumo = r.tipo === "formula" && vistaDosDados(f, r.id) === "recolhidos" ? resumoDosDados(r.conteudo) : null;
      if (resumo) return { ...r, conteudo: resumo.latex, legenda: [r.legenda, textoDoResumo(resumo.escondidas)].filter(Boolean).join(", ") };
      const escolha = campoDaRegiao(f, r.id)?.escolha; // o nome escolhido na lista aparece ao lado do valor
      return escolha ? { ...r, legenda: [escolha, r.legenda].filter(Boolean).join(", ") } : r;
    });
    const [lf, af] = tamanhoPagina(f);
    const cr = f.cabecalhoRodape ?? deFabrica();
    const total = paginasImpressas(f.regioes.length ? numeroDePaginas(f) : 0);
    const valores = { titulo: f.titulo || arquivo, arquivo, data: hoje, paginas: total, autor: f.autor ?? "" };
    // sem seleção, a imagem é a página inteira, com cabeçalho e rodapé; regiões selecionadas vão sem eles
    const paginasInteiras = !ids.length && cr.ligado
      ? { larguraMm: lf, alturaMm: af, margemMm: f.margem, total, faixas: (pg: number) => faixasDaPagina(cr, pg, valores) } : undefined;
    const desligadas = vis.filter((r) => regiaoDesligada(f, r.id)).map((r) => r.id);
    const todas = f.regioes.filter((r) => r.tipo === "formula" && tabelaToda(f, r.id)).map((r) => r.id);
    return montarSvg(vis, res, { fundo: comFundo, tabelasTodas: todas, paginas: paginasInteiras, desligadas }, ids);
  }

  // ---------- o agente de IA no memorial aberto (agenteAberto.ts) ----------

  function folhaDoTexto(lida: any): Folha {
    const f = arquivoParaFolha(lida);
    return converterNaAbertura(f);
  }

  /** O PDF de outra folha (`nome`: o arquivo dela, para {titulo} e {arquivo}): troca a folha da tela só durante a
   *  impressão (sem Desfazer, sem medir), como o comoNoPapel, com uma faixa por cima que segura o mouse e as teclas
   *  presas; depois volta a folha do documento (a do histórico, nunca uma cópia de antes da espera). Auditoria B06: a
   *  faixa e a trava entram antes da primeira espera, senão uma edição feita enquanto o motor calcula sumia na volta. */
  async function pdfDe(f: Folha, nome: string): Promise<{ bytes: Uint8Array; paginas: number; marcasOcultas: number }> {
    agenteOcupado = t('folha.agente_ia_gerando_pdf_sua');
    noPapel = true;
    imprimindo = true; // na aula, a folha emprestada sai com os resultados dela, sem a substituição da aula
    soltarFoco();
    const resAntes = resultados, selAntes = selecao, pontoAntes = ponto, nomeAntes = nomeDoPapel;
    clearTimeout(espera);
    pedido++; // um cálculo da tela que ainda vinha não cai na folha emprestada
    try {
      const res = lerResposta(await calcular(regioesDoCalculo(f), folhaDoPedido(f)));
      nomeDoPapel = nome;
      // o memorial fechado vem com as alturas do arquivo, que podem não ser as medidas (um memorial feito
      // à mão ou pelo agente); sem medir, a tabela longa não se partia e saía por cima do rodapé, em páginas sem
      // cabeçalho. Aqui as regiões emprestadas se medem como na tela, até as medidas pararem (no máximo ~2 s).
      medirEmprestada = true;
      folha = f; resultados = res; selecao = []; ponto = null;
      await tick();
      await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, 300))));
      for (let i = 0; i < 12; i++) {
        const medida = folha;
        await new Promise((r) => requestAnimationFrame(() => setTimeout(r, 150)));
        if (folha === medida) break;
      }
      medirEmprestada = false;
      folha = separarCobertas(folha);
      await tick();
      // as páginas contadas na folha do papel (com os pedaços da tabela), não na emprestada
      let nPaginas = 0;
      const ocultasNoPapel = marcasForaDoPapel().total;
      const bytes = new Uint8Array(await comoNoPapel(async () => { const b = await gerarPdf(largura, altura); nPaginas = impressas; return b; }));
      return { bytes, paginas: nPaginas, marcasOcultas: ocultasNoPapel };
    } finally {
      medirEmprestada = false;
      nomeDoPapel = nomeAntes;
      folha = hist.atual; resultados = resAntes; selecao = selAntes; ponto = pontoAntes;
      await tick();
      noPapel = false;
      imprimindo = false;
      agenteOcupado = "";
      agendarCalculo();
    }
  }

  const atendente: Atendente = {
    estado: () => ({ caminhoAberto, pausado: agentePausado, editando: !!(editId || editando() || arrasto || retangulo),
      ocupado: noPapel || !!agenteOcupado, agora: Date.now(), somenteLeitura: !!somenteLeitura,
      docId, revisao, permitido: agenteNivel4 }),
    texto: () => paraTexto(folhaParaArquivo(hist.atual)), // a do documento, nunca a emprestada ao papel
    async aplicar(texto: string, p: PedidoDoAgente, antes: EstadoDaFolha) {
      const lida = await deTexto(texto);
      // auditoria 4, B01: durante a conversão o professor pode ter aberto outro memorial (ou reaberto este), editado,
      // pausado ou desligado o agente. Confere de novo aqui, sem outra espera até o histórico mudar.
      const recusa = recusaNaVolta(p, antes, atendente.estado());
      if (recusa) return recusa;
      const nova = folhaDoTexto(lida);
      hist.cortar(); // o lote do agente é uma entrada só do Desfazer, separada do que o professor fez antes
      aplicar(nova, null, true);
      hist.cortar();
      const existe = new Set(nova.regioes.map((r) => r.id));
      selecao = selecao.filter((id) => existe.has(id));
      avisoAgente = avisoDaMudanca(p.resumo, p.ids); // faixa discreta, com "Ver mudanças" e "Fechar aviso"
    },
    async exportar(p: PedidoDoAgente) {
      const f = folhaDoTexto(await deTexto(String(p.texto ?? "")));
      if (p.formato === "pdf") return pdfDe(f, String(p.nome ?? "memorial.mcl"));
      const res = lerResposta(await calcular(regioesDoCalculo(f), folhaDoPedido(f)));
      const m = imagemDe(f, res, p.fundo === "transparente" ? "transparente" : "branco", Array.isArray(p.ids) ? p.ids : [],
        String(p.nome ?? "memorial.mcl"));
      return { bytes: p.formato === "svg" ? m.svg : await rasterizar(m, p.ppp === 600 ? 600 : 300) };
    },
  };

  async function lerNivelDoAgente() {
    try { const c = await lerConfigIa(); agenteNivel4 = c.permitido && c.nivel === 4; } catch { agenteNivel4 = false; }
  }

  async function copiarComoImagem() {
    mostrarImagem = false;
    try {
      await calculoEmDia();
      const m = imagemAtual(); // retrato da folha e dos resultados na hora (o PNG sai dele)
      const png = await rasterizar(m, ppp);
      if (naJanela()) { // pela janela: o PNG chega intacto, com os ppp (prova no PC)
        const r = await copiarImagemPelaJanela(png);
        situacao = avisoDaCopia(ppp, r.ppp, m.regioes.length);
        return;
      }
      await navigator.clipboard.write([new ClipboardItem({ "image/png": new Blob([png], { type: "image/png" }) })]);
      situacao = avisoDaCopia(ppp, ppp, m.regioes.length);
    } catch (e) {
      situacao = avisoDeSaida(t('folha.nao_consegui_copiar_imagem'), e);
    }
  }

  async function salvarComoImagem(formato: "png" | "svg") {
    mostrarImagem = false;
    try {
      await calculoEmDia();
      const m = imagemAtual(); // retrato tirado antes da caixa de salvar: uma edição enquanto ela está aberta não entra
      const dados = formato === "svg" ? m.svg : await rasterizar(m, ppp);
      const alca = await escolherParaSalvar(formato, nomeDaImagem(folha.titulo, nomeNaTela(nomeArquivo), formato));
      if (!alca) return;
      await gravarNa(alca, dados);
      situacao = formato === "png" ? t('imagem.salva_png', { n: m.regioes.length, ppp }) : t('imagem.salva_svg', { n: m.regioes.length });
    } catch (e) {
      if (!cancelado(e)) situacao = avisoDeSaida(t('folha.nao_consegui_salvar_imagem'), e);
    }
  }

  async function imprimir() {
    try {
      await calculoEmDia();
      if (!await podeSairSemMarcas()) { situacao = t('folha.impressao_cancelada'); return; }
      await calculoEmDia();
      await comoNoPapel(() => window.print()); // caixa de impressão do Windows
    } catch (e) {
      situacao = avisoDeSaida(t('folha.nao_consegui_imprimir'), e);
    }
  }

  function trocarPapel(papel: NomePapel, orientacao: Orientacao) { aplicar({ ...folha, papel, orientacao }); }

  onMount(() => {
    window.addEventListener("wheel", rodinha, { passive: false });
    const semVigia = vigiarCampos(window, confirmarEdicao); // parou de digitar: o campo aberto também vai para a cópia de recuperação
    window.addEventListener("mclivre-lista", pedidoDeLista);
    const primeiroCalculo = recalcular();
    const invocar = (c: string, a: unknown = undefined): Promise<any> => (globalThis as any).__TAURI_INTERNALS__.invoke(c, a);
    const modo: Promise<boolean> = naJanela() ? invocar("modo_exportar").then((v) => v === true, () => false) : Promise.resolve(false);
    modo.then((v) => {
      soExportar = v;
      if (!v) lerRecuperacao().then(copiasGuardadas, () => [] as CopiaGuardada[]).then(async (copias) => {
        const volta = pegarVolta(globalThis.sessionStorage); // a página se carregou de novo para trocar o idioma?
        try { recuperaveis = volta ? await voltarDoIdioma(volta, copias) : copias; } finally { soltarEntrada(); }
        if (volta || !naJanela()) return;
        const pedida = await invocar("folha_do_comando").catch(() => null);
        if (pedida?.erro) await primeiroCalculo; // o fim do cálculo apaga o texto de situação, e o motivo sumiria
        await abrirDoComando(pedida);
      });
    });
    // o X da janela (janela/src/main.rs): a janela espera a cópia da última edição antes de fechar
    const aoFechar = () => { sairGuardando(); };
    window.addEventListener("mclivre-fechar", aoFechar);
    listarConstantes().then((lista) => { constantes = lista; }).catch(() => {});
    pedirCatalogo();
    // os pedidos do agente chegam pela janela (janela/src/agente.rs); um de cada vez
    let atendendo = false;
    const vigia = naJanela() ? setInterval(async () => {
      if (atendendo) return;
      atendendo = true;
      try {
        while (await umaVolta(atendente, invocar)) {
          if (await modo) { clearInterval(vigia); await invocar("sair"); return; } // um pedido e fecha
        }
      } catch { /* a janela fechando */ } finally { atendendo = false; }
    }, 400) : undefined;
    lerNivelDoAgente();
    return () => { clearInterval(vigia); semVigia(); window.removeEventListener("mclivre-fechar", aoFechar); window.removeEventListener("wheel", rodinha); window.removeEventListener("mclivre-lista", pedidoDeLista); };
  });
</script>

<svelte:window bind:innerWidth={larguraJanela} onblur={() => { if (guardadas.length) saiuDepoisDeCopiar = true; }} oninput={digitouNaFormula} onfocusin={aoReceberFoco}
  onpastecapture={colarNaEntrada} onkeydowncapture={teclaAntes} onkeypresscapture={caractereAntes} onkeydown={tecla} onpointermove={moverPonteiro} onpointerup={soltar} onpaste={colarImagem} />

<Menus executar={(id) => { executar(id); }} menus={menusVisiveis}
  marcados={{ grade: mostrarGrade, paleta: paleta.aberta, rotulos_barra: rotulos, projetor, regua, so_campos: trancada, nivel_interface: nivel === "basico", compactas,
    ...marcasDoEstilo(estilo), [`idioma_${t.idioma}`]: true, ...marcasDaNotacao() }} />
{#if aula}
  <!-- Modo aula: sair à vista, etapas pelas seções do autor e a substituição revelada por etapa (só na tela) -->
  <div class="barra-aula" role="toolbar" aria-label={t('folha.modo_aula')}>
    <button class="sair" onclick={() => sairDaAula()} title={t('folha.sair_aula_esc_volta_ponto')}><Icone nome="sair-aula" /> {t('folha.sair_aula')}</button>
    <span class="nome-aula">{nomeNaTela(nomeArquivo)}</span>
    {#if etapasAula.length}
      <span class="etapas" role="group" aria-label={t('folha.etapas_aula')}>
        <button onclick={() => irEtapa((aula?.etapa ?? 0) - 1)} disabled={aula.etapa === 0} title={t('folha.etapa_anterior_seta_esquerda')}
          aria-label={t('folha.etapa_anterior')}><Icone nome="anterior" /></button>
        <span class="etapa" aria-live="polite">{t('folha.de', { etapa: aula.etapa + 1, n: etapasAula.length, titulo: etapasAula[aula.etapa]?.titulo })}</span>
        <button onclick={() => irEtapa((aula?.etapa ?? 0) + 1)} disabled={aula.etapa >= etapasAula.length - 1}
          title={t('folha.proxima_etapa_seta_direita_espaco')}>{t('folha.proxima')} <Icone nome="proxima" /></button>
      </span>
    {:else}
      <span class="etapa">{t('folha.folha_ampliada_folha_secoes')}</span>
    {/if}
    <button class:ligado={aula.mostrar} aria-pressed={aula.mostrar} onclick={alternarSubstituicaoNaAula}
      title={t('folha.mostra_valores_lugar_variaveis_ate')}>
      <Icone nome="substituicao" /> {t('folha.mostrar_substituicao')}</button>
  </div>
{/if}
{#if painelIa}
  <PainelIA aba={painelIa} arquivoAberto={alcaArquivo ? nomeArquivo : ""} fechar={() => { painelIa = null; lerNivelDoAgente(); }}
    desfeito={(arq) => { if (arq === nomeArquivo) situacao = t('folha.memorial_mudou_disco_abra_novo'); }} />
{/if}
{#if ac}
  <Autocompletar itens={ac.itens} indice={ac.indice} x={ac.x} y={ac.y}
    escolher={(i) => { if (ac && !ac.andou) ac = { ...ac, indice: i }; }} aceitar={aceitarSugestao} />
{/if}
{#if mostrarConstantes}
  <QuadroConstantes {constantes} inserir={(latex) => { mostrarConstantes = false; naFormula(latex, true); }}
    fechar={() => (mostrarConstantes = false)} />
{/if}
{#if informacao}<Informacao bind:tipo={informacao} fechar={() => (informacao = null)} versaoNova={() => executar("versao_nova")}
  abrir={(url) => abrirPagina(url).catch((e) => { situacao = t('folha.nao_consegui_abrir_pagina', { e: textoDoErro(e) }); })} />{/if}
{#if ajuda}<Ajuda bind:tipo={ajuda} fechar={() => (ajuda = null)} />{/if}
{#if quadroCasas}
  <QuadroCasas alvo={quadroCasas.alvo}
    inicial={quadroCasas.alvo === "regiao" && quadroCasas.id ? opcoesDaRegiao(folha, quadroCasas.id) : opcoesDaFolha(folha)}
    aplicar={(op) => {
      const q = quadroCasas!;
      aplicar(q.alvo === "regiao" && q.id ? comOpcoesDaRegiao(folha, q.id, op) : comOpcoesDaFolha(folha, op ?? opcoesDaFolha(folha)));
      quadroCasas = null;
    }}
    fechar={() => (quadroCasas = null)} />
{/if}
{#if quadroCampo}
  <QuadroCampo atual={campoDaRegiao(folha, quadroCampo)} unidades={unidadesDoCatalogo} fechar={() => (quadroCampo = null)}
    aplicar={(campo, emBranco) => { aplicar(marcarCampo(folha, quadroCampo!, campo, emBranco)); unidadesDoAluno = unidadesDoAluno.filter((id) => id !== quadroCampo); quadroCampo = null; }} />
{/if}
{#if quadroDados}
  <QuadroDados textoInicial={quadroDados.texto} unidades={unidadesDoCatalogo} estadoDasUnidades={estadoDoCatalogo} pedirUnidades={pedirCatalogo}
    existentes={(nomes) => nomesQueJaExistem(folha, nomes)} inserir={porDados} fechar={() => (quadroDados = null)} />
{/if}
{#if procurando}
  <BarraProcurar {folha} achar={(id) => { if (id) abrirAchada(id); selecao = id ? [id] : []; if (id) rolarAte(id); }} fechar={() => (procurando = false)} />
{/if}
{#if mostrarRecentes}
  <Recentes lista={recentes} abrir={abrirRecente} esquecer={(nome) => (recentes = esquecerRecente(recentes, nome))}
    fechar={() => (mostrarRecentes = false)} />
{/if}
{#if mostrarModelos}<QuadroModelos abrir={abrirModelo} fechar={() => (mostrarModelos = false)} />{/if}
{#if mostrarVersao}<QuadroVersaoNova fechar={() => (mostrarVersao = false)} />{/if}
{#if avisoExperimental && !aula}
  <div class="recuperar" role="status">
    {t('idioma.experimental')} <button onclick={() => executar("relatar")}>{t('idioma.relatar_erro')}</button>
    <button onclick={fecharExperimental}>{t('folha.fechar_aviso')}</button>
  </div>
{/if}
{#if avisoAgente}
  <div class="recuperar" role="status">
    {avisoAgente} <button onclick={() => { painelIa = "mudancas"; avisoAgente = ""; }}>{t('folha.ver_mudancas')}</button>
    <button onclick={() => (avisoAgente = "")}>{t('folha.fechar_aviso')}</button>
  </div>
{/if}

{#if recuperavel}
  <div class="recuperar" role="alert">
    {recuperavel.nome && recuperavel.nome !== SEM_NOME
      ? t(recuperaveis.length > 1 ? 'folha.recuperar.com_nome_e_mais' : 'folha.recuperar.com_nome', { nome: recuperavel.nome, n: recuperaveis.length - 1 })
      : t(recuperaveis.length > 1 ? 'folha.recuperar.sem_nome_e_mais' : 'folha.recuperar.sem_nome', { n: recuperaveis.length - 1 })}
    <button onclick={recuperar}>{t('folha.recuperar')}</button> <button onclick={descartar}>{t('folha.descartar')}</button>
  </div>
{/if}
{#if trancada && !aula}
  <div class="recuperar trancada" role="status" title={NAO_E_SEGURANCA}>
    <Icone nome="cadeado" tamanho={14} /> {t('folha.folha_preencher_so_campos_mudam')} <button onclick={() => executar("so_campos")}>{t('folha.destrancar')}</button>
  </div>
{/if}
{#if somenteLeitura}
  <div class="recuperar" role="status">{somenteLeitura}</div>
{/if}
{#if perguntaSair}
  <div class="fundo-quadro" role="presentation">
    <div class="quadro" role="alertdialog" aria-label={t('folha.sair_sem_copia_recuperacao')}>
      <p>{t('folha.sair_agora_mudanca_salva_pode', { texto: perguntaSair.texto })}</p>
      {#if perguntaSair.detalhe}<details class="detalhe-erro"><summary>{t('folha.detalhe_tecnico')}</summary>{perguntaSair.detalhe}</details>{/if}
      <div class="acoes">
        <button onclick={() => perguntaSair?.responder("tentar")}>{t('folha.tentar_novo')}</button>
        <button onclick={() => perguntaSair?.responder("salvar_como")}>{t('folha.salvar_como')}</button>
        <button onclick={() => perguntaSair?.responder("sair")}>{t('folha.sair_mesmo_assim')}</button>
        <button onclick={() => perguntaSair?.responder("ficar")}>{t('folha.nao_sair')}</button>
      </div>
    </div>
  </div>
{/if}
{#if perguntaPapel}
  <div class="fundo-quadro" role="presentation">
    <div class="quadro" role="alertdialog" aria-label={t('folha.papel_sem_mensagens')}>
      <p>{perguntaPapel.texto}</p>
      <div class="acoes">
        <button onclick={() => perguntaPapel?.responder(true)}>{t('folha.continuar')}</button>
        <button onclick={() => perguntaPapel?.responder(false)}>{t('folha.cancelar')}</button>
      </div>
    </div>
  </div>
{/if}
{#if pergunta}
  <div class="fundo-quadro" role="presentation">
    <div class="quadro" role="alertdialog" aria-label={t('folha.nao_mudancas_salvas')}>
      <p>{t('folha.salvar_antes', { texto: pergunta.texto })}</p>
      <div class="acoes">
        <button onclick={() => pergunta?.responder("salvar")}>{t('folha.salvar')}</button>
        <button onclick={() => pergunta?.responder("descartar")}>{t('folha.nao_salvar')}</button>
        <button onclick={() => pergunta?.responder("cancelar")}>{t('folha.cancelar')}</button>
      </div>
    </div>
  </div>
{/if}

<!-- barra numa linha só, por grupos, montada do catálogo (menus.ts, BARRAS do estilo). Na Clássica, só ícones (os nomes
     voltam em Exibir → Nomes nos botões da barra); na Profissional, o nome e o estado do documento à vista, o PDF
     e o Modo aula na barra, e os grupos com nome sempre que o grupo pede. -->
<div class="barra" class:com-nomes={rotulos} class:profissional={estilo === "profissional"} role="toolbar" aria-label={t('folha.barra_ferramentas')}>
  {#if estilo === "profissional"}
    <span class="grupo documento" title={nomeNaTela(nomeArquivo)}>
      <span class="nome-arquivo">{nomeNaTela(nomeArquivo)}</span>
      <span class="lugar-do-estado">
        <span class="estado-doc {estadoDoc}" role="status" aria-live="polite"><Icone nome={ICONE_DO_ESTADO[estadoDoc]} tamanho={16} />
          {ROTULO_DO_ESTADO[estadoDoc]}</span>
        {#each Object.values(ROTULO_DO_ESTADO) as rotulo}
          <span class="medida-estado" aria-hidden="true">{rotulo}</span>
        {/each}
      </span>
    </span>
  {/if}
  {#each BARRAS[estilo] as g (g.id)}
    {#if g.id === "zoom"}
      <span class="grupo zoom" role="group" aria-label={g.rotulo}>
        <button onclick={() => executar("diminuir")} title={t('folha.diminuir_ctrl')} aria-label={t('folha.diminuir')}><Icone nome="reduzir" /></button>
        <button class="porcento" title={t('folha.tamanho_folha_ctrl_rodinha_muda')} onclick={() => (zoom = 1)}>{Math.round(zoom * 100)} %</button>
        <button onclick={() => executar("aumentar")} title={t('folha.aumentar_ctrl')} aria-label={t('folha.aumentar')}><Icone nome="zoom" /></button>
      </span>
    {:else if g.id !== "alinhar" || selecao.length >= 2}
      <span class="grupo" class:com-nomes={g.nomes} role="group" aria-label={g.rotulo}>
        {#each g.itens as id (id)}
          {@const item = itemDoEstilo(id, estilo)}
          {@const dica = DICA_DA_BARRA[id] ?? `${item.rotulo}${item.atalho ? ` (${item.atalho})` : ""}`}
          <button class:ligado={id === "paleta" && paleta.aberta} aria-pressed={id === "paleta" ? paleta.aberta : undefined}
            disabled={desligadoNaBarra(id, { salvar: !!somenteLeitura, desfazer: folha && !hist.podeDesfazer(), refazer: folha && !hist.podeRefazer(),
              distribuir: selecao.length < 3 })}
            onmousedown={(e) => { if (SEM_TIRAR_O_FOCO.has(id)) e.preventDefault(); }} onclick={() => executar(id)}
            title={dica} aria-label={item.rotulo}><Icone nome={item.icone ?? "formula"} /><span class="nome">{NOME_NA_BARRA[id] ?? item.rotulo}</span></button>
        {/each}
      </span>
    {/if}
  {/each}
</div>
<!-- o lugar do texto de situação já fica reservado: a folha não anda quando ele aparece, some ou quebra a linha -->
<div class="lugar-da-nota">
{#if calculandoLongo}
  <div class="nota calculando" role="status">{t('folha.calculando')} <button onclick={cancelarCalculoLongo}
    title={t('folha.conta_andamento_folha_fica_como')}>{t('folha.cancelar')}</button>
    {#if erroSalvar}<span>{mensagemSalvar}</span>{/if}</div>
{:else if erroSalvar || situacao || avisoDoIdioma}<div class="nota" role="status">{erroSalvar ? mensagemSalvar : situacao || avisoDoIdioma}</div>{/if}
</div>
{#if agenteNivel4 && caminhoAberto}
  <div class="selo-ia" role="status">
    <span class="ponto-ia" class:pausado={agentePausado}></span>
    {agentePausado ? t('folha.agente_ia_pausado') : t('folha.agente_ia_pode_mexer_neste')}
    <button onclick={() => { agentePausado = !agentePausado; situacao = agentePausado ? t('folha.agente_ia_pausado_ele_mexe') : t('folha.agente_ia_retomado'); }}>
      {agentePausado ? t('folha.retomar') : t('folha.pausar')}</button>
  </div>
{/if}
{#if agenteOcupado}<div class="agente-ocupado" role="status">{agenteOcupado}</div>{/if}

{#if mostrarImagem}
  <div class="fundo-quadro" role="presentation" onclick={(e) => { if (e.target === e.currentTarget) mostrarImagem = false; }}>
    <div class="quadro" role="dialog" aria-label={t('folha.salvar_como_imagem')}>
      <h3>{t('folha.salvar_como_imagem')}</h3>
      <label>{t('folha.resolucao')}
        <select value={String(ppp)} onchange={(e) => (ppp = Number((e.target as HTMLSelectElement).value) as Ppp)}>
          <option value="300">{t('folha.300_ppp')}</option><option value="600">{t('folha.600_ppp')}</option>
        </select>
      </label>
      <label>{t('folha.fundo')}
        <select value={fundo} onchange={(e) => (fundo = (e.target as HTMLSelectElement).value as Fundo)}>
          <option value="branco">{t('folha.branco')}</option><option value="transparente">{t('folha.transparente')}</option>
        </select>
      </label>
      <small>{selecao.length ? t('imagem.vai_selecao', { n: selecao.length }) : t('imagem.vai_folha_toda')}</small>
      <div class="acoes">
        <button onclick={() => salvarComoImagem("png")}>{t('folha.salvar_png')}</button>
        <button onclick={() => salvarComoImagem("svg")}>{t('folha.salvar_svg_vetorial')}</button>
        <button onclick={copiarComoImagem}>{t('folha.copiar')}</button>
        <button onclick={() => (mostrarImagem = false)}>{t('folha.fechar')}</button>
      </div>
    </div>
  </div>
{/if}

{#if mostrarPagina}
  <div class="fundo-quadro" role="presentation" onclick={(e) => { if (e.target === e.currentTarget) mostrarPagina = false; }}>
    <div class="quadro" role="dialog" aria-label={t('folha.configurar_pagina')}>
      <h3>{t('folha.configurar_pagina')}</h3>
      <label>{t('folha.papel')}
        <select value={folha.papel} onchange={(e) => trocarPapel((e.target as HTMLSelectElement).value as NomePapel, folha.orientacao)}>
          <option>A4</option><option value="Carta">{t('folha.carta')}</option>
        </select>
      </label>
      <label>{t('folha.orientacao')}
        <select value={folha.orientacao} onchange={(e) => trocarPapel(folha.papel, (e.target as HTMLSelectElement).value as Orientacao)}>
          <option value="retrato">{t('folha.retrato')}</option><option value="paisagem">{t('folha.paisagem')}</option>
        </select>
      </label>
      <label class="marcar"><input type="checkbox" checked={folha.empurrar}
        onchange={(e) => aplicar({ ...folha, empurrar: (e.target as HTMLInputElement).checked })} /> {t('folha.regiao_cresce_empurra_baixo')}</label>
      <label class="marcar" title={t('folha.contas_variaveis_mostra_tambem_conta')}>
        <input type="checkbox" checked={substituirDaFolha(folha)}
        onchange={(e) => aplicar(comSubstituirDaFolha(folha, (e.target as HTMLInputElement).checked))} /> {t('folha.mostrar_substituicao_contas')}</label>
      <QuadroCabecalho valor={cabRod} autor={folha.autor ?? ""}
        mudar={(novo) => aplicar({ ...folha, cabecalhoRodape: novo })} mudarAutor={(a) => aplicar({ ...folha, autor: a })} />
      <label title={t('folha.como_secoes_saem_pdf_impressao')}>{t('folha.secoes_pdf_impressao')}
        <select value={secoesDoPapel() || "tela"} onchange={(e) => aplicar(comSecoesDoPapel(folha, (e.target as HTMLSelectElement).value))}>
          <option value="tela">{t('folha.como_estao_tela')}</option><option value="abertas">{t('folha.todas_abertas')}</option><option value="fechadas">{t('folha.todas_fechadas')}</option>
        </select>
      </label>
      <label title={t('folha.selos_avisos_contas_saem_papel')}>{t('folha.mensagens_pdf_impressao')}
        <select value={mensagensDoPapel(folha)} onchange={(e) => aplicar(comMensagensDoPapel(folha, (e.target as HTMLSelectElement).value))}>
          {#each NIVEIS_DE_MENSAGENS as m (m.valor)}<option value={m.valor}>{m.nome}</option>{/each}
        </select>
      </label>
      <div class="acoes"><button onclick={() => (mostrarPagina = false)}>{t('folha.fechar')}</button></div>
    </div>
  </div>
{/if}

<svelte:head>{@html `<style>${regraDePagina(largura, altura)}</style>`}</svelte:head>

{#snippet faixaDaPagina(f: Faixa, meio: number, qual: string)}
  <div class="faixa-pagina {qual}" aria-hidden="true"
    style="top: {meio - ALTURA_LOGO_MM / 2 - 0.5}mm; height: {ALTURA_LOGO_MM + 1}mm; left: {folha.margem}mm; right: {folha.margem}mm">
    {#each LUGARES as l (l)}
      <span class="parte {l}">
        {#if f.logo && f.logoLugar === l && l !== "direita"}<img src={f.logo} alt="" style="height: {ALTURA_LOGO_MM}mm; width: {ALTURA_LOGO_MM}mm" />{/if}
        <span>{@html htmlDosTrechos(f.partes[l])}</span>
        {#if f.logo && f.logoLugar === l && l === "direita"}<img src={f.logo} alt="" style="height: {ALTURA_LOGO_MM}mm; width: {ALTURA_LOGO_MM}mm" />{/if}
      </span>
    {/each}
  </div>
{/snippet}

<div class="area" class:em-aula={!!aula} role="presentation" onpointerdown={apertarNaArea}>
<div class="paginas" class:sem-grade={!mostrarGrade} class:com-regua={regua} style="zoom: {zoom}">
  {#each Array(total) as _, i}
    <div class="pagina" class:fora-da-impressao={i + 1 > impressas} bind:this={paginas[i]} role="presentation"
      style="width: {largura}mm; height: {altura}mm; --margem: {folha.margem}mm; --grade: {folha.grade}mm;"
      ondblclick={(e) => cliqueDuploNaPagina(e, i + 1)}
      ondragover={(e) => e.preventDefault()} ondrop={(e) => soltarArquivo(e, i + 1)}>
      {#if i + 1 <= impressas}
        <!-- a área do cabeçalho e do rodapé: clique duplo edita ali, botão direito abre o menu; vazia, a dica -->
        {#each FAIXAS as q (q)}
          {@const vazia = faixaVazia(cabRod, q, i + 1)}
          {#if !(edicaoFaixa && edicaoFaixa.pagina === i + 1 && edicaoFaixa.faixa === q)}
            <div class="zona-faixa {q}" class:vazia role="button" tabindex="-1" data-dica={dicaDaFaixa(q)}
              aria-label={vazia ? dicaDaFaixa(q) : t(`faixa.editar.${q}`)}
              title={vazia ? undefined : t(`faixa.clique.${q}`)}
              style="top: {(q === 'cabecalho' ? folha.margem / 2 : altura - folha.margem / 2) - ALTURA_LOGO_MM / 2 - 0.5}mm; height: {ALTURA_LOGO_MM + 1}mm; left: {folha.margem}mm; right: {folha.margem}mm"
              ondblclick={(e) => { e.stopPropagation(); e.preventDefault(); editarFaixa(i + 1, q, lugarNoClique(e)); }}
              oncontextmenu={(e) => { e.preventDefault(); e.stopPropagation(); menuFaixa = { x: e.clientX, y: e.clientY, pagina: i + 1, faixa: q }; }}></div>
          {/if}
        {/each}
      {/if}
      {#each visiveis.filter((r) => r.pagina === i + 1) as r (r.id)}
        <RegiaoFolha {nivel} regiao={r} selecionada={selecao.includes(r.id)} editando={editId === r.id} resultado={resultadoNaTela(pedacos[r.id]?.origem ?? r.id)} {pxPorMm}
          desligada={regiaoDesligada(folha, pedacos[r.id]?.origem ?? r.id)} pedaco={pedacos[r.id] ?? null} noPapel={imprimindo}
          teclaInicial={filas[r.id] instanceof FilaFormula ? filas[r.id] : null}
          retomarFormula={(id) => {
            if (id !== editId) return null;
            if (!(filas[id] instanceof FilaFormula)) filas[id] = new FilaFormula();
            return filas[id];
          }}
          continuar={continuar?.id === r.id ? continuar.texto : null}
          inserirAoAbrir={pendente?.id === r.id ? { latex: pendente.latex, fim: pendente.fim } : null}
          inseriu={() => { pendente = null; }}
          usou={r.tipo === "formula" && editId !== r.id ? variavelNoLugarDaUnidade(r) : null}
          deslocamento={arrasto && arrasto.ids.includes(r.id) ? [arrasto.dx, arrasto.dy] : [0, 0]}
          consumiu={(id, resto, semFoco = false) => {
            semFila(id);
            if (editId !== id) { // a edição já tinha passado para outro lugar: só as teclas de antes valem
              const q = folha.regioes.find((x) => x.id === id);
              if (q && conteudoVazio(q.conteudo)) trocarSemEntrada(apagar(folha, [id]));
              return;
            }
            if (resto === null) return;
            if (semFoco) saiu(id); // o editor não tinha o foco para perder: o que se faz ao sair da linha (a vazia some, a frase vira texto) se faz aqui
            if (resto[0] === "\u001b") { sairDaFila(id, resto.slice(1).includes("\u001b")); return; } // houve um Esc
            enterNaFormula(id); // houve um Enter antes de a fórmula abrir
            if (resto.length > 1 && trancada) { // as teclas de depois do Enter são do campo seguinte
              if (editId && editId !== id && filas[editId]) filas[editId].passos.push(...resto.slice(1));
            } else if (resto.length > 1) criarNoPonto("formula", resto.slice(1));
          }}
          {alca} {entrar} {mudou} {medida} {saiu} enter={enterNaFormula}
          redimensionou={(id, w) => aplicar(redimensionar(folha, id, w))}
          legendou={(id, l) => aplicar(mudarLegenda(folha, id, l))}
          faixa={r.tipo === "secao" && !r.fechada ? faixaDaSecao(folha, r)[1] - r.y - r.h : 0}
          {alternar} renomear={(id, t) => aplicar(renomearSecao(folha, id, t))} presa={presa(folha, r)}
          tabelaToda={tabelasTodas.includes(pedacos[r.id]?.origem ?? r.id)}
          resultadosDoTexto={r.tipo === "texto" ? formulasDoTexto(r.conteudo).map((_, k) => resultados[idDaFormulaNoTexto(r.id, k + 1)]) : []}
          alternarTabela={(id) => aplicar(alternarTabelaToda(folha, id), null, true)}
          dados={r.tipo === "formula" ? vistaDosDados(folha, r.id) : null} alternarDados={(id) => aplicar(alternarDados(folha, id), null, true)}
          {trancada} campoAluno={r.tipo === "formula" ? campoDaRegiao(folha, r.id) : null} escolherOpcao={(id, nome) => aplicar(escolher(folha, id, nome))}
          {mudouCampo} unidadeDentro={unidadesDoAluno.includes(r.id)} {voltas} anotados={presosDe(pedacos[r.id]?.origem ?? r.id)} />
      {/each}
      {#if regua}
        {@const fr = faixaNaRegua(folha.regioes, editId ? [editId, ...selecao] : selecao, i + 1)}
        <!-- Exibir → Régua: em mm, por fora da página, com a faixa da região escolhida marcada -->
        <svg class="regua horizontal" aria-hidden="true" style="top: -{ESPESSURA_REGUA}mm; width: {largura}mm; height: {ESPESSURA_REGUA}mm"
          viewBox="0 0 {largura} {ESPESSURA_REGUA}">
          {#if fr}<rect class="marca" x={fr[0]} y="0" width={fr[1] - fr[0]} height={ESPESSURA_REGUA} />{/if}
          <path d={caminhoDaRegua(largura, false)} />
          {#each numerosDaRegua(largura) as n}<text x={n} y="2.1">{n}</text>{/each}
        </svg>
        <svg class="regua vertical" aria-hidden="true" style="left: -{ESPESSURA_REGUA}mm; width: {ESPESSURA_REGUA}mm; height: {altura}mm"
          viewBox="0 0 {ESPESSURA_REGUA} {altura}">
          {#if fr}<rect class="marca" x="0" y={fr[2]} width={ESPESSURA_REGUA} height={fr[3] - fr[2]} />{/if}
          <path d={caminhoDaRegua(altura, true)} />
          {#each numerosDaRegua(altura) as n}<text x="1.6" y={n} transform="rotate(-90 1.6 {n})">{n}</text>{/each}
        </svg>
      {/if}
      {#if ponto && ponto[0] === i + 1}
        <div class="ponto" style="left: {ponto[1]}mm; top: {ponto[2]}mm; --x: {ALGARISMO.x}mm; --alto: {ALGARISMO.topo}mm; --pe: {ALGARISMO.pe}mm" aria-label={t('folha.ponto_insercao')}></div>
      {/if}

      {#if i + 1 <= impressas}
        {@const fx = faixasDe(i + 1)}
        {#each FAIXAS as q (q)}
          {@const meio = q === "cabecalho" ? folha.margem / 2 : altura - folha.margem / 2}
          {#if edicaoFaixa && edicaoFaixa.pagina === i + 1 && edicaoFaixa.faixa === q}
            {@const ed = edicaoFaixa}
            <!-- a edição no lugar da faixa -->
            <EdicaoFaixa faixa={q} partes={partesDaFaixa(ed.base, q, ed.primeira)} logo={ed.base.logo} logoLugar={ed.base.logo_lugar}
              primeira={ed.primeira} lugar={ed.lugar} topo={meio - ALTURA_LOGO_MM / 2 - 0.5} margem={folha.margem}
              terminar={terminarFaixa} remover={() => removerDaPagina(ed.pagina, q)} />
            <!-- no papel a caixa da edição não sai (EdicaoFaixa.svelte), e a faixa vai no lugar dela, com o que está escrito -->
            {#if imprimindo && fx && !faixaVazia(cabRod, q, i + 1)}{@render faixaDaPagina(fx[q], meio, q)}{/if}
          {:else if fx && !faixaVazia(cabRod, q, i + 1)}
            <!-- cabeçalho e rodapé numa faixa cinza clara na margem (no papel, sem o cinza); vazia, nada -->
            {@render faixaDaPagina(fx[q], meio, q)}
          {/if}
        {/each}
      {/if}
    </div>
  {/each}
</div>
{#if retangulo?.ativo}
  <div class="retangulo" style="left: {Math.min(retangulo.x0, retangulo.x1)}px; top: {Math.min(retangulo.y0, retangulo.y1)}px;
    width: {Math.abs(retangulo.x1 - retangulo.x0)}px; height: {Math.abs(retangulo.y1 - retangulo.y0)}px"></div>
{/if}
{#if paleta.aberta && !aula}
  <Paleta bind:estado={paleta} {nivel} abas={estilo === "profissional"} bind:this={painelPaleta} apertada={!cabeAoLado(larguraJanela, largura, zoom)} inserir={(latex) => naFormula(latex)} avisar={(t) => (situacao = t)} comando={(id) => executar(id)} fechar={() => (paleta = { ...paleta, aberta: false })} />
{/if}
</div>
{#if menuFaixa}
  {@const m = menuFaixa}
  <!-- o menu do botão direito no cabeçalho e no rodapé -->
  <div class="fundo-menu-faixa" role="presentation" onpointerdown={() => (menuFaixa = null)}
    oncontextmenu={(e) => { e.preventDefault(); menuFaixa = null; }}></div>
  <div class="menu-faixa" role="menu" aria-label={t(`faixa.menu.${m.faixa}`)} style="left: {m.x}px; top: {m.y}px">
    {#each menuDaFaixa(m.faixa, faixaVazia(cabRod, m.faixa, m.pagina)) as [acao, rotulo, desligado] (acao)}
      <button type="button" role="menuitem" disabled={desligado} onclick={() => acaoDoMenuFaixa(acao, m)}>{rotulo}</button>
    {/each}
  </div>
{/if}

<style>
  /* selo do agente no nível 4 (pausar) e a faixa que segura a folha enquanto ela gera um PDF para o agente */
  /* no canto de baixo à esquerda; à direita, cobria os últimos botões da paleta (Gráficos: 3D) */
  .selo-ia { position: fixed; left: .8rem; bottom: .8rem; z-index: 40; display: flex; align-items: center; gap: .4rem;
    background: white; border: 1px solid #c9c9c4; border-radius: 4px; padding: .25rem .5rem; font-size: .85rem;
    box-shadow: 0 1px 3px rgba(0, 0, 0, .15); }
  .selo-ia button { font: inherit; }
  .ponto-ia { width: .55rem; height: .55rem; border-radius: 50%; background: #2e7d4f; }
  .ponto-ia.pausado { background: #b07a12; }
  .agente-ocupado { position: fixed; inset: 0; z-index: 80; background: rgba(244, 244, 242, .6); display: flex;
    align-items: flex-start; justify-content: center; padding-top: 30vh; font-size: 1rem; cursor: progress; }
  /* barra limpa, uma linha, grupos separados por um traço fino; zoom à direita */
  .barra { display: flex; flex-wrap: nowrap; align-items: center; gap: 0; margin-bottom: .5rem; padding: .25rem .4rem;
    background: #f7f7f4; border: 1px solid #e1e1dc; border-radius: 6px; overflow-x: auto; font-size: .85rem; }
  .grupo { display: inline-flex; align-items: center; gap: 2px; padding: 0 .45rem; border-left: 1px solid #dcdcd6; }
  .grupo:first-child { border-left: none; padding-left: 0; }
  .grupo.zoom { margin-left: auto; border-left: none; }
  .barra button { font: inherit; display: inline-flex; align-items: center; gap: .3rem; height: 30px; min-width: 30px;
    justify-content: center; padding: 0 5px; border: 1px solid transparent; border-radius: 4px; background: none; color: #2b2b28;
    cursor: pointer; white-space: nowrap; }
  .barra button:hover:not(:disabled) { background: #e7efe9; border-color: #c4d6cb; }
  .barra button:disabled { opacity: .4; cursor: default; }
  .barra button.ligado { background: #e3ece7; border-color: #2e5e48; }
  .barra .nome { display: none; }
  .barra.com-nomes .nome, .barra .grupo.com-nomes .nome { display: inline; }
  /* Profissional: o nome do arquivo e o estado do documento (ícone e palavra), à esquerda da barra */
  .barra .documento { gap: .45rem; padding-right: .7rem; max-width: 22rem; }
  .barra .nome-arquivo { font-weight: 600; color: #1f3d30; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  /* Na mesma célula, os rótulos medem a largura máxima no idioma atual. A troca de estado não
     liga ou desliga a rolagem horizontal da barra, que deslocaria a folha sob o cursor. */
  .lugar-do-estado { display: grid; justify-items: start; }
  .lugar-do-estado > span { grid-area: 1 / 1; display: inline-flex; align-items: center; gap: .25rem; font-size: .8rem; padding: .1rem .45rem; border-radius: 999px;
    border: 1px solid #c4d6cb; background: #eef5f0; color: #2e5e48; white-space: nowrap; }
  .medida-estado { visibility: hidden; }
  .medida-estado::before { content: ""; width: 16px; } /* espaço do ícone */
  .estado-doc.pendente { background: #fff6dc; border-color: #e3c977; color: #6b4e0a; }
  .estado-doc.calculando { background: #eef1f5; border-color: #c9d2de; color: #34465e; }
  .estado-doc.erro { background: #fdecea; border-color: #e3a49c; color: #8a2318; }
  .estado-doc.leitura { background: #f3f3f0; border-color: #c9c9c4; color: #4a4a46; }
  .barra .porcento { min-width: 48px; font-variant-numeric: tabular-nums; color: #4a4a46; }
  .lugar-da-nota { position: relative; height: 1.5rem; margin-top: -.3rem; }
  .nota { color: #8a5a1a; font-size: .85rem; line-height: 1.3; position: absolute; z-index: 30; left: 0; top: 0; max-width: 100%; box-sizing: border-box; padding: 0 .3rem .1rem; border-radius: 4px;
    background: #f4f4f2; pointer-events: none; }
  .nota button { pointer-events: auto; }
  .nota.calculando button { font-size: .8rem; margin-left: .3rem; }
  .fundo-quadro { position: fixed; inset: 0; z-index: 50; background: rgba(0, 0, 0, .18); display: flex; align-items: flex-start;
    justify-content: center; padding-top: 12vh; }
  .detalhe-erro { margin: 0 0 3mm; font-size: .85em; color: #555; }
  .detalhe-erro summary { cursor: pointer; }
  .quadro { max-height: 86vh; overflow-y: auto; background: white; border: 1px solid #c9c9c4; border-radius: 8px; box-shadow: 0 2mm 6mm rgba(0, 0, 0, .2);
    padding: .8rem 1rem; min-width: 18rem; display: flex; flex-direction: column; gap: .5rem; font-size: .9rem; }
  .quadro h3 { margin: 0 0 .2rem; font-size: 1rem; color: #2e5e48; }
  .quadro label { display: flex; justify-content: space-between; align-items: center; gap: .8rem; }
  .quadro label.marcar { justify-content: flex-start; gap: .4rem; }
  .quadro small { color: #5a5a55; }
  .quadro .acoes { display: flex; gap: .4rem; justify-content: flex-end; flex-wrap: wrap; margin-top: .3rem; }
  .recuperar.trancada { background: #eef5f0; border-color: #c4d6cb; }
  .recuperar { background: #fff6dc; border: 1px solid #e3c977; padding: .4rem .8rem; margin-bottom: .6rem; }
  .sem-grade .pagina { background-image: none; }
  /* Exibir → Régua: por fora da página (no vão entre as páginas), sem pegar clique e fora do papel */
  .paginas.com-regua { padding-top: 5mm; }
  .regua { position: absolute; left: 0; top: 0; overflow: visible; pointer-events: none; background: #f7f7f4; }
  .regua path { stroke: #7a7a74; stroke-width: 0.15; fill: none; }
  .regua text { font: 1.6px "Segoe UI", sans-serif; fill: #5a5a55; text-anchor: middle; }
  .regua .marca { fill: #cfe3d6; }
  @media print { .regua { display: none; } .paginas.com-regua { padding-top: 0; } }
  /* o ponto de inserção, nosso: o traço que pisca fica onde nasce o primeiro algarismo, com a altura dele, e o risco parado marca o pé da linha.
     A borda é a da região (RegiaoFolha.svelte), para os dois andarem juntos em qualquer zoom; ALGARISMO, em modelo.ts, desconta a borda */
  .ponto { position: absolute; box-sizing: content-box; border: 1px solid transparent; width: 0; height: 0; pointer-events: none; }
  .ponto::after { content: ""; position: absolute; left: calc(var(--x) - 0.265mm - 0.1mm); top: calc(var(--alto) - 0.265mm); width: 0.4mm; height: calc(var(--pe) - var(--alto) + 0.1mm); background: #2e5e48;
    animation: piscar 1s steps(1) infinite; }
  .ponto::before { content: ""; position: absolute; left: calc(var(--x) - 0.265mm - 0.1mm); top: calc(var(--pe) + 0.25mm); width: 3mm; height: 0.35mm; background: #2e5e48; }
  @keyframes piscar { 50% { opacity: 0; } }
  .retangulo { position: fixed; z-index: 30; border: 1px dashed #2e5e48; background: rgba(46, 94, 72, 0.06); pointer-events: none; }
  @media print { .ponto, .retangulo { display: none; } }
  .barra button { display: inline-flex; align-items: center; gap: .3rem; }
  .barra button.ligado { background: #e3ece7; border-color: #2e5e48; }
  .area { display: flex; gap: 4mm; align-items: flex-start; min-height: calc(100vh - 7rem); }
  /* Modo aula: a folha só se lê (clicar não cria nem abre região; a rolagem continua) */
  .area.em-aula .paginas { pointer-events: none; }
  /* a seção da etapa para logo abaixo da barra da aula (que fica presa no alto), não por baixo dela */
  .area.em-aula :global(.regiao) { scroll-margin-top: 5rem; }
  .barra-aula { position: sticky; top: 0; z-index: 45; display: flex; flex-wrap: wrap; align-items: center; gap: .6rem;
    padding: .4rem .6rem; margin-bottom: .6rem; background: #ffffff; border: 2px solid #1f3d30; border-radius: 6px; font-size: 1.05rem; }
  .barra-aula button { font: inherit; display: inline-flex; align-items: center; gap: .35rem; min-height: 40px; padding: 0 .7rem;
    border: 1px solid #1f3d30; border-radius: 4px; background: #ffffff; color: #000000; cursor: pointer; }
  .barra-aula button:disabled { opacity: .4; cursor: default; }
  .barra-aula button.ligado { background: #1f3d30; color: #ffffff; }
  .barra-aula button:focus-visible { outline: 3px solid #b07a12; outline-offset: 1px; }
  .barra-aula .sair { font-weight: 600; }
  .barra-aula .nome-aula { font-weight: 600; color: #1f3d30; }
  .barra-aula .etapas { display: inline-flex; align-items: center; gap: .4rem; margin-left: auto; }
  .barra-aula .etapa { min-width: 12rem; }
  @media print { .barra-aula { display: none; } }
  .area > .paginas { flex: 1; }
  @media print { .area { display: block; } }
  .paginas { display: flex; flex-direction: column; align-items: center; gap: 8mm; }
  .pagina { position: relative; background-color: white; box-shadow: 0 0 2mm rgba(0, 0, 0, .18); cursor: default;
    /* cada ponto da grade é um lugar do traço: o começo e o pé do primeiro algarismo (ALGARISMO, modelo.ts) */
    background-image: radial-gradient(circle at center, #c4c4be 0.2mm, transparent 0.25mm);
    background-size: var(--grade) var(--grade); background-position: calc(var(--margem) + 2.05mm - var(--grade) / 2) calc(var(--margem) + 6.4mm - var(--grade) / 2);
    background-clip: content-box; padding: 0; }
  /* a faixa do cabeçalho e do rodapé (as mesmas medidas do SVG de folha/cabecalho.ts) */
  .faixa-pagina { position: absolute; display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 2mm;
    font: 3mm "Segoe UI", sans-serif; color: #5a5a55; background: #f3f3f0; border-radius: 1mm; pointer-events: none;
    white-space: nowrap; overflow: hidden; }
  .faixa-pagina .parte { display: inline-flex; align-items: center; gap: 2mm; min-width: 0; }
  .faixa-pagina .parte.esquerda { justify-self: start; }
  .faixa-pagina .parte.centro { justify-self: center; }
  .faixa-pagina .parte.direita { justify-self: end; }
  .faixa-pagina img { object-fit: contain; }
  /* a área de cada faixa (transparente); vazia, a dica discreta ao passar o mouse (nunca no papel) */
  .zona-faixa { position: absolute; border-radius: 1mm; cursor: text; }
  .zona-faixa:not(.vazia):hover { outline: 1px dashed #b9c9bf; }
  .zona-faixa.vazia:hover::after { content: attr(data-dica); position: absolute; inset: 0; display: flex; align-items: center;
    justify-content: center; font: italic 2.8mm "Segoe UI", sans-serif; color: #9a9a94; border: 1px dashed #d6d6d0;
    border-radius: 1mm; pointer-events: none; }
  .fundo-menu-faixa { position: fixed; inset: 0; z-index: 60; }
  .menu-faixa { position: fixed; z-index: 61; display: flex; flex-direction: column; min-width: 11rem; background: white;
    border: 1px solid #c9c9c4; border-radius: 4px; box-shadow: 0 1mm 3mm rgba(0, 0, 0, .18); padding: 2px; font-size: .85rem; }
  .menu-faixa button { font: inherit; text-align: left; padding: .3rem .6rem; border: none; background: none; cursor: pointer;
    border-radius: 3px; color: #2b2b28; }
  .menu-faixa button:hover:not(:disabled) { background: #e7efe9; }
  .menu-faixa button:disabled { opacity: .45; cursor: default; }
  @media print {
    .barra, .recuperar, .nota, .fundo-quadro, .lugar-da-nota, .selo-ia, .agente-ocupado { display: none; }
    .paginas { gap: 0; display: block; zoom: 1 !important; }
    .pagina { box-shadow: none; background-image: none; margin: 0; }
    .pagina + .pagina { break-before: page; }
    .pagina.fora-da-impressao { display: none; }
    .faixa-pagina { background: none; }
    .zona-faixa, .menu-faixa, .fundo-menu-faixa { display: none; }
  }
</style>
