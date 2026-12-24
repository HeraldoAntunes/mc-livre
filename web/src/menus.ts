// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Menus e atalhos. Um catálogo só: a barra de menus, a barra de ferramentas, a tela "Atalhos do teclado" e
// o teclado leem daqui. Atalhos de costume no Windows. Dentro de uma fórmula, as teclas do editor
// (tabela 16.1) têm prioridade: só os atalhos marcados `tambemNaFormula` passam. Testes: testes/menus.test.mjs.

import { PUBLICACAO } from './versaoNova.ts';

export interface ItemMenu {
  id: string;
  rotulo: string;
  atalho?: string;       // como aparece e como se compara: "Ctrl+Shift+C", "F9", "Delete"
  icone?: string;        // nome do arquivo em web/icones/ (sem .svg)
  tambemNaFormula?: boolean;
  /** Ainda sem tela pronta: aparece apagado, com "em breve" (controles visíveis, nada escondido). */
  emBreve?: boolean;
  /** Atalho que o editor de fórmula trata sozinho (/, ^, _): aparece no menu, mas a folha não o pega. */
  doEditor?: boolean;
  separarAntes?: boolean;
  /** o atalho só vale dentro da fórmula (o Ctrl+U de unidade; no texto, Ctrl+U é sublinhado). */
  soNaFormula?: boolean;
  /** cabeçalho de submenu (não é comando; os comandos estão dentro). */
  submenu?: ItemMenu[];
  /** navegação nova (o estilo da interface), fora da contagem dos 76 comandos da referência. */
  foraDaContagem?: boolean;
}
export interface Menu { nome: string; itens: ItemMenu[] }

// ---- um catálogo só de comandos e as ordens de cada estilo ----
// O catálogo guarda o que o comando é (nome, atalho, ícone, regras de contexto); a ordem de cada estilo é só uma
// lista de identificadores ('-' = separador; { submenu } = um submenu). Os menus e a barra se montam daqui, e a
// função, o atalho e a regra de cada comando não se repetem. Testes: testes/tres-interfaces.test.mjs.

/** Os dois estilos de edição (a Aula não tem menus próprios: usa os do estilo de onde veio). */
export type EstiloDeEdicao = 'classica' | 'profissional';

/** Item do catálogo: o rótulo pode mudar por estilo (a Profissional usa nomes mais curtos). */
export interface ComandoDoCatalogo extends ItemMenu { rotuloNo?: Partial<Record<EstiloDeEdicao, string>> }

/** as duas escolhas de Exibir → Estilo da interface (navegação nova, fora da contagem dos 76). */
const ESCOLHAS_DE_ESTILO: ComandoDoCatalogo[] = [
  { id: 'estilo_classica', rotulo: 'Clássica', foraDaContagem: true },
  { id: 'estilo_profissional', rotulo: 'Profissional', foraDaContagem: true },
];

