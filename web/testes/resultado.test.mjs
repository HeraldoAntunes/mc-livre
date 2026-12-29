// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// o desenho do resultado (src/folha/resultado.ts), sem janela. A tela desenha o LaTeX de
// desenhoDoResultado no MathLive; a cópia como imagem desenha o MESMO LaTeX no MathJax (copiaImagem.ts); o PDF e a
// impressão imprimem a tela. Os blocos abaixo têm a forma que o motor manda (FORMATO 3.4 a 3.7). Dados sintéticos.
import { resultadoNaTela } from '../src/naTela.ts';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { desenhoDoResultado, latexDaTabela, LINHAS_DA_TABELA, textoDasEscondidas } from '../src/folha/resultado.ts';
import { montarSvg } from '../src/folha/copiaImagem.ts';
import { formulaParaSvg } from '../src/folha/formulaSvg.ts';
import { opcoesDoPedido, folhaDoPedido, comOpcoesDaRegiao, comOpcoesDaFolha, opcoesDaRegiao, opcoesDaFolha } from '../src/folha/numeros.ts';
import { novaFolha } from '../src/folha/modelo.ts';

const MATRIZ = { tipo: 'pergunta', nome: 'A', tipo_valor: 'matriz', valor_latex: '\\begin{bmatrix}1&2\\\\3&4\\end{bmatrix}', dimensao: [2, 2] };
const faixa = (n) => ({
  tipo: 'pergunta', nome: 'y', tipo_valor: 'matriz', dimensao: [n, 1], valor_latex: '\\begin{bmatrix}0\\end{bmatrix}',
  tabela: { linhas: n, colunas: [
    { titulo: 'x', titulo_latex: 'x', unidade: 'm', valores_latex: Array.from({ length: n }, (_, i) => String(i)) },
    { titulo: 'y', titulo_latex: 'y', unidade: 'm^2', valores_latex: Array.from({ length: n }, (_, i) => String(i * i)) }] },
});
const COMPLEXO_RET = { tipo: 'pergunta', nome: 'z', tipo_valor: 'complexo', valor_latex: '3+4\\mathrm{i}', partes: [3, 4] };
const COMPLEXO_POLAR = { tipo: 'pergunta', nome: 'z', tipo_valor: 'complexo', valor_latex: '5\\angle 53{,}13\\degree', partes: [3, 4] };
const MAIS_MENOS = { tipo: 'pergunta', nome: 'x', tipo_valor: 'matriz', valor_latex: '\\begin{bmatrix}2\\\\-3\\end{bmatrix}', mais_menos: true, valores_latex: ['2', '-3'] };
const SETA = { tipo: 'pergunta', tipo_valor: 'simbolico', valor_latex: 'a^{2}+2\\cdot a\\cdot b+b^{2}' };
const SETA_DEF = { tipo: 'funcao', nome: 'f', tipo_valor: 'simbolico', valor_latex: 'c+x^{2}' };
const SETA_MATRIZ = { tipo: 'pergunta', tipo_valor: 'simbolico', valor_latex: '\\begin{bmatrix}2\\cdot a&2\\cdot b\\end{bmatrix}', dimensao: [1, 2] };
const TEXTO = { tipo: 'pergunta', nome: 't', tipo_valor: 'texto', valor_latex: '\\text{"aço 1020"}' };

test('matriz em 2D: o bmatrix do motor, como veio', () => {
  assert.equal(desenhoDoResultado(MATRIZ, 'A=').latex, MATRIZ.valor_latex);
});

