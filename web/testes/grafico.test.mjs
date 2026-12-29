// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// desenho do gráfico em SVG (src/folha/grafico.ts), sem janela.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { desenharGrafico, marcas, formatarNumero, esc } from '../src/folha/grafico.ts';

// G03, dados de funções avaliadas em malha regular. Contar os vértices do
// traçado, sem contar o trecho curto que identifica a curva na legenda.
function trechos(f, n, tipo = 'funcao', malha = t => 2*t-1, nome = 'curva') {
  const x = Array.from({length:n}, (_,i)=>malha(i/(n-1)));
  const y = x.map(v=>Number.isFinite(f(v)) ? f(v) : null);
  const svg = desenharGrafico({escala_x:'linear', escala_y:'linear',
    series:[{nome, modo:'linha', tipo, x, y}]});
  return [...svg.matchAll(/<polyline [^>]*points="([^"]+)"/g)].map(m=>m[1].split(' ').length);
}

test('G03, separar os ramos de uma função com polo na amostra ou entre duas amostras', () => {
  assert.deepEqual(trechos(x=>1/x,100),[50,50]);
  assert.deepEqual(trechos(x=>1/x,101),[50,50]);
  for (const n of [100,101,400]) {
    for (const p of [-0.4,0.127,0.721]) {
      const malha = Array.from({length:n}, (_,i)=>2*(i/(n-1))-1);
      const ramos = [malha.filter(x=>x<p).length, malha.filter(x=>x>p).length];
      assert.deepEqual(trechos(x=>3/(x-p),n),ramos);
      assert.deepEqual(trechos(x=>500-3/(x-p),n),ramos);
    }
  }
  assert.deepEqual(trechos(x=>1/(x-2),100,'funcao',t=>4**t),[50,50]);
  assert.deepEqual(trechos(x=>1/x,100,'funcao',t=>1-2*t),[50,50]);
});

test('G03, preservar zeros reais, inclinações fortes, buracos e ligações explícitas', () => {
  for (const f of [x=>x,x=>1e7*x,x=>Math.sin(50*x),x=>Math.atan(1e5*x),x=>x**3-x,x=>7]) {
    assert.deepEqual(trechos(f,100),[100]);
  }
  assert.deepEqual(trechos(x=>x === 0 ? NaN : x,101),[50,50]);
  // Em ±1 e ±3 esta cúbica coincide com -9/x. As amostras vizinhas desfazem a dúvida.
  assert.deepEqual(trechos(x=>x**3-10*x,6,'funcao',t=>10*t-5),[6]);
  for (const tipo of ['vetores','parametrica','polar','pontos']) {
    assert.deepEqual(trechos(x=>1/x,100,tipo),[100]);
  }
});

test('H02, não transformar um denominador positivo em polo por arredondamento', () => {
  for (const nome of ['x/(x*x+1e-32)', 'x/(x^2+1/10^32)', 'x/(x^2+10^(-32))']) {
    assert.deepEqual(trechos(x=>x/(x*x+1e-32),100,'funcao',undefined,nome),[100],nome);
  }
  for (const n of [100,101]) {
    assert.deepEqual(trechos(x=>x/(x*x+1e-12),n,'funcao',undefined,'x/(x^2+10^(-12))'),[n]);
  }
});

test('G03 e H02, comparar polo com parte linear e raiz contínua em 432 malhas', () => {
  const erros = [];
  for (const n of [20,46,60,100,128,202]) for (const sentido of [1,-1]) {
    const malha = t => sentido*(2*t-1);
    for (const p of [-.453,-.2,0,.047,.127,.711]) {
      const antes = Array.from({length:n}, (_,i)=>malha(i/(n-1))).filter(x=>sentido*(x-p)<0).length;
      const separado = [antes,n-antes];
      const casos = [
        [x=>7-3/(x-p),separado], [x=>3/(x-p)+x,separado],
        [x=>(x-p)/((x-p)**2+1e-12),[n]], [x=>1e8*(x-p),[n]],
        [x=>Math.atan((x-p)*1e8),[n]], [x=>3/(x-p)+x,[n],'vetores'],
      ];
      casos.forEach(([f,esperado,tipo], i)=>{
        const obtido = trechos(f,n,tipo,malha);
        if (String(obtido)!==String(esperado)) erros.push({n,sentido,p,i,obtido});
      });
    }
  }
  assert.equal(erros.length,0,JSON.stringify(erros.slice(0,4)));
});

