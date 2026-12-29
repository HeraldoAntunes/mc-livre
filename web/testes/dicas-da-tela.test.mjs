// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
import test from 'node:test';
import assert from 'node:assert/strict';
import { latexParaTexto } from '../src/folha/procurar.ts';
import { contaNoTexto, anguloSemGrau, pareceConta, comBarra } from '../src/folha/dicasDaTela.ts';
test('C5: a conta que virou texto', () => {
  for (const [t, nome] of [['area total:=5', 'area_total'], ['massa do bloco := 5\n2+2=', 'massa_bloco'], ['área total:=5', 'área_total'], ['notas\n2+2=', ''], ['3*x + 1 =', '']]) assert.equal(contaNoTexto(t), nome, t);
  for (const t of ['Lista 3', 'O valor de a =', 'temos 3 + 2 pessoas =', 'F = m a', 'veja $x:=5$ aqui', 'questão 2: a+b', '']) assert.equal(contaNoTexto(t), null, t);
});
test('C7: ângulo inteiro com cara de grau', () => {
  assert.equal(anguloSemGrau('\\sin\\left(30\\right)='), 'sen(30°)'); assert.equal(anguloSemGrau('2\\cdot\\operatorname{sen}\\left(45\\right)'), 'sen(45°)'); assert.equal(anguloSemGrau('\\operatorname{tg}\\left(360\\right)'), 'tg(360°)');
  for (const l of ['\\sin\\left(30\\degree\\right)', '\\sin\\left(31\\right)', '\\sin\\left(5\\right)', '\\sin\\left(375\\right)', '\\sin\\left(30\\pi\\right)', '\\sin\\left(x\\right)', '\\arcsin\\left(30\\right)', '\\sin\\left(0{,}15\\right)']) assert.equal(anguloSemGrau(l), null, l);
});
test('C10: só o que parece conta', () => {
  for (const l of ['3+', 'a+b', '2,,5', '\\sqrt{}', '2^{^{a}b}', '\\frac{1}{}']) assert.equal(pareceConta(l), true, l);
  for (const l of ['Lista', 'x', '12', '2{,}5', 'Prova\\:final', 'questão\\:1-a']) assert.equal(pareceConta(l), false, l);
});
test('o trecho citado no aviso não perde a barra', () => {
  for (const [l, t] of [['\\cdot\\frac{\\sqrt{i}}{n}', '·√i/n'], ['+\\frac13', '+1/3'], ['\\:+\\:\\frac{1}{\\:3}', '+1/3'], ['\\:+\\:4\\:\\cdot\\:L\\:\\cdot\\:3', '+4·L·3'], ['+x^{\\:2\\:}', '+x^2'], ['\\cdot\\frac{x^{2}}{\\sqrt{a+b}}', '·(x^2)/√(a+b)'], ['+\\frac{\\frac{a}{b}}{2{,}5}', '+(a/b)/2,5'], ['\\cdot3^{\\frac12}', '·3^(1/2)'], ['+\\frac{v_{1}}{2}', '+v_1/2']]) assert.equal(latexParaTexto(comBarra(l)), t, l);
});
