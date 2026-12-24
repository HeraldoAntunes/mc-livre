// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {montarSvg,pixels} from '../src/folha/copiaImagem.ts';
import {desenhoDoResultado} from '../src/folha/resultado.ts';
import {formulasDoSvg,caixaDaFormula} from './apoio/formulas-svg.mjs';

const aviso='⚠ não conferido: divida o intervalo ou confira à mão';
const formulas=[String.raw`\int_{\frac{1}{2}}^2 1\,\mathrm{d}x=`,String.raw`\int_{0}^{2^{13}} 1\,\mathrm{d}x=`];
function montar(dist, selo, coluna=false) {
  const linhas=formulas.map((conteudo,i)=>({id:'r'+i,tipo:'formula',pagina:1,x:14,y:20+i*dist,w:120,h:16,conteudo}));
  if (coluna) linhas.push({...linhas[0],id:'r2',x:49});
  const dados={r0:{tipo:'pergunta',valor_latex:'1{,}5',selo},
      r1:{tipo:'pergunta',valor_latex:'8192',selo:aviso}};
  return montarSvg(linhas,dados,{fundo:'branco'});
}
for (const dist of [17,21,24]) for (const selo of ['conferido',aviso]) {
  test('J01, selo fora da fórmula seguinte, '+dist+' mm, '+selo,()=>{
    const {svg,larguraMm}=montar(dist,selo);
    const [primeiro,segundo]=svg.split('</text>');
    const nota=primeiro.match(/<text x="([^"]+)" y="([^"]+)"/);
    const inicio=caixaDaFormula(formulasDoSvg(segundo)[0],formulas[1]).y;
    const resposta=desenhoDoResultado({tipo:'pergunta',valor_latex:'1{,}5',selo},formulas[0]).latex;
    const valor=caixaDaFormula(formulasDoSvg(primeiro).at(-1),resposta);
    assert.equal(formulasDoSvg(primeiro).length,2);
    assert.ok(+nota[1] > valor.x+valor.larg);
    assert.ok(+nota[1]<larguraMm && primeiro.endsWith(selo));
    for (const ppp of [300,600]) assert.ok(pixels(inicio,ppp)>pixels(Number(nota[2])+1.5,ppp));
  });
}
test('J01, uma fórmula à direita impede que o selo ocupe sua coluna',()=>{
  const {svg}=montar(24,'conferido',true);
  assert.equal(Number(svg.match(/<text x="([^"]+)"/)[1]),3);
});