const LISTA: ComandoDoCatalogo[] = [
  // Arquivo
  { id: 'novo', rotulo: 'Novo', atalho: 'Ctrl+N', icone: 'novo', tambemNaFormula: true },
  { id: 'abrir', rotulo: 'Abrir', atalho: 'Ctrl+O', icone: 'abrir', tambemNaFormula: true },
  { id: 'recentes', rotulo: 'Recentes' },
  { id: 'modelos', rotulo: 'Modelos prontos', foraDaContagem: true },
  { id: 'salvar', rotulo: 'Salvar', atalho: 'Ctrl+S', icone: 'salvar', tambemNaFormula: true },
  { id: 'salvar_como', rotulo: 'Salvar como', atalho: 'Ctrl+Shift+S', tambemNaFormula: true },
  { id: 'exportar_pdf', rotulo: 'Exportar PDF', atalho: 'Ctrl+Shift+E', icone: 'exportar-pdf', tambemNaFormula: true },
  { id: 'salvar_imagem', rotulo: 'Salvar como imagem', icone: 'copiar-imagem' },
  { id: 'configurar_pagina', rotulo: 'Configurar página', icone: 'configurar-pagina' },
  { id: 'imprimir', rotulo: 'Imprimir', atalho: 'Ctrl+P', icone: 'imprimir', tambemNaFormula: true },
  { id: 'fechar', rotulo: 'Fechar', atalho: 'Ctrl+W', tambemNaFormula: true },
  { id: 'sair', rotulo: 'Sair', atalho: 'Alt+F4' },
  // Editar
  { id: 'desfazer', rotulo: 'Desfazer', atalho: 'Ctrl+Z', icone: 'desfazer' },
  { id: 'refazer', rotulo: 'Refazer', atalho: 'Ctrl+Y', icone: 'refazer' },
  { id: 'recortar', rotulo: 'Recortar', atalho: 'Ctrl+X', icone: 'recortar' },
  { id: 'copiar', rotulo: 'Copiar', atalho: 'Ctrl+C', icone: 'copiar' },
  { id: 'colar', rotulo: 'Colar', atalho: 'Ctrl+V', icone: 'colar' },
  { id: 'copiar_imagem', rotulo: 'Copiar como imagem', atalho: 'Ctrl+Shift+C', icone: 'copiar-imagem', tambemNaFormula: true },
  { id: 'selecionar_tudo', rotulo: 'Selecionar tudo', atalho: 'Ctrl+A' },
  { id: 'apagar', rotulo: 'Apagar', atalho: 'Delete' },
  // alinhar as regiões selecionadas (duas ou mais; distribuir pede três)
  { id: 'alinhar_esquerda', rotulo: 'Alinhar à esquerda', icone: 'alinhar-esquerda' },
  { id: 'alinhar_direita', rotulo: 'Alinhar à direita', icone: 'alinhar-direita' },
  { id: 'alinhar_topo', rotulo: 'Alinhar ao topo', icone: 'alinhar-topo' },
  { id: 'alinhar_base', rotulo: 'Alinhar pela base', icone: 'alinhar-base' },
  { id: 'centralizar_h', rotulo: 'Centralizar na horizontal', icone: 'centralizar-h' },
  { id: 'centralizar_v', rotulo: 'Centralizar na vertical', icone: 'centralizar-v' },
  { id: 'distribuir_v', rotulo: 'Distribuir na vertical', icone: 'distribuir-v' },
  { id: 'distribuir_h', rotulo: 'Distribuir na horizontal', icone: 'distribuir-h' },
  { id: 'procurar', rotulo: 'Procurar', atalho: 'Ctrl+F', icone: 'procurar', tambemNaFormula: true },
  // Inserir (opção B): o Ctrl+M passou a ser a matriz; a fórmula nova nasce clicando e digitando (ou por este item)
  { id: 'inserir_formula', rotulo: 'Fórmula (clicar e digitar)', icone: 'formula', rotuloNo: { profissional: 'Fórmula' } },
  { id: 'inserir_texto', rotulo: 'Texto', atalho: 'Ctrl+T', icone: 'texto', tambemNaFormula: true },
  { id: 'inserir_imagem', rotulo: 'Imagem', atalho: 'Ctrl+I', icone: 'imagem' },
  { id: 'inserir_grafico', rotulo: 'Gráfico', atalho: 'Ctrl+G', icone: 'grafico', tambemNaFormula: true },
  { id: 'tabela_dados', rotulo: 'Tabela de dados (Excel ou CSV)', icone: 'tabela', foraDaContagem: true, rotuloNo: { profissional: 'Tabela de dados' } },
  { id: 'quebra_pagina', rotulo: 'Quebra de página', atalho: 'Ctrl+Enter', icone: 'quebra-pagina' },
  { id: 'inserir_secao', rotulo: 'Seção (das regiões selecionadas)', icone: 'secao', rotuloNo: { profissional: 'Criar seção' } },
  { id: 'trancar_secao', rotulo: 'Trancar ou destrancar a seção', icone: 'cadeado', rotuloNo: { profissional: 'Trancar ou destrancar seção' } },
  { id: 'campo_aluno', rotulo: 'Campo do aluno', icone: 'campo-aluno', foraDaContagem: true },
  { id: 'so_campos', rotulo: 'Trancar tudo, menos os campos', foraDaContagem: true },
  // Fórmula
  { id: 'fracao', rotulo: 'Fração', atalho: '/', icone: 'fracao', doEditor: true },
  { id: 'potencia', rotulo: 'Potência', atalho: '^', icone: 'potencia', doEditor: true },
  { id: 'subscrito', rotulo: 'Subscrito', atalho: '_', icone: 'subscrito', doEditor: true },
  { id: 'raiz', rotulo: 'Raiz', atalho: 'Ctrl+R', icone: 'raiz', tambemNaFormula: true },
  { id: 'somatorio', rotulo: 'Somatório', icone: 'somatorio' },
  { id: 'produtorio', rotulo: 'Produtório', icone: 'produtorio' },
  { id: 'gregas', rotulo: 'Letras gregas', icone: 'gregas' },
  { id: 'constantes', rotulo: 'Constantes', icone: 'constantes' },
  { id: 'unidade', rotulo: 'Unidade', atalho: 'Ctrl+U', icone: 'unidades', tambemNaFormula: true, soNaFormula: true },
  { id: 'simplificar', rotulo: 'Simplificar', atalho: 'Ctrl+Shift+M', icone: 'simplificar', tambemNaFormula: true },
  // matriz (quadro de linhas e colunas) e o → simbólico, no fim da fórmula
  { id: 'matriz', rotulo: 'Matriz', atalho: 'Ctrl+M', icone: 'matriz', tambemNaFormula: true },
  { id: 'simbolico', rotulo: 'Resultado simbólico (→)', atalho: 'Ctrl+.', icone: 'simbolico', tambemNaFormula: true },
  // derivada no ponto, integral definida e resolver (numéricos). As teclas ? e & são do editor.
  { id: 'derivada', rotulo: 'Derivada', atalho: '?', doEditor: true },
  { id: 'integral', rotulo: 'Integral', atalho: '&', doEditor: true },
  { id: 'resolver', rotulo: 'Resolver' },
  { id: 'isolar', rotulo: 'Isolar uma letra', foraDaContagem: true },
  { id: 'recalcular', rotulo: 'Recalcular', atalho: 'F9', icone: 'recalcular', tambemNaFormula: true },
  { id: 'casas', rotulo: 'Casas decimais e notação', rotuloNo: { profissional: 'Decimais e notação' } },
  { id: 'mostrar_substituicao', rotulo: 'Mostrar a substituição', rotuloNo: { profissional: 'Mostrar substituição' } },
  { id: 'desligar_regiao', rotulo: 'Ligar ou desligar cálculo da região', atalho: 'Ctrl+Shift+D', tambemNaFormula: true,
    rotuloNo: { profissional: 'Ligar ou desligar o cálculo da região' } },
  // Exibir
  { id: 'grade', rotulo: 'Grade', icone: 'grade' },
  { id: 'regua', rotulo: 'Régua' }, // folha/regua.ts
  { id: 'aumentar', rotulo: 'Aumentar', atalho: 'Ctrl+=', icone: 'zoom', tambemNaFormula: true },
  { id: 'diminuir', rotulo: 'Diminuir', atalho: 'Ctrl+-', icone: 'reduzir', tambemNaFormula: true },
  { id: 'tamanho_normal', rotulo: 'Tamanho normal', atalho: 'Ctrl+0', tambemNaFormula: true },
  { id: 'tela_cheia', rotulo: 'Tela cheia', atalho: 'F11', tambemNaFormula: true },
  { id: 'paleta', rotulo: 'Paleta de funções', atalho: 'Ctrl+Shift+P', icone: 'paleta', tambemNaFormula: true },
  { id: 'rotulos_barra', rotulo: 'Nomes nos botões da barra' },
  // o modo projetor virou o Modo aula (folha/aula.ts); o identificador continua o mesmo
  { id: 'projetor', rotulo: 'Modo projetor (aula)', icone: 'projetor', rotuloNo: { profissional: 'Modo aula' } },
  { id: 'nivel_interface', rotulo: 'Nível básico ou completo', icone: 'nivel', rotuloNo: { profissional: 'Nível de interface (básico ou completo)' } }, // nivel.ts
  { id: 'compactas', rotulo: 'Barras compactas' },
  // IA
  { id: 'ia_permitir', rotulo: 'Permitir agentes de IA', icone: 'agente' },
  { id: 'ia_nivel', rotulo: 'Nível de permissão (1 a 4)' },
  { id: 'ia_pasta', rotulo: 'Pasta dos memoriais' },
  { id: 'ia_mudancas', rotulo: 'Mudanças do agente neste memorial', icone: 'mudancas-agente', rotuloNo: { profissional: 'Mudanças neste memorial' } },
  { id: 'ia_registro', rotulo: 'Ver registro do agente' },
  // Ajuda
  { id: 'guia', rotulo: 'Guia de uso', atalho: 'F1', icone: 'ajuda', tambemNaFormula: true },
  { id: 'atalhos', rotulo: 'Atalhos do teclado' },
  { id: 'funcoes', rotulo: 'Funções e unidades' },
  // a página de problemas do GitHub: apagada ("em breve") até o repositório existir
  { id: 'relatar', rotulo: 'Relatar problema', emBreve: !PUBLICACAO.repositorioExiste },
  { id: 'licencas', rotulo: 'Licenças' },
  { id: 'sobre', rotulo: 'Sobre', icone: 'sobre' },
  // fora da contagem dos 76: as duas escolhas do submenu Exibir → Estilo da interface
  ...ESCOLHAS_DE_ESTILO,
];

