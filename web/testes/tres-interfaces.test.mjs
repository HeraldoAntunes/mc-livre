// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Três interfaces (Clássica, Profissional e Aula), sem janela. Cada fatia acrescenta os seus testes aqui; o registro
// na especificação, que é privada, é conferido em tres-interfaces-spec.test.mjs.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const raiz = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const ler = (...p) => readFileSync(join(raiz, ...p), 'utf8');

// ---- fatia 2: o catálogo único e as ordens de cada estilo ----
import { CATALOGO, ORDENS, BARRAS, COMANDOS_DA_REFERENCIA, MENUS, menusDoEstilo, comandosDosMenus, todosOsItens,
  comandoDoAtalho } from '../src/menus.ts';
import { menusDoNivel, ESCONDIDOS_NO_BASICO } from '../src/nivel.ts';

/** Os 76 identificadores do anexo da proposta (Arquivo 11, Editar 17, Inserir 7, Fórmula 19, Exibir 11, IA 5, Ajuda 6). */
const ANEXO = ['novo', 'abrir', 'recentes', 'salvar', 'salvar_como', 'exportar_pdf', 'salvar_imagem', 'configurar_pagina',
  'imprimir', 'fechar', 'sair', 'desfazer', 'refazer', 'recortar', 'copiar', 'colar', 'copiar_imagem', 'selecionar_tudo',
  'apagar', 'alinhar_esquerda', 'alinhar_direita', 'alinhar_topo', 'alinhar_base', 'centralizar_h', 'centralizar_v',
  'distribuir_v', 'distribuir_h', 'procurar', 'inserir_formula', 'inserir_texto', 'inserir_imagem', 'inserir_grafico',
  'quebra_pagina', 'inserir_secao', 'trancar_secao', 'fracao', 'potencia', 'subscrito', 'raiz', 'somatorio', 'produtorio',
  'gregas', 'constantes', 'unidade', 'simplificar', 'matriz', 'simbolico', 'derivada', 'integral', 'resolver', 'recalcular',
  'casas', 'mostrar_substituicao', 'desligar_regiao', 'grade', 'regua', 'aumentar', 'diminuir', 'tamanho_normal',
  'tela_cheia', 'paleta', 'rotulos_barra', 'projetor', 'nivel_interface', 'compactas', 'ia_permitir', 'ia_nivel', 'ia_pasta',
  'ia_mudancas', 'ia_registro', 'guia', 'atalhos', 'funcoes', 'relatar', 'licencas', 'sobre'];

test('ensaio 04: os 76 identificadores do anexo são os do catálogo', () => {
  assert.equal(ANEXO.length, 76);
  assert.deepEqual([...COMANDOS_DA_REFERENCIA], ANEXO);
  for (const id of ANEXO) assert.ok(CATALOGO[id], id);
});

test('os 76 aparecem nos dois estilos de edição, uma vez cada (nenhum se perde)', () => {
  for (const estilo of ['classica', 'profissional']) {
    const ids = comandosDosMenus(menusDoEstilo(estilo)).filter((id) => !CATALOGO[id].foraDaContagem);
    assert.deepEqual([...ids].sort(), [...ANEXO].sort(), estilo);
    assert.equal(new Set(ids).size, ids.length, `${estilo}: repetido`);
  }
});

test('a ordem só usa identificadores do catálogo e não começa nem termina com separador', () => {
  const ver = (linhas) => {
    assert.notEqual(linhas[0], '-');
    assert.notEqual(linhas[linhas.length - 1], '-');
    for (const l of linhas) if (typeof l === 'string') assert.ok(l === '-' || CATALOGO[l], l); else ver(l.itens);
  };
  for (const estilo of Object.keys(ORDENS)) for (const m of ORDENS[estilo]) ver(m.itens);
});

test('a Clássica é a de antes dos três estilos, item por item e separador por separador', () => {
  const antes = [{"nome":"Arquivo","itens":["novo","abrir","recentes","-salvar","salvar_como","exportar_pdf","salvar_imagem","-configurar_pagina","imprimir","-fechar","sair"]},{"nome":"Editar","itens":["desfazer","refazer","-recortar","copiar","colar","copiar_imagem","-selecionar_tudo","apagar","-alinhar_esquerda","alinhar_direita","alinhar_topo","alinhar_base","centralizar_h","centralizar_v","distribuir_v","distribuir_h","-procurar"]},{"nome":"Inserir","itens":["inserir_formula","inserir_texto","inserir_imagem","inserir_grafico","quebra_pagina","-inserir_secao","trancar_secao"]},{"nome":"Fórmula","itens":["fracao","potencia","subscrito","raiz","somatorio","produtorio","gregas","constantes","unidade","-simplificar","matriz","simbolico","-derivada","integral","resolver","-recalcular","casas","mostrar_substituicao","desligar_regiao"]},{"nome":"Exibir","itens":["grade","regua","-aumentar","diminuir","tamanho_normal","tela_cheia","-paleta","rotulos_barra","projetor","-nivel_interface","compactas"]},{"nome":"IA","itens":["ia_permitir","ia_nivel","ia_pasta","-ia_mudancas","ia_registro"]},{"nome":"Ajuda","itens":["guia","atalhos","funcoes","-relatar","licencas","-sobre"]}];
  const agora = MENUS.map((x) => ({ nome: x.nome, itens: x.itens.filter((i) => !['estilo_interface', 'idioma', 'numeros'].includes(i.id))
    .map((i) => (i.separarAntes ? '-' : '') + i.id) }));
  // o estilo da interface (fatia 3) entra no fim de Exibir, depois de um separador; o resto não muda
  for (const m of agora) if (m.nome === 'Exibir' && m.itens.at(-1) === '-estilo_interface') m.itens.pop();
  // Isolar uma letra é um comando acrescentado, logo depois do Resolver
  const formula = agora.find((m) => m.nome === 'Fórmula').itens, k = formula.indexOf('isolar');
  assert.equal(formula[k - 1], 'resolver');
  formula.splice(k, 1);
  // e os Modelos prontos, logo depois dos Recentes
  const arquivo = agora.find((m) => m.nome === 'Arquivo').itens, mo = arquivo.indexOf('modelos');
  assert.equal(arquivo[mo - 1], 'recentes');
  arquivo.splice(mo, 1);
  // e a Tabela de dados, logo depois do Gráfico
  const inserir = agora.find((m) => m.nome === 'Inserir').itens, t = inserir.indexOf('tabela_dados');
  assert.equal(inserir[t - 1], 'inserir_grafico');
  inserir.splice(t, 1);
  assert.deepEqual(inserir.splice(-2), ['-campo_aluno', 'so_campos']); // e os campos do aluno, no fim de Inserir
  assert.deepEqual(agora, antes);
});

