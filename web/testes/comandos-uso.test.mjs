// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
// Executa o despachante da folha com efeitos observáveis. Sem janela, rede, impressora ou disco.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { stripTypeScriptTypes } from 'node:module';
import { BARRAS, CATALOGO, menusDoEstilo, comandosDosMenus, comandoDoAtalho, atalhoDoEvento, idiomaDoComando, notacaoDoComando,
  LATEX_DERIVADA, LATEX_INTEGRAL } from '../src/menus.ts';
import { copiarAnotados } from '../src/contaPresa.ts';

const ler = nome => readFileSync(new URL('../src/folha/' + nome + '.svelte', import.meta.url), 'utf8').replaceAll('\r', '');
function funcao(fonte, nome) {
  const inicio = fonte.indexOf('function ' + nome + '(');
  assert.ok(inicio >= 0);
  return stripTypeScriptTypes(fonte.slice(inicio, fonte.indexOf('\n  }', inicio) + 4));
}

const folha = ler('Folha'), menus = ler('Menus');
const chamadas = {
  novo: 'novo', fechar: 'novo', abrir: 'abrir', salvar: 'salvar', salvar_como: 'salvarComo',
  exportar_pdf: 'exportarPdf', imprimir: 'imprimir', sair: 'sairGuardando', desfazer: 'desfazer',
  refazer: 'refazer', copiar_imagem: 'copiarComoImagem', inserir_imagem: 'escolherImagem',
  inserir_secao: 'inserirSecao', quebra_pagina: 'quebrarPagina', simplificar: 'simplificarAtual',
  recalcular: 'recalcular', casas: 'abrirCasas', projetor: 'entrarNaAula', simbolico: 'setaNaFormula',
  tela_cheia: 'requestFullscreen', relatar: 'abrirPagina', trancar_secao: 'trancarSecao',
  'idioma_pt-BR': 'trocarIdioma', idioma_en: 'trocarIdioma', idioma_es: 'trocarIdioma', idioma_zh: 'trocarIdioma', idioma_ru: 'trocarIdioma',
  notacao_virgula: 'trocarIdioma', notacao_ponto: 'trocarIdioma', notacao_milhar: 'trocarIdioma',
};
const quadros = {
  recentes: ['mostrarRecentes', true], modelos: ['mostrarModelos', true], salvar_imagem: ['mostrarImagem', true],
  configurar_pagina: ['mostrarPagina', true], procurar: ['procurando', true],
  constantes: ['mostrarConstantes', true], grade: ['mostrarGrade', true], regua: ['regua', true],
  compactas: ['compactas', true], rotulos_barra: ['rotulos', true], nivel_interface: ['nivel', 'basico'],
  guia: ['ajuda', 'guia'], funcoes: ['ajuda', 'funcoes'], sobre: ['informacao', 'sobre'],
  licencas: ['informacao', 'licencas'], atalhos: ['informacao', 'atalhos'],
  ia_nivel: ['painelIa', 'config'], ia_permitir: ['painelIa', 'config'], ia_pasta: ['painelIa', 'config'],
  ia_registro: ['painelIa', 'registro'], ia_mudancas: ['painelIa', 'mudancas'],
  estilo_classica: ['estilo', 'classica'], estilo_profissional: ['estilo', 'profissional'],
  campo_aluno: ['quadroCampo', 'a'], tabela_dados: ['quadroDados', { texto: '' }], aumentar: ['zoom', 1.3], diminuir: ['zoom', 1.1], tamanho_normal: ['zoom', 1],
};
const latex = {
  fracao: '\\frac{#@}{#?}', potencia: '#@^{#?}', subscrito: '#@_{#?}', raiz: '\\sqrt{#@}',
  somatorio: '\\sum_{#?}^{#?}#?', produtorio: '\\prod_{#?}^{#?}#?',
  unidade: '\\left\\lbrack \\mathrm{#?}\\right\\rbrack ', matriz: 'PEDIR_MATRIZ',
  derivada: LATEX_DERIVADA, integral: LATEX_INTEGRAL, resolver: '\\operatorname{resolver}\\left(#0;#?;#?\\right)', isolar: '\\operatorname{isolar}\\left(#0;#?\\right)\\to',
};
const posicao = {
  alinhar_esquerda: 'esquerda', alinhar_direita: 'direita', alinhar_base: 'base', alinhar_topo: 'topo',
  centralizar_h: 'centro_h', centralizar_v: 'centro_v', distribuir_h: 'distribuir_h', distribuir_v: 'distribuir_v',
};

