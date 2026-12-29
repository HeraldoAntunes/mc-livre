// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Menus e atalhos. Um catálogo só: a barra de menus, a barra de ferramentas, a tela "Atalhos do teclado" e
// o teclado leem daqui. Atalhos de costume no Windows. Dentro de uma fórmula, as teclas do editor
// (tabela 16.1) têm prioridade: só os atalhos marcados `tambemNaFormula` passam. Testes: testes/menus.test.mjs.

import { NOTACAO, sinais, comMilhar, type Notacao } from './notacao.ts';
import { t } from './textos.ts';
import { ehIdioma, idiomasDoMenu, type Idioma } from './idioma.ts';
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
  { id: 'estilo_classica', rotulo: t('menu.estilo_classica'), foraDaContagem: true },
  { id: 'estilo_profissional', rotulo: t('menu.estilo_profissional'), foraDaContagem: true },
];

/** Exibir → Idioma: cada língua com o nome que ela mesma se dá (idiomas/idiomas.json). */
const ESCOLHAS_DE_IDIOMA: ComandoDoCatalogo[] = idiomasDoMenu(false, t.idioma).map(({ id, nome }) => ({ id: `idioma_${id}`, rotulo: nome, foraDaContagem: true }));

/** Exibir → Números: como os números se escrevem na tela (notacao.ts). */
const ESCOLHAS_DE_NOTACAO: ComandoDoCatalogo[] = [
  { id: 'notacao_auto', rotulo: t('menu.notacao_auto', { exemplo: exemploDaNotacao('auto') }), foraDaContagem: true },
  { id: 'notacao_virgula', rotulo: t('menu.notacao_virgula', { exemplo: exemploDaNotacao(',') }), foraDaContagem: true },
  { id: 'notacao_ponto', rotulo: t('menu.notacao_ponto', { exemplo: exemploDaNotacao('.') }), foraDaContagem: true },
  { id: 'notacao_milhar', rotulo: t('menu.notacao_milhar'), foraDaContagem: true },
];
function exemploDaNotacao(decimal: Notacao['decimal']): string { const n = { decimal, milhar: NOTACAO.milhar }, { decimal: d, argumento } = sinais(t.idioma, n); return `${comMilhar(`1234${d}50`, t.idioma, n)} · max(1${d}5${argumento} 2)`; } // o separador dos argumentos muda junto, e se vê aqui
/** A notação que um comando de menu escolhe, ou null. */
export function notacaoDoComando(id: string): Notacao | null {
  if (id === 'notacao_milhar') return { ...NOTACAO, milhar: !NOTACAO.milhar };
  const decimal = ({ notacao_auto: 'auto', notacao_virgula: ',', notacao_ponto: '.' } as Record<string, Notacao['decimal']>)[id];
  return decimal ? { ...NOTACAO, decimal } : null;
}
export const marcasDaNotacao = (): Record<string, boolean> => ({ [{ auto: 'notacao_auto', ',': 'notacao_virgula', '.': 'notacao_ponto' }[NOTACAO.decimal]]: true, notacao_milhar: NOTACAO.milhar });

/** O idioma que um comando de menu escolhe (`idioma_en`), ou null. */
export function idiomaDoComando(id: string): Idioma | null {
  const qual = id.startsWith('idioma_') ? id.slice('idioma_'.length) : null;
  return ehIdioma(qual) ? qual : null;
}