test('G03, separar a tangente nos polos, inclusive com intervalo invertido', () => {
  for (const n of [100,101,201,1000]) {
    const lado = Math.ceil(Math.PI/2*(n-1)/3);
    assert.deepEqual(trechos(Math.tan,n,'funcao',t=>3*t,'tan(x)'),[lado,n-lado]);
    assert.deepEqual(trechos(Math.tan,n,'funcao',t=>3*(1-t),'tan(x)'),[n-lado,lado]);
  }
  assert.deepEqual(trechos(x=>Math.tan(x),100,'funcao',t=>t,'tan(x)'),[100]);
});

test('G03 e H02, não confundir raízes e assíntotas mesmo entre duas amostras', () => {
  for (const n of [100,101]) {
    assert.deepEqual(trechos(x=>1/x+x,n),[50,50]);
    assert.deepEqual(trechos(x=>x/(x*x+1e-12),n),[n]);
    assert.deepEqual(trechos(x=>x/(x*x+1e-32),n,'funcao',undefined,'x/(x^2+10^(-32))'),[n]);
    assert.deepEqual(trechos(x=>1/(x-1.002),n),[n]);
  }
  assert.deepEqual(trechos(x=>3/(x-.127)-2*x,100),[56,44]);
});

test('o formato escrito de um deslocamento racional não muda a separação de ramos', () => {
  for (const nome of ['1/(x-1/3)', '1/(x-3.333333333333333e-1)', '1/((x-1/3))']) {
    assert.deepEqual(trechos(x=>1/(x-1/3),101,'funcao',undefined,nome),[67,34],nome);
  }
});

test('polo escrito, sinais e parcelas suaves que mudam a geometria do traço', () => {
  for (const nome of ['3/(x+0.173)+x','3/(x--0.173)+x','3/(x-(-0.173))+x']) {
    assert.deepEqual(trechos(x=>3/(x+.173)+x,100,'funcao',undefined,nome), [41,59],nome);
  }
  for (const [f,nome] of [[x=>1/x+x*x,'1/x+x^2'],[x=>1/x+Math.sin(x),'1/x+sen(x)'],
      [x=>1/(2*x)+Math.exp(x),'1/(2*x)+exp(x)']]) {
    assert.deepEqual(trechos(f,100,'funcao',undefined,nome),[50,50],nome);
  }
  assert.deepEqual(trechos(x=>Math.tan(x)+1,100,'funcao',t=>3*t,'tan(x)+1'),[52,48]);
  // Uma divisão fora do domínio, termos cancelados ou um quadrado positivo não justificam cortes.
  for (const [f,nome] of [[x=>1/(x-1.002),'1/(x-1.002)'],[x=>x,'1/x-1/x+x'],
      [x=>x/(x*x+1e-32),'x/((x-0)^2+10^(-32))'],[x=>x,'tan(x)-tan(x)+x']]) {
    assert.deepEqual(trechos(f,100,'funcao',undefined,nome),[100],nome);
  }
});

