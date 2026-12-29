// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// editar o cabeçalho e o rodapé na própria página (src/folha/cabecalho.ts, EdicaoFaixa.svelte e Folha.svelte),
// sem janela. Dados sintéticos.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import {
  deFabrica, faixasDaPagina, usaPrimeira, partesDaFaixa, comPartes, faixaVazia, removerFaixa, ligarParaEditar,
  dicaDaFaixa, menuDaFaixa, CAMPOS_DA_EDICAO, htmlDaParte, parteDoHtml, parteEditada, fimDaEdicao, trechosDaParte,
} from '../src/folha/cabecalho.ts';
import { folhaParaArquivo, arquivoParaFolha } from '../src/folha/arquivo.ts';
import { novaFolha } from '../src/folha/modelo.ts';
import { Historico } from '../src/folha/historico.ts';

const LOGO = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==';
const fonte = (nome) => readFileSync(new URL(`../src/folha/${nome}`, import.meta.url), 'utf8');
const VAZIAS = { esquerda: '', centro: '', direita: '' };

test('a edição vale para a parte da página clicada (primeira página diferente)', () => {
  const cr = { ...deFabrica(), primeira_diferente: true };
  assert.equal(usaPrimeira(cr, 1), true);
  assert.equal(usaPrimeira(cr, 2), false);
  assert.equal(usaPrimeira(deFabrica(), 1), false);
  const so1 = comPartes(cr, 'cabecalho', true, { esquerda: 'Capa', centro: '', direita: '' });
  assert.equal(partesDaFaixa(so1, 'cabecalho', true).esquerda, 'Capa');
  assert.equal(partesDaFaixa(so1, 'cabecalho', false).esquerda, '{titulo}', 'as outras páginas não mudam');
  const outras = comPartes(cr, 'rodape', false, { esquerda: '', centro: 'fim', direita: '' });
  assert.equal(outras.rodape.centro, 'fim');
  assert.equal(outras.primeira.rodape.centro, 'página {pagina} de {paginas}');
});

test('comPartes limpa como a Configurar página (uma linha, até 300 caracteres)', () => {
  const cr = comPartes(deFabrica(), 'rodape', false, { esquerda: ' a\nb ', centro: 'x'.repeat(400), direita: '' });
  assert.equal(cr.rodape.esquerda, 'a b');
  assert.equal(cr.rodape.centro.length, 300);
});

test('Remover cabeçalho e Remover rodapé: cada um sozinho, o outro fica', () => {
  const sem = removerFaixa(deFabrica(), 'cabecalho', false);
  assert.deepEqual(sem.cabecalho, VAZIAS);
  assert.deepEqual(sem.rodape, deFabrica().rodape);
  assert.equal(sem.ligado, true);
  assert.equal(faixaVazia(sem, 'cabecalho', 2), true);
  assert.equal(faixaVazia(sem, 'rodape', 2), false);
  const fx = faixasDaPagina(sem, 2, { titulo: 'T', data: 'd', paginas: 3 });
  assert.deepEqual(Object.values(fx.cabecalho.partes).flat(), []);
  const semRod = removerFaixa(deFabrica(), 'rodape', false);
  assert.deepEqual(semRod.rodape, VAZIAS);
  assert.deepEqual(semRod.cabecalho, deFabrica().cabecalho);
});

test('remover o cabeçalho leva o logo; com a primeira diferente, só quando nenhum cabeçalho o mostra', () => {
  const com = { ...deFabrica(), logo: LOGO };
  assert.equal(faixaVazia(comPartes(com, 'cabecalho', false, VAZIAS), 'cabecalho', 2), false, 'só o logo já é cabeçalho');
  assert.equal(removerFaixa(com, 'cabecalho', false).logo, null);
  const dif = { ...com, primeira_diferente: true };
  const so1 = removerFaixa(dif, 'cabecalho', true);
  assert.equal(so1.logo, LOGO, 'as outras páginas ainda mostram o logo');
  assert.deepEqual(so1.primeira.cabecalho, VAZIAS);
  assert.equal(removerFaixa(so1, 'cabecalho', false).logo, null);
  assert.equal(removerFaixa(com, 'rodape', false).logo, LOGO, 'o rodapé não tem logo');
});

test('a faixa removida fica vazia no arquivo e volta vazia (o formato não muda)', () => {
  const f = { ...novaFolha(), cabecalhoRodape: removerFaixa(deFabrica(), 'cabecalho', false) };
  const d = folhaParaArquivo(f);
  assert.deepEqual(d.cabecalho_rodape.cabecalho, VAZIAS);
  assert.deepEqual(arquivoParaFolha(d).cabecalhoRodape.cabecalho, VAZIAS);
});

