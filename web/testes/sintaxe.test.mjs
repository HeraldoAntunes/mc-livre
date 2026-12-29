// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A fórmula no idioma da tela, ida e volta sem perda (src/sintaxe.ts). O corpo (apoio/formulas-neutras.json) saiu do motor: 300 árvores sorteadas, as
// fórmulas do guia e dos exemplos e os exemplos da paleta.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { latexParaTela, latexParaNeutro, linearParaTela, linearParaNeutro, graficoParaTela, graficoParaNeutro, numeroNaTela, milharDuvidoso, contagem } from '../src/sintaxe.ts';

const ler = (p) => JSON.parse(readFileSync(new URL(p, import.meta.url), 'utf8'));
const CORPO = ler('./apoio/formulas-neutras.json'), FUNCOES = ler('../../idiomas/funcoes.json').funcoes;
const IDIOMAS = ['pt-BR', 'en', 'es', 'zh', 'ru'], COM_PONTO = ['en', 'zh'];
const APELIDO = new RegExp(`(?<![\\p{L}\\p{N}_])(${Object.values(FUNCOES).flatMap((f) => f.apelidos_em_portugues).join('|')})(?![\\p{L}\\p{N}_])`, 'u');

test('o português não passa por conversão nenhuma', () => {
  for (const { latex, linear } of CORPO) {
    assert.equal(latexParaTela(latex, 'pt-BR'), latex); assert.equal(latexParaNeutro(latex, 'pt-BR'), latex);
    if (linear) assert.equal(linearParaNeutro(linearParaTela(linear, 'pt-BR'), 'pt-BR'), linear);
  }
});

for (const id of IDIOMAS) {
  test(`${id}: neutra, tela e neutra de novo dá a mesma fórmula`, () => {
    let exatas = 0;
    for (const { latex, linear } of CORPO) {
      for (const [f, tela, neutro] of [[latex, latexParaTela, latexParaNeutro], [linear, linearParaTela, linearParaNeutro]]) {
        if (!f) continue;
        const volta = neutro(tela(f, id), id);
        // quem escreveu sen recebe sin, o nome oficial: a volta seguinte já não muda nada
        if (id !== 'pt-BR' && APELIDO.test(f)) assert.equal(neutro(tela(volta, id), id), volta, f);
        else { assert.equal(volta, f, tela(f, id)); exatas++; }
      }
    }
    assert.ok(exatas > 1500, `${exatas} idas e voltas exatas`);
  });
}

test('na tela em inglês e em chinês não sobra vírgula decimal nem ponto e vírgula', () => {
  for (const id of COM_PONTO) for (const { latex, linear } of CORPO) {
    const semTexto = (t) => t.replace(/\\text\s*\{.*?\}|"[^"]*"/g, '').replace(/\\[;,]/g, '');
    assert.doesNotMatch(semTexto(latexParaTela(latex, id)), /\{,\}|;/, latex);
    if (linear) assert.doesNotMatch(semTexto(linearParaTela(linear, id)), /;|\d,\d/, linear);
  }
});

test('os exemplos do plano, lado a lado', () => {
  for (const [neutro, tela] of [
    ['R_2 := 4,7 [kΩ]', 'R_2 := 4.7 [kΩ]'], ['y := round(2,675; 2)', 'y := round(2.675, 2)'], ['m := media(v)', 'm := mean(v)'],
    ['k := se(a > 0 e b > 0; 1; 0)', 'k := if(a > 0 and b > 0, 1, 0)'], ['x := 0; 0,5..10', 'x := 0, 0.5..10'],
    ['t := "aço 1020; tipo A"', 't := "aço 1020; tipo A"'], ['M := [1,5; 2 | 3; 4]', 'M := [1.5, 2 | 3, 4]'],
    ['s := soma(v) + sum(i; 1; 3; i)', 's := total(v) + sum(i, 1, 3, i)'], ['p := não a ou b', 'p := not a or b'],
    ['v_[2; 1] =', 'v_[2, 1] ='], ['x := 2 [m^0,5]', 'x := 2 [m^0.5]'],
  ]) { assert.equal(linearParaTela(neutro, 'en'), tela); assert.equal(linearParaNeutro(tela, 'en'), neutro); }
  assert.equal(linearParaTela('a := sen(30°) + raiz(2)', 'en'), 'a := sin(30°) + sqrt(2)');
  assert.equal(linearParaTela('m := media(v; 1,5)', 'es'), 'm := mean(v; 1,5)');
  assert.equal(linearParaTela('m := media(v; 1,5)', 'ru'), 'm := mean(v; 1,5)');
});