/** O catálogo, por identificador. */
export const CATALOGO: Readonly<Record<string, ComandoDoCatalogo>> = Object.freeze(Object.fromEntries(LISTA.map((c) => [c.id, c])));

/** Linha de uma ordem: um identificador, '-' (separador) ou um submenu com a sua própria lista. */
export type LinhaDaOrdem = string | { submenu: string; rotulo: string; icone?: string; itens: LinhaDaOrdem[] };
export interface OrdemDoMenu { nome: string; itens: LinhaDaOrdem[] }

const ESTILO_DA_INTERFACE: LinhaDaOrdem = { submenu: 'estilo_interface', rotulo: 'Estilo da interface', icone: 'estilo',
  itens: ['estilo_classica', 'estilo_profissional'] };

/** Clássica: a ordem de sempre (a de antes dos três estilos), com o estilo novo no fim de Exibir. */
const ORDEM_CLASSICA: OrdemDoMenu[] = [
  { nome: 'Arquivo', itens: ['novo', 'abrir', 'recentes', 'modelos', '-', 'salvar', 'salvar_como', 'exportar_pdf', 'salvar_imagem', '-',
    'configurar_pagina', 'imprimir', '-', 'fechar', 'sair'] },
  { nome: 'Editar', itens: ['desfazer', 'refazer', '-', 'recortar', 'copiar', 'colar', 'copiar_imagem', '-', 'selecionar_tudo', 'apagar',
    '-', 'alinhar_esquerda', 'alinhar_direita', 'alinhar_topo', 'alinhar_base', 'centralizar_h', 'centralizar_v', 'distribuir_v',
    'distribuir_h', '-', 'procurar'] },
  { nome: 'Inserir', itens: ['inserir_formula', 'inserir_texto', 'inserir_imagem', 'inserir_grafico', 'tabela_dados', 'quebra_pagina', '-',
    'inserir_secao', 'trancar_secao', '-', 'campo_aluno', 'so_campos'] },
  { nome: 'Fórmula', itens: ['fracao', 'potencia', 'subscrito', 'raiz', 'somatorio', 'produtorio', 'gregas', 'constantes', 'unidade',
    '-', 'simplificar', 'matriz', 'simbolico', '-', 'derivada', 'integral', 'resolver', 'isolar', '-', 'recalcular', 'casas',
    'mostrar_substituicao', 'desligar_regiao'] },
  { nome: 'Exibir', itens: ['grade', 'regua', '-', 'aumentar', 'diminuir', 'tamanho_normal', 'tela_cheia', '-', 'paleta',
    'rotulos_barra', 'projetor', '-', 'nivel_interface', 'compactas', '-', ESTILO_DA_INTERFACE] },
  { nome: 'IA', itens: ['ia_permitir', 'ia_nivel', 'ia_pasta', '-', 'ia_mudancas', 'ia_registro'] },
  { nome: 'Ajuda', itens: ['guia', 'atalhos', 'funcoes', '-', 'relatar', 'licencas', '-', 'sobre'] },
];