test('G03, a posição dos polos independe do agrupamento e da escrita do divisor', () => {
  const erros = [];
  for (const n of [42,60,100,102,120,200,300]) for (const s of [1,-1]) {
    const verificar = (nome,f,polos,a=-1,b=1) => {
      const malha = t => s>0 ? a+(b-a)*t : b-(b-a)*t;
      const x = Array.from({length:n},(_,i)=>malha(i/(n-1)));
      if (polos.some(p=>x.some(v=>Math.abs(v-p)<1e-14))) return; // buracos amostrados em outro teste
      const limites = [0,...polos.map(p=>x.filter(v=>s*(v-p)<0).length).sort((u,v)=>u-v),n];
      const esperado = limites.slice(1).map((fim,i)=>fim-limites[i]);
      const obtido = trechos(f,n,'funcao',malha,nome);
      if (String(esperado)!==String(obtido)) erros.push({nome,n,s,esperado,obtido});
    };
    for (const nome of ['1/(x^2-0.25)','1/((x-0.5)*(x+0.5))','(x*x-1/4)^(-1)']) {
      verificar(nome,x=>1/(x*x-.25),[-.5,.5]);
    }
    verificar('1/((x-0.127))+sen(x)',x=>1/(x-.127)+Math.sin(x),[.127]);
    verificar('1/(((x-0,127)))+exp(x)',x=>1/(x-.127)+Math.exp(x),[.127]);
    verificar('1/(x-1/3)+x^2',x=>1/(x-1/3)+x*x,[1/3]);
    verificar('1/(3x-1)+cos(x)',x=>1/(3*x-1)+Math.cos(x),[1/3]);
    verificar('1/cos(x)',x=>1/Math.cos(x),[Math.PI/2],0,3);
    verificar('sec(x)',x=>1/Math.cos(x),[Math.PI/2],0,3);
    verificar('1/sen(2*x)',x=>1/Math.sin(2*x),[-Math.PI/2,0,Math.PI/2],-2,2);
    verificar('tan(2*(x+0.13))+1',x=>Math.tan(2*(x+.13))+1,[-Math.PI/4-.13,Math.PI/4-.13]);
  }
  assert.equal(erros.length,0,JSON.stringify(erros.slice(0,6)));
});

test('G03, uma escrita parcial ou inválida não executa texto nem altera a folha', () => {
  for (const nome of ['1/((x-1)', '1/'+'('.repeat(6000)+'x'+')'.repeat(6000),
      '1/(globalThis.valor=123)', '1/(x+f(x))', '1/(x^2+10^(-30))']) {
    assert.deepEqual(trechos(x=>x,100,'funcao',undefined,nome),[100]);
  }
  assert.equal(globalThis.valor,undefined);
});

test('H02, a raiz permanece em divisões aninhadas e potências negativas', () => {
  const erros = [];
  for (const n of [42,60,100,101,102,120,200,300]) for (const s of [1,-1]) {
    for (const p of [0,0.127,-0.173]) {
      const a = '(x-('+p+'))', d = '('+a+'^2+10^(-26))';
      const f = x => (x-p)/((x-p)**2+1e-26);
      for (const [nome,valor] of [[a+'/'+d,f],[a+'*'+d+'^(-1)',f],[a+'*'+d+'^-1',f],
          [a+'/('+d+'/(x+2))',x=>f(x)*(x+2)],[a+'/(('+d+')/(2-x))',x=>f(x)*(2-x)]]) {
        const obtido = trechos(valor,n,'funcao',t=>s*(2*t-1),nome);
        if (String(obtido)!==String(n)) erros.push({nome,n,s,obtido});
      }
    }
  }
  assert.equal(erros.length,0,JSON.stringify(erros.slice(0,4)));
});

test('H02, manter o corte de polo explícito ou com deslocamento da folha', () => {
  assert.deepEqual(trechos(x=>1/x,100,'funcao',undefined,'x^(-1)'),[50,50]);
  assert.deepEqual(trechos(x=>1/(x-.127),100,'funcao',undefined,'1/(x-p)'),[56,44]);
  assert.deepEqual(trechos(x=>x/(x*x+1e-30),100,'funcao',undefined,'x/(x^2+a)'),[100]);
});

test('G03 e H02, rótulos da folha e divisões por constantes preservam o modelo de polo simples', () => {
  for (const nome of ['f(x)','f((x))','1/(x-a)+1/3','1/(x-1/3)+10000*x']) {
    const p = nome.includes('10000') ? 1/3 : .127;
    const f = x => 1/(x-p)+(p===1/3 ? 10000*x : 1/3);
    const antes = p===1/3 ? 67 : 56;
    assert.deepEqual(trechos(f,100,'funcao',undefined,nome),[antes,100-antes],nome);
  }
});

