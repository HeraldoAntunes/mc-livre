// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// paleta de funções, sem janela. Que o motor calcula cada botão é conferido em
// motor/tests/test_paleta.py; aqui, a lista, os ícones, o menu e o estado guardado.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { lerEstado, alternarGrupo, dentroDaTela, porGrandeza, dicaDo, ESTADO_INICIAL, cabeAoLado, LARGURA_PALETA_MM, VAO_MM } from '../src/paleta.ts';
import { todosOsItens, comandoDoAtalho } from '../src/menus.ts';

const web = join(dirname(fileURLToPath(import.meta.url)), '..');
const PALETA = JSON.parse(readFileSync(join(web, 'src', 'paleta.json'), 'utf8'));
const botoes = PALETA.grupos.flatMap((g) => g.botoes);

test('grupos da 5.5 e botões completos', () => {
  assert.deepEqual(PALETA.grupos.map((g) => g.nome), ['Teclado', 'Operadores', 'Comparações e lógicos', 'Funções',
    'Gregas minúsculas', 'Gregas maiúsculas', 'Constantes', 'Unidades', 'Matrizes', 'Complexos', 'Faixas e ±∞', 'Sistemas',
    'Estatística', 'Simbólico', 'Texto', 'Programação', 'Gráficos']);
  for (const b of botoes) {
    if (b.emBreve) { assert.ok(b.id && b.rotulo && b.dica, JSON.stringify(b)); continue; }
    if (b.comando) { assert.ok(['constantes', 'inserir_grafico', 'inserir_grafico3d', 'matriz'].includes(b.comando)); continue; }
    assert.ok(b.id && b.rotulo && b.latex && b.exemplo, JSON.stringify(b));
    if (b.icone) assert.ok(existsSync(join(web, 'icones', `${b.icone}.svg`)), `falta o ícone ${b.icone}`);
    if (b.id !== 'menor') assert.doesNotMatch(b.latex, /<|script|http/i);
  }
  const ops = PALETA.grupos[1].botoes.map((b) => b.id);
  for (const o of ['fracao', 'potencia', 'raiz', 'subscrito', 'somatorio', 'produtorio', 'parenteses']) assert.ok(ops.includes(o), o);
  const fun = PALETA.grupos[3].botoes.map((b) => b.id);
  for (const f of ['sin', 'cos', 'tan', 'ln', 'log', 'exp', 'abs', 'mod']) assert.ok(fun.includes(f), f);
});

test('nada que o motor recusa: sem comparação solta nem ≈', () => {
  assert.ok(!botoes.some((b) => b.latex.includes('\\approx')));
  for (const b of PALETA.grupos.find((g) => g.id === 'comparacoes').botoes.filter((b) => !b.emBreve)) {
    assert.match(b.exemplo, /^\\operatorname\{se\}/);
  }
  // teclado numérico completo
  const tec = PALETA.grupos[0].botoes.map((b) => b.rotulo);
  for (const t of ['0', '1', '9', ',', ';', ':=', '=', '+', '−', '·', '(']) assert.ok(tec.includes(t), t);
});

test('Exibir → Paleta de funções, Ctrl+Shift+P, também dentro da fórmula', () => {
  const item = todosOsItens().find((i) => i.id === 'paleta');
  assert.equal(item.atalho, 'Ctrl+Shift+P');
  assert.equal(comandoDoAtalho('Ctrl+Shift+P', true), 'paleta');
});

test('estado guardado: lido com cuidado', () => {
  assert.deepEqual(lerEstado(null), ESTADO_INICIAL);
  assert.equal(ESTADO_INICIAL.aberta, true, 'a paleta vem aberta de fábrica');
  assert.equal(ESTADO_INICIAL.presa, true, 'presa ao lado da folha');
  assert.deepEqual(lerEstado('lixo{'), ESTADO_INICIAL);
  const e = lerEstado(JSON.stringify({ aberta: true, presa: false, x: -50, y: 99999, recolhidos: ['gregas', 3] }));
  assert.deepEqual(e, { aberta: true, presa: false, x: 0, y: 5000, recolhidos: ['gregas'] });
  assert.deepEqual(alternarGrupo(alternarGrupo(e, 'unidades'), 'unidades').recolhidos, ['gregas']);
});