/** Profissional (anexo da proposta): menus mais curtos; Fórmula com 10 e Calcular com 9; alinhar num submenu. */
const ORDEM_PROFISSIONAL: OrdemDoMenu[] = [
  { nome: 'Arquivo', itens: ['novo', 'abrir', 'recentes', 'modelos', '-', 'salvar', 'salvar_como', '-', 'exportar_pdf', 'salvar_imagem', '-',
    'configurar_pagina', 'imprimir', '-', 'fechar', 'sair'] },
  { nome: 'Editar', itens: ['desfazer', 'refazer', '-', 'recortar', 'copiar', 'colar', 'copiar_imagem', '-', 'selecionar_tudo', 'apagar',
    '-', { submenu: 'alinhar_distribuir', rotulo: 'Alinhar e distribuir', icone: 'alinhar-esquerda', itens: ['alinhar_esquerda',
      'alinhar_direita', 'alinhar_topo', 'alinhar_base', 'centralizar_h', 'centralizar_v', '-', 'distribuir_v', 'distribuir_h'] },
    '-', 'procurar'] },
  { nome: 'Inserir', itens: ['inserir_formula', 'inserir_texto', 'inserir_imagem', 'inserir_grafico', 'tabela_dados', 'quebra_pagina', '-',
    'inserir_secao', 'trancar_secao', '-', 'campo_aluno', 'so_campos'] },
  { nome: 'Fórmula', itens: ['fracao', 'potencia', 'subscrito', 'raiz', '-', 'somatorio', 'produtorio', 'matriz', '-', 'gregas',
    'constantes', 'unidade'] },
  { nome: 'Calcular', itens: ['recalcular', '-', 'resolver', 'isolar', 'derivada', 'integral', 'simplificar', 'simbolico', '-', 'casas',
    'mostrar_substituicao', 'desligar_regiao'] },
  { nome: 'Exibir', itens: [ESTILO_DA_INTERFACE, 'projetor', '-', 'nivel_interface', 'compactas', 'rotulos_barra', '-', 'paleta',
    'grade', 'regua', '-', 'aumentar', 'diminuir', 'tamanho_normal', 'tela_cheia'] },
  { nome: 'IA', itens: ['ia_permitir', 'ia_nivel', 'ia_pasta', '-', 'ia_mudancas', 'ia_registro'] },
  { nome: 'Ajuda', itens: ['guia', 'atalhos', 'funcoes', '-', 'relatar', 'licencas', '-', 'sobre'] },
];