test('faixa vira tabela, com a unidade no título; até 50 linhas e "mostrar tudo"', () => {
  const curta = desenhoDoResultado(faixa(3), 'y=');
  assert.equal(curta.escondidas, 0);
  assert.equal(curta.latex, '\\begin{array}{c|c}\\underline{x\\;\\left\\lbrack\\mathrm{m}\\right\\rbrack}&'
    + '\\underline{y\\;\\left\\lbrack\\mathrm{m^2}\\right\\rbrack}\\\\0&0\\\\1&1\\\\2&4\\end{array}');
  const longa = desenhoDoResultado(faixa(120), 'y=');
  assert.equal(longa.escondidas, 120 - LINHAS_DA_TABELA);
  assert.equal(longa.latex.split('\\\\').length, 1 + LINHAS_DA_TABELA + 1, 'título, 50 linhas e as reticências');
  assert.match(longa.latex, /\\vdots&\\vdots\\end\{array\}$/);
  const toda = desenhoDoResultado(faixa(120), 'y=', true);
  assert.equal(toda.escondidas, 0);
  assert.equal(toda.latex.split('\\\\').length, 121);
  assert.equal(textoDasEscondidas(70), 'mais 70 linhas');
  assert.equal(textoDasEscondidas(1), 'mais 1 linha');
  assert.equal(latexDaTabela({ linhas: 0, colunas: [] }).latex, null);
});

test('complexo nas duas formas (o motor manda na forma escolhida)', () => {
  assert.equal(desenhoDoResultado(COMPLEXO_RET, 'z=').latex, '3+4\\mathrm{i}');
  assert.equal(desenhoDoResultado(COMPLEXO_POLAR, 'z=').latex, '5\\angle 53{,}13\\degree');
});

test('± como "x = 2 e x = −3" (o "x =" de antes é a própria fórmula)', () => {
  assert.equal(desenhoDoResultado(MAIS_MENOS, 'x=').latex, '2\\;\\text{e}\\;x=-3');
  // sem nome (uma conta perguntada), só os valores
  assert.equal(desenhoDoResultado({ ...MAIS_MENOS, nome: null }, '\\left(1\\pm2\\right)=').latex, '2\\;\\text{e}\\;-3');
});

test('→ na pergunta, numa definição de função e com matriz simbólica; texto', () => {
  assert.equal(desenhoDoResultado(SETA, '\\left(a+b\\right)^2\\to').latex, SETA.valor_latex);
  assert.equal(desenhoDoResultado(SETA_DEF, 'f\\left(x\\right):=x^2+c\\to').latex, 'c+x^{2}');
  assert.equal(desenhoDoResultado(SETA_MATRIZ, 'M\\cdot2\\to').latex, SETA_MATRIZ.valor_latex);
  assert.equal(desenhoDoResultado(TEXTO, 't=').latex, '\\text{"aço 1020"}');
});

test('definição numérica e erro não mostram nada depois', () => {
  assert.equal(desenhoDoResultado({ ...MATRIZ, tipo: 'definicao' }, 'A:=').latex, null);
  assert.equal(desenhoDoResultado({ ...MATRIZ, erro: 'dimensão' }, 'A=').latex, null);
  assert.equal(desenhoDoResultado(undefined).latex, null);
});

// A mesma saída na tela, no PDF e na imagem: a imagem desenha, com o MathJax, exatamente o LaTeX que a tela entrega ao
// MathLive (e o PDF imprime a tela). Conferido peça por peça no SVG montado.
test('a cópia como imagem desenha o mesmo LaTeX da tela, para cada tipo novo', () => {
  const casos = [['A=', MATRIZ], ['y=', faixa(3)], ['z=', COMPLEXO_RET], ['z=', COMPLEXO_POLAR], ['x=', MAIS_MENOS],
    ['\\left(a+b\\right)^2\\to', SETA], ['f\\left(x\\right):=x^2+c\\to', SETA_DEF], ['M\\cdot2\\to', SETA_MATRIZ], ['t=', TEXTO]];
  casos.forEach(([conteudo, bloco], k) => {
    const regiao = { id: `r${k}`, tipo: 'formula', pagina: 1, x: 20, y: 20, w: 40, h: 10, conteudo };
    const m = montarSvg([regiao], { [regiao.id]: bloco }, { fundo: 'branco' });
    const tela = desenhoDoResultado(bloco, conteudo).latex;
    assert.ok(tela, conteudo);
    assert.ok(m.svg.includes(formulaParaSvg(tela).corpo), `imagem diferente da tela: ${conteudo}`);
  });
});