const LISTA: ComandoDoCatalogo[] = [
  // Arquivo
  { id: 'novo', rotulo: t('menu.novo'), atalho: 'Ctrl+N', icone: 'novo', tambemNaFormula: true },
  { id: 'abrir', rotulo: t('menu.abrir'), atalho: 'Ctrl+O', icone: 'abrir', tambemNaFormula: true },
  { id: 'recentes', rotulo: t('menu.recentes') },
  { id: 'modelos', rotulo: t('menu.modelos'), foraDaContagem: true },
  { id: 'salvar', rotulo: t('menu.salvar'), atalho: 'Ctrl+S', icone: 'salvar', tambemNaFormula: true },
  { id: 'salvar_como', rotulo: t('menu.salvar_como'), atalho: 'Ctrl+Shift+S', tambemNaFormula: true },
  { id: 'exportar_pdf', rotulo: t('menu.exportar_pdf'), atalho: 'Ctrl+Shift+E', icone: 'exportar-pdf', tambemNaFormula: true },
  { id: 'salvar_imagem', rotulo: t('menu.salvar_imagem'), icone: 'copiar-imagem' },
  { id: 'configurar_pagina', rotulo: t('menu.configurar_pagina'), icone: 'configurar-pagina' },
  { id: 'imprimir', rotulo: t('menu.imprimir'), atalho: 'Ctrl+P', icone: 'imprimir', tambemNaFormula: true },
  { id: 'fechar', rotulo: t('menu.fechar'), atalho: 'Ctrl+W', tambemNaFormula: true },
  { id: 'sair', rotulo: t('menu.sair'), atalho: 'Alt+F4' },
  // Editar
  { id: 'desfazer', rotulo: t('menu.desfazer'), atalho: 'Ctrl+Z', icone: 'desfazer' },
  { id: 'refazer', rotulo: t('menu.refazer'), atalho: 'Ctrl+Y', icone: 'refazer' },
  { id: 'recortar', rotulo: t('menu.recortar'), atalho: 'Ctrl+X', icone: 'recortar' },
  { id: 'copiar', rotulo: t('menu.copiar'), atalho: 'Ctrl+C', icone: 'copiar' },
  { id: 'colar', rotulo: t('menu.colar'), atalho: 'Ctrl+V', icone: 'colar' },
  { id: 'copiar_imagem', rotulo: t('menu.copiar_imagem'), atalho: 'Ctrl+Shift+C', icone: 'copiar-imagem', tambemNaFormula: true },
  { id: 'selecionar_tudo', rotulo: t('menu.selecionar_tudo'), atalho: 'Ctrl+A' },
  { id: 'apagar', rotulo: t('menu.apagar'), atalho: 'Delete' },
  // alinhar as regiões selecionadas (duas ou mais; distribuir pede três)
  { id: 'alinhar_esquerda', rotulo: t('menu.alinhar_esquerda'), icone: 'alinhar-esquerda' },
  { id: 'alinhar_direita', rotulo: t('menu.alinhar_direita'), icone: 'alinhar-direita' },
  { id: 'alinhar_topo', rotulo: t('menu.alinhar_topo'), icone: 'alinhar-topo' },
  { id: 'alinhar_base', rotulo: t('menu.alinhar_base'), icone: 'alinhar-base' },
  { id: 'centralizar_h', rotulo: t('menu.centralizar_h'), icone: 'centralizar-h' },
  { id: 'centralizar_v', rotulo: t('menu.centralizar_v'), icone: 'centralizar-v' },
  { id: 'distribuir_v', rotulo: t('menu.distribuir_v'), icone: 'distribuir-v' },
  { id: 'distribuir_h', rotulo: t('menu.distribuir_h'), icone: 'distribuir-h' },
  { id: 'procurar', rotulo: t('menu.procurar'), atalho: 'Ctrl+F', icone: 'procurar', tambemNaFormula: true },
  // Inserir (opção B): o Ctrl+M passou a ser a matriz; a fórmula nova nasce clicando e digitando (ou por este item)
  { id: 'inserir_formula', rotulo: t('menu.inserir_formula'), icone: 'formula', rotuloNo: { profissional: t('menu.inserir_formula.profissional') } },
  { id: 'inserir_texto', rotulo: t('menu.inserir_texto'), atalho: 'Ctrl+T', icone: 'texto', tambemNaFormula: true },
  { id: 'inserir_imagem', rotulo: t('menu.inserir_imagem'), atalho: 'Ctrl+I', icone: 'imagem' },
  { id: 'inserir_grafico', rotulo: t('menu.inserir_grafico'), atalho: 'Ctrl+G', icone: 'grafico', tambemNaFormula: true },
  { id: 'tabela_dados', rotulo: t('menu.tabela_dados'), icone: 'tabela', foraDaContagem: true, rotuloNo: { profissional: t('menu.tabela_dados.profissional') } },
  { id: 'quebra_pagina', rotulo: t('menu.quebra_pagina'), atalho: 'Ctrl+Enter', icone: 'quebra-pagina' },
  { id: 'inserir_secao', rotulo: t('menu.inserir_secao'), icone: 'secao', rotuloNo: { profissional: t('menu.inserir_secao.profissional') } },
  { id: 'trancar_secao', rotulo: t('menu.trancar_secao'), icone: 'cadeado', rotuloNo: { profissional: t('menu.trancar_secao.profissional') } },
  { id: 'campo_aluno', rotulo: t('menu.campo_aluno'), icone: 'campo-aluno', foraDaContagem: true },
  { id: 'so_campos', rotulo: t('menu.so_campos'), foraDaContagem: true },
  // Fórmula
  { id: 'fracao', rotulo: t('menu.fracao'), atalho: '/', icone: 'fracao', doEditor: true },
  { id: 'potencia', rotulo: t('menu.potencia'), atalho: '^', icone: 'potencia', doEditor: true },
  { id: 'subscrito', rotulo: t('menu.subscrito'), atalho: '_', icone: 'subscrito', doEditor: true },
  { id: 'raiz', rotulo: t('menu.raiz'), atalho: 'Ctrl+R', icone: 'raiz', tambemNaFormula: true },
  { id: 'somatorio', rotulo: t('menu.somatorio'), icone: 'somatorio' },
  { id: 'produtorio', rotulo: t('menu.produtorio'), icone: 'produtorio' },
  { id: 'gregas', rotulo: t('menu.gregas'), icone: 'gregas' },
  { id: 'constantes', rotulo: t('menu.constantes'), icone: 'constantes' },
  { id: 'unidade', rotulo: t('menu.unidade'), atalho: 'Ctrl+U', icone: 'unidades', tambemNaFormula: true, soNaFormula: true },
  { id: 'simplificar', rotulo: t('menu.simplificar'), atalho: 'Ctrl+Shift+M', icone: 'simplificar', tambemNaFormula: true },
  // matriz (quadro de linhas e colunas) e o → simbólico, no fim da fórmula
  { id: 'matriz', rotulo: t('menu.matriz'), atalho: 'Ctrl+M', icone: 'matriz', tambemNaFormula: true },
  { id: 'simbolico', rotulo: t('menu.simbolico'), atalho: 'Ctrl+.', icone: 'simbolico', tambemNaFormula: true },
  // derivada no ponto, integral definida e resolver (numéricos). As teclas ? e & são do editor.
  { id: 'derivada', rotulo: t('menu.derivada'), atalho: '?', doEditor: true },
  { id: 'integral', rotulo: t('menu.integral'), atalho: '&', doEditor: true },
  { id: 'resolver', rotulo: t('menu.resolver') },
  { id: 'isolar', rotulo: t('menu.isolar'), foraDaContagem: true },
  { id: 'recalcular', rotulo: t('menu.recalcular'), atalho: 'F9', icone: 'recalcular', tambemNaFormula: true },
  { id: 'casas', rotulo: t('menu.casas'), rotuloNo: { profissional: t('menu.casas.profissional') } },
  { id: 'mostrar_substituicao', rotulo: t('menu.mostrar_substituicao'), rotuloNo: { profissional: t('menu.mostrar_substituicao.profissional') } },
  { id: 'desligar_regiao', rotulo: t('menu.desligar_regiao'), atalho: 'Ctrl+Shift+D', tambemNaFormula: true,
    rotuloNo: { profissional: t('atalho.ligar_desligar_calculo_regiao') } },
  // Exibir
  { id: 'grade', rotulo: t('menu.grade'), icone: 'grade' },
  { id: 'regua', rotulo: t('menu.regua') }, // folha/regua.ts
  { id: 'aumentar', rotulo: t('menu.aumentar'), atalho: 'Ctrl+=', icone: 'zoom', tambemNaFormula: true },
  { id: 'diminuir', rotulo: t('menu.diminuir'), atalho: 'Ctrl+-', icone: 'reduzir', tambemNaFormula: true },
  { id: 'tamanho_normal', rotulo: t('menu.tamanho_normal'), atalho: 'Ctrl+0', tambemNaFormula: true },
  { id: 'tela_cheia', rotulo: t('menu.tela_cheia'), atalho: 'F11', tambemNaFormula: true },
  { id: 'paleta', rotulo: t('menu.paleta'), atalho: 'Ctrl+Shift+P', icone: 'paleta', tambemNaFormula: true },
  { id: 'rotulos_barra', rotulo: t('menu.rotulos_barra') },
  // o modo projetor virou o Modo aula (folha/aula.ts); o identificador continua o mesmo
  { id: 'projetor', rotulo: t('menu.projetor'), icone: 'projetor', rotuloNo: { profissional: t('menu.projetor.profissional') } },
  { id: 'nivel_interface', rotulo: t('menu.nivel_interface'), icone: 'nivel', rotuloNo: { profissional: t('menu.nivel_interface.profissional') } }, // nivel.ts
  { id: 'compactas', rotulo: t('menu.compactas') },
  // IA
  { id: 'ia_permitir', rotulo: t('menu.ia_permitir'), icone: 'agente' },
  { id: 'ia_nivel', rotulo: t('menu.ia_nivel') },
  { id: 'ia_pasta', rotulo: t('menu.ia_pasta') },
  { id: 'ia_mudancas', rotulo: t('menu.ia_mudancas'), icone: 'mudancas-agente', rotuloNo: { profissional: t('menu.ia_mudancas.profissional') } },
  { id: 'ia_registro', rotulo: t('menu.ia_registro') },
  // Ajuda
  { id: 'guia', rotulo: t('menu.guia'), atalho: 'F1', icone: 'ajuda', tambemNaFormula: true },
  { id: 'atalhos', rotulo: t('menu.atalhos') },
  { id: 'funcoes', rotulo: t('menu.funcoes') },
  // a página de problemas do GitHub: apagada ("em breve") até o repositório existir
  { id: 'relatar', rotulo: t('menu.relatar'), emBreve: !PUBLICACAO.repositorioExiste },
  { id: 'licencas', rotulo: t('menu.licencas') },
  { id: 'sobre', rotulo: t('menu.sobre'), icone: 'sobre' },
  // fora da contagem dos 76: as duas escolhas do submenu Exibir → Estilo da interface
  ...ESCOLHAS_DE_ESTILO,
  ...ESCOLHAS_DE_IDIOMA,
  ...ESCOLHAS_DE_NOTACAO,
];

