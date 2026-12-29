// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// fórmula em linha dentro do texto. Marcação `[LaTeX]{formula}` (texto.ts, FORMATO 7), editor
// na barrinha e no Ctrl+Shift+F (TextoRico.svelte), pedido ao motor na posição do texto (Folha.svelte) e desenho 2D
// na cópia como imagem (copiaImagem.ts). Sem janela; o cálculo está em motor/tests/test_falta_10_tela.py.
import { itensDoMotor, novaFolha } from '../src/folha/modelo.ts';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { lerTexto, escreverTexto, textoParaHtml, htmlParaTexto, formulasDoTexto, idDaFormulaNoTexto, latexSeguro,
  formulaHtml, PASSO_DA_FORMULA_NO_TEXTO } from '../src/folha/texto.ts';
import { comandoDoAtalho, atalhoDoTexto, secoesDeAtalhos } from '../src/menus.ts';
import { montarSvg } from '../src/folha/copiaImagem.ts';
import { formulasDoSvg } from './apoio/formulas-svg.mjs';

const ler = (p) => readFileSync(new URL(p, import.meta.url), 'utf8');
const folhaSvelte = ler('../src/folha/Folha.svelte');
const rico = ler('../src/folha/TextoRico.svelte');
const formato = ler('../../docs/FORMATO.md');
const motor = ler('../../motor/mc_motor/texto_formulas.py');

const MARCACAO = 'Com [b:=2\\\\cdot a]{formula} o dobro dá [b=]{formula}, e **R$ 10** fica texto.';

test('a marcação guarda o LaTeX com os escapes do texto e volta igual', () => {
  const blocos = lerTexto(MARCACAO);
  const formulas = blocos[0].trechos.filter((t) => t.formula !== undefined).map((t) => t.formula);
  assert.deepEqual(formulas, ['b:=2\\cdot a', 'b=']);
  assert.equal(escreverTexto(blocos), MARCACAO, 'canônica');
  assert.deepEqual(formulasDoTexto(MARCACAO), ['b:=2\\cdot a', 'b=']);
  assert.deepEqual(formulasDoTexto('[x_\\{1\\}=]{formula}'), ['x_{1}=']);
  assert.deepEqual(formulasDoTexto('\\[x\\]{formula} e [y]{sublinhado}'), [], 'escapado ou outro atributo: não é fórmula');
  assert.match(formato, /\[LaTeX\]\{formula\}/, 'FORMATO 7 documenta');
});

test('na tela, a fórmula é um pedaço fora da edição do texto, e volta do HTML', () => {
  const html = textoParaHtml(lerTexto(MARCACAO));
  assert.match(html, /<span class="formula-em-linha" contenteditable="false" data-latex="b:=2\\cdot a"/);
  assert.match(html, /<math-field read-only tabindex="-1">b=<\/math-field>/);
  assert.equal(escreverTexto(htmlParaTexto(html)), MARCACAO);
  // o resultado desenhado dentro do pedaço não entra no texto (só o data-latex conta)
  const comResultado = html.replace('>b=</math-field>', '>b=6</math-field>');
  assert.equal(escreverTexto(htmlParaTexto(comResultado)), MARCACAO);
  // colado de fora: sem endereço nem HTML dentro do LaTeX
  assert.equal(latexSeguro('\\href{http://x}{a}+\\htmlData{x}{b}'), '{http://x}{a}+{x}{b}');
  assert.equal(htmlParaTexto('<p>a <span data-latex="\\url{x}">z</span></p>')[0].trechos[1].formula, '{x}');
  assert.match(formulaHtml('a<b'), /data-latex="a&lt;b"/, 'escapado no HTML');
});

test('inserir pela barrinha e pelo Ctrl+Shift+F; dentro do texto a tecla é do texto', () => {
  assert.equal(atalhoDoTexto('Ctrl+Shift+F'), 'formula');
  assert.equal(comandoDoAtalho('Ctrl+Shift+F', true, false), null, 'a folha deixa passar');
  assert.ok(secoesDeAtalhos().find((s) => s.titulo === 'Dentro do texto').linhas.some((l) => l.tecla === 'Ctrl+Shift+F'));
  assert.match(rico, /aria-label="Fórmula no texto"[\s\S]*onclick=\{inserirFormula\}/, 'botão na barrinha');
  assert.match(rico, /if \(acao === "formula"\) inserirFormula\(\);/);
  assert.match(rico, /<MathField editable=\{true\} autofocus=\{true\}/, 'editor 2D da fórmula');
});

test('o pedido ao motor leva cada fórmula na posição do texto, com o id combinado com o motor', () => {
  assert.equal(idDaFormulaNoTexto('t1', 2), 't1~f2');
  assert.match(motor, /return f"\{id_texto\}~f\{k\}"/, 'o motor usa o mesmo id');
  assert.match(motor, /PASSO_X_MM = 0\.001/);
  assert.equal(PASSO_DA_FORMULA_NO_TEXTO, 0.001);
  assert.match(folhaSvelte, /itensDoMotor\(folha, /);
  const r = { id: 't1', tipo: 'texto', pagina: 2, x: 20, y: 25, w: 35, h: 9, conteudo: '[q=]{formula} e [r=]{formula}' };
  assert.deepEqual(itensDoMotor({ ...novaFolha(), regioes: [r] }), [
    { id: 't1~f1', x: 20.001, y: 25, pagina: 2, latex: 'q=' },
    { id: 't1~f2', x: 20.002, y: 25, pagina: 2, latex: 'r=' },
  ]);
  assert.match(folhaSvelte, /resultadosDoTexto=\{r\.tipo === "texto"/, 'o resultado volta para o texto');
  assert.match(folhaSvelte, /if \(mf\.closest\("\.editor-formula"\)\) return;/, 'o autocompletar não grava a fórmula no lugar do texto');
});

test('na cópia como imagem, a fórmula sai em 2D no meio da linha, com o resultado', () => {
  const regiao = { id: 't1', tipo: 'texto', pagina: 1, x: 20, y: 20, w: 150, h: 10, conteudo: 'Vale [b=]{formula} aqui.' };
  const resultados = { 't1~f1': { tipo: 'pergunta', valor_latex: '6' } };
  const { svg } = montarSvg([regiao], resultados, { fundo: 'branco' });
  assert.match(svg, /<text [^>]*>Vale <\/text>/);
  assert.equal(formulasDoSvg(svg).length, 1, 'a fórmula do MathJax');
  assert.match(svg, /<text [^>]*> aqui\.<\/text>/);
  const sem = montarSvg([regiao], {}, { fundo: 'branco' }).svg;
  assert.ok(svg.length > sem.length, 'com o resultado (= 6), o desenho é maior');
  const xVale = Number(/<text x="([\d.]+)"[^>]*>Vale/.exec(svg)[1]);
  const xAqui = Number(/<text x="([\d.]+)"[^>]*> aqui/.exec(svg)[1]);
  const xForm = formulasDoSvg(svg)[0].x;
  assert.ok(xVale < xForm && xForm < xAqui, 'na ordem da linha');
});
