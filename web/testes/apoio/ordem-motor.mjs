// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Gera os passos para ordem-motor.py, sem navegador. Uma linha JSON por folha.
import assert from 'node:assert/strict';
import * as m from '../../src/folha/modelo.ts';
import { formulasDoTexto, idDaFormulaNoTexto, PASSO_DA_FORMULA_NO_TEXTO } from '../../src/folha/texto.ts';

// Réplica independente da montagem do pedido em Folha.svelte (sem opções de exibição).
// Um texto pode dar zero, um ou vários ids. Não usar a ordem de leitura do modelo como gabarito.
function pedido(f) {
  const secoes = f.regioes.filter(r => r.tipo === 'secao');
  const posicao = ({ id, pagina, x, y }) => ({ id, pagina, x, y });
  const lugar = r => secoes.some(s => s.id === r.secao) ? { ...posicao(r), secao: r.secao } : posicao(r);
  const lista = [];
  for (const r of f.regioes) {
    if (!r.conteudo.trim()) continue;
    if (r.tipo === 'formula') lista.push({ ...lugar(r), latex: r.conteudo });
    if (r.tipo === 'grafico') lista.push({ ...lugar(r), grafico: r.conteudo });
  }
  for (const s of secoes) lista.push({ ...posicao(s), tipo: 'secao' });
  for (const r of f.regioes.filter(r => r.tipo === 'texto')) {
    formulasDoTexto(r.conteudo).forEach((latex, i) => {
      const k = i + 1;
      if (latex.trim()) lista.push({ ...lugar(r), id: idDaFormulaNoTexto(r.id, k), x: r.x + k * PASSO_DA_FORMULA_NO_TEXTO, latex });
    });
  }
  return lista;
}

const referencia = process.argv.includes('--referencia');
const regiao = (id, x, y, conteudo, tipo = 'formula', h = 9.2) => ({ id, tipo, pagina: 1, x, y, w: 35, h, conteudo });
const tipos = {
  legenda: ['Vazão', 'texto'], imagem: ['data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=', 'imagem'],
  texto: ['Área [q=]{formula} e [r=]{formula}', 'texto'], grafico: [m.GRAFICO_NOVO, 'grafico'],
  formula: ['q+r=', 'formula'], vazia: ['  ', 'formula'], graficoVazio: ['', 'grafico'],
};