/** O catálogo, por identificador. */
export const CATALOGO: Readonly<Record<string, ComandoDoCatalogo>> = Object.freeze(Object.fromEntries(LISTA.map((c) => [c.id, c])));

/** Linha de uma ordem: um identificador, '-' (separador) ou um submenu com a sua própria lista. */
export type LinhaDaOrdem = string | { submenu: string; rotulo: string; icone?: string; itens: LinhaDaOrdem[] };
export interface OrdemDoMenu { nome: string; itens: LinhaDaOrdem[] }

const ESTILO_DA_INTERFACE: LinhaDaOrdem = { submenu: 'estilo_interface', rotulo: t('atalho.estilo_interface'), icone: 'estilo',
  itens: ['estilo_classica', 'estilo_profissional'] };

const IDIOMA_DA_TELA: LinhaDaOrdem = { submenu: 'idioma', rotulo: t('menu.idioma'), itens: ESCOLHAS_DE_IDIOMA.map((c) => c.id) };
const NUMEROS_DA_TELA: LinhaDaOrdem = { submenu: 'numeros', rotulo: t('menu.numeros'), itens: ['notacao_auto', 'notacao_virgula', 'notacao_ponto', '-', 'notacao_milhar'] };

/** Clássica: a ordem de sempre (a de antes dos três estilos), com o estilo e o idioma no fim de Exibir. */
const ORDEM_CLASSICA: OrdemDoMenu[] = [
  { nome: t('menu.nome.arquivo'), itens: ['novo', 'abrir', 'recentes', 'modelos', '-', 'salvar', 'salvar_como', 'exportar_pdf', 'salvar_imagem', '-',
    'configurar_pagina', 'imprimir', '-', 'fechar', 'sair'] },
  { nome: t('menu.nome.editar'), itens: ['desfazer', 'refazer', '-', 'recortar', 'copiar', 'colar', 'copiar_imagem', '-', 'selecionar_tudo', 'apagar',
    '-', 'alinhar_esquerda', 'alinhar_direita', 'alinhar_topo', 'alinhar_base', 'centralizar_h', 'centralizar_v', 'distribuir_v',
    'distribuir_h', '-', 'procurar'] },
  { nome: t('menu.nome.inserir'), itens: ['inserir_formula', 'inserir_texto', 'inserir_imagem', 'inserir_grafico', 'tabela_dados', 'quebra_pagina', '-',
    'inserir_secao', 'trancar_secao', '-', 'campo_aluno', 'so_campos'] },
  { nome: t('menu.nome.formula'), itens: ['fracao', 'potencia', 'subscrito', 'raiz', 'somatorio', 'produtorio', 'gregas', 'constantes', 'unidade',
    '-', 'simplificar', 'matriz', 'simbolico', '-', 'derivada', 'integral', 'resolver', 'isolar', '-', 'recalcular', 'casas',
    'mostrar_substituicao', 'desligar_regiao'] },
  { nome: t('menu.nome.exibir'), itens: ['grade', 'regua', '-', 'aumentar', 'diminuir', 'tamanho_normal', 'tela_cheia', '-', 'paleta',
    'rotulos_barra', 'projetor', '-', 'nivel_interface', 'compactas', '-', ESTILO_DA_INTERFACE, IDIOMA_DA_TELA, NUMEROS_DA_TELA] },
  { nome: t('menu.nome.ia'), itens: ['ia_permitir', 'ia_nivel', 'ia_pasta', '-', 'ia_mudancas', 'ia_registro'] },
  { nome: t('menu.nome.ajuda'), itens: ['guia', 'atalhos', 'funcoes', '-', 'relatar', 'licencas', '-', 'sobre'] },
];