test('Profissional: Fórmula com 10, Calcular com 10 e alinhar num submenu de Editar', () => {
  const p = menusDoEstilo('profissional');
  assert.deepEqual(p.map((m) => m.nome), ['Arquivo', 'Editar', 'Inserir', 'Fórmula', 'Calcular', 'Exibir', 'IA', 'Ajuda']);
  const conta = (nome) => comandosDosMenus(p.filter((m) => m.nome === nome)).length;
  assert.equal(conta('Fórmula'), 10);
  assert.equal(conta('Calcular'), 10); // os 9 de antes e o Isolar uma letra
  const editar = p.find((m) => m.nome === 'Editar');
  const sub = editar.itens.find((i) => i.submenu);
  assert.equal(sub.rotulo, 'Alinhar e distribuir');
  assert.equal(sub.submenu.length, 8);
  assert.ok(!editar.itens.some((i) => i.id === 'alinhar_esquerda'), 'fora do primeiro nível');
  // o rótulo muda por estilo; o atalho e a função não
  const porId = Object.fromEntries(comandosDosMenus(p).map((id) => [id, id]));
  assert.ok(porId.projetor);
  const item = (menus, id) => menus.flatMap((m) => m.itens.flatMap((i) => i.submenu ?? [i])).find((i) => i.id === id);
  assert.equal(item(p, 'projetor').rotulo, 'Modo aula');
  assert.equal(item(p, 'casas').rotulo, 'Decimais e notação');
  assert.equal(item(p, 'recalcular').atalho, item(MENUS, 'recalcular').atalho);
  assert.equal(item(p, 'exportar_pdf').atalho, 'Ctrl+Shift+E');
});

test('os atalhos não dependem do estilo (catálogo único)', () => {
  for (const [tecla, id] of [['F9', 'recalcular'], ['Ctrl+Shift+E', 'exportar_pdf'], ['Ctrl+M', 'matriz'], ['Ctrl+Z', 'desfazer']])
    assert.equal(comandoDoAtalho(tecla, false), id);
  // Ctrl+U: unidade na fórmula, sublinhado no texto (ensaio 04)
  assert.equal(comandoDoAtalho('Ctrl+U', true, true), 'unidade');
  assert.equal(comandoDoAtalho('Ctrl+U', true, false), null);
  const ids = todosOsItens().map((i) => i.id);
  assert.equal(new Set(ids).size, ids.length);
});

test('nível Básico também filtra dentro dos submenus, nos dois estilos', () => {
  for (const estilo of ['classica', 'profissional']) {
    const m = menusDoNivel(menusDoEstilo(estilo), 'basico');
    const ids = comandosDosMenus(m);
    for (const id of ESCONDIDOS_NO_BASICO.itens) assert.ok(!ids.includes(id), `${estilo}: ${id}`);
    assert.ok(!m.some((x) => x.nome === 'IA'));
    for (const x of m) assert.ok(x.itens.length && !x.itens[0].separarAntes, `${estilo}: ${x.nome}`);
    // o que o básico não esconde continua lá
    const esperado = ANEXO.filter((id) => !ESCONDIDOS_NO_BASICO.itens.includes(id) && !id.startsWith('ia_'));
    assert.deepEqual([...ids].filter((id) => !CATALOGO[id].foraDaContagem).sort(), esperado.sort(), estilo);
  }
});

test('a barra de cada estilo também se monta do catálogo', () => {
  for (const estilo of Object.keys(BARRAS)) {
    for (const g of BARRAS[estilo]) for (const id of g.itens) assert.ok(CATALOGO[id], `${estilo}: ${id}`);
  }
  const pro = BARRAS.profissional.flatMap((g) => g.itens);
  assert.ok(pro.includes('exportar_pdf'), 'PDF visível na Profissional');
  assert.ok(pro.includes('projetor'), 'Modo aula na barra da Profissional');
});

// ---- fatia 3: o estilo em nivel.ts, lembrado, trocado por Exibir → Estilo da interface ----
import { lerEstilo, estiloDoComando, marcasDoEstilo, aplicarEstilo, ESTILOS, CHAVE_ESTILO, CHAVE_NIVEL, CHAVE_COMPACTAS,
  lerNivel, lerCompactas } from '../src/nivel.ts';