test('marcas lineares de 1, 2 ou 5 e marcas log nas décadas', () => {
  assert.deepEqual(marcas(0, 10, 'linear'), [0, 2, 4, 6, 8, 10]);
  assert.deepEqual(marcas(1, 10, 'linear').slice(0, 3), [2, 4, 6]);
  assert.deepEqual(marcas(-1, 1, 'linear'), [-1, -0.5, 0, 0.5, 1]);
  assert.deepEqual(marcas(10, 10000, 'log'), [10, 100, 1000, 10000]);
});

test('números do eixo com vírgula decimal', () => {
  assert.equal(formatarNumero(0.5), '0,5');
  assert.equal(formatarNumero(1234.5678), '1.235');
  assert.equal(formatarNumero(2e-6), '2e-6');
  assert.equal(formatarNumero(0), '0');
});

const curva = { titulo: 'Divisor <teste>', escala_x: 'linear', escala_y: 'linear', nome_x: 'R_2', unidade_x: 'kΩ', unidade_y: 'V',
  series: [{ nome: 'V_s', x: [1, 2, 3, 4], y: [1, null, 3, 4], modo: 'linha' }, { nome: 'pontos', x: [2], y: [2], modo: 'pontos' }] };

test('SVG com curva cortada no buraco, pontos, eixos com unidade e legenda', () => {
  const svg = desenharGrafico(curva);
  assert.match(svg, /^<svg xmlns="http:\/\/www\.w3\.org\/2000\/svg"/);
  assert.equal((svg.match(/<polyline/g) ?? []).length, 1, 'o buraco corta a curva: só o trecho de 2 pontos é desenhado');
  assert.equal((svg.match(/<circle/g) ?? []).length, 2, 'o ponto e a amostra dele na legenda');
  assert.ok(svg.includes('R_2 [kΩ]') && svg.includes('[V]'));
  assert.ok(svg.includes('Divisor &lt;teste&gt;'), 'texto escapado');
  assert.ok(!svg.includes('<script'));
});

test('escala log não desenha valor não positivo', () => {
  const svg = desenharGrafico({ escala_x: 'log', escala_y: 'log', series: [{ nome: 'a', x: [1, 10, 100], y: [1, -1, 100], modo: 'linha' }] });
  assert.equal((svg.match(/<polyline/g) ?? []).length, 0);
});

test('esc', () => { assert.equal(esc(`<a href="x">'&'</a>`), '&lt;a href=&quot;x&quot;&gt;&#39;&amp;&#39;&lt;/a&gt;'); });

// a caixa da legenda, dentro do quadro, no canto que menos cobre as curvas
import { cantoDaLegenda, tamanhoDaLegenda, textoDaLegenda } from '../src/folha/grafico.ts';

const SUBINDO = { escala_x: 'linear', escala_y: 'linear', series: [
  { nome: 'x', x: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10], y: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10], modo: 'linha', legenda: 'reta' },
  { nome: 'x/2', x: [0, 2, 4, 6, 8, 10], y: [0, 1, 2, 3, 4, 5], modo: 'linha', legenda: 'metade <b>' },
] };

test('legenda: caixa com os nomes, escapados, só quando há nome', () => {
  const svg = desenharGrafico(SUBINDO, 480, 320);
  assert.match(svg, /<g class="legenda"><rect /);
  assert.match(svg, />reta<\/text>/);
  assert.match(svg, />metade &lt;b&gt;<\/text>/);
  const sem = desenharGrafico({ ...SUBINDO, series: SUBINDO.series.map(({ legenda, ...s }) => s) }, 480, 320);
  assert.doesNotMatch(sem, /class="legenda"/, 'sem nome, sem caixa (as expressões ficam ao lado, como antes)');
  assert.match(sem, />x\/2<\/text>/);
  // a mesma entrada dá o mesmo desenho (tela, PDF e cópia como imagem usam esta função)
  const a = desenharGrafico(SUBINDO, 480, 320).replace(/quadro-grafico-\d+/g, 'q');
  const b = desenharGrafico(SUBINDO, 480, 320).replace(/quadro-grafico-\d+/g, 'q');
  assert.equal(a, b);
});