test('desligado: o clique duplo liga só a faixa clicada, e só se algo for escrito', () => {
  const off = { ...deFabrica(), ligado: false, logo: LOGO };
  assert.equal(faixaVazia(off, 'cabecalho', 1), true);
  assert.equal(faixaVazia(off, 'rodape', 1), true);
  const base = ligarParaEditar(off, 'rodape');
  assert.equal(base.ligado, true);
  assert.deepEqual(base.cabecalho, VAZIAS);
  assert.deepEqual(base.primeira.cabecalho, VAZIAS);
  assert.equal(base.logo, null);
  assert.deepEqual(base.rodape, deFabrica().rodape, 'a faixa clicada volta como estava guardada');
  const ligado = deFabrica();
  assert.equal(ligarParaEditar(ligado, 'rodape'), ligado, 'ligado: nada muda ao abrir');
  // nada escrito: nada muda
  assert.equal(fimDaEdicao(off, ligarParaEditar(off, 'cabecalho'), 'cabecalho', false, VAZIAS, null, 'esquerda'), null);
  // escrito: liga, com o que se escreveu
  const novo = fimDaEdicao(off, ligarParaEditar(off, 'cabecalho'), 'cabecalho', false,
    { esquerda: 'Obra X', centro: '', direita: '' }, null, 'esquerda');
  assert.equal(novo.ligado, true);
  assert.equal(novo.cabecalho.esquerda, 'Obra X');
  assert.deepEqual(novo.rodape, VAZIAS);
});

test('fim da edição: nada mudou, nada entra no Ctrl+Z; mudou, entra tudo de uma vez', () => {
  const cr = deFabrica();
  assert.equal(fimDaEdicao(cr, cr, 'cabecalho', false, { ...cr.cabecalho }, null, 'esquerda'), null);
  const novo = fimDaEdicao(cr, cr, 'cabecalho', false, { esquerda: '**{titulo}**', centro: 'Rev. 2', direita: '{data}' }, LOGO, 'centro');
  assert.equal(novo.cabecalho.esquerda, '**{titulo}**');
  assert.equal(novo.cabecalho.centro, 'Rev. 2');
  assert.equal(novo.logo, LOGO);
  assert.equal(novo.logo_lugar, 'centro');
  // no rodapé o logo não conta
  const rod = fimDaEdicao(cr, cr, 'rodape', false, { ...cr.rodape, esquerda: 'x' }, LOGO, 'direita');
  assert.equal(rod.logo, null);
  // uma edição = uma entrada no histórico
  const f0 = novaFolha();
  const h = new Historico(f0);
  h.fazer({ ...f0, cabecalhoRodape: novo });
  assert.equal(h.desfazer().cabecalhoRodape, f0.cabecalhoRodape);
  assert.equal(h.podeDesfazer(), false, 'uma entrada só');
});

test('a parte vai para o HTML editável e volta igual (formatação e campos)', () => {
  for (const m of ['{titulo}', 'página {pagina} de {paginas}', '**Viga** {data}', '*Rev.* 2',
    '[{autor}]{sublinhado cor=#c00000}', 'chave \\{x\\} escrita']) {
    assert.equal(parteDoHtml(htmlDaParte(m)), m, m);
  }
  assert.match(htmlDaParte('**Viga** {data}'), /<b>Viga<\/b> \{data\}/);
});

test('o HTML editado vira uma linha só, sem título, lista nem fórmula; o campo continua campo', () => {
  assert.equal(parteDoHtml('<div>Olá <b>{autor}</b></div><div>linha 2</div>'), 'Olá **{autor}** linha 2');
  assert.equal(parteDoHtml('<h1>Grande</h1>'), 'Grande');
  assert.equal(parteDoHtml('<ul><li>um</li><li>dois</li></ul>'), 'um dois');
  assert.equal(parteDoHtml('<div>a <span style="color: #c00000">{data}</span></div>'), 'a [{data}]{cor=#c00000}');
  const t = trechosDaParte(parteDoHtml('<div>feito em {data}</div>'), { data: '15/12/2030' });
  assert.equal(t.map((x) => x.texto).join(''), 'feito em 15/12/2030');
  assert.equal(parteDoHtml('<div><script>x</script>ok</div>'), 'ok');
});

test('parteEditada: o que se vê igual mantém a marcação de antes (sem entrada à toa)', () => {
  assert.equal(parteEditada('a * b', htmlDaParte('a * b')), 'a * b');
  assert.equal(parteEditada('{titulo}', '<div>{titulo} novo</div>'), '{titulo} novo');
  assert.equal(parteEditada('{titulo}', ''), '');
});