export const ORDENS: Readonly<Record<EstiloDeEdicao, OrdemDoMenu[]>> = { classica: ORDEM_CLASSICA, profissional: ORDEM_PROFISSIONAL };

/** O item do catálogo, com o rótulo do estilo. Identificador fora do catálogo é erro de programação: lança. */
export function itemDoEstilo(id: string, estilo: EstiloDeEdicao): ItemMenu {
  const c = CATALOGO[id];
  if (!c) throw new Error(`comando fora do catálogo: ${id}`);
  const { rotuloNo, ...item } = c;
  return { ...item, rotulo: rotuloNo?.[estilo] ?? c.rotulo };
}

function montarItens(linhas: LinhaDaOrdem[], estilo: EstiloDeEdicao): ItemMenu[] {
  const itens: ItemMenu[] = [];
  let separar = false;
  for (const l of linhas) {
    if (l === '-') { separar = itens.length > 0; continue; }
    const item: ItemMenu = typeof l === 'string' ? itemDoEstilo(l, estilo)
      : { id: l.submenu, rotulo: l.rotulo, ...(l.icone ? { icone: l.icone } : {}), submenu: montarItens(l.itens, estilo) };
    itens.push(separar ? { ...item, separarAntes: true } : item);
    separar = false;
  }
  return itens;
}

/** Os menus de um estilo, montados da ordem dele (o nível Básico filtra depois: nivel.ts, menusDoNivel). */
export function menusDoEstilo(estilo: EstiloDeEdicao): Menu[] {
  return ORDENS[estilo].map((m) => ({ nome: m.nome, itens: montarItens(m.itens, estilo) }));
}

/** Os comandos de uma lista de menus, com os de dentro dos submenus (os cabeçalhos de submenu não contam). */
export function comandosDosMenus(menus: Menu[]): string[] {
  const ids: string[] = [];
  const ver = (itens: ItemMenu[]) => { for (const i of itens) { if (i.submenu) ver(i.submenu); else ids.push(i.id); } };
  for (const m of menus) ver(m.itens);
  return ids;
}

/** A Clássica, que continua sendo a tabela de referência da tela "Atalhos do teclado" e da lista de menus. */
export const MENUS: Menu[] = menusDoEstilo('classica');

/** Os 76 comandos da referência (anexo da proposta das três interfaces), na ordem da Clássica. */
export const COMANDOS_DA_REFERENCIA: readonly string[] = Object.freeze(LISTA.filter((c) => !c.foraDaContagem).map((c) => c.id));

/** Todos os itens do catálogo (um por identificador). */
export function todosOsItens(): ItemMenu[] {
  return LISTA.map((c) => itemDoEstilo(c.id, 'classica'));
}