/** Profissional (anexo da proposta): menus mais curtos; Fórmula com 10 e Calcular com 9; alinhar num submenu. */
const ORDEM_PROFISSIONAL: OrdemDoMenu[] = [
  { nome: t('menu.nome.arquivo'), itens: ['novo', 'abrir', 'recentes', 'modelos', '-', 'salvar', 'salvar_como', '-', 'exportar_pdf', 'salvar_imagem', '-',
    'configurar_pagina', 'imprimir', '-', 'fechar', 'sair'] },
  { nome: t('menu.nome.editar'), itens: ['desfazer', 'refazer', '-', 'recortar', 'copiar', 'colar', 'copiar_imagem', '-', 'selecionar_tudo', 'apagar',
    '-', { submenu: 'alinhar_distribuir', rotulo: t('atalho.alinhar_distribuir'), icone: 'alinhar-esquerda', itens: ['alinhar_esquerda',
      'alinhar_direita', 'alinhar_topo', 'alinhar_base', 'centralizar_h', 'centralizar_v', '-', 'distribuir_v', 'distribuir_h'] },
    '-', 'procurar'] },
  { nome: t('menu.nome.inserir'), itens: ['inserir_formula', 'inserir_texto', 'inserir_imagem', 'inserir_grafico', 'tabela_dados', 'quebra_pagina', '-',
    'inserir_secao', 'trancar_secao', '-', 'campo_aluno', 'so_campos'] },
  { nome: t('menu.nome.formula'), itens: ['fracao', 'potencia', 'subscrito', 'raiz', '-', 'somatorio', 'produtorio', 'matriz', '-', 'gregas',
    'constantes', 'unidade'] },
  { nome: t('menu.nome.calcular'), itens: ['recalcular', '-', 'resolver', 'isolar', 'derivada', 'integral', 'simplificar', 'simbolico', '-', 'casas',
    'mostrar_substituicao', 'desligar_regiao'] },
  { nome: t('menu.nome.exibir'), itens: [ESTILO_DA_INTERFACE, IDIOMA_DA_TELA, NUMEROS_DA_TELA, 'projetor', '-', 'nivel_interface', 'compactas', 'rotulos_barra', '-', 'paleta',
    'grade', 'regua', '-', 'aumentar', 'diminuir', 'tamanho_normal', 'tela_cheia'] },
  { nome: t('menu.nome.ia'), itens: ['ia_permitir', 'ia_nivel', 'ia_pasta', '-', 'ia_mudancas', 'ia_registro'] },
  { nome: t('menu.nome.ajuda'), itens: ['guia', 'atalhos', 'funcoes', '-', 'relatar', 'licencas', '-', 'sobre'] },
];