test('janela solta não sai da tela', () => {
  assert.deepEqual(dentroDaTela(-10, -10, 1000, 800), [0, 0]);
  assert.deepEqual(dentroDaTela(5000, 5000, 1000, 800), [780, 760]);
});

test('unidades em linhas por grandeza, com dica', () => {
  const linhas = porGrandeza(PALETA.grupos.find((g) => g.id === 'unidades'));
  assert.deepEqual(linhas.map((l) => l.grandeza), ['', 'comprimento', 'área e volume', 'massa e tempo', 'força e pressão',
    'energia e potência', 'elétricas', 'temperatura e ângulo']);
  assert.equal(dicaDo(linhas[1].botoes[0]), 'unidade m (comprimento)');
});

// Retorno de 14/12 (print 14): o botão da paleta sempre põe o elemento em algum lugar.
import { destinoDaPaleta, MOTIVO_EM_BREVE } from '../src/paleta.ts';
import { novaFolha as novaFolhaP, criarRegiao as criarP, proximoLugarLivre } from '../src/folha/modelo.ts';

test('paleta (a): fórmula em edição recebe no cursor, mesmo com ponto ou seleção', () => {
  assert.deepEqual(destinoDaPaleta({ formulaEmEdicao: true, ponto: true, selecao: [{ id: 'r1', tipo: 'formula' }] }), { caso: 'a' });
});

test('paleta (b): com o ponto verde, cria a fórmula ali', () => {
  assert.deepEqual(destinoDaPaleta({ formulaEmEdicao: false, ponto: true, selecao: [] }), { caso: 'b' });
});

test('paleta (c): uma fórmula selecionada, sem edição: entra nela e insere no fim', () => {
  assert.deepEqual(destinoDaPaleta({ formulaEmEdicao: false, ponto: false, selecao: [{ id: 'r7', tipo: 'formula' }] }), { caso: 'c', id: 'r7' });
  // texto selecionado, ou duas fórmulas, não é o caso (c)
  assert.deepEqual(destinoDaPaleta({ formulaEmEdicao: false, ponto: false, selecao: [{ id: 't', tipo: 'texto' }] }), { caso: 'd' });
  assert.deepEqual(destinoDaPaleta({ formulaEmEdicao: false, ponto: false,
    selecao: [{ id: 'a', tipo: 'formula' }, { id: 'b', tipo: 'formula' }] }), { caso: 'd' });
});

test('paleta (d): nada aberto: próximo lugar livre, abaixo da última região', () => {
  assert.deepEqual(destinoDaPaleta({ formulaEmEdicao: false, ponto: false, selecao: [] }), { caso: 'd' });
  const vazia = novaFolhaP();
  assert.deepEqual(proximoLugarLivre(vazia), [1, vazia.margem, vazia.margem]);
  let [f] = criarP(vazia, 'formula', 1, 30, 40, 'a:=1');
  [f] = criarP(f, 'formula', 1, 30, 80, 'b:=2');
  const [pg, x, y] = proximoLugarLivre(f);
  const baixa = f.regioes.find((r) => r.conteudo === 'b:=2');
  assert.equal(pg, 1); assert.equal(x, baixa.x); assert.ok(y >= baixa.y + baixa.h);
});

test('botão apagado diz por quê', () => {
  const ebreve = PALETA.grupos.flatMap((g) => g.botoes).filter((b) => b.emBreve);
  assert.ok(ebreve.length > 0);
  for (const b of ebreve) assert.ok(dicaDo(b).includes(MOTIVO_EM_BREVE), b.id);
});