// ---- a barra de ferramentas de cada estilo, também por identificador ----
// Grupo da barra: os comandos e, se `nomes`, os botões mostram o nome mesmo sem "Nomes nos botões da barra".
// 'zoom' é o grupo do zoom (diminuir, o tanto em %, aumentar); 'alinhar' aparece com duas regiões selecionadas.
export interface GrupoDaBarra { id: string; rotulo: string; itens: string[]; nomes?: boolean }
export const BARRAS: Readonly<Record<EstiloDeEdicao, GrupoDaBarra[]>> = {
  classica: [
    { id: 'arquivo', rotulo: 'Arquivo', itens: ['novo', 'abrir', 'salvar'] },
    { id: 'historico', rotulo: 'Desfazer e refazer', itens: ['desfazer', 'refazer'] },
    { id: 'inserir', rotulo: 'Inserir', itens: ['inserir_texto', 'inserir_grafico', 'inserir_imagem', 'constantes', 'paleta'] },
    { id: 'alinhar', rotulo: 'Alinhar as regiões selecionadas', itens: ['alinhar_esquerda', 'alinhar_direita', 'alinhar_topo',
      'alinhar_base', 'centralizar_h', 'centralizar_v', 'distribuir_v', 'distribuir_h'] },
    { id: 'zoom', rotulo: 'Tamanho da folha', itens: ['diminuir', 'aumentar'] },
  ],
  profissional: [
    { id: 'arquivo', rotulo: 'Arquivo', itens: ['novo', 'abrir', 'salvar'] },
    { id: 'historico', rotulo: 'Desfazer e refazer', itens: ['desfazer', 'refazer'] },
    { id: 'inserir', rotulo: 'Inserir', itens: ['inserir_formula', 'inserir_texto', 'inserir_grafico', 'inserir_imagem'], nomes: true },
    { id: 'formula', rotulo: 'Fórmula', itens: ['paleta', 'constantes', 'recalcular'] },
    { id: 'alinhar', rotulo: 'Alinhar as regiões selecionadas', itens: ['alinhar_esquerda', 'alinhar_direita', 'alinhar_topo',
      'alinhar_base', 'centralizar_h', 'centralizar_v', 'distribuir_v', 'distribuir_h'] },
    { id: 'saida', rotulo: 'Saída', itens: ['exportar_pdf', 'projetor'], nomes: true },
    { id: 'zoom', rotulo: 'Tamanho da folha', itens: ['diminuir', 'aumentar'] },
  ],
};

/** Tecla do evento no formato da tabela: "Ctrl+Shift+C", "F9", "Delete", "Ctrl+=". */
export function atalhoDoEvento(e: { key: string; ctrlKey?: boolean; metaKey?: boolean; shiftKey?: boolean; altKey?: boolean; code?: string }): string {
  let tecla = e.key;
  if (tecla === '+' && (e.ctrlKey || e.metaKey)) tecla = '='; // Ctrl++ no teclado numérico ou com Shift
  if (tecla.length === 1) tecla = tecla.toUpperCase();
  if (tecla === ' ') tecla = 'Espaço';
  const partes: string[] = [];
  if (e.ctrlKey || e.metaKey) partes.push('Ctrl');
  if (e.altKey) partes.push('Alt');
  // Shift só conta com letra, número ou tecla de função (o "^" e o "_" já trazem o Shift no próprio caractere)
  if (e.shiftKey && (/^[A-Z0-9]$/.test(tecla) || tecla.length > 1)) partes.push('Shift');
  partes.push(tecla);
  return partes.join('+');
}

/**
 * O comando do atalho, ou null. Dentro de um campo (fórmula, texto), só passam os itens `tambemNaFormula`; os do
 * editor (/, ^, _) nunca saem daqui, para o editor tratar. Item "em breve" não roda.
 */
/** Atalhos a mais para um item que já tem o seu (o menu mostra só o principal). */
export const ATALHOS_EXTRAS: Record<string, string> = { 'Ctrl+Shift+Z': 'refazer' };

export function comandoDoAtalho(atalho: string, dentroDeCampo: boolean, naFormula = dentroDeCampo): string | null {
  // regra de conflito: dentro da fórmula vence o editor (Ctrl+G é grega, Ctrl+= é ≡); fora dela, o menu
  if (naFormula && atalhoDaFormula(atalho)) return null;
  // dentro do texto vencem as teclas do texto (Ctrl+B, Ctrl+I, Ctrl+U)
  if (dentroDeCampo && !naFormula && atalhoDoTexto(atalho)) return null;
  if (ATALHOS_EXTRAS[atalho]) atalho = todosOsItens().find((i) => i.id === ATALHOS_EXTRAS[atalho])?.atalho ?? atalho;
  const item = todosOsItens().find((i) => i.atalho === atalho && !i.doEditor);
  if (!item || item.emBreve) return null;
  if (dentroDeCampo && !item.tambemNaFormula) return null;
  if (item.soNaFormula && !naFormula) return null;
  return item.id;
}

// ---- teclas dentro do texto (TextoRico.svelte trata; a tela "Atalhos do teclado" também lê daqui) ----
export type AcaoTexto = 'negrito' | 'italico' | 'sublinhado' | 'formula';
export const ATALHOS_TEXTO: { tecla: string; rotulo: string; acao: AcaoTexto }[] = [
  { tecla: 'Ctrl+B', rotulo: 'Negrito', acao: 'negrito' },
  { tecla: 'Ctrl+I', rotulo: 'Itálico', acao: 'italico' },
  { tecla: 'Ctrl+U', rotulo: 'Sublinhado', acao: 'sublinhado' },
  // fórmula pequena dentro do parágrafo, que calcula como as outras
  { tecla: 'Ctrl+Shift+F', rotulo: 'Fórmula no texto (calcula como as outras)', acao: 'formula' },
];