export const ORDENS: Readonly<Record<EstiloDeEdicao, OrdemDoMenu[]>> = { classica: ORDEM_CLASSICA, profissional: ORDEM_PROFISSIONAL };

/** O item do catálogo, com o rótulo do estilo. Identificador fora do catálogo é erro de programação: lança. */
export function itemDoEstilo(id: string, estilo: EstiloDeEdicao): ItemMenu {
  const c = CATALOGO[id];
  if (!c) throw new Error(t('atalho.comando_fora_catalogo', { id }));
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
    { id: 'arquivo', rotulo: t('menu.arquivo'), itens: ['novo', 'abrir', 'salvar'] },
    { id: 'historico', rotulo: t('menu.historico'), itens: ['desfazer', 'refazer'] },
    { id: 'inserir', rotulo: t('menu.inserir'), itens: ['inserir_texto', 'inserir_grafico', 'inserir_imagem', 'constantes', 'paleta'] },
    { id: 'alinhar', rotulo: t('menu.alinhar'), itens: ['alinhar_esquerda', 'alinhar_direita', 'alinhar_topo',
      'alinhar_base', 'centralizar_h', 'centralizar_v', 'distribuir_v', 'distribuir_h'] },
    { id: 'zoom', rotulo: t('menu.zoom'), itens: ['diminuir', 'aumentar'] },
  ],
  profissional: [
    { id: 'arquivo', rotulo: t('menu.arquivo'), itens: ['novo', 'abrir', 'salvar'] },
    { id: 'historico', rotulo: t('menu.historico'), itens: ['desfazer', 'refazer'] },
    { id: 'inserir', rotulo: t('menu.inserir'), itens: ['inserir_formula', 'inserir_texto', 'inserir_grafico', 'inserir_imagem'], nomes: true },
    { id: 'formula', rotulo: t('menu.formula'), itens: ['paleta', 'constantes', 'recalcular'] },
    { id: 'alinhar', rotulo: t('menu.alinhar'), itens: ['alinhar_esquerda', 'alinhar_direita', 'alinhar_topo',
      'alinhar_base', 'centralizar_h', 'centralizar_v', 'distribuir_v', 'distribuir_h'] },
    { id: 'saida', rotulo: t('menu.saida'), itens: ['exportar_pdf', 'projetor'], nomes: true },
    { id: 'zoom', rotulo: t('menu.zoom'), itens: ['diminuir', 'aumentar'] },
  ],
};

