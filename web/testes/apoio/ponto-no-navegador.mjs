// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O traço que pisca é o lugar do número: clique, setas e Enter, em folha nova e em folha antiga com regiões fora da grade, com zoom de 75%, 100% e 150%. De cada caso saem três
// lugares, em mm da página: o mouse, o traço e a tinta do primeiro algarismo (lida nos pontos da tela, e não no que o programa diz). Edge sem janela, programa montado e motor de verdade.
// Uso: node testes/apoio/ponto-no-navegador.mjs [web/dist] [--tabela arquivo.csv] [--zoom 1] [--fotos pasta]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';

const args = process.argv.slice(2), opcao = (n) => { const i = args.indexOf(n); return i < 0 ? null : args.splice(i, 2)[1]; };
const tabela = opcao('--tabela'), soZoom = opcao('--zoom'), fotos = opcao('--fotos');
const LIMITE = 0.3; // mm
const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-ponto-')), n = await comMotor(args[0] ?? path.join(import.meta.dirname, '../../dist'));
let ruins = 0, total = 0; const linhas = [];
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
const SETA = { direita: ['ArrowRight', 39], esquerda: ['ArrowLeft', 37], cima: ['ArrowUp', 38], baixo: ['ArrowDown', 40] };
const seta = async (qual, fina = false) => { await tecla(SETA[qual][0], SETA[qual][0], SETA[qual][1], fina ? 8 : 0); await dorme(60); };
const enter = () => tecla('Enter', 'Enter', 13), esc = () => tecla('Escape', 'Escape', 27);
const parada = async () => { await dorme(350); await n.ate(`!window.__fora&&Date.now()-window.__hora>350`, 60000); await dorme(150); };
const r2 = (v) => Math.round(v * 100) / 100;
const f = (id, x, y, t) => `::: formula {id=${id} x=${String(x).replace('.', ',')} y=${String(y).replace('.', ',')} w=40 h=8}\n${t}\n:::\n\n`;

async function abrir(corpo, zoom) {
  const a = path.join(pasta, 'f.mcl'); fs.writeFileSync(a, 'mc-livre 1\ntitulo: prova\npapel: A4 retrato\n\n' + corpo);
  await n.cdp('Page.reload'); await dorme(800); n.limparMorta(); await n.ate(`document.querySelector('.pagina')`);
  await n.js(`(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;window.__fora=0;window.__fez=0;window.__hora=Date.now();T.invoke=async(c,a)=>{const m=c==='calcular_latex';if(m)window.__fora++;try{const r=await i(c,a);if(m)window.__fez=1;return r}finally{if(m){window.__fora--;window.__hora=Date.now()}}}})()`);
  n.caixa.proximo = a; await tecla('o', 'KeyO', 79, 2); await n.ate(`document.querySelector('[data-id]')`);
  await n.js(`document.querySelector('.paginas').style.zoom='${zoom}'`); await n.ate('window.__fez', 60000); await parada(); await dorme(600);
}
/** A folha como está na tela: em mm, a caixa e a linha de texto (o pé dos algarismos) de cada fórmula, e o traço. */
const ver = () => n.js(`(()=>{
  const p=document.querySelector('.pagina'),q=p.getBoundingClientRect(),k=q.width/210,X=(v)=>(v-q.left)/k,Y=(v)=>(v-q.top)/k,regioes={};
  for(const e of p.querySelectorAll('.regiao[data-id]')){const c=e.getBoundingClientRect(),s=e.querySelector('math-field')?.shadowRoot?.querySelector('.ML__strut')?.getBoundingClientRect();
    regioes[e.dataset.id]={x:X(c.left),y:Y(c.top),x2:X(c.right),y2:Y(c.bottom),linha:s&&s.height?Y(s.bottom):null,em:!!e.classList.contains('editando')}}
  const t=document.querySelector('.ponto');let traco=null;
  if(t){const c=t.getBoundingClientRect(),d=getComputedStyle(t,'::after'),z=parseFloat(document.querySelector('.paginas').style.zoom)||1;
    traco=d.content==='none'?{x:X(c.left+c.width/2),topo:Y(c.top),pe:Y(c.bottom)}:{x:X(c.left+(t.clientLeft+parseFloat(d.left)+parseFloat(d.width)/2)*z),topo:Y(c.top+(t.clientTop+parseFloat(d.top))*z),pe:Y(c.top+(t.clientTop+parseFloat(d.top)+parseFloat(d.height))*z)}}
  return{k,left:q.left,top:q.top,regioes,traco}})()`);