test('o LaTeX do editor', () => {
  for (const [neutro, tela] of [
    ['R_{2}:=4{,}7\\left\\lbrack \\mathrm{kΩ}\\right\\rbrack ', 'R_{2}:=4.7\\left\\lbrack \\mathrm{kΩ}\\right\\rbrack '],
    ['\\operatorname{se}\\left(a>0\\operatorname{e}b>0;1;0\\right)=', '\\operatorname{if}\\left(a>0\\operatorname{and}b>0,1,0\\right)='],
    ['v_{\\left\\lbrack 2;1\\right\\rbrack}=', 'v_{\\left\\lbrack 2,1\\right\\rbrack}='],
    ['\\sum_{i=1}^{3}2{,}5\\cdot i=', '\\sum_{i=1}^{3}2.5\\cdot i='],
    ['\\int_{0}^{1{,}5}x\\,\\mathrm{d}x=', '\\int_{0}^{1.5}x\\,\\mathrm{d}x='],
    ['x\\;\\text{"a; 1,5"}', 'x\\;\\text{"a; 1,5"}'],
    ['x:=0;0{,}5\\ldots 10', 'x:=0,0.5\\ldots 10'],
  ]) { assert.equal(latexParaTela(neutro, 'en'), tela); assert.equal(latexParaNeutro(tela, 'en'), neutro); }
  assert.equal(latexParaTela('\\operatorname{sen}\\left(x\\right)', 'en'), '\\sin\\left(x\\right)');
  assert.equal(latexParaNeutro('mean\\left(v\\right)=', 'en'), '\\operatorname{media}\\left(v\\right)=', 'o nome digitado letra a letra');
  assert.equal(latexParaTela('v_{\\operatorname{media}}+e^{x}', 'en'), 'v_{\\operatorname{media}}+e^{x}', 'subscrito e número de Euler não mudam');
});

test('o nome da folha vence', () => {
  const minha = new Set(['trace']);
  assert.equal(linearParaTela('trace(x) + traço(M)', 'en', minha), 'trace(x) + traço(M)', 'o da função pronta fica com o nome oficial, para não se confundir');
  assert.equal(linearParaNeutro('trace(x) + traço(M)', 'en', minha), 'trace(x) + traço(M)');
  assert.equal(linearParaNeutro('trace(x) := x^2', 'en'), 'trace(x) := x^2', 'a definição que ainda não foi calculada');
  assert.equal(latexParaNeutro('\\operatorname{mean}\\left(x\\right):=x^{2}', 'en'), '\\operatorname{mean}\\left(x\\right):=x^{2}');
  assert.equal(linearParaNeutro('length := 5 [m]', 'en'), 'length := 5 [m]');
});

test('o ponto e vírgula digitado por costume também separa', () => {
  assert.equal(linearParaNeutro('round(2.675; 2)', 'en'), 'round(2,675; 2)');
});

test('1,000 sozinho é recusado com as duas saídas; dentro de função ou de faixa, separa', () => {
  const mil = { escrito: '1,000', inteiro: '1000', decimal: '1.000' };
  for (const id of COM_PONTO) {
    for (const t of ['1,000', 'x := 1,000', 'x:=1,000\\left\\lbrack \\mathrm{m}\\right\\rbrack ', '2*1,000 =']) assert.deepEqual(milharDuvidoso(t, id), mil, t);
    for (const t of ['round(1,000)', 'max\\left(1,200\\right)', '[1,000 | 2,000]', '100,200..1000', '1,5', 'v_[1,200]', '0,100\\ldots 1000', '"1,000"', 'a_1,000', '1.000']) assert.equal(milharDuvidoso(t, id), null, t);
  }
  assert.deepEqual(milharDuvidoso('1,234,567', 'en'), { escrito: '1,234,567', inteiro: '1234567', decimal: null });
  assert.deepEqual(milharDuvidoso('1,234.56', 'en'), { escrito: '1,234.56', inteiro: '1234.56', decimal: null });
  for (const id of ['pt-BR', 'es', 'ru']) assert.equal(milharDuvidoso('1,000', id), null, 'ali a vírgula é a decimal');
});