// os lógicos acendem; ± e ∞ continuam "em breve"; botões das funções novas.
test('e, ou, não, xor e ≡ acesos, com o LaTeX que o motor lê', () => {
  const comp = PALETA.grupos.find((g) => g.id === 'comparacoes').botoes;
  const por = Object.fromEntries(comp.map((b) => [b.id, b]));
  for (const [id, latex] of [['e', '\\operatorname{e}'], ['ou', '\\operatorname{ou}'], ['nao', '\\operatorname{não}'],
    ['xor', '\\operatorname{xor}'], ['igual_cond', '\\equiv ']]) {
    assert.ok(por[id], id);
    assert.ok(!por[id].emBreve, `${id} ainda apagado`);
    assert.equal(por[id].latex, latex);
    assert.ok(por[id].exemplo.includes(latex.trim()), id);
  }
  assert.equal(por.igual_cond.rotulo, '≡');
  const tec = Object.fromEntries(PALETA.grupos[0].botoes.map((b) => [b.id, b]));
  // ± e ∞ acenderam
  assert.ok(!tec.maismenos.emBreve && !tec.infinito.emBreve, '± e ∞ acesos');
  assert.equal(tec.maismenos.latex, '\\pm ');
  assert.equal(tec.infinito.latex, '\\infty ');
});