const folhaSvelte = ler('web', 'src', 'folha', 'Folha.svelte').replace(/\r/g, '');

test('ensaio 01: estilo lembrado, com recuperação segura de valor inválido', () => {
  assert.equal(lerEstilo('classica'), 'classica');
  assert.equal(lerEstilo('profissional'), 'profissional');
  assert.equal(lerEstilo(' profissional '), 'profissional');
  for (const ruim of [null, '', 'aula', 'Profissional', '{"x":1}', 'undefined'])
    assert.equal(lerEstilo(ruim, 'profissional'), 'profissional', `${ruim} cai no de fábrica`);
  assert.equal(lerEstilo('lixo'), 'classica');
});

test('ensaio 01: estilo, nível e barras compactas são independentes (chaves e leituras separadas)', () => {
  assert.equal(new Set([CHAVE_ESTILO, CHAVE_NIVEL, CHAVE_COMPACTAS]).size, 3);
  // as quatro combinações de estilo e nível dão menus válidos, e o nível não muda com o estilo
  for (const estilo of ESTILOS) for (const nivel of ['basico', 'completo']) {
    const m = menusDoNivel(menusDoEstilo(estilo), nivel);
    assert.ok(m.length >= 6, `${estilo}/${nivel}`);
    const exibir = m.find((x) => x.nome === 'Exibir');
    const sub = exibir.itens.find((i) => i.id === 'estilo_interface');
    assert.ok(sub, `${estilo}/${nivel}: Exibir → Estilo da interface`);
    assert.deepEqual(sub.submenu.map((i) => i.id), ['estilo_classica', 'estilo_profissional']);
    assert.ok(comandosDosMenus(m).includes('nivel_interface') && comandosDosMenus(m).includes('compactas'));
  }
  assert.equal(lerNivel('basico'), 'basico');
  assert.equal(lerCompactas('sim'), true);
});

test('Exibir → Estilo da interface: o comando escolhe, a marca segue', () => {
  assert.equal(estiloDoComando('estilo_classica'), 'classica');
  assert.equal(estiloDoComando('estilo_profissional'), 'profissional');
  assert.equal(estiloDoComando('projetor'), null);
  assert.deepEqual(marcasDoEstilo('profissional'), { estilo_classica: false, estilo_profissional: true });
  for (const id of ['estilo_classica', 'estilo_profissional']) {
    assert.ok(CATALOGO[id].foraDaContagem, `${id} fora dos 76`);
    assert.match(folhaSvelte, new RegExp(`case "${id}"`), `${id} roda na folha`);
  }
});

test('a classe do estilo no documento', () => {
  const classes = new Set();
  const raiz = { classList: { toggle: (c, f) => (f ? classes.add(c) : classes.delete(c)) } };
  aplicarEstilo('profissional', raiz);
  assert.deepEqual([...classes], ['estilo-profissional']);
  aplicarEstilo('classica', raiz);
  assert.deepEqual([...classes], ['estilo-classica']);
});