test('as linhas do gráfico: a tela traduz, o arquivo não muda', () => {
  const neutro = 'titulo: Tensão, saída\nvariavel: R_2\nde: 0,5 [kΩ]\nate: 10 [kΩ]\ncurva: se(R_2 > 1 [kΩ]; media(v); 2,5)\nnome: a; b\ncor: vermelho\ntraco: tracejado\nponto: 4,7 [kΩ]; 3,84 [V]\nmalha: 41; 21\nmesma_escala: nao\nescala_x: log';
  assert.equal(graficoParaTela(neutro, 'en'), 'title: Tensão, saída\nvariable: R_2\nfrom: 0.5 [kΩ]\nto: 10 [kΩ]\ncurve: if(R_2 > 1 [kΩ], mean(v), 2.5)\nname: a; b\ncolor: red\nline: dashed\npoint: 4.7 [kΩ], 3.84 [V]\nmesh: 41, 21\nsame_scale: no\nscale_x: log');
  for (const id of IDIOMAS) assert.equal(graficoParaNeutro(graficoParaTela(neutro, id), id), neutro, id);
  assert.equal(graficoParaNeutro(neutro.split('\n').slice(0, 2).join('\n'), 'en'), 'titulo: Tensão, saída\nvariavel: R_2', 'a palavra do arquivo também vale');
});

test('número pronto do motor', () => {
  assert.equal(numeroNaTela('1,23e4', 'en'), '1.23e4'); assert.equal(numeroNaTela('4,615', 'zh'), '4.615');
  assert.equal(numeroNaTela('4,615', 'ru'), '4,615');
});

// ---------- escritas que davam outra conta ----------

test('a função da folha com o nome oficial: o nome em inglês não vira o dela', () => {
  for (const [oficial, ingles] of [['media', 'mean'], ['ret', 'rect'], ['inversa', 'inverse'], ['traço', 'trace']]) {
    const folha = new Set([oficial]);
    assert.equal(linearParaNeutro(`${ingles}(v) =`, 'en', folha), `${ingles}(v) =`, 'media(v) seria a conta da pessoa');
    assert.equal(linearParaNeutro(linearParaTela(`${ingles}(v)`, 'en', folha), 'en', folha), `${ingles}(v)`);
    assert.equal(latexParaNeutro(`\\operatorname{${ingles}}\\left(v\\right)`, 'en', folha), `\\operatorname{${ingles}}\\left(v\\right)`);
  }
});

test('a variável com nome de função não esconde a função, como no motor', () => {
  assert.equal(linearParaNeutro('total := total(v)', 'en'), 'total := soma(v)');
  assert.equal(linearParaNeutro('v_[total(w)] := 50', 'en'), 'v_[soma(w)] := 50');
  assert.equal(linearParaNeutro('f(total) := total(total)', 'en'), 'f(total) := soma(total)');
  assert.equal(latexParaNeutro('\\operatorname{trace}:=\\operatorname{trace}\\left(A\\right)', 'en'), '\\operatorname{trace}:=\\operatorname{traço}\\left(A\\right)');
  assert.equal(linearParaTela('M_[3,5; derivada(0,125; x; x)] := media(v)', 'en'), 'M_[3.5, derivative(0.125, x, x)] := mean(v)');
});

test('a letra grega que começa um nome digitado letra a letra', () => {
  assert.equal(latexParaNeutro('\\Delta mean\\left(3\\right)=', 'en'), '\\Delta mean\\left(3\\right)=');
  assert.equal(latexParaTela('\\Delta media\\left(3\\right)', 'en'), '\\Delta media\\left(3\\right)');
  assert.equal(latexParaNeutro('2\\cdot mean\\left(v\\right)', 'en'), '2\\cdot \\operatorname{media}\\left(v\\right)');
});

test('o colchete e o := de dentro das aspas não contam', () => {
  for (const id of ['en', 'ru']) for (const t of ['x := [1; "]"; "sen(x)"]', 'x := [1; "se(1; 2)"; "]"; 2]', 't := juntar("a := b"; "c")'])
    assert.equal(linearParaNeutro(linearParaTela(t, id), id), t, id);
  assert.equal(linearParaNeutro('x := [1, "]", 2.5]', 'en'), 'x := [1; "]"; 2,5]');
  assert.equal(milharDuvidoso('x := "a\\" 1,000 b"', 'en'), null);
  assert.equal(milharDuvidoso('x:=\\text{"a\\} 1,000"}', 'en'), null);
});

test('o milhar com ponto, que a forma neutra aceita, sai sem separador e continua o mesmo número', () => {
  for (const [neutro, tela, volta] of [['1.234,56', '1234.56', '1234,56'], ['1.234.567', '1234567', '1234567'], ['1.234.567,8', '1234567.8', '1234567,8']]) {
    assert.equal(linearParaTela(neutro, 'en'), tela); assert.equal(linearParaNeutro(tela, 'en'), volta);
  }
  assert.equal(latexParaTela('1\\mathord{,}234{,}56', 'en'), '1234.56');
  assert.equal(linearParaTela('1.234,56', 'ru'), '1.234,56');
});