test('campos do botão Inserir campo e o menu do botão direito', () => {
  assert.deepEqual(CAMPOS_DA_EDICAO.map(([, r]) => r), ['Título', 'Data', 'Página X de Y', 'Autor', 'Arquivo']);
  assert.deepEqual(CAMPOS_DA_EDICAO.map(([, , t]) => t),
    ['{titulo}', '{data}', 'página {pagina} de {paginas}', '{autor}', '{arquivo}']);
  assert.deepEqual(menuDaFaixa('cabecalho', false), [['editar', 'Editar', false], ['remover', 'Remover cabeçalho', false],
    ['configurar', 'Configurar página…', false]]);
  assert.deepEqual(menuDaFaixa('rodape', true)[1], ['remover', 'Remover rodapé', true]);
  assert.equal(dicaDaFaixa('cabecalho'), 'clique duas vezes para pôr um cabeçalho');
  assert.equal(dicaDaFaixa('rodape'), 'clique duas vezes para pôr um rodapé');
});

test('Folha.svelte: clique duplo e botão direito na faixa, menu, dica fora do papel, Configurar página junto', () => {
  const s = fonte('Folha.svelte');
  assert.match(s, /class="zona-faixa \{q\}"[\s\S]*?ondblclick=\{\(e\) => \{ e\.stopPropagation\(\); e\.preventDefault\(\); editarFaixa\(i \+ 1, q, lugarNoClique\(e\)\)/);
  assert.match(s, /oncontextmenu=\{\(e\) => \{ e\.preventDefault\(\); e\.stopPropagation\(\); menuFaixa = /);
  assert.match(s, /menuDaFaixa\(m\.faixa, faixaVazia\(cabRod, m\.faixa, m\.pagina\)\)/);
  assert.match(s, /acao === "configurar"\) \{ edicaoFaixa = null; mostrarPagina = true; \}/);
  assert.match(s, /\.zona-faixa\.vazia:hover::after \{ content: attr\(data-dica\)/);
  assert.match(s, /@media print \{[\s\S]*?\.zona-faixa, \.menu-faixa, \.fundo-menu-faixa \{ display: none; \}/);
  // o laço não começa na faixa (o clique duplo chega nela)
  assert.match(s, /math-field, \.zona-faixa, \.edicao-faixa"\)\) return;/);
  // Configurar página e a página leem o mesmo cabRod
  assert.match(s, /<QuadroCabecalho valor=\{cabRod\}/);
  assert.match(s, /terminar=\{terminarFaixa\} remover=\{\(\) => removerDaPagina\(ed\.pagina, q\)\}/);
  // a faixa vazia não desenha a faixa cinza
  assert.match(s, /\{:else if fx && !faixaVazia\(cabRod, q, i \+ 1\)\}/);
  // remover e terminar passam por aplicar (uma entrada no Ctrl+Z)
  assert.match(s, /if \(novo\) aplicar\(\{ \.\.\.folha, cabecalhoRodape: novo \}\);/);
  assert.match(s, /aplicar\(\{ \.\.\.folha, cabecalhoRodape: removerFaixa\(cabRod, faixa, usaPrimeira\(cabRod, pagina\)\) \}\);/);
});

test('EdicaoFaixa.svelte: três partes editáveis, barrinha de formatação, Inserir campo, Remover, teclas presas', () => {
  const s = fonte('EdicaoFaixa.svelte');
  assert.equal((s.match(/contenteditable="true"/g) || []).length, 1, 'uma caixa por parte, no #each LUGARES');
  assert.match(s, /\{#each LUGARES as l \(l\)\}[\s\S]*?contenteditable="true"/);
  for (const i of ['negrito', 'italico', 'sublinhado', 'cor-texto', 'tamanho-texto', 'campo', 'remover-faixa']) {
    assert.ok(s.includes(`"${i}"`) || s.includes(`nome="${i}"`), i);
  }
  assert.match(s, /t\(`faixa\.remover\.\$\{faixa\}`\)/);
  assert.match(s, /onclick=\{\(\) => \{ acabou = true; remover\(\); \}\}/);
  assert.match(s, /if \(e\.key === "Escape"\) return;\s*if \(DA_FOLHA\.has\([^\n]*\n\s*e\.stopPropagation\(\);/);
  assert.match(s, /@media print \{ \.edicao-faixa \{ display: none; \} \}/);
  assert.match(s, /O logo fica no cabeçalho/);
  // ícones novos são nossos, de traço único
  for (const n of ['campo', 'remover-faixa']) {
    const svg = readFileSync(new URL(`../icones/${n}.svg`, import.meta.url), 'utf8');
    assert.match(svg, /stroke-width="2"/);
    assert.match(svg, /fill="none"/);
  }
});