test('legenda: no canto livre (a reta sobe da esquerda de baixo para a direita de cima)', () => {
  const svg = desenharGrafico(SUBINDO, 480, 320);
  const [, x, y] = /<g class="legenda"><rect x="([\d.]+)" y="([\d.]+)"/.exec(svg);
  assert.ok(Number(x) < 200, 'à esquerda');
  assert.ok(Number(y) < 100, 'em cima');
  const quadro = { x: 0, y: 0, w: 100, h: 100 };
  assert.equal(cantoDaLegenda([], quadro, [20, 10]).canto, 'sup-dir', 'sem pontos: em cima à direita');
  assert.equal(cantoDaLegenda([[90, 10], [10, 10]], quadro, [20, 10]).canto, 'inf-dir');
  assert.equal(cantoDaLegenda([[90, 10], [10, 10], [90, 90]], quadro, [20, 10]).canto, 'inf-esq');
});

test('legenda: tamanho pela maior linha, nome longo cortado', () => {
  assert.ok(tamanhoDaLegenda(['应力'])[0] > tamanhoDaLegenda(['ab'])[0] + 8, 'o ideograma é mais largo que a letra'); assert.deepEqual(tamanhoDaLegenda(['σя']), tamanhoDaLegenda(['ab']));
  const [w1, h1] = tamanhoDaLegenda(['a']);
  const [w2, h2] = tamanhoDaLegenda(['a', 'um nome bem mais comprido']);
  assert.ok(w2 > w1 && h2 > h1);
  assert.equal(textoDaLegenda('x'.repeat(50)).length, 30);
  assert.ok(textoDaLegenda('x'.repeat(50)).endsWith('…'));
});

function escalas(a, b, escala = 'linear') {
  const svg = desenharGrafico({ escala_x: escala, escala_y: escala, x_min: a, x_max: b, y_min: a, y_max: b,
    series: [{ nome: 'a', x: [a, b], y: [a, b], modo: 'linha' }] });
  return ['middle', 'end'].map(lado => [...svg.matchAll(/<text [^>]*text-anchor="(\w+)"[^>]*>([^<]+)<\/text>/g)]
    .filter(m => m[1] === lado).map(m => Number(m[2].replace(/\.(?=\d{3})/g, "").replace(',', '.'))).filter(Number.isFinite));
}
test('Os dois eixos distinguem intervalos estreitos com origem grande', () => {
  for (const eixo of escalas(1e6, 1e6 + 5)) assert.deepEqual(eixo, [1000000, 1000001, 1000002, 1000003, 1000004, 1000005]);
  assert.deepEqual(marcas(1e12, 1e12 + 5, 'linear'), Array.from({ length: 6 }, (_, i) => 1e12 + i));
});
test('Os dois eixos logarítmicos têm marcas dentro de uma década', () => {
  for (const eixo of escalas(2, 8, 'log')) assert.deepEqual(eixo, [2, 8]);
  assert.deepEqual(marcas(0, 1, 'log'), []);
});
test('Os dois eixos conservam as pontas negativas', () => {
  for (const eixo of escalas(-3, -1)) assert.deepEqual(eixo, [-3, -2.5, -2, -1.5, -1]);
});

test('título e rótulo compridos encolhem para caber, e os curtos saem como sempre', async () => {
  const { paraCaber, letraQueCabe } = await import('../src/folha/desenhoGrafico.ts');
  assert.equal(paraCaber('Tensão no aço', 468, 13), ''); assert.match(paraCaber('Зависимость изгибающего момента балки от расстояния до левой опоры', 468, 13), /^ font-size="1[01]/);
  for (const texto of ['a'.repeat(70), '混'.repeat(60), 'a'.repeat(200)]) { const l = letraQueCabe(texto, 468, 13); assert.ok(l.tam >= 7 && l.largura <= 468); assert.equal(/textLength/.test(paraCaber(texto, 468, 13)), l.apertar); }
  assert.ok(letraQueCabe('a'.repeat(200), 468, 13).apertar);
});