test('o expoente decimal da unidade: no LaTeX neutro, a vírgula sem chaves, que o motor lê', () => {
  assert.equal(latexParaNeutro('3\\left\\lbrack \\mathrm{m}^{0.5}\\right\\rbrack ', 'en'), '3\\left\\lbrack \\mathrm{m}^{0,5}\\right\\rbrack ');
  for (const t of ['0{,}5', '0,5']) assert.equal(latexParaTela(`3\\left\\lbrack \\mathrm{m}^{${t}}\\right\\rbrack `, 'en'), '3\\left\\lbrack \\mathrm{m}^{0.5}\\right\\rbrack ');
});

test('o número de Euler não vira and; o "e" lógico vira, mesmo com e definido na folha', () => {
  for (const [neutro, tela] of [['2\\cdot \\operatorname{\\mathrm{e}}', '2\\cdot \\operatorname{\\mathrm{e}}'], ['\\operatorname{e}+1', '\\operatorname{e}+1'], ['a>0\\operatorname{\\mathrm{e}}b>0', 'a>0\\operatorname{and}b>0'],
    ['a>0\\operatorname{e}\\operatorname{e}>1', 'a>0\\operatorname{and}\\operatorname{e}>1'], ['\\left(a\\right)\\operatorname{e}\\left(b\\right)', '\\left(a\\right)\\operatorname{and}\\left(b\\right)']]) assert.equal(latexParaTela(neutro, 'en'), tela);
  for (const [neutro, tela] of [['não e > 2', 'not e > 2'], ['a > 0 e e > 1', 'a > 0 and e > 1'], ['x > 1 e -2 < y', 'x > 1 and -2 < y'], ['2 * e + 1', '2 * e + 1']]) {
    assert.equal(linearParaTela(neutro, 'en', new Set(['e'])), tela); assert.equal(linearParaNeutro(tela, 'en'), neutro);
  }
  assert.equal(linearParaNeutro('p := 3 > 1and+2', 'en'), 'p := 3 > 1 e +2', 'sem o espaço, 1e+2 seria cem');
});

test('sem o parêntese logo depois, o nome é de variável', () => {
  assert.equal(latexParaNeutro('\\operatorname{total}^{2}\\left(x\\right)', 'en'), '\\operatorname{total}^{2}\\left(x\\right)');
  assert.equal(linearParaNeutro('total^2 * (x)', 'en'), 'total^2 * (x)');
});

test('v.mean é o nome v_mean', () => {
  assert.equal(linearParaNeutro('v.mean(3)', 'en'), 'v.mean(3)');
});

test('gráfico: maiúscula, ё russo e número da unidade', () => {
  assert.equal(graficoParaNeutro('color: Red\nLine: Dashed', 'en'), 'cor: vermelho\ntraco: tracejado');
  assert.equal(graficoParaTela('cor: Vermelho', 'en'), 'color: red');
  assert.equal(graficoParaNeutro('цвет: зеленый', 'ru'), 'cor: verde');
  assert.equal(graficoParaNeutro('unit_x: m^0.5', 'en'), 'unidade_x: m^0,5');
});

test('a pontuação larga do teclado chinês', () => {
  assert.equal(linearParaNeutro('max（1，2.5）', 'zh'), 'max(1; 2,5)');
  assert.equal(linearParaNeutro('t := “a，b”', 'zh'), 't := "a，b"', 'dentro das aspas não muda');
  assert.equal(graficoParaNeutro('标题：a', 'zh'), 'titulo: a');
  assert.deepEqual(milharDuvidoso('1，000', 'zh'), { escrito: '1,000', inteiro: '1000', decimal: '1.000' });
});

test('1,000 é recusado mesmo com uma faixa em outro lugar da fórmula', () => {
  assert.equal(milharDuvidoso('x := 1,000 + sum(i, 1..3, i)', 'en').escrito, '1,000');
  assert.equal(milharDuvidoso('100,200..1000', 'en'), null);
});

test('a contagem numa frase leva o milhar do idioma', () => {
  assert.equal(contagem(12000, 'pt-BR'), '12.000'); assert.equal(contagem(12000, 'en'), '12,000');
});

test('embaixo da barra da derivada num ponto, o número segue a escrita da língua; no nome, o subscrito não muda', () => {
  const barra = '\\left.\\frac{\\mathrm{d}}{\\mathrm{d}x}x^{2}\\right|_{x=1{,}234}';
  for (const l of COM_PONTO) { assert.equal(latexParaTela(barra, l), barra.replace('1{,}234', '1.234')); assert.equal(latexParaNeutro(latexParaTela(barra, l), l), barra); }
  for (const l of ['es', 'ru']) assert.equal(latexParaTela(barra, l), barra);
  assert.equal(latexParaTela('v_{1{,}2}', 'en'), 'v_{1{,}2}');
});