/** A tinta escura num retângulo da página (mm), vista de perto. */
async function tinta(v, x, y, w, h) {
  const clip = { x: v.left + x * v.k, y: v.top + y * v.k, width: w * v.k, height: h * v.k, scale: 6 / Math.max(.5, v.k / 3.78) };
  const png = (await n.cdp('Page.captureScreenshot', { format: 'png', clip })).data;
  const r = await n.js(`(async()=>{const i=new Image();i.src='data:image/png;base64,${png}';await i.decode();const c=document.createElement('canvas');c.width=i.width;c.height=i.height;const g=c.getContext('2d');g.drawImage(i,0,0);
    const d=g.getImageData(0,0,i.width,i.height).data,preto=(x,y)=>{const o=(y*i.width+x)*4;return d[o]+d[o+1]+d[o+2]<330};let a=-1,b=-1,t=1e9,p=-1;
    for(let x=0;x<i.width;x++){let tem=false;for(let y=0;y<i.height;y++)if(preto(x,y)){tem=true;if(y<t)t=y;if(y>p)p=y}if(tem){if(a<0)a=x;b=x}else if(a>=0)break}
    return a<0?null:{x:a/i.width,x2:(b+1)/i.width,topo:t/i.height,pe:(p+1)/i.height}})()`);
  return r && { x: x + r.x * w, x2: x + r.x2 * w, topo: y + r.topo * h, pe: y + r.pe * h };
}
const clicar = async (mm) => { const v = await ver(); await n.clicar(v.left + mm[0] * v.k, v.top + mm[1] * v.k); await dorme(150); };
const cruzam = (a, b) => Math.min(a.x2, b.x2) - Math.max(a.x, b.x) > 1 && Math.min(a.y2, b.y2) - Math.max(a.y, b.y) > 1;

/** Digita o 5 no ponto e compara; depois desfaz. `espera` confere o que o caso pede a mais, com a folha antes e depois. */
async function digitar(zoom, nome, mouse, espera = null) {
  const antes = await ver(), t = antes.traco, erros = [];
  if (!t) { ruins++; total++; console.log('ERRADO', zoom, nome, 'sem ponto'); return null; }
  if (fotos) await n.foto(path.join(fotos, `${nome.replace(/[^\wÀ-ú]+/g, '-')}-${zoom}-1.png`));
  await n.digitar('abnt2', '5'); await n.ate(`document.querySelector('.regiao.editando math-field')?.value==='5'`); await dorme(200);
  await n.js(`document.querySelector('.regiao.editando math-field').style.setProperty('--caret-color','transparent')`); await dorme(120);
  let v = await ver(); const id = Object.keys(v.regioes).find((i) => !antes.regioes[i]), r = v.regioes[id];
  let d; for (let k = 0; k < 8; k++) { d = await tinta(v, r.x + .3, r.y - .5, 6, r.y2 - r.y + .5); const de = v.top; v = await ver(); if (v.top === de) break; await dorme(200); } // um aviso que chega move a folha na tela
  if (fotos) await n.foto(path.join(fotos, `${nome.replace(/[^\wÀ-ú]+/g, '-')}-${zoom}-2.png`));
  const dif = { x: d.x - t.x, topo: d.topo - t.topo, pe: d.pe - t.pe };
  if (Math.abs(dif.x) > LIMITE || Math.abs(dif.topo) > LIMITE || Math.abs(dif.pe) > LIMITE) erros.push(`o número nasce a ${r2(dif.x)} mm para o lado, ${r2(dif.topo)} no alto e ${r2(dif.pe)} no pé`);
  await parada(); const fim = await ver();
  for (const [i, a] of Object.entries(fim.regioes)) if (i !== id && cruzam(a, fim.regioes[id])) erros.push('por cima de ' + i);
  const mexidas = Object.keys(antes.regioes).filter((i) => Math.abs(antes.regioes[i].y - fim.regioes[i].y) > .15 || Math.abs(antes.regioes[i].x - fim.regioes[i].x) > .15);
  const queixa = espera?.({ antes, fim, nova: fim.regioes[id], mexidas, t }); if (queixa) erros.push(queixa);
  await esc(); await dorme(150); await tecla('z', 'KeyZ', 90, 2); await parada(); await esc(); await esc();
  const volta = await ver(); if (Object.keys(volta.regioes).length !== Object.keys(antes.regioes).length) erros.push('o Desfazer não voltou');
  total++; if (erros.length) ruins++;
  const meio = (t.topo + t.pe) / 2;
  linhas.push([zoom, nome, mouse ? r2(mouse[0]) : '', mouse ? r2(mouse[1]) : '', r2(t.x), r2(meio), r2(t.pe), r2(d.x), r2(d.pe), mouse ? r2(t.x - mouse[0]) : '', mouse ? r2(meio - mouse[1]) : '', r2(dif.x), r2(dif.topo), r2(dif.pe), r2(r.x), r2(r.y), mexidas.join(' '), erros.join('; ')]);
  console.log(erros.length ? 'ERRADO' : 'certo ', zoom, nome, mouse ? `mouse→traço ${r2(t.x - mouse[0])} ${r2(meio - mouse[1])};` : '', `traço→número ${r2(dif.x)} ${r2(dif.topo)} ${r2(dif.pe)};`, `região ${r2(r.x)} ${r2(r.y)}`, mexidas.length ? 'desceram ' + mexidas : '', erros.join('; '));
  return { t, r };
}
const junto = (id) => ({ antes, nova, mexidas }) => mexidas.length ? 'mexeu em ' + mexidas : Math.abs(nova.linha - antes.regioes[id].linha) > LIMITE ? `fora da linha de ${id}: ${r2(nova.linha - antes.regioes[id].linha)} mm` : '';
const parado = ({ mexidas }) => mexidas.length ? 'mexeu em ' + mexidas : '';
const naGrade = ({ nova }) => [nova.x, nova.y].some((v) => Math.abs(v / 5 - Math.round(v / 5)) > .02) ? 'fora da grade' : '';