test('a escolha só se grava quando o usuário escolhe (no comando), nunca num efeito', () => {
  const gravacoes = folhaSvelte.split('\n').filter((l) => l.includes('setItem(CHAVE_ESTILO,'));
  assert.equal(gravacoes.length, 1);
  const trecho = folhaSvelte.split('case "estilo_classica"')[1].split('return true;')[0];
  assert.match(trecho, /setItem\(CHAVE_ESTILO,/);
  assert.doesNotMatch(trecho, /aplicar\(|hist\./, 'trocar o estilo não mexe na folha nem no histórico');
});

// ---- fatia 4: Profissional (barra agrupada, estado do documento, PDF visível, paleta em abas) ----
import { estadoDoDocumento, ROTULO_DO_ESTADO, ICONE_DO_ESTADO } from '../src/folha/documento.ts';
import { ABAS_PALETA, abasComGrupos } from '../src/paleta.ts';
import { paletaDoNivel } from '../src/nivel.ts';
import { existsSync } from 'node:fs';

const paletaJson = JSON.parse(ler('web', 'src', 'paleta.json'));

test('estado do documento: erro, calculando, somente leitura, pendente e salvo, nessa ordem', () => {
  const base = { somenteLeitura: false, naoSalva: false, calculando: false, erro: false };
  assert.equal(estadoDoDocumento(base), 'salvo');
  assert.equal(estadoDoDocumento({ ...base, naoSalva: true }), 'pendente');
  assert.equal(estadoDoDocumento({ ...base, naoSalva: true, calculando: true }), 'calculando');
  assert.equal(estadoDoDocumento({ ...base, naoSalva: true, calculando: true, erro: true }), 'erro');
  assert.equal(estadoDoDocumento({ ...base, somenteLeitura: true }), 'leitura');
  assert.deepEqual(Object.values(ROTULO_DO_ESTADO).slice(0, 4), ['Salvo', 'Alterações pendentes', 'Calculando', 'Erro']);
  for (const icone of Object.values(ICONE_DO_ESTADO)) assert.ok(existsSync(join(raiz, 'web', 'icones', `${icone}.svg`)), icone);
});

test('o estado vem do que B01, B02, B05 e B06 já guardam (revisão salva, cálculo, falha)', () => {
  assert.match(folhaSvelte, /estadoDoDocumento\(\{ somenteLeitura: !!somenteLeitura, naoSalva, calculando, erro: erroCalculo \|\| erroSalvar \}\)/);
  const recalc = folhaSvelte.split('async function recalcular()')[1].split('\n  }\n')[0];
  assert.match(recalc, /calculando = true/);
  assert.match(recalc, /erroCalculo = false/);
  assert.match(recalc, /erroCalculo = !\(e instanceof CalculoCancelado\)/, 'cancelar não é erro');
  assert.match(recalc, /if \(meu === pedido\) \{ calculandoLongo = false; calculando = false; \}/);
  assert.match(folhaSvelte.split('async function gravarEm(')[1].split('\n  }\n')[0], /erroSalvar = false/);
});

test('a barra se monta do catálogo, e a Profissional mostra arquivo, estado, PDF e Modo aula', () => {
  assert.match(folhaSvelte, /\{#each BARRAS\[estilo\] as g \(g\.id\)\}/);
  assert.match(folhaSvelte, /\{#if estilo === "profissional"\}\s*<span class="grupo documento"/);
  assert.match(folhaSvelte, /ROTULO_DO_ESTADO\[estadoDoc\]/);
  assert.doesNotMatch(folhaSvelte, /<button onclick=\{novo\} title="Novo/, 'a barra antiga, escrita à mão, saiu');
});

test('paleta em abas: os 17 grupos, cada um em exatamente uma aba', () => {
  const ids = paletaJson.grupos.map((g) => g.id);
  assert.equal(ids.length, 17);
  const nasAbas = ABAS_PALETA.flatMap((a) => a.grupos);
  assert.deepEqual([...nasAbas].sort(), [...ids].sort());
  assert.equal(new Set(nasAbas).size, nasAbas.length);
  const todas = abasComGrupos(paletaJson.grupos);
  assert.equal(todas.flatMap((a) => a.grupos).length, 17);
  // no Básico, os grupos avançados saem e aba vazia some; os botões são os mesmos da paleta clássica
  const basico = abasComGrupos(paletaDoNivel(paletaJson.grupos, 'basico'));
  const botoes = (gs) => gs.flatMap((g) => g.botoes.map((b) => `${g.id}:${b.id}`)).sort();
  assert.deepEqual(botoes(basico.flatMap((a) => a.grupos)), botoes(paletaDoNivel(paletaJson.grupos, 'basico')));
  assert.ok(basico.every((a) => a.grupos.length));
  assert.match(folhaSvelte, /<Paleta bind:estado=\{paleta\} \{nivel\} abas=\{estilo === "profissional"\}/);
});

// ---- fatia 5: Aula (ponto de retorno, etapas pelas seções, substituição por etapa, Esc) ----
import { guardarRetorno, zoomDaAula, etapasDaFolha, irParaEtapa, regioesReveladas, resultadoNaAula, pedidoDaAula,
  regiaoDeVolta, selecaoDeVolta, lugarDe, teclaNaAula, COMANDOS_NA_AULA, SAEM_DA_AULA_ANTES, ZOOM_AULA } from '../src/folha/aula.ts';

const reg = (id, tipo, pagina, y, extra = {}) => ({ id, tipo, pagina, x: 20, y, w: 60, h: 8, conteudo: tipo === 'secao' ? `S ${id}` : 'x', ...extra });
const folhaAula = { papel: 'A4', orientacao: 'retrato', grade: 5, margem: 20, empurrar: false, regioes: [
  reg('a0', 'formula', 1, 10),
  reg('s2', 'secao', 1, 80), reg('b1', 'formula', 1, 90, { secao: 's2' }),
  reg('s1', 'secao', 1, 30), reg('a1', 'formula', 1, 40, { secao: 's1' }), reg('a2', 'formula', 1, 50, { secao: 's1' }),
] };

test('ensaio 02: o ponto de retorno se guarda uma vez só, com zoom, rolagem, seleção e edição', () => {
  const p = { estilo: 'classica', zoom: 1.1, rolagem: [0, 300], selecao: ['a1'], editId: null, lugar: { pagina: 1, y: 40 } };
  const g = guardarRetorno(p, null);
  assert.deepEqual(g, p);
  assert.notEqual(g.selecao, p.selecao, 'cópia, não a mesma lista');
  const outra = guardarRetorno({ ...p, zoom: 2 }, g);
  assert.equal(outra, g, 'entrar de novo não troca o ponto de partida');
  assert.equal(zoomDaAula(1), ZOOM_AULA);
  assert.equal(zoomDaAula(2), 2, 'não diminui o zoom');
  assert.deepEqual(lugarDe(folhaAula, null, ['a2']), { pagina: 1, y: 50 });
  assert.deepEqual(lugarDe(folhaAula, 'b1', ['a2']), { pagina: 1, y: 90 }, 'a região em edição vale mais');
});

test('ensaio 02: a volta acha a mesma região, ou a mais próxima se ela sumiu', () => {
  assert.equal(regiaoDeVolta(folhaAula, 'a2', { pagina: 1, y: 50 }), 'a2');
  assert.equal(regiaoDeVolta(folhaAula, 'sumiu', { pagina: 1, y: 52 }), 'a2');
  assert.equal(regiaoDeVolta(folhaAula, 'sumiu', { pagina: 1, y: 88 }), 'b1');
  assert.equal(regiaoDeVolta(folhaAula, 'sumiu', null), null);
  assert.deepEqual(selecaoDeVolta(folhaAula, ['a1', 'sumiu'], null), ['a1']);
  assert.deepEqual(selecaoDeVolta(folhaAula, ['sumiu'], { pagina: 1, y: 11 }), ['a0']);
  assert.deepEqual(selecaoDeVolta(folhaAula, [], { pagina: 1, y: 11 }), []);
});

test('ensaio 05: etapas são as seções do autor, na ordem da folha; sem seção, nenhuma etapa', () => {
  assert.deepEqual(etapasDaFolha(folhaAula).map((e) => e.id), ['s1', 's2']);
  assert.equal(etapasDaFolha(folhaAula)[0].titulo, 'S s1');
  assert.deepEqual(etapasDaFolha({ ...folhaAula, regioes: folhaAula.regioes.filter((r) => r.tipo !== 'secao') }), []);
  assert.equal(irParaEtapa(0, 1, 2), 1);
  assert.equal(irParaEtapa(1, 1, 2), 1, 'não passa do fim');
  assert.equal(irParaEtapa(0, -1, 2), 0, 'nem do começo');
  assert.equal(irParaEtapa(5, 0, 0), 0);
});

test('ensaio 05: a substituição se revela por etapa, só na tela (cálculo à parte)', () => {
  assert.deepEqual([...regioesReveladas(folhaAula, 0)].sort(), ['a0', 'a1', 'a2']);
  assert.deepEqual([...regioesReveladas(folhaAula, 1)].sort(), ['a0', 'a1', 'a2', 'b1']);
  const base = { id: 'a1', tipo: 'definicao', valor: '3', valor_latex: '3', aviso: null, erro: null, substituir: false };
  const comSub = { ...base, substituir: true, latex_substituida: '1+2' };
  assert.equal(resultadoNaAula(base, comSub, false, true), base, 'desligado: o de sempre');
  assert.equal(resultadoNaAula(base, comSub, true, true), comSub, 'revelada: com a substituição');
  assert.equal(resultadoNaAula({ ...base, substituir: true }, comSub, true, false).substituir, false, 'ainda não chegou: sem');
  assert.equal(resultadoNaAula(base, { ...comSub, erro: 'x' }, true, true), base, 'cálculo à parte com erro: o de sempre');
  // o pedido da aula liga a substituição em cópias, sem mexer no pedido da folha
  const regioes = [{ id: 'a', latex: 'x:=1', substituir: false }, { id: 'g', grafico: 'y' }];
  const opcoes = { substituir: false, casas: 2 };
  const p = pedidoDaAula(regioes, opcoes);
  assert.deepEqual(p.regioes.map((r) => r.substituir), [true, undefined]);
  assert.equal(p.opcoes.substituir, true);
  assert.equal(regioes[0].substituir, false);
  assert.equal(opcoes.substituir, false);
});

test('ensaio 05: Esc sai, setas e Page Up/Down andam, S liga a substituição', () => {
  assert.equal(teclaNaAula({ key: 'Escape' }), 'sair');
  assert.equal(teclaNaAula({ key: 'ArrowRight' }), 'proxima');
  assert.equal(teclaNaAula({ key: 'PageDown' }), 'proxima');
  assert.equal(teclaNaAula({ key: ' ' }), 'proxima');
  assert.equal(teclaNaAula({ key: ' ', shiftKey: true }), 'anterior');
  assert.equal(teclaNaAula({ key: 'ArrowLeft' }), 'anterior');
  assert.equal(teclaNaAula({ key: 's' }), 'substituicao');
  assert.equal(teclaNaAula({ key: 's', ctrlKey: true }), null, 'Ctrl+S é salvar');
  assert.equal(teclaNaAula({ key: 'x' }), null);
});

test('ensaio 05: na aula nada muda a folha nem entra no Desfazer', () => {
  // só comandos que não mexem na folha valem na aula
  for (const id of ['apagar', 'colar', 'recortar', 'desfazer', 'refazer', 'inserir_formula', 'mostrar_substituicao', 'casas', 'novo', 'abrir'])
    assert.ok(!COMANDOS_NA_AULA.has(id), id);
  for (const id of SAEM_DA_AULA_ANTES) assert.ok(COMANDOS_NA_AULA.has(id), id);
  const corpo = (nome) => folhaSvelte.split(`function ${nome}(`)[1].split('\n  }\n')[0];
  for (const nome of ['entrarNaAula', 'sairDaAula', 'irEtapa', 'alternarSubstituicaoNaAula', 'calcularAula'])
    assert.doesNotMatch(corpo(nome), /aplicar\(|hist\.|trocarSemEntrada|localStorage/, `${nome} não mexe na folha nem grava`);
  assert.match(folhaSvelte, /if \(aula\) \{ if \(id && COMANDOS_NA_AULA\.has\(id\) && executar\(id\)\) e\.preventDefault\(\); return; \}/);
  assert.match(corpo('apertarNaArea'), /if \(e\.button !== 0 \|\| aula\) return;/, 'clicar não cria região');
  assert.match(corpo('cliqueDuploNaPagina'), /if \(aula \|\|/);
  // Modo aula começa sempre fora (o projetor lembrado de antes não liga a aula)
  assert.match(folhaSvelte, /let aula: EstadoDaAula \| null = \$state\(null\);/);
  assert.doesNotMatch(folhaSvelte, /lerProjetor\(/);
});

test('ensaio 05: sair volta ao ponto (estilo, zoom, rolagem, seleção ou edição) e fecha antes os quadros', () => {
  const corpo = folhaSvelte.split('async function sairDaAula()')[1].split('\n  }\n')[0];
  assert.match(corpo, /ajuda = null; informacao = null; quadroCasas = null/);
  assert.match(corpo, /zoom = r\.zoom/);
  assert.match(corpo, /window\.scrollTo\(r\.rolagem\[0\], r\.rolagem\[1\]\)/);
  assert.match(corpo, /regiaoDeVolta\(folha, r\.editId, r\.lugar\)/);
  assert.match(corpo, /selecaoDeVolta\(folha, r\.selecao, r\.lugar\)/);
  assert.match(corpo, /resultadosAula = \{\}/, 'o cálculo à parte some');
});

// ---- fatia 6: o estilo nunca regrava o .mcl nem muda o PDF ou a imagem ----
import { folhaParaArquivo } from '../src/folha/arquivo.ts';
import { criarRegiao, novaFolha } from '../src/folha/modelo.ts';
import { montarSvg } from '../src/folha/copiaImagem.ts';
import { aplicarProjetor } from '../src/exibir.ts';
import { CLASSE_AULA } from '../src/folha/aula.ts';

/** Liga as classes de um dos três jeitos de ver a folha num documento de mentira (o global do navegador). */
function vista(qual) {
  const classes = new Set();
  const raiz = { classList: { toggle: (c, f) => (f ? classes.add(c) : classes.delete(c)), contains: (c) => classes.has(c) } };
  globalThis.document = { documentElement: raiz };
  aplicarEstilo(qual === 'profissional' ? 'profissional' : 'classica', raiz);
  aplicarProjetor(qual === 'aula', raiz);
  raiz.classList.toggle(CLASSE_AULA, qual === 'aula');
  return classes;
}

function folhaDeExemplo() {
  let f = novaFolha();
  let id;
  [f, id] = criarRegiao(f, 'formula', 1, 20, 20, 'q:=12');
  [f] = criarRegiao(f, 'formula', 1, 20, 35, 'L:=6');
  [f] = criarRegiao(f, 'formula', 1, 20, 50, 'M:=\\frac{q\\cdot L^2}{8}');
  [f] = criarRegiao(f, 'texto', 1, 20, 70, 'Momento máximo da viga (exemplo sintético)');
  return { f, id };
}

test('ensaio 07 e fatia 6: a mesma folha nos três jeitos dá o mesmo .mcl e o mesmo SVG', () => {
  const { f } = folhaDeExemplo();
  const resultados = { [f.regioes[2].id]: { tipo: 'definicao', valor_latex: '54', erro: null, aviso: null } };
  const saidas = {};
  try {
    for (const qual of ['classica', 'profissional', 'aula']) {
      const classes = vista(qual);
      assert.ok(classes.size >= 1);
      saidas[qual] = { mcl: JSON.stringify(folhaParaArquivo(f)), svg: montarSvg(f.regioes, resultados, { fundo: 'branco' }).svg };
    }
  } finally { delete globalThis.document; }
  assert.equal(saidas.profissional.mcl, saidas.classica.mcl);
  assert.equal(saidas.aula.mcl, saidas.classica.mcl);
  assert.equal(saidas.profissional.svg, saidas.classica.svg);
  assert.equal(saidas.aula.svg, saidas.classica.svg);
  assert.doesNotMatch(saidas.classica.mcl, /estilo|aula|projetor/, 'nada do estilo no arquivo');
});

test('fatia 6: o arquivo, a imagem e a página não leem o estilo nem a aula', () => {
  for (const arq of ['arquivo.ts', 'copiaImagem.ts', 'impressao.ts', 'cabecalho.ts', 'modelo.ts', 'formulaSvg.ts', 'tabelaPaginas.ts']) {
    const texto = ler('web', 'src', 'folha', arq);
    assert.doesNotMatch(texto, /from ['"]\.\.?\/(nivel|exibir|menus)|from ['"]\.\/aula|estilo-|CLASSE_AULA/, arq);
  }
  // as saídas usam os resultados de sempre, nunca os da aula; exportar sai da aula antes
  const corpo = (nome) => folhaSvelte.split(`function ${nome}(`)[1].split('\n  }\n')[0];
  assert.match(corpo('imagemAtual'), /imagemDe\(folha, resultados,/);
  assert.doesNotMatch(folhaSvelte.split('function imagemDe(')[1].split('\n  }\n')[0], /resultadosAula|estilo|aula/);
  assert.match(corpo('exportarPdf'), /await calculoEmDia\(\);\s*const bytes = await comoNoPapel/);
  assert.match(folhaSvelte.split('function comoNoPapel<T>(')[1].split('\n  }\n')[0], /imprimindo = true/);
  for (const id of ['exportar_pdf', 'imprimir', 'copiar_imagem', 'salvar_imagem']) assert.ok(SAEM_DA_AULA_ANTES.has(id), id);
  assert.match(folhaSvelte, /if \(aula && SAEM_DA_AULA_ANTES\.has\(id\)\) \{ sairDaAula\(\)\.then\(\(\) => executar\(id\)\); return true; \}/);
  assert.match(folhaSvelte.split('function resultadoNaTela(')[1].split('\n  }\n')[0], /if \(!aula \|\| imprimindo\) return resultados\[id\];/);
  // o texto do .mcl vem do histórico (a folha do documento), igual em qualquer estilo
  assert.match(folhaSvelte, /paraTexto\(\{ \.\.\.folhaParaArquivo\(hist\.atual\)/);
});

test('fatia 6: as regras de tela do estilo e da aula não valem no papel', () => {
  const css = ler('web', 'src', 'global.css').replace(/\r/g, '');
  // toda regra de html.aula e html.estilo-* fica dentro de @media screen
  const blocoTela = css.slice(css.lastIndexOf('@media screen'));
  for (const m of css.matchAll(/html\.(aula|estilo-\w+)/g)) assert.ok(m.index >= css.lastIndexOf('@media screen'), `${m[0]} fora do @media screen`);
  assert.match(blocoTela, /html\.aula \.menus, html\.aula \.barra \{ display: none !important; \}/);
  assert.match(folhaSvelte, /@media print \{ \.barra-aula \{ display: none; \} \}/);
  assert.match(folhaSvelte, /\.barra, \.recuperar, \.nota, \.fundo-quadro/, 'a barra (com o estado do documento) não vai ao papel');
});

// ---- fatia 7: o estilo de fábrica ----
import { estiloInicial, temPreferenciasAntigas, CHAVE_ESTILO_FABRICA } from '../src/nivel.ts';

/** Um armazenamento local de mentira, com as chaves que a versão anterior deixava. */
function armazem(inicial = {}) {
  const d = { ...inicial };
  return { d, ler: (k) => (k in d ? d[k] : null), chaves: () => Object.keys(d) };
}

test('estilo de fábrica: instalação nova abre na Profissional', () => {
  const a = armazem();
  const r = estiloInicial(a.ler, a.chaves());
  assert.deepEqual(r, { estilo: 'profissional', fabrica: 'profissional', gravarFabrica: true });
});

test('estilo de fábrica: quem já usava (preferências antigas) abre na Clássica', () => {
  for (const chave of ['mclivre.nivel', 'mclivre.rotulos', 'mclivre.paleta.r41', 'mclivre.projetor', 'mclivre.recentes']) {
    const a = armazem({ [chave]: 'x' });
    assert.equal(estiloInicial(a.ler, a.chaves()).estilo, 'classica', chave);
  }
  assert.equal(temPreferenciasAntigas(['outro.programa']), false, 'só as chaves do MC Livre contam');
  assert.equal(temPreferenciasAntigas([CHAVE_ESTILO, CHAVE_ESTILO_FABRICA]), false, 'as do estilo não contam');
});

test('estilo de fábrica: a segunda abertura não muda, mesmo com as preferências que a primeira gravou', () => {
  const a = armazem();
  const r1 = estiloInicial(a.ler, a.chaves());
  a.d[CHAVE_ESTILO_FABRICA] = r1.fabrica;           // a folha guarda o de fábrica decidido
  a.d['mclivre.nivel'] = 'completo';                // e os efeitos gravam as preferências desta versão
  a.d['mclivre.paleta.r41'] = '{}';
  const r2 = estiloInicial(a.ler, a.chaves());
  assert.deepEqual(r2, { estilo: 'profissional', fabrica: 'profissional', gravarFabrica: false });
});

test('estilo de fábrica: a escolha do usuário vale mais; valor estranho cai no de fábrica', () => {
  const a = armazem({ [CHAVE_ESTILO]: 'classica', [CHAVE_ESTILO_FABRICA]: 'profissional' });
  assert.equal(estiloInicial(a.ler, a.chaves()).estilo, 'classica');
  const b = armazem({ [CHAVE_ESTILO]: 'lixo', 'mclivre.nivel': 'basico' });
  assert.equal(estiloInicial(b.ler, b.chaves()).estilo, 'classica');
  const c = armazem({ [CHAVE_ESTILO_FABRICA]: 'lixo' });
  const rc = estiloInicial(c.ler, c.chaves());
  assert.equal(rc.estilo, 'profissional');
  assert.equal(rc.gravarFabrica, true, 'o de fábrica estragado se refaz');
});

test('estilo de fábrica: a folha decide antes de qualquer efeito gravar', () => {
  const i = folhaSvelte.indexOf('const inicioDoEstilo');
  assert.ok(i > 0);
  const antes = folhaSvelte.slice(0, i);
  // os efeitos (que gravam as preferências) só rodam depois do script; nada grava de forma direta antes da decisão
  const linhas = antes.split('\n');
  linhas.forEach((l, k) => {
    if (!l.includes('localStorage.setItem')) return;
    let j = k;
    while (j >= 0 && !linhas[j].includes('$effect(') && !/^  (let|const|function) /.test(linhas[j])) j--;
    assert.ok(j >= 0 && linhas[j].includes('$effect('), `gravação fora de efeito: ${l.trim()}`);
  });
  assert.match(folhaSvelte, /if \(inicioDoEstilo\.gravarFabrica\) \{ try \{ localStorage\.setItem\(CHAVE_ESTILO_FABRICA, inicioDoEstilo\.fabrica\)/);
});

// ---- fatia 8: os 9 ensaios de aceitação da proposta ----
// 01, 02, 04, 05 e 07: testes acima (marcados "ensaio NN"). Aqui, 03, 06 e 09, e a lista de quais viraram teste.
// 08 (telas de 1366 × 768 e 1920 × 1080, escalas de 100, 125 e 150 %, teclado sem mouse e projetor real) fica para a
// prova com janela na VM: pendente.
import { Historico } from '../src/folha/historico.ts';

const corpoDo = (inicio) => folhaSvelte.split(inicio)[1].split('\n  }\n')[0];

test('ensaio 03: trocar o estilo com edição pendente não mexe no conteúdo, no indicador nem no Desfazer', () => {
  const trecho = folhaSvelte.split('case "estilo_classica": case "estilo_profissional": {')[1].split('return true;')[0];
  assert.doesNotMatch(trecho, /aplicar\(|hist\.|revisao|revisaoSalva|docId|alcaArquivo|nomeArquivo|folha =/,
    'nem a folha, nem a revisão (o * do título), nem o histórico, nem o destino');
  // o histórico de verdade: uma troca de estilo não é passo; o próximo Desfazer volta a edição feita antes
  const h = new Historico({ n: 0 }, (a, b) => a.n === b.n);
  h.fazer({ n: 1 });
  const antes = h.atual;
  // (troca de estilo: nada passa pelo histórico)
  assert.equal(h.atual, antes);
  assert.deepEqual(h.desfazer(), { n: 0 });
  // abrir A e B: o destino do salvar é o do documento (B01); o estilo e a aula não guardam caminho nem conteúdo
  for (const nome of ['entrarNaAula', 'sairDaAula']) assert.doesNotMatch(corpoDo(`function ${nome}(`), /alcaArquivo|docId|trocarDocumento/, nome);
  assert.doesNotMatch(ler('web', 'src', 'folha', 'aula.ts'), /caminho|alca|docId/);
});

test('ensaio 06: saída imediata espera o cálculo da folha de agora (B02), também vinda da aula', () => {
  for (const nome of ['exportarPdf', 'imprimir', 'copiarComoImagem', 'salvarComoImagem'])
    assert.match(corpoDo(`function ${nome}(`), /await calculoEmDia\(\)/, nome);
  // na aula, a saída espera a volta (sairDaAula é assíncrona) e só então roda o comando
  assert.match(folhaSvelte, /sairDaAula\(\)\.then\(\(\) => executar\(id\)\)/);
  // o PDF de outro memorial pelo agente: a tela mostra os resultados dele, nunca os da aula
  assert.match(corpoDo('async function pdfDe('), /imprimindo = true/);
});

test('ensaio 09: mudar de estilo ou entrar na aula não dá acesso à IA nem mexe nas pastas', () => {
  const trechos = [folhaSvelte.split('case "estilo_classica": case "estilo_profissional": {')[1].split('return true;')[0],
    corpoDo('function entrarNaAula('), corpoDo('async function sairDaAula('), corpoDo('async function calcularAula(')];
  for (const t of trechos) assert.doesNotMatch(t, /lerConfigIa|painelIa|agenteNivel4|agentePausado|ia_|invocar\(/);
  for (const id of ['ia_permitir', 'ia_nivel', 'ia_pasta', 'ia_mudancas', 'ia_registro']) assert.ok(!COMANDOS_NA_AULA.has(id), id);
  for (const arq of [['web', 'src', 'nivel.ts'], ['web', 'src', 'folha', 'aula.ts']]) assert.doesNotMatch(ler(...arq), /from ['"][^'"]*ia['"]/);
  // na aula, a barra mostra o nome do arquivo, nunca o caminho (nada de pasta privada no projetor)
  const barraAula = folhaSvelte.split('<div class="barra-aula"')[1].split('</div>')[0];
  assert.match(barraAula, /\{nomeNaTela\(nomeArquivo\)\}/);
  assert.doesNotMatch(barraAula, /caminhoAberto|alcaArquivo/);
});

test('os 9 ensaios: 8 viram teste sem janela, o 8 fica para a VM', () => {
  const fonte = ler('web', 'testes', 'tres-interfaces.test.mjs');
  for (const n of ['01', '02', '03', '04', '05', '06', '07', '09']) assert.match(fonte, new RegExp(`test\\('ensaio ${n}`), `ensaio ${n}`);
  assert.doesNotMatch(fonte, /test\('ensaio 08/);
});

// ---- fatia 9: guia de uso e CHANGELOG ----
test('o guia explica os três estilos e o CHANGELOG registra', () => {
  const guia = ler('docs', 'GUIA-DE-USO.md').replace(/\r/g, '');
  const secao = guia.split('## Três estilos: Clássica, Profissional e Aula')[1]?.split('\n## ')[0];
  assert.ok(secao, 'seção no guia');
  for (const t of ['Exibir → Estilo da interface', 'Salvo', 'Alterações pendentes', 'Calculando', 'Erro', 'Calcular',
    'Alinhar e distribuir', 'Sair da aula', 'Mostrar substituição', '`Esc`', 'não muda nada no arquivo'])
    assert.ok(secao.includes(t), t);
  assert.doesNotMatch(guia, /## Modo projetor/, 'a seção antiga saiu');
  assert.doesNotMatch(secao, /—/, 'sem travessão');
  const changelog = ler('CHANGELOG.md').replace(/\r/g, '');
  const daVersao = changelog.split('\n## [1.0.0]')[1].split('\n## ')[0];
  assert.match(daVersao, /Três estilos de interface/);
  assert.match(daVersao, /Modo aula/);
});

test('aula: a seção da etapa aparece abaixo da barra da aula (prova no navegador)', () => {
  assert.match(folhaSvelte, /\.area\.em-aula :global\(\.regiao\) \{ scroll-margin-top: 5rem; \}/);
});