test('botões da derivada, da integral, do resolver e das funções novas', () => {
  const ops = Object.fromEntries(PALETA.grupos.find((g) => g.id === 'operadores').botoes.map((b) => [b.id, b]));
  assert.ok(ops.derivada.latex.startsWith('\\frac{\\mathrm{d}}{\\mathrm{d}x}'));
  assert.match(ops.integral.latex, /^\\int_\{#\?\}\^\{#\?\}#0\\,\\mathrm\{d\}x$/);
  const fun = PALETA.grupos.find((g) => g.id === 'funcoes').botoes;
  const nomes = fun.map((b) => /\\operatorname\{([^}]+)\}/.exec(b.latex)?.[1] ?? b.latex);
  for (const n of ['mdc', 'mmc', 'div', 'hypot', 'mround', 'nCr', 'nPr', 'log10', 'log2', 'graus', 'rad', 'erf', 'erfc',
    'J0', 'J1', 'Jn', 'Y0', 'Y1', 'Yn', 'resolver']) assert.ok(nomes.includes(n), n);
  assert.ok(fun.some((b) => b.latex.startsWith('\\Gamma\\left(')), 'Γ');
  const ids = PALETA.grupos.flatMap((g) => g.botoes.map((b) => `${g.id}:${b.id}`));
  assert.equal(new Set(ids).size, ids.length);
});

// ----, etapa 5: grupos novos, conferidos contra a lista do agente (listar_funcoes) no pytest
// (motor/tests/test_paleta.py, que também calcula o exemplo de cada botão) ----
test('Matrizes, Complexos, Faixas e ±∞, Sistemas, Estatística, Simbólico e Texto, todos acesos', () => {
  const por = Object.fromEntries(PALETA.grupos.map((g) => [g.id, g]));
  for (const id of ['matrizes', 'complexos', 'faixas', 'sistemas', 'estatistica', 'simbolico', 'texto']) {
    assert.ok(por[id]?.botoes.length >= 3, id);
    assert.ok(por[id].botoes.every((b) => !b.emBreve), `${id} tem botão apagado`);
  }
  const ids = (g) => por[g].botoes.map((b) => b.id);
  for (const id of ['matriz', 'indice', 'transposta', 'inversa', 'det', 'vetorial']) assert.ok(ids('matrizes').includes(id), id);
  assert.equal(por.matrizes.botoes.find((b) => b.id === 'matriz').comando, 'matriz', 'o botão abre o quadro de linhas e colunas');
  assert.ok(ids('complexos').includes('j') && ids('complexos').includes('angulo'));
  assert.ok(ids('faixas').includes('maismenos') && ids('faixas').includes('infinito'));
  assert.match(por.faixas.botoes.find((b) => b.id === 'faixa').latex, /\\ldots/);
  assert.equal(por.simbolico.botoes.find((b) => b.id === 'seta').latex, '\\to ');
  assert.equal(por.texto.botoes.find((b) => b.id === 'aspas').latex, '\\text{""}');
  // só a programação em bloco continua apagada (falta para a 1.0: o 3D acendeu)
  assert.deepEqual(botoes.filter((b) => b.emBreve).map((b) => b.id).sort(), ['enquanto', 'para', 'se_bloco']);
  // a paleta chama o comando "matriz", que o menu também tem
  assert.ok(todosOsItens().some((i) => i.id === 'matriz'));
});

// prova no PC: modo projetor (zoom 1,3) numa janela de 1100 px, a paleta presa saía pela direita
test('paleta presa: quando a folha e a paleta não cabem lado a lado, ela encosta na borda, recolhida', () => {
  assert.equal(cabeAoLado(1100, 210, 1.3), false, 'projetor em 1100 px: não cabe');
  assert.equal(cabeAoLado(1920, 210, 1.3), true, 'projetor em tela cheia: cabe');
  assert.equal(cabeAoLado(1100, 210, 1), true, 'A4 sem zoom em 1100 px: cabe');
  assert.equal(cabeAoLado(1100, 297, 1), false, 'A4 deitada em 1100 px: não cabe');
  // as medidas da conta são as do CSS
  const paleta = readFileSync(join(web, 'src', 'folha', 'Paleta.svelte'), 'utf8');
  const folha = readFileSync(join(web, 'src', 'folha', 'Folha.svelte'), 'utf8');
  assert.match(paleta, new RegExp(`\\.paleta \\{ width: ${LARGURA_PALETA_MM}mm;`));
  assert.match(folha, new RegExp(`\\.area \\{ display: flex; gap: ${VAO_MM}mm;`));
  assert.match(folha, /apertada=\{!cabeAoLado\(larguraJanela, largura, zoom\)\}/);
  assert.match(paleta, /\.paleta\.encostada \{ position: fixed;[^}]*max-height:/, 'aberta por cima, com rolagem própria');
});

// falta para a 1.0: o botão 3D acende e insere o modelo de superfície (o mesmo do painel do gráfico)
test('botão 3D: acende e insere o modelo de superfície no ponto', async () => {
  const { acrescentarTraco } = await import('../src/folha/graficoLinhas.ts');
  const { GRAFICO_3D_NOVO } = await import('../src/folha/modelo.ts');
  const b = PALETA.grupos.find((g) => g.id === 'graficos').botoes.find((x) => x.id === 'grafico3d');
  assert.ok(!b.emBreve);
  assert.equal(b.comando, 'inserir_grafico3d');
  assert.equal(GRAFICO_3D_NOVO, acrescentarTraco('', 'superficie'));
  assert.match(folhaSvelte3d(), /case "inserir_grafico3d": criarNoPonto\("grafico", null, GRAFICO_3D_NOVO\)/);
});
function folhaSvelte3d() {
  return readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8');
}

import { latexParaTela, latexParaNeutro, linearParaTela, linearParaNeutro } from '../src/sintaxe.ts';

test('ano tem dica de duração e conserva a mesma escrita no arquivo em todos os idiomas', () => {
  const ano = PALETA.grupos.find((g) => g.id === 'unidades').botoes.find((b) => b.id === 'ano');
  assert.equal(ano?.rotulo, 'ano');
  assert.match(ano.latex, /\\mathrm\{ano\}/);
  for (const idioma of ['pt-BR', 'en', 'es', 'ru', 'zh']) {
    const textos = JSON.parse(readFileSync(join(web, '..', 'idiomas', idioma, 'paleta.json'), 'utf8'));
    const dica = textos['unidades.ano.dica'];
    assert.match(dica, /365.*8760/);
    if (idioma === 'pt-BR') assert.equal(dicaDo(ano), dica);
    assert.equal(latexParaNeutro(latexParaTela(ano.exemplo, idioma), idioma), ano.exemplo);
    const conta = 'ano := 1600 [mm/ano]';
    assert.equal(linearParaNeutro(linearParaTela(conta, idioma), idioma), conta);
  }
});
