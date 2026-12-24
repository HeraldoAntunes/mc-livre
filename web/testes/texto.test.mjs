// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// texto formatado (src/folha/texto.ts), sem janela: marcação <-> árvore <-> HTML, lista fechada e escape.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { lerTexto, escreverTexto, textoParaHtml, htmlParaTexto } from '../src/folha/texto.ts';

const EXEMPLOS = [
  '# Divisor de tensão',
  '## Dados de entrada {alinhar=centro}',
  'Entrada de **12 V**, saída para o *conversor* A/D.',
  '**negrito *e itálico* juntos**',
  'Cuidado: [importante]{sublinhado cor=#c00000} e [nota]{fonte=serif tamanho=14}',
  '- primeiro item\n- segundo **item**',
  '1. passo um\n2. passo dois',
  'Texto à direita {alinhar=direita}',
  'símbolos \\* \\[ \\] \\{ \\} \\\\ ficam',
];

for (const m of EXEMPLOS) {
  test(`ida e volta: ${m.split('\n')[0]}`, () => {
    const arvore = lerTexto(m);
    assert.equal(escreverTexto(arvore), m, 'marcação -> árvore -> marcação');
    assert.deepEqual(htmlParaTexto(textoParaHtml(arvore)), arvore, 'árvore -> HTML -> árvore');
  });
}

test('HTML do contenteditable (comandos do WebView2) vira marcação', () => {
  const html = '<div><b>Título</b> com <span style="color: rgb(192, 0, 0); text-decoration: underline;">cor</span></div>'
    + '<div style="text-align: center;"><i>meio</i></div><ul><li>a</li><li><font color="#00f" face="Arial" size="5">b</font></li></ul>'
    + '<h1>Grande</h1><div><br></div><div>fim</div>';
  assert.equal(escreverTexto(htmlParaTexto(html)),
    '**Título** com [cor]{sublinhado cor=#c00000}\n*meio* {alinhar=centro}\n- a\n- [b]{cor=#0000ff fonte=Arial tamanho=18}\n# Grande\n\nfim');
});

test('o que não está na lista some, e nada é executado', () => {
  const html = '<div onclick="alert(1)">oi<script>alert(2)</script><img src=x onerror=alert(3)>'
    + '<a href="javascript:alert(4)">link</a><span style="color: url(javascript:x); font-family: evil">x</span></div>';
  const m = escreverTexto(htmlParaTexto(html));
  assert.equal(m, 'oilinkx');
  assert.ok(!textoParaHtml(lerTexto('<script>alert(1)</script>')).includes('<script'));
  assert.equal(textoParaHtml(lerTexto('a < b & "c"')), '<div>a &lt; b &amp; &quot;c&quot;</div>');
});

test('atributos fora da lista não entram', () => {
  assert.equal(escreverTexto(lerTexto('[x]{cor=vermelho fonte=Comic tamanho=500}')), '[x]{tamanho=72}');
});

// ---- título de nível 3 ----
test('título de nível 3 vai e volta pela marcação e pelo HTML', () => {
  const m = '# Um\n## Dois\n### Três {alinhar=centro}\nTexto **forte**';
  const blocos = lerTexto(m);
  assert.equal(blocos[2].tipo, 'h3');
  assert.equal(blocos[2].alinhar, 'centro');
  assert.equal(escreverTexto(blocos), m);
  const html = textoParaHtml(blocos);
  assert.match(html, /<h3 style="text-align: center">Três<\/h3>/);
  assert.equal(escreverTexto(htmlParaTexto(html)), m);
  assert.equal(escreverTexto(htmlParaTexto('<h4>Quatro</h4><h6>Seis</h6>')), '### Quatro\n### Seis');
  assert.equal(escreverTexto(lerTexto('#### não é título')), '#### não é título');
});