/** Tecla do evento no formato da tabela: "Ctrl+Shift+C", "F9", "Delete", "Ctrl+=". */
export function atalhoDoEvento(e: { key: string; ctrlKey?: boolean; metaKey?: boolean; shiftKey?: boolean; altKey?: boolean; code?: string }): string {
  let tecla = e.key;
  if (tecla === '+' && (e.ctrlKey || e.metaKey)) tecla = '='; // Ctrl++ no teclado numérico ou com Shift
  if (tecla.length === 1) tecla = tecla.toUpperCase();
  if (tecla === ' ') tecla = t('atalho.espaco');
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
  { tecla: 'Ctrl+B', rotulo: t('atalho.negrito'), acao: 'negrito' },
  { tecla: 'Ctrl+I', rotulo: t('atalho.italico'), acao: 'italico' },
  { tecla: 'Ctrl+U', rotulo: t('atalho.sublinhado'), acao: 'sublinhado' },
  // fórmula pequena dentro do parágrafo, que calcula como as outras
  { tecla: 'Ctrl+Shift+F', rotulo: t('atalho.formula_texto_calcula_como_outras'), acao: 'formula' },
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
  { tecla: ':', rotulo: t('atalho.definir'), acao: { tipo: 'inserir', latex: ':=' } },
  { tecla: '*', rotulo: t('atalho.multiplicar'), acao: { tipo: 'inserir', latex: '\\cdot' } },
  { tecla: '\\', rotulo: t('atalho.raiz_quadrada'), acao: { tipo: 'inserir', latex: '\\sqrt{#0}' } },
  { tecla: 'Ctrl+\\', rotulo: t('atalho.raiz_esima'), acao: { tipo: 'inserir', latex: '\\sqrt[#?]{#0}' } },
  { tecla: 'Ctrl+G', rotulo: t('atalho.letra_grega_troca_letra_antes'), acao: { tipo: 'grega' } },
  { tecla: 'Ctrl+=', rotulo: t('atalho.igual_logico'), acao: { tipo: 'inserir', latex: '\\equiv ' } },
  { tecla: "'", rotulo: t('atalho.unidade'), acao: { tipo: 'inserir', latex: LATEX_UNIDADE } },
  { tecla: '?', rotulo: t('atalho.derivada'), acao: { tipo: 'inserir', latex: LATEX_DERIVADA }, noMenu: 'derivada' },
  { tecla: '&', rotulo: t('atalho.integral'), acao: { tipo: 'inserir', latex: LATEX_INTEGRAL }, noMenu: 'integral' },
  { tecla: '.', rotulo: t('atalho.depois_letra_indice_max_depois'), acao: { tipo: 'ponto' } },
  { tecla: '_', rotulo: t('atalho.subscrito_indice_letras_entram_sem'), acao: { tipo: 'indice' }, noMenu: 'subscrito' },
  { tecla: 'Ctrl+E', rotulo: t('atalho.lista_funcoes_busca'), acao: { tipo: 'lista', modo: 'funcoes' } },
  { tecla: t('atalho.ctrl_espaco'), rotulo: t('atalho.autocompletar'), acao: { tipo: 'lista', modo: 'tudo' } },
  { tecla: 'Ctrl+M', rotulo: t('atalho.matriz_escolha_linhas_colunas'), acao: { tipo: 'matriz' }, noMenu: 'matriz' },
  { tecla: 'Alt+Enter', rotulo: t('atalho.matriz_acrescentar_linha_abaixo'), acao: { tipo: 'celula', comando: 'addRowAfter' } },
  { tecla: 'Alt+Shift+Enter', rotulo: t('atalho.matriz_acrescentar_coluna_direita'), acao: { tipo: 'celula', comando: 'addColumnAfter' } },
  { tecla: 'Shift+Delete', rotulo: t('atalho.matriz_tirar_linha'), acao: { tipo: 'celula', comando: 'removeRow' } },
  { tecla: 'Shift+Backspace', rotulo: t('atalho.matriz_tirar_coluna'), acao: { tipo: 'celula', comando: 'removeColumn' } },
  { tecla: '[', rotulo: t('atalho.depois_nome_indice_partir_1'), acao: { tipo: 'colchete' } },
  { tecla: 'Ctrl+.', rotulo: t('atalho.resultado_simbolico_fim_tambem_numa'), acao: { tipo: 'seta' }, noMenu: 'simbolico' },
  { tecla: '"', rotulo: t('atalho.texto_entre_aspas_aco_1020'), acao: { tipo: 'aspas' } },
];

