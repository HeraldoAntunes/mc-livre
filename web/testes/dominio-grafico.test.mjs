// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { desenharGrafico } from '../src/folha/grafico.ts';
import { montarSvg } from '../src/folha/copiaImagem.ts';

const s = {nome:'f(x)', tipo:'funcao', modo:'linha', x:[-3,-2,-1,1,2,3], y:[-1/3,-1/2,-1,1,1/2,1/3]};
function grafico(trechos, serie={}, info={}) {
  return {escala_x:'linear',escala_y:'linear',series:[{...s,...serie,tracado:{trechos,...info}}]};
}
const tamanhos = svg => [...svg.matchAll(/<polyline [^>]*points="([^"]+)"/g)].map(m=>m[1].split(' ').length);
function copia(g) {
  return montarSvg([{id:'g',tipo:'grafico',pagina:1,x:5,y:25,w:120,h:80,conteudo:'curva: f(x)'}],
    {g:{grafico:g}},{fundo:'branco'}).svg;
}

test('uma mesma nuvem de pontos obedece aos trechos do motor, qualquer que seja o nome', () => {
  for (const nome of ['f(x)','1/x','1/(x*x+0.01)','trecho']) {
    for (const [intervalos,esperado] of [[[[0,5]],[6]], [[[0,2],[3,5]],[3,3]], [[[0,1],[2,3],[4,5]],[2,2,2]]]) {
      const g = grafico(intervalos,{nome});
      assert.deepEqual(tamanhos(desenharGrafico(g)),esperado);
      assert.deepEqual(tamanhos(copia(g)),esperado);
    }
  }
});

test('pontos isolados são visíveis e o aviso de incerteza também sai na cópia', () => {
  const g=grafico(s.x.map((_,i)=>[i,i]),{}, {incerto:true,aviso:'Continuidade incerta. Divida o intervalo.'});
  for (const svg of [desenharGrafico(g),copia(g)]) {
    assert.deepEqual(tamanhos(svg),[]);
    assert.equal((svg.match(/<circle /g)??[]).length,6);
    assert.match(svg,/Continuidade incerta/);
  }
});

test('a ordem é a do parâmetro e um nulo não é ligado nem se o plano estiver incompleto', () => {
  const g=grafico([[0,1],[2,5]],{tipo:'parametrica',x:[2,1,0,1,2,3]});
  assert.deepEqual(tamanhos(desenharGrafico(g)),[2,4]);
  const n=grafico([[0,5]],{y:[0,1,null,10,11,12]});
  assert.deepEqual(tamanhos(desenharGrafico(n)),[2,3]);
  assert.deepEqual(tamanhos(desenharGrafico(grafico([]))),[]);
});