export function atalhoDoTexto(tecla: string): AcaoTexto | null {
  return ATALHOS_TEXTO.find((a) => a.tecla === tecla)?.acao ?? null;
}

// ---- teclas dentro da fórmula (o editor trata; ver MathField.svelte e teclasFormula.ts) ----
export type AcaoFormula =
  | { tipo: 'inserir'; latex: string }         // entra no cursor (#0 = seleção ou lugar vazio, #? = lugar vazio)
  | { tipo: 'grega' }                          // troca a letra antes do cursor pela grega (e de volta)
  | { tipo: 'ponto' }                          // depois de letra ou nome: subscrito; depois de algarismo: vírgula
  | { tipo: 'indice' }                         // `_`: subscrito com as letras uma a uma (v_max não vira \max)
  | { tipo: 'lista'; modo: 'funcoes' | 'tudo' } // Ctrl+E (funções, com busca) e Ctrl+Espaço (autocompletar)
  | { tipo: 'matriz' }                         // Ctrl+M: o quadro de linhas e colunas (MathField.svelte)
  | { tipo: 'seta' }                           // Ctrl+.: o → no fim da fórmula (troca o = do fim)
  | { tipo: 'colchete' }                       // [ depois de um nome: o índice v[i] (subscrito com colchetes)
  | { tipo: 'aspas' }                          // ": abre um texto entre aspas; dentro dele, fecha
  | { tipo: 'celula'; comando: 'addRowAfter' | 'addColumnAfter' | 'removeRow' | 'removeColumn' }; // só na matriz
export interface AtalhoFormula {
  tecla: string; rotulo: string; acao: AcaoFormula;
  /** O item de menu que faz o mesmo com a mesma tecla: a tela "Atalhos do teclado" mostra a tecla uma vez só. */
  noMenu?: string;
}

export const LATEX_UNIDADE = '\\left\\lbrack \\mathrm{#?}\\right\\rbrack ';
export const LATEX_DERIVADA = '\\frac{\\mathrm{d}}{\\mathrm{d}x}#0';
export const LATEX_INTEGRAL = '\\int_{#?}^{#?}#0\\,\\mathrm{d}x';

/** Teclas da fórmula. A tela "Atalhos do teclado" também lê daqui. */
export const ATALHOS_FORMULA: AtalhoFormula[] = [
  { tecla: ':', rotulo: 'Definir (:=)', acao: { tipo: 'inserir', latex: ':=' } },
  { tecla: '*', rotulo: 'Multiplicar (·)', acao: { tipo: 'inserir', latex: '\\cdot' } },
  { tecla: '\\', rotulo: 'Raiz quadrada', acao: { tipo: 'inserir', latex: '\\sqrt{#0}' } },
  { tecla: 'Ctrl+\\', rotulo: 'Raiz n-ésima', acao: { tipo: 'inserir', latex: '\\sqrt[#?]{#0}' } },
  { tecla: 'Ctrl+G', rotulo: 'Letra grega (troca a letra antes do cursor)', acao: { tipo: 'grega' } },
  { tecla: 'Ctrl+=', rotulo: 'Igual lógico ≡', acao: { tipo: 'inserir', latex: '\\equiv ' } },
  { tecla: "'", rotulo: 'Unidade', acao: { tipo: 'inserir', latex: LATEX_UNIDADE } },
  { tecla: '?', rotulo: 'Derivada', acao: { tipo: 'inserir', latex: LATEX_DERIVADA }, noMenu: 'derivada' },
  { tecla: '&', rotulo: 'Integral', acao: { tipo: 'inserir', latex: LATEX_INTEGRAL }, noMenu: 'integral' },
  { tecla: '.', rotulo: 'Depois de letra: índice (v.max); depois de algarismo: vírgula; logo depois da vírgula: faixa (0..10)', acao: { tipo: 'ponto' } },
  { tecla: '_', rotulo: 'Subscrito (índice): as letras entram uma a uma, sem virar função (v_max)', acao: { tipo: 'indice' }, noMenu: 'subscrito' },
  { tecla: 'Ctrl+E', rotulo: 'Lista de funções, com busca', acao: { tipo: 'lista', modo: 'funcoes' } },
  { tecla: 'Ctrl+Espaço', rotulo: 'Autocompletar', acao: { tipo: 'lista', modo: 'tudo' } },
  { tecla: 'Ctrl+M', rotulo: 'Matriz (escolha linhas e colunas)', acao: { tipo: 'matriz' }, noMenu: 'matriz' },
  { tecla: 'Alt+Enter', rotulo: 'Na matriz: acrescentar uma linha abaixo', acao: { tipo: 'celula', comando: 'addRowAfter' } },
  { tecla: 'Alt+Shift+Enter', rotulo: 'Na matriz: acrescentar uma coluna à direita', acao: { tipo: 'celula', comando: 'addColumnAfter' } },
  { tecla: 'Shift+Delete', rotulo: 'Na matriz: tirar a linha', acao: { tipo: 'celula', comando: 'removeRow' } },
  { tecla: 'Shift+Backspace', rotulo: 'Na matriz: tirar a coluna', acao: { tipo: 'celula', comando: 'removeColumn' } },
  { tecla: '[', rotulo: 'Depois de um nome: índice, a partir de 1 (v[2], M[1; 2])', acao: { tipo: 'colchete' } },
  { tecla: 'Ctrl+.', rotulo: 'Resultado simbólico → no fim (também numa definição)', acao: { tipo: 'seta' }, noMenu: 'simbolico' },
  { tecla: '"', rotulo: 'Texto entre aspas ("aço 1020"); dentro do texto, fecha as aspas', acao: { tipo: 'aspas' } },
];

