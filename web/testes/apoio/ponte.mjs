// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Digita no programa montado, tecla por tecla, cada linha de digitar.json (motor/tests/ponte.py) e grava o LaTeX que chegaria ao motor em digitado.json.
// Uso: node testes/apoio/ponte.mjs [web/dist] [teclado] [estilo:nível] [saída]
// PONTE_PARTE=0/4 digita só um quarto da lista (quatro ao mesmo tempo); PONTE_FALTAM=1 digita só o que ainda não está em digitado.json; PONTE_MS=70 espera 70 ms entre as teclas, como uma pessoa.
import fs from 'node:fs';
import path from 'node:path';
import { navegador, dorme } from './navegador.mjs';

const aqui = import.meta.dirname;
const [dist = path.join(aqui, '../../dist'), teclado = 'abnt2', tela = 'classica:completo', saida = path.join(aqui, 'digitado.json')] = process.argv.slice(2);
const jaFeito = process.env.PONTE_FALTAM ? JSON.parse(fs.readFileSync(path.join(aqui, 'digitado.json'), 'utf8')) : {};
const pedidos = JSON.parse(fs.readFileSync(path.join(aqui, 'digitar.json'), 'utf8')).filter(([, texto]) => !Object.hasOwn(jaFeito, texto)), n = await navegador(dist), feito = { ...jaFeito };
const [parte, partes] = (process.env.PONTE_PARTE ?? '0/1').split('/').map(Number), espera = Number(process.env.PONTE_MS ?? 0);
const abrir = async () => {
  await n.cdp('Page.reload');
  await dorme(1500);
  n.limparMorta();
  const p = await n.js(`(async()=>{for(let i=0;i<150;i++){const f=document.querySelector('.pagina,.folha')?.getBoundingClientRect();if(f?.width)return[f.x,f.y];await new Promise(r=>setTimeout(r,60))}})()`);
  for (const type of ['mousePressed', 'mouseReleased']) await n.cdp('Input.dispatchMouseEvent', { type, x: p[0] + 200, y: p[1] + 150, button: 'left', clickCount: 1 });
  await n.digitar(teclado, 'q');
  await dorme(500);
};
const limpar = `(()=>{const m=[...document.querySelectorAll('math-field')].find(m=>!m.readOnly);if(!m)return false;m.value='q';m.position=m.lastOffset;return true})()`;
try {
  const [estilo, nivel] = tela.split(':');
  await dorme(2000);
  await n.js(`localStorage.setItem('mclivre.estilo','${estilo}');localStorage.setItem('mclivre.nivel','${nivel}')`);
  await abrir();
  const inicio = Date.now(); let abertas = 0, k = 0;
  for (const [, texto, teclas] of pedidos.filter((_, i) => i % partes === parte).slice(0, Number(process.env.PONTE_MAX ?? 1e9))) {
    if (++k % 50 === 0) console.log(k, `${((Date.now() - inicio) / 1000).toFixed(0)} s`, `reaberta ${abertas} vezes`);
    if (!await n.js(limpar)) { abertas++; await abrir(); await n.js(limpar); }
    await n.especial('Backspace', 8); // apagar a última letra também fecha o que a linha anterior deixou aberto
    if ([...teclas].some((c) => !'→ ⌃'.includes(c) && !n.temTecla(teclado, c))) { feito[texto] = 'SEM TECLA'; continue; }
    for (const c of teclas) {
      if (c === '→') await n.especial('ArrowRight', 39);
      else if (c === '⌃') for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key: 'g', code: 'KeyG', windowsVirtualKeyCode: 71, modifiers: 2 });
      else if (c === ' ') await n.tecla(teclado, 'Space');
      else await n.digitar(teclado, c === '^' && !/americano$/.test(teclado) ? '^ ' : c);
      if (espera) await dorme(espera);
    }
    await dorme(15);
    feito[texto] = await n.js(`[...document.querySelectorAll('math-field')].find(m=>!m.readOnly)?.value??null`);
  }
} finally { await n.fim(); }
fs.writeFileSync(saida, JSON.stringify(feito, null, 0).replaceAll('","', '",\n"') + '\n');
console.log(`${Object.keys(feito).length} linhas digitadas (${teclado}, ${tela})`);
process.exit(0);
