// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O programa montado no Edge sem janela, com o motor de verdade no lugar da janela: a página pede como pediria ao Tauri, e os pedidos vão para
// `mc_motor servir`. Serve para provar uma tela inteira (digitar, calcular, salvar, reabrir) e para fotografá-la, sem abrir janela nenhuma.
import http from 'node:http'; import path from 'node:path'; import fs from 'node:fs'; import { spawn } from 'node:child_process'; import { createInterface } from 'node:readline';
import { navegador, dorme } from './navegador.mjs';

const MOTOR = process.env.MC_MOTOR ?? path.join(import.meta.dirname, '../../../motor'); // outra versão do motor: MC_MOTOR=pasta
const PEDIDOS = {
  calcular_latex: (a) => ({ regioes: a.regioes, folha: a.folha }), folha_para_texto: (a) => ({ salvar: a.folha }), texto_para_folha: (a) => ({ abrir: a.texto }),
  listar_catalogo: () => ({ catalogo: true }), listar_constantes: () => ({ constantes: true }), listar_ajuda: () => ({ ajuda: true }),
  simplificar: (a) => ({ simplificar: a.latex, folha: a.folha }),
};

/** `arquivos`: { nome: bytes } que a caixa de abrir devolve, na ordem pedida por `escolher`. */
export async function comMotor(dist) {
  const motor = spawn(path.join(MOTOR, '.venv/Scripts/python.exe'), ['-B', '-m', 'mc_motor', 'servir'], { cwd: MOTOR, windowsHide: true, stdio: ['pipe', 'pipe', 'inherit'],
    env: { ...process.env, PYTHONPATH: MOTOR, PYTHONUTF8: '1' } });
  const espera = new Map(); let n = 0;
  createInterface({ input: motor.stdout }).on('line', (l) => { const d = JSON.parse(l); espera.get(d.id)?.(d); espera.delete(d.id); });
  const pedir = (p) => new Promise((ok) => { const id = ++n; espera.set(id, ok); motor.stdin.write(JSON.stringify({ id, ...p }) + '\n'); });
  const caixa = { proximo: null, gravado: {}, catalogo: null }; // o arquivo que a próxima caixa de abrir ou de salvar escolhe; `catalogo`: função que segura o catálogo do motor (ou devolve 'falha')
  const srv = http.createServer((q, s) => {
    s.setHeader('Access-Control-Allow-Origin', '*'); s.setHeader('Access-Control-Allow-Headers', '*');
    if (q.method === 'OPTIONS') return s.end();
    const partes = []; q.on('data', (c) => partes.push(c)); q.on('end', async () => {
      const { c, a } = JSON.parse(Buffer.concat(partes).toString('utf8'));
      let r = null;
      if (c === 'listar_catalogo' && await caixa.catalogo?.() === 'falha') return s.end('falha'); // não é JSON: o pedido da página falha
      if (PEDIDOS[c]) r = await pedir(PEDIDOS[c](a ?? {}));
      else if (c === 'escolher_arquivo') r = caixa.proximo && { caminho: caixa.proximo, nome: path.basename(caixa.proximo) };
      else if (c === 'ler_arquivo') r = { bytes: [...fs.readFileSync(a.caminho)] };
      else if (c === 'gravar_arquivo') { const b = Buffer.from(a.corpo), k = b.readUInt32LE(0); caixa.gravado[b.subarray(4, 4 + k).toString()] = b.subarray(4 + k).toString(); }
      else if (c === 'ler_recuperacao') r = [];
      s.end(JSON.stringify(r));
    });
  });
  await new Promise((r) => srv.listen(0, '127.0.0.1', r));
  const nav = await navegador(dist);
  await nav.cdp('Page.enable');
  await nav.cdp('Page.setBypassCSP', { enabled: true });
  await nav.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `window.__TAURI_INTERNALS__={invoke:async(c,a)=>{
    if(a instanceof Uint8Array)a={corpo:[...a]};
    const r=await(await fetch('http://127.0.0.1:${srv.address().port}/',{method:'POST',body:JSON.stringify({c,a})})).json();
    return c==='ler_arquivo'?new Uint8Array(r.bytes).buffer:r}};` });
  await nav.cdp('Page.reload');
  await dorme(1500);
  const ate = async (expr, ms = 20000) => { const fim = Date.now() + ms; while (Date.now() < fim) { const v = await nav.js(expr); if (v) return v; await dorme(120); } throw new Error('não chegou: ' + expr); };
  const foto = async (arquivo, corte) => fs.writeFileSync(arquivo, Buffer.from((await nav.cdp('Page.captureScreenshot', { format: 'png', ...(corte ? { clip: { ...corte, scale: 1 } } : {}) })).data, 'base64'));
  const clicar = async (x, y, vezes = 1) => { for (let k = 1; k <= vezes; k++) for (const type of ['mousePressed', 'mouseReleased']) await nav.cdp('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: k }); };
  /** Clica no botão, no item de menu ou no rótulo que tem este texto. */
  const botao = async (texto, dentro = 'body') => {
    const p = await ate(`(()=>{const e=[...document.querySelectorAll(${JSON.stringify(dentro)}+' :is(button,label,[role=menuitem])')].filter(e=>e.offsetParent&&e.textContent.replace(/\\s+/g,' ').trim().startsWith(${JSON.stringify(texto)}))[0];if(!e)return null;e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect();return[r.x+Math.min(12,r.width/2),r.y+r.height/2]})()`);
    await clicar(...p); await dorme(150);
  };
  const colar = (texto) => nav.js(`(()=>{const d=new DataTransfer();d.setData('text/plain',${JSON.stringify(texto)});(document.activeElement??document.body).dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true,cancelable:true}))})()`);
  const fim = async () => { await nav.fim(); srv.close(); motor.stdin.end(); motor.kill(); };
  return { ...nav, ate, foto, clicar, botao, colar, caixa, pedir, fim };
}