/** Os outros sinais que entram pelo teclado do editor (MathLive), sem tecla própria: a tela
 *  "Atalhos do teclado" mostra junto com a tabela de cima. */
export const DIGITACAO_FORMULA: { tecla: string; rotulo: string }[] = [
  { tecla: '+-', rotulo: 'Mais ou menos ±' },
  { tecla: 'pi', rotulo: 'Letra grega pelo nome: pi, alpha, Delta. Dentro de um nome maior, como em piso, continua letra' },
  { tecla: 'sqrt', rotulo: 'Raiz quadrada: sqrt(2) fecha a raiz no parêntese' },
  { tecla: 'oo', rotulo: 'Infinito ∞ (só nos limites do Σ, do Π, da integral e do lim)' },
  { tecla: '..', rotulo: 'Faixa: 0..10, ou 0;0.5..10 com passo (o segundo ponto vira …)' },
];

export function atalhoDaFormula(tecla: string): AtalhoFormula | undefined {
  return ATALHOS_FORMULA.find((a) => a.tecla === tecla);
}

/** teclas no ponto de inserção da folha (sem nada em edição). Quem liga é a folha. */
export const ATALHOS_PONTO: { tecla: string; rotulo: string; comando: string }[] = [
  { tecla: '"', rotulo: 'Texto no ponto de inserção', comando: 'inserir_texto' },
  { tecla: '@', rotulo: 'Gráfico no ponto de inserção', comando: 'inserir_grafico' },
];

export function comandoNoPonto(tecla: string): string | null {
  return ATALHOS_PONTO.find((a) => a.tecla === tecla)?.comando ?? null;
}

// ---- Tela "Atalhos do teclado" (Ajuda): seções lidas das tabelas acima, sem mostrar a mesma tecla duas vezes ----
export interface LinhaAtalho { tecla: string; rotulo: string; icone?: string }
export interface SecaoAtalhos { titulo: string; linhas: LinhaAtalho[] }

export function secoesDeAtalhos(): SecaoAtalhos[] {
  const menus = MENUS.map((m) => ({ titulo: m.nome, linhas: m.itens.filter((i) => i.atalho)
    .map((i) => ({ tecla: i.atalho!, rotulo: i.rotulo, ...(i.icone ? { icone: i.icone } : {}) })) }))
    .filter((s) => s.linhas.length);
  const formula = ATALHOS_FORMULA.filter((a) => !a.noMenu).map((a) => ({ tecla: a.tecla, rotulo: a.rotulo }))
    .concat(DIGITACAO_FORMULA.map((d) => ({ tecla: d.tecla, rotulo: d.rotulo })));
  return [...menus,
    { titulo: 'Dentro da fórmula', linhas: formula },
    { titulo: 'Dentro do texto', linhas: ATALHOS_TEXTO.map((a) => ({ tecla: a.tecla, rotulo: a.rotulo })) },
    { titulo: 'No ponto de inserção', linhas: ATALHOS_PONTO.map((a) => ({ tecla: a.tecla, rotulo: a.rotulo })) }];
}
