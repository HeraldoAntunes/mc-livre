// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Mensagens no PDF e na impressão: Todas, Só as importantes ou Nenhuma (Arquivo → Configurar página).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { stripTypeScriptTypes } from 'node:module';
import * as P from '../src/folha/mensagensPapel.ts';
import { atender } from '../src/folha/agenteAberto.ts';
import { arquivoParaFolha, folhaParaArquivo } from '../src/folha/arquivo.ts';
import { folhaNova } from '../src/folha/numeros.ts';
import { formulasDoTexto, idDaFormulaNoTexto } from '../src/folha/texto.ts';

const ler = (n) => readFileSync(new URL(n, import.meta.url), 'utf8').replace(/\r/g, '');
const fonte = ler('../src/folha/Folha.svelte'), css = ler('../src/global.css');
const KELVIN = 'temperatura em °C convertida para kelvin';
const ALERTA = '⚠ não conferido: divida o intervalo ou confira à mão';
const BLOCOS = {
  ok: { valor: '2', selo: 'conferido' }, simples: { valor: '3' }, kelvin: { valor: '293', aviso: KELVIN },
  naoConferido: { valor: '4', selo: ALERTA }, inconclusivo: { erro: 'a integral não convergiu', selo: 'inconclusivo' },
  erro: { erro: 'divisão por zero' }, semValor: { aviso: 'x ainda não foi definido acima' },
  grafico: { grafico: {}, aviso: 'Continuidade incerta.' }, misto: { valor: '5', aviso: `${KELVIN}; outro aviso` },
};

test('o aviso informativo é o do motor, e na dúvida o aviso é importante', () => {
  assert.match(ler('../../motor/mc_motor/unidades.py'), new RegExp(`AVISO_KELVIN = diz\\("unidades.temperatura_convertida_kelvin", "${KELVIN}"`));
  const informam = Object.entries(BLOCOS).filter(([, b]) => P.soInformativo(b)).map(([n]) => n);
  assert.deepEqual(informam, ['kelvin']);
  assert.equal(P.soInformativo({ aviso: KELVIN }), false, 'sem resultado, não é só informação');
  assert.equal(P.soInformativo({ aviso: `lido como potência de 10: 2e+1 é 2*10^1. Para o número de Euler, escreva 2*e + 1`, valor: '20' }), true, 'como o número foi lido');
  assert.equal(P.soInformativo({ aviso: KELVIN, valor: '1', erro: 'x' }), false);
});

test('o aviso de que o tempo acabou é importante: sai no papel, e escondê-lo é contado', () => {
  const b = { valor: '2', aviso: 'O tempo acabou antes de conferir este valor.' };
  assert.equal(P.soInformativo(b), false);
  assert.equal(P.marcasOcultas([b], 'importantes').total, 0);
  assert.equal(P.avisoAntesDoPapel(P.marcasOcultas([b], 'nenhuma')), '1 aviso vai sair sem marca no papel. Na tela, tudo continua marcado.');
});

test('a contagem de cada nível', () => {
  const b = Object.values(BLOCOS);
  assert.equal(P.marcasOcultas(b, 'todas').total, 0);
  assert.deepEqual(P.marcasOcultas(b, 'importantes'), { total: 2, naoConferidos: 0, erros: 0, avisos: 0 });
  assert.deepEqual(P.marcasOcultas(b, 'nenhuma'), { total: 9, naoConferidos: 1, erros: 3, avisos: 2 });
  assert.equal(P.avisoAntesDoPapel(P.marcasOcultas(b, 'importantes')), null);
  assert.equal(P.avisoAntesDoPapel(P.marcasOcultas(b, 'nenhuma')),
    '1 resultado não conferido, 3 erros e 2 avisos vão sair sem marca no papel. Na tela, tudo continua marcado.');
  assert.equal(P.avisoAntesDoPapel(P.marcasOcultas([BLOCOS.erro], 'nenhuma')),
    '1 erro vai sair sem marca no papel. Na tela, tudo continua marcado.');
  assert.equal(P.avisoAntesDoPapel(P.marcasOcultas([BLOCOS.ok, BLOCOS.kelvin], 'nenhuma')), null);
});