/** Os outros sinais que entram pelo teclado do editor (MathLive), sem tecla própria: a tela
 *  "Atalhos do teclado" mostra junto com a tabela de cima. */
export const DIGITACAO_FORMULA: { tecla: string; rotulo: string }[] = [
  { tecla: '+-', rotulo: t('atalho.menos') },
  { tecla: 'pi', rotulo: t('atalho.letra_grega_pelo_nome_pi') },
  { tecla: 'sqrt', rotulo: t('atalho.raiz_quadrada_sqrt_2_fecha') },
  { tecla: 'oo', rotulo: t('atalho.infinito_so_limites_integral_lim') },
  { tecla: '..', rotulo: t('atalho.faixa_0_10_0_0') },
];

export function atalhoDaFormula(tecla: string): AtalhoFormula | undefined {
  return ATALHOS_FORMULA.find((a) => a.tecla === tecla);
}

/** teclas no ponto de inserção da folha (sem nada em edição). Quem liga é a folha. */
export const ATALHOS_PONTO: { tecla: string; rotulo: string; comando: string }[] = [
  { tecla: '"', rotulo: t('atalho.texto_ponto_insercao'), comando: 'inserir_texto' },
  { tecla: '@', rotulo: t('atalho.grafico_ponto_insercao'), comando: 'inserir_grafico' },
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
    { titulo: t('atalho.dentro_formula'), linhas: formula },
    { titulo: t('atalho.dentro_texto'), linhas: ATALHOS_TEXTO.map((a) => ({ tecla: a.tecla, rotulo: a.rotulo })) },
    { titulo: t('atalho.ponto_insercao'), linhas: ATALHOS_PONTO.map((a) => ({ tecla: a.tecla, rotulo: a.rotulo })) }];
}