test('tabela longa: a imagem segue o "mostrar tudo" da tela e avisa as linhas recolhidas', () => {
  const regiao = { id: 'r1', tipo: 'formula', pagina: 1, x: 20, y: 20, w: 40, h: 10, conteudo: 'y=' };
  const recolhida = montarSvg([regiao], { r1: faixa(60) }, { fundo: 'branco' });
  assert.ok(recolhida.svg.includes(formulaParaSvg(resultadoNaTela(desenhoDoResultado(faixa(60), 'y=').latex)).corpo));
  assert.ok(recolhida.svg.includes('mais 10 linhas'));
  const aberta = montarSvg([regiao], { r1: faixa(60) }, { fundo: 'branco', tabelasTodas: ['r1'] });
  assert.ok(aberta.svg.includes(formulaParaSvg(resultadoNaTela(desenhoDoResultado(faixa(60), 'y=', true).latex)).corpo));
  assert.ok(!aberta.svg.includes('mais 10 linhas'));
  assert.ok(aberta.alturaMm > recolhida.alturaMm);
});

test('forma do complexo e ângulo: na região e na folha, e no pedido ao motor', () => {
  let f = novaFolha();
  assert.deepEqual(folhaDoPedido(f), { substituir: false }, 'de fábrica: retangular e grau, sem chave');
  f = comOpcoesDaFolha(f, { casas: null, notacao: 'automatica', complexo: 'polar', angulo: 'radiano' });
  assert.deepEqual(opcoesDaFolha(f), { casas: null, notacao: 'automatica', complexo: 'polar', angulo: 'radiano' });
  assert.equal(folhaDoPedido(f).complexo, 'polar');
  assert.equal(folhaDoPedido(f).angulo, 'radiano');
  f = comOpcoesDaRegiao(f, 'r1', { casas: null, notacao: 'automatica', complexo: 'retangular', angulo: 'grau' });
  assert.deepEqual(opcoesDaRegiao(f, 'r1'), { casas: null, notacao: 'automatica', complexo: 'retangular', angulo: 'grau' });
  assert.deepEqual(opcoesDoPedido(f, 'r1'), { notacao: 'automatica', complexo: 'retangular', angulo: 'grau' });
  f = comOpcoesDaFolha(f, { casas: null, notacao: 'automatica', complexo: 'retangular', angulo: 'grau' });
  assert.equal(f.extras.cabecalho_extra.complexo, undefined, 'a fábrica não grava chave');
});

test('Erros orientam a correção e preservam o diagnóstico em tela e imagem', async () => {
  const { aviso } = await import('../src/folha.ts');
  const r = { id: 'r', tipo: 'formula', pagina: 1, x: 20, y: 20, w: 40, h: 10, conteudo: 'f=' };
  for (const [erro, dica] of [
    ['divisão por zero', 'Revise o denominador'],
    ['unidades que não combinam: m + s', 'Some ou subtraia'],
    ['a unidade pedida (s) não combina com o resultado (m)', 'Escolha uma unidade'],
  ]) {
    const bloco = Object.freeze({ erro });
    assert.ok(aviso(bloco).startsWith(erro));
    assert.ok(aviso(bloco).includes(dica), erro);
    const imagem = montarSvg([r], { r: bloco }, { fundo: 'branco' });
    assert.ok(imagem.svg.includes(aviso(bloco)));
  }
  assert.equal(aviso({ aviso: 'aviso original' }), 'aviso original');
  assert.equal(aviso({ erro: 'erro original', aviso: 'outro' }), 'erro original');
});

test('a resposta em letras que não cabe sai em linhas: uma por solução, e a condição por último', async () => {
  const { emLinhas } = await import('../src/folha/resultado.ts');
  const linhas = (x) => emLinhas(x).split('\\\\[0.3em]').length;
  assert.equal(linhas('u=2\\cdot n+\\operatorname{arcsen}\\left(c\\right)\\ \\text{ ou }\\ u=\\pi,\\quad\\text{se }-1 \\leq c \\leq 1,\\ n\\text{ inteiro}'), 3);
  assert.equal(linhas('u=a\\ \\text{ или }\\ u=b,\\quad\\text{если }a>0'), 3);
  for (const x of ['x^{2}+1', '3', '\\frac{a,\\quad\\text{se }b}{2}', '\\begin{bmatrix}1&2\\end{bmatrix}']) assert.equal(emLinhas(x), x);
});