function testar(id, origem) {
  const efeitos = [];
  const marcar = nome => (...args) => { efeitos.push([nome, ...args]); return true; };
  const estado = {
    aula: null, editId: null, ponto: null, ultimoPonto: [0, 15, 15], selecao: ['a'], guardadas: ['b'], presosGuardados: [[{ escrita: 'x', ativo: true }]], copiarAnotados, presos: {}, presosDe(id) { return this.presos[id] ??= []; },
    folha: { regioes: [{ id: 'a', tipo: 'formula', conteudo: 'm:=2' }] }, trancada: false, PARADOS_NA_TRAVA: new Set(), partes: () => ({}), campoDaRegiao: () => ({}), comTrava: marcar('trava'), visiveis: [{id:'a'}, {id:'b'}], situacao: '', ac: null, mostrarGrade: false, regua: false,
    compactas: false, rotulos: false, zoom: 1.2, nivel: 'completo', paleta: {aberta: false, recolhidos:['gregas']},
    alternarNivel: nivel => nivel === 'completo' ? 'basico' : 'completo',
    estiloDoComando: id => id.replace('estilo_', ''), CHAVE_ESTILO: 'estilo', NOME_DO_ESTILO: {},
    localStorage: { setItem: marcar('guardar') }, tick: () => ({then() {}}),
    document: { activeElement: null, documentElement: {requestFullscreen: marcar('requestFullscreen')} },
    ISSUES: 'destino-relato', abrirPagina: url => { marcar('abrirPagina')(url); return {catch(){}}; },
    aplicar: marcar('aplicar'), copiar: () => ['a'], apagar: () => 'apagou', colar: () => ['colou', ['c']], lugarRuim: () => false,
    criarNoPonto: marcar('criar'), alinharSelecao: marcar('alinhar'), naFormula: marcar('formula'),
    mudarAsEscolhidas: marcar('alternar'), alternarSubstituir: 'substituir', alternarDesligada: 'desligar',
    secaoEscolhida: () => 's', LATEX_DERIVADA, LATEX_INTEGRAL, PEDIR_MATRIZ: 'PEDIR_MATRIZ',
    idiomaDoComando, notacaoDoComando, NOTACAO: { decimal: 'auto', milhar: true }, t: { idioma: 'pt-BR' }, fechar: marcar('fechar'), soltarFoco: () => {}, GRAFICO_3D_NOVO: '3d',
    ...Object.fromEntries(Object.values(quadros).map(([k])=>[k,null]).filter(([k])=>!['zoom','nivel'].includes(k))),
  };
  for (const n of Object.values(chamadas)) if (!(n in estado)) estado[n] = marcar(n);
  // Os únicos trechos executados são funções versionadas do MC.
  const acao = new Function('ambiente', 'id', 'with(ambiente){' + funcao(folha, 'executar') + funcao(folha, 'apagarSelecao') +
    funcao(menus, 'escolher') + (origem === 'menu' ? ';escolher(id);return true;}' : ';return executar(id);}'));
  assert.ok(acao(estado, id), id);
  if (origem === 'menu') assert.deepEqual(efeitos.shift(), ['fechar',false]);
  if (id in chamadas) {
    assert.equal(efeitos[0]?.[0], chamadas[id], id);
    if (id==='relatar') assert.equal(efeitos[0][1], 'destino-relato');
  } else if (id in quadros) {
    const [campo, valor] = quadros[id];
    assert.deepEqual(estado[campo], valor, id);
  } else if (id in latex) assert.deepEqual(efeitos[0], ['formula', latex[id]], id);
  else if (id in posicao) assert.deepEqual(efeitos[0], ['alinhar', posicao[id]], id);
  else if (id === 'gregas' || id === 'paleta') {
    assert.ok(estado.paleta.aberta);
    if (id === 'gregas') assert.deepEqual(estado.paleta.recolhidos, []);
  } else if (id === 'copiar' || id === 'recortar' || id === 'apagar') {
    if (id !== 'apagar') assert.deepEqual(estado.guardadas,['a']);
    if (id !== 'copiar') assert.deepEqual(efeitos[0], ['aplicar','apagou']);
  } else if (id === 'colar') { assert.deepEqual(efeitos[0],['aplicar','colou']); assert.deepEqual(estado.presos.c, [{ escrita: 'x', ativo: true }], 'o aviso da conta presa vai com a linha colada'); }
  else if (id === 'selecionar_tudo') assert.deepEqual(estado.selecao, ['a','b']);
  else if (['inserir_texto','inserir_formula','inserir_grafico'].includes(id))
    assert.deepEqual(efeitos[0], ['criar', id.slice(8)]);
  else if (id === 'mostrar_substituicao' || id === 'desligar_regiao')
    assert.equal(efeitos[0][2], id === 'desligar_regiao' ? 'desligar' : 'substituir');
  else if (id === 'so_campos') assert.equal(efeitos[0][0], 'trava');
  else if (id === 'inserir_grafico3d') assert.deepEqual(efeitos[0], ['criar','grafico',null,'3d']);
  else if (id === 'notacao_auto') assert.deepEqual(efeitos, [], 'a que já vale não recarrega a página');
  else assert.fail('Sem prova do efeito de ' + id);
}

for (const estilo of ['classica','profissional']) {
  test(estilo + ' percorre cada item, submenu e botão até seu efeito', () => {
    const ids = comandosDosMenus(menusDoEstilo(estilo));
    assert.deepEqual(new Set(ids), new Set(Object.keys(CATALOGO)));
    assert.match(menus, /escolher\(i\.id\)/);
    assert.match(folha, /onclick=\{\(\) => executar\(id\)\}/);
    for (const id of ids) testar(id,'menu');
    for (const g of BARRAS[estilo]) for (const id of g.itens) testar(id,'barra');
    testar('inserir_grafico3d','paleta');
  });
}
test('cada tecla chega ao efeito do comando, inclusive refazer pelo atalho adicional', () => {
  for (const c of [...Object.values(CATALOGO), {id:'refazer',atalho:'Ctrl+Shift+Z'}]) {
    if (!c.atalho || c.doEditor) continue;
    const partes = c.atalho.split('+');
    const lida = atalhoDoEvento({ key: partes.at(-1), altKey: partes.includes('Alt'),
      shiftKey: partes.includes('Shift'), ctrlKey: partes.includes('Ctrl') });
    assert.equal(comandoDoAtalho(lida, !!c.soNaFormula), c.id, lida);
    testar(c.id,'tecla');
  }
});