function provar(nome, tipo, selecao, y, dy, dz, h, controle = false, x = 135) {
  const f = { ...m.novaFolha(), regioes: [
    regiao('a', 20, 20, 'q:=12'), regiao('b', 20, 35, 'r:=3'),
    regiao('c', x, y, ...tipos[tipo], 7.5), regiao('d', 80, y + dy, 'q\\cdot r=', 'formula', h),
    regiao('e', 20, y + dy + dz, 'q:=7'),
  ] };
  const estados = {}, passos = [];
  function registrar(etapa, folha) {
    const itens = pedido(folha);
    if (!referencia) assert.deepEqual(m.itensDoMotor(folha), itens, nome + '/' + etapa);
    estados[etapa] = { itens, ordem: referencia ? null : m.ordemDoMotor(folha) };
  }
  function passo(etapa, de, depois, origem = 'inicio', removidos = [], editada = null) {
    const g = m.respeitarQuebras(depois);
    for (const r of de.regioes) {
      const nova = g.regioes.find(q => q.id === r.id);
      assert.equal(!!nova, !removidos.includes(r.id), nome + '/' + etapa + '/' + r.id);
      if (nova && r.id !== editada) assert.equal(nova.conteudo, r.conteudo, nome + '/' + etapa + '/' + r.id);
    }
    registrar(etapa, g);
    passos.push([origem, etapa]);
    return g;
  }
  registrar('inicio', f);
  if (tipo === 'texto') {
    const ids = estados.inicio.itens.filter(i => i.id.startsWith('c')).map(i => i.id);
    assert.deepEqual(ids, ['c~f1', 'c~f2']);
  }
  const [criada, sid] = m.criarSecao(f, selecao, [1, 20, 35]);
  if (!sid) assert.equal(criada, f, 'Recusa precisa deixar a folha intacta');
  else {
    const g = passo('criar', f, criada);
    assert.ok(g.regioes.some(r => r.id === sid && r.tipo === 'secao'));
    if (controle) assert.equal(g.regioes.find(r => r.id === 'b').secao, sid);
    const fechada = passo('recolher', g, m.alternarSecao(g, sid), 'criar');
    assert.ok(fechada.regioes.find(r => r.id === sid).fechada);
    const aberta = passo('abrir', fechada, m.alternarSecao(fechada, sid), 'recolher');
    assert.ok(!aberta.regioes.find(r => r.id === sid).fechada);
    // Ao reabrir não há o mapa de posições da sessão. Só o recuo do cabeçalho sobrevive.
    const semMapa = { ...fechada, regioes: fechada.regioes.map(({ recuo, ...r }) => r) };
    const lida = m.comRecuos(semMapa, m.recuosParaTexto(fechada));
    passo('abrirComRecuo', lida, m.alternarSecao(lida, sid), 'recolher');
    passo('medirNaSecao', g, m.medir(g, 'b', 100, 55), 'criar');
    passo('apagarSecao', g, m.apagar(g, [sid]), 'criar', g.regioes.filter(r => r.id === sid || r.secao === sid).map(r => r.id));
  }
  const [linha, id] = m.criarRegiao(f, 'formula', 1, 125, y, 'r+1=', [35, 10], false);
  const comLinha = passo('inserirLinha', f, linha);
  assert.ok(comLinha.regioes.some(r => r.id === id));
  passo('apagarLinha', comLinha, m.apagar(comLinha, [id]), 'inserirLinha', [id]);
  passo('apagarVizinha', f, m.apagar(f, ['c']), 'inicio', ['c']);
  // O campo nasce vazio. A primeira tecla e a última exclusão mudam os itens enviados
  // mesmo sem deslocar a caixa. Preservar a ordem das contas que a pessoa não editou.
  if (tipo !== 'imagem') {
    const troca = { legenda: 'texto', texto: 'legenda', formula: 'vazia', vazia: 'formula',
      grafico: 'graficoVazio', graficoVazio: 'grafico' };
    const editada = passo('editarLinha', f, m.mudarConteudo(f, 'c', tipos[troca[tipo]][0]), 'inicio', [], 'c');
    passo('restaurarLinha', editada, m.mudarConteudo(editada, 'c', tipos[tipo][0]), 'editarLinha', [], 'c');
  }
  if (tipo === 'formula') passo('virarTexto', f, m.mudarTipo(f, 'c', 'texto', 'Vazão'), 'inicio', [], 'c');
  const [colada, novos] = m.colar(f, m.copiar(f, ['b', 'c']), 1, 20, y);
  assert.equal(novos.length, 2);
  passo('colar', f, colada);
  const [quebrada, qid] = m.inserirQuebra(f, 1, y + dy);
  const comQuebra = passo('quebrar', f, quebrada);
  assert.ok(comQuebra.regioes.some(r => r.id === qid && r.tipo === 'quebra'));
  passo('apagarQuebra', comQuebra, m.apagar(comQuebra, [qid]), 'quebrar', [qid]);
  passo('crescer', f, m.medir(f, 'd', 110, h + 25));
  passo('paginar', f, m.passarDaPagina(f, 'd'));
  const coberta = { ...f, regioes: f.regioes.map(r => r.id === 'd' ? { ...r, x: 30 } : r) };
  registrar('sobrepostas', coberta);
  passo('separar', coberta, m.separarCobertas(coberta), 'sobrepostas');
  console.log(JSON.stringify({ nome, tipo, selecao, controle, recusada: !sid, estados, passos }));
}

// Ordem com legenda e controles afastados. Recusar todas as seções não é solução.
provar('ordem-legenda', 'legenda', ['b'], 263, 1, 2, 9.2);
for (const tipo of Object.keys(tipos)) provar('controle-' + tipo, tipo, ['b'], 65, 30, 35, 9.2, true);
provar('empate-texto', 'texto', ['d'], 95, 0, 2, 12, false, 80);
provar('imagem-sem-quebra', 'imagem', ['d'], 45, 1, 2, 9);

// Gerador congruencial de 32 bits. Repetir com mais folhas preserva todo o prefixo.
let estado = Number(process.argv[3]);
function um(v) {
  estado = (Math.imul(estado, 1664525) + 1013904223) >>> 0;
  return v[Math.floor(estado / 4294967296 * v.length)];
}
const distancia = () => um([0, 0.5, 1, 2, 2.4, 2.5, 2.6, 3, 5, 10, 15]);
for (let n = 1; n <= Number(process.argv[2]); n++) {
  provar('sorteio-' + n, um(Object.keys(tipos)), um([['b'], ['c'], ['d'], ['e'], ['b', 'd'], ['c', 'e'], []]),
    um([50, 74, 95, 180, 230, 244, 249, 252, 255, 260, 263]) + um([0, 0.1, 0.5]), distancia(), distancia(),
    um([7.5, 9.2, 22, 34, 80, 267, 268, 312, 495]));
}