const NOVA = f('a', 20, 40, 'a := 2') + f('b', 20, 50, 'b := 3') + f('fr', 20, 60, 'a / 7850 =') + f('c', 120, 60, 'c := 7') + f('m', 20, 85, 'M := [1; 2 | 3; 4 | 5; 6]') + f('q', 110, 120, 'b / 12 =');
const ANTIGA = f('o1', 22.3, 43.6, 'a := 2') + f('o2', 22.3, 53.7, 'b := a / 3') + f('o3', 97.2, 43.6, 'c := 7');
try {
  for (const zoom of soZoom ? [soZoom] : ['0.75', '1', '1.5']) {
    await n.cdp('Emulation.setDeviceMetricsOverride', { width: 1900, height: 2000, deviceScaleFactor: 1, mobile: false });
    await abrir(NOVA, zoom); let v = await ver(), g = v.regioes; const meio = (r) => r.linha - 1.7; // o meio do algarismo
    const clique = async (nome, mm, espera) => { await clicar(mm); await digitar(zoom, 'clique ' + nome, mm, espera); };
    await clique('no vazio 1', [63, 183], naGrade); await clique('no vazio 2', [61.3, 187.4], naGrade); await clique('no vazio 3', [87.4, 211.2], naGrade);
    await clique('na margem esquerda', [6, 200], naGrade); await clique('na margem direita', [203, 200], naGrade);
    await clique('à direita de a', [g.a.x2 + 9, meio(g.a)], junto('a'));
    await clique('encostado à direita de a', [g.a.x2 + .7, meio(g.a)], junto('a'));
    await clique('à direita da fração', [g.fr.x2 + 12, meio(g.fr)], junto('fr'));
    await clique('à direita da matriz', [g.m.x2 + 12, meio(g.m)], junto('m'));
    await clique('à esquerda da fração', [70, meio(g.q)], ({ antes, nova, mexidas }) => mexidas.length ? 'mexeu em ' + mexidas : nova.y - antes.regioes.q.y >= 2.5 ? 'a conta à esquerda ficou depois' : '');
    await clique('acima de a', [24, g.a.y - 3], naGrade);
    await clique('entre a e b', [30, (g.a.y2 + g.b.y) / 2], ({ fim, nova }) => nova.y > fim.regioes.a.y + 2.5 && nova.y < fim.regioes.b.y - 2.5 ? '' : 'não ficou entre as duas');
    await clique('abaixo da matriz', [24, g.m.y2 + 2], (x) => parado(x) || naGrade(x));
    // setas: um passo da grade em cada direção, e 1 mm com Shift
    for (const [qual, fina, dx, dy] of [['direita', 0, 5, 0], ['esquerda', 0, -5, 0], ['cima', 0, 0, -5], ['baixo', 0, 0, 5], ['direita', 1, 1, 0], ['esquerda', 1, -1, 0], ['cima', 1, 0, -1], ['baixo', 1, 0, 1]]) {
      await clicar([63, 183]); const de = (await ver()).traco; await seta(qual, !!fina);
      await digitar(zoom, `seta ${fina ? 'com Shift ' : ''}${qual}`, null, ({ t }) => Math.abs(t.x - de.x - dx) > .1 || Math.abs(t.pe - de.pe - dy) > .1 ? `andou ${r2(t.x - de.x)} ${r2(t.pe - de.pe)}` : '');
    }
    // descer e subir pela coluna das fórmulas: nenhuma parada em lugar que cobre a de cima
    for (const [qual, coluna] of [['baixo', 21], ['cima', 21], ['baixo', 34], ['cima', 34]]) {
      await clicar(qual === 'baixo' ? [coluna, 27] : [coluna, 130]); const paradas = [], presas = [];
      for (let k = 0; k < 30; k++) {
        const s = await ver(), t = s.traco, y = t.pe - 6.5; paradas.push(r2(t.pe));
        for (const [i, r] of Object.entries(s.regioes)) if (t.x > r.x && t.x < r.x2 && y < r.y2 - 1.2 && (y > r.y + .3 || (y > r.y - 2.5 && t.x > r.x + 2.6))) presas.push(`${i} em ${r2(t.pe)}`);
        if (qual === 'baixo' ? t.pe > 125 : t.pe < 32) break; await seta(qual);
      }
      total++; if (presas.length) ruins++; console.log(presas.length ? 'ERRADO' : 'certo ', zoom, `seta para ${qual} pela coluna ${coluna}: parou em`, paradas.join(' '), presas.length ? 'no meio de ' + presas.join(', ') : '');
      linhas.push([zoom, `seta para ${qual} pela coluna ${coluna}`, ...Array(14).fill(''), paradas.join(' '), presas.length ? 'parou no meio de ' + presas.join(', ') : '']);
    }
    for (const [nome, texto] of [['uma linha simples', 'd:=4'], ['uma fração', '1/7850='], ['uma matriz', '[1;2|3;4]*[5;6|7;8]=']]) {
      await abrir(f('a', 20, 40, 'a := 2'), zoom); await clicar([63, 90]); await n.digitar('abnt2', texto); await enter(); if (texto.endsWith('=')) await n.ate(`document.querySelector('.regiao .resultado')`); await parada(); await dorme(400);
      await digitar(zoom, 'Enter depois de ' + nome, null, (x) => parado(x) || naGrade(x) || (Math.abs(x.nova.x - x.antes.regioes.r1?.x) > .1 ? 'não começa no mesmo x' : ''));
    }
    await abrir(ANTIGA, zoom); g = (await ver()).regioes;
    await clique('à direita da antiga', [g.o1.x2 + 12, meio(g.o1)], junto('o1')); await clique('à direita da fração antiga', [g.o2.x2 + 12, meio(g.o2)], junto('o2'));
    await clique('longe das antigas', [60, 150], naGrade);
    v = await ver(); await n.clicar(v.left + (g.o2.x + 4) * v.k, v.top + (g.o2.y + 3) * v.k, 2); await dorme(500); await tecla('End', 'End', 35); await enter(); await parada();
    await digitar(zoom, 'Enter depois da antiga', null, (x) => parado(x) || (Math.abs(x.nova.x - x.antes.regioes.o2.x) > .1 ? 'não começa no mesmo x' : ''));
  }
} catch (e) { ruins++; console.log('PAROU', e.stack); } finally { await Promise.race([n.fim(), dorme(5000)]); fs.rmSync(pasta, { recursive: true, force: true }); }
if (tabela) fs.writeFileSync(tabela, '\ufeff' + [['zoom', 'caso', 'mouse x', 'mouse y', 'traço x', 'traço meio y', 'traço pé y', 'número x', 'número pé y', 'mouse→traço x', 'mouse→traço y', 'traço→número x', 'traço→número alto', 'traço→número pé', 'região x', 'região y', 'desceram, ou paradas', 'erros'], ...linhas].map((l) => l.map((c) => typeof c === 'number' ? String(c).replace('.', ',') : `"${c}"`).join(';')).join('\r\n'));
console.log(`ponto de inserção: ${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