test('a escolha fica no arquivo, e o arquivo sem ela abre com Todas', () => {
  const nova = folhaNova();
  assert.equal(P.mensagensDoPapel(nova), 'todas');
  const f = P.comMensagensDoPapel({ ...nova, extras: { cabecalho_extra: { secoes_pdf: 'abertas' } } }, 'nenhuma');
  const gravada = folhaParaArquivo(f);
  assert.deepEqual([gravada.cabecalho_extra.mensagens_pdf, gravada.cabecalho_extra.secoes_pdf], ['nenhuma', 'abertas']);
  assert.equal(P.mensagensDoPapel(arquivoParaFolha(gravada)), 'nenhuma');
  assert.ok(!('mensagens_pdf' in P.comMensagensDoPapel(f, 'todas').extras.cabecalho_extra), 'Todas não grava chave');
  assert.equal(P.mensagensDoPapel({ extras: { cabecalho_extra: { mensagens_pdf: 'de outra versão' } } }), 'todas');
});

test('as regras de estilo só valem com a classe do papel', () => {
  const regras = [...css.matchAll(/([^{}]*papel-(?:importantes|sem-mensagens)[^{}]*)\{([^}]*)\}/g)];
  assert.ok(regras.length >= 3);
  for (const [, seletor] of regras) for (const s of seletor.replace(/\/\*[\s\S]*?\*\//g, '').split(',')) assert.match(s.trim(), /^html\.papel-/);
  const some = regras.filter((r) => r[2].includes('display: none')).map((r) => r[1]).join();
  assert.match(some, /papel-importantes \.regiao \.selo-calculo\.conferido/);
  assert.match(some, /papel-importantes \.regiao \.nota\.informativa/);
  assert.doesNotMatch(some, /papel-importantes \.regiao \.(selo-calculo|nota)\s*[,{]/, 'o que é importante continua no papel');
  assert.match(some, /papel-sem-mensagens \.regiao \.selo-calculo,/);
});

function funcao(nome) {
  const i = fonte.search(new RegExp('  (?:async )?function ' + nome + '(?:<T>)?\\('));
  assert.ok(i >= 0, nome);
  return fonte.slice(i, fonte.indexOf('\n  }', i) + 4);
}

/** A folha de verdade nos dois caminhos do papel; só a janela, o disco e o desenho são de mentira. */
function montar(nivel, resposta = true, blocos = BLOCOS) {
  const regioes = Object.keys(blocos).map((id) => ({ id, tipo: 'formula', conteudo: 'x' }));
  regioes.push({ id: 't', tipo: 'texto', conteudo: 'Vale [y=]{formula}.' });
  const codigo = `
    let folha = inicial, situacao = '', noPapel = false, imprimindo = false, pedacos = {}, perguntaPapel = null, agenteOcupado = '';
    const hist = { atual: inicial }, paginas = [], impressas = 1, largura = 210, altura = 297, nomeArquivo = 'a.mcl', saidas = [], classes = new Set();
    const document = { fonts: { ready: null }, documentElement: { classList: { add: (c) => classes.add(c), remove: (c) => classes.delete(c) } } };
    const tick = async () => { if (perguntaPapel) return; }, calculoEmDia = async () => {}, tabelaToda = () => false, linhasDaTabela = () => 0,
      partirTabelas = (f) => ({ folha: f, pedacos: {} }), escondidas = () => new Set(fora), regiaoDesligada = () => false, todasAsSecoes = (f) => f,
      desenhado = async () => {}, ajustarFormulasNoPapel = async (_p, fazer) => { ordem.push([...classes].join()); return fazer(); }, ordem = [],
      gerarPdf = async () => { saidas.push(['pdf', [...classes].join()]); return [1]; }, escolherParaSalvar = async () => 'x', gravarNa = async () => {},
      nomeDoPdf = () => 'a.pdf', nomeNaTela = (n) => n, cancelado = () => false, avisoDeSaida = (a, e) => a + e,
      window = { print: () => saidas.push(['impressão', [...classes].join()]) };
    ${['secoesDoPapel', 'comSecoesDaEscolha', 'marcasForaDoPapel', 'podeSairSemMarcas', 'comoNoPapel', 'exportarPdf', 'imprimir'].map(funcao).join('\n')}
    return { exportarPdf, imprimir, saidas, ordem, classes, situacao: () => situacao, pergunta: () => perguntaPapel, folha: () => folha, marcas: marcasForaDoPapel };`;
  const inicial = P.comMensagensDoPapel({ regioes, extras: {} }, nivel);
  const nomes = { ...P, formulasDoTexto, idDaFormulaNoTexto, inicial, fora: [], resultados: { ...blocos, [idDaFormulaNoTexto('t', 1)]: { valor: '1', selo: 'conferido' } } };
  const f = new Function(...Object.keys(nomes), stripTypeScriptTypes('function montar(){' + codigo + '}\n') + 'return montar();')(...Object.values(nomes));
  f.rodar = async (caminho) => {
    const fim = f[caminho]();
    for (let i = 0; i < 20 && !f.pergunta(); i++) await Promise.resolve();
    f.perguntou = f.pergunta()?.texto ?? null;
    f.pergunta()?.responder(resposta);
    await fim;
  };
  return f;
}

for (const [caminho, saida, desistiu] of [['exportarPdf', 'pdf', 'PDF cancelado.'], ['imprimir', 'impressão', 'Impressão cancelada.']]) {
  for (const nivel of ['todas', 'importantes', 'nenhuma']) {
    test(`${saida}, nível ${nivel}: a marca sai do papel e volta à tela`, async () => {
      const f = montar(nivel), antes = f.folha();
      await f.rodar(caminho);
      assert.deepEqual(f.saidas, [[saida, P.CLASSE_DO_PAPEL[nivel]]]);
      assert.deepEqual(f.ordem, [P.CLASSE_DO_PAPEL[nivel]], 'a medida das fórmulas já é a do papel');
      assert.equal(f.classes.size, 0, 'a tela volta a mostrar tudo');
      assert.equal(f.folha(), antes);
      if (nivel === 'nenhuma') assert.match(f.perguntou, /1 resultado não conferido, 3 erros e 2 avisos/);
      else assert.equal(f.perguntou, null);
      assert.equal(f.marcas().total, { todas: 0, importantes: 3, nenhuma: 10 }[nivel], 'conta também a fórmula dentro do texto');
    });
  }
  test(`${saida}: cancelar não gera papel nem mexe na folha`, async () => {
    const f = montar('nenhuma', false);
    await f.rodar(caminho);
    assert.deepEqual(f.saidas, []);
    assert.equal(f.situacao(), desistiu);
    assert.equal(f.classes.size, 0);
  });
  test(`${saida}: sem nada importante escondido, não pergunta`, async () => {
    const f = montar('nenhuma', false, { ok: BLOCOS.ok, kelvin: BLOCOS.kelvin });
    await f.rodar(caminho);
    assert.equal(f.saidas.length, 1);
  });
}

test('o agente recebe o PDF sem pergunta e fica sabendo das marcas que faltam', async () => {
  const pdfDe = funcao('pdfDe');
  assert.doesNotMatch(pdfDe, /podeSairSemMarcas/);
  assert.match(pdfDe, /marcasOcultas: ocultasNoPapel/);
  const estado = () => ({ doc: 'd', revisao: 1, ocupado: false, agora: 0, somenteLeitura: false, caminho: null });
  const a = (n) => ({ estado, exportar: async () => ({ bytes: new Uint8Array([1]), paginas: 1, marcasOcultas: n }) });
  const pedido = { id: '1', acao: 'exportar', formato: 'pdf', texto: 'x', ate: 9e15 };
  const com = await atender(pedido, a(4)), sem = await atender(pedido, a(0));
  assert.equal(com.marcas_ocultas, 4, JSON.stringify(com));
  assert.ok(!('marcas_ocultas' in sem));
});

test('a mesma opção nas três interfaces: um quadro só, sem depender do estilo', () => {
  assert.equal(fonte.split('Mensagens no PDF e na impressão').length, 2);
  const quadro = fonte.slice(fonte.indexOf('{#if mostrarPagina}'), fonte.indexOf('Mensagens no PDF e na impressão'));
  assert.doesNotMatch(quadro, /estilo ===/);
  assert.deepEqual(P.NIVEIS_DE_MENSAGENS.map((n) => n.nome), ['Todas', 'Só as importantes', 'Nenhuma']);
});
