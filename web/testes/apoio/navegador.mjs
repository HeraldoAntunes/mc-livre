// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O Edge sem janela com o programa montado, e as teclas como o Windows as entrega em cada teclado: código físico, tecla, tecla morta e o texto que chega.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os'; import { spawn } from 'node:child_process';
export const dorme = (ms) => new Promise((r) => setTimeout(r, ms));
// código da tecla: [VK, normal, Shift, AltGr]; '´' etc. com M na frente é tecla morta
const letras = Object.fromEntries([...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'].map((c) => [`Key${c}`, [c.charCodeAt(0), c.toLowerCase(), c]]));
const pad = Object.fromEntries([...'0123456789'].map((c) => [`Numpad${c}`, [96 + +c, c]]));
const comum = { ...letras, ...pad, Space: [32, ' ', ' '], NumpadAdd: [107, '+'], NumpadSubtract: [109, '-'], NumpadMultiply: [106, '*'], NumpadDivide: [111, '/'] };
const nums = (s, alt = []) => Object.fromEntries([...'1234567890'].map((c, i) => [`Digit${c}`, [c.charCodeAt(0), c, s[i], alt[i]]]));
export const LAYOUTS = {
  abnt2: { ...comum, ...nums(['!', '@', '#', '$', '%', 'M¨', '&', '*', '(', ')'], ['¹', '²', '³', '£', '¢', '¬']), Backquote: [192, "'", '"'], Minus: [189, '-', '_'], Equal: [187, '=', '+', '§'],
    BracketLeft: [219, 'M´', 'M`'], BracketRight: [221, '[', '{', 'ª'], Semicolon: [186, 'ç', 'Ç'], Quote: [222, 'M~', 'M^'], Backslash: [220, ']', '}', 'º'], IntlBackslash: [226, '\\', '|'],
    Comma: [188, ',', '<'], Period: [190, '.', '>'], Slash: [191, ';', ':'], IntlRo: [193, '/', '?', '°'], KeyQ: [81, 'q', 'Q', '/'], KeyW: [87, 'w', 'W', '?'], NumpadDecimal: [110, ','], NumpadComma: [194, '.'] },
  abnt: { ...comum, ...nums(['!', '@', '#', '$', '%', 'M¨', '&', '*', '(', ')'], ['¹', '²', '³', '£', '¢', '¬']), Backquote: [192, "'", '"'], Minus: [189, '-', '_'], Equal: [187, '=', '+', '§'],
    BracketLeft: [219, 'M´', 'M`'], BracketRight: [221, '[', '{', 'ª'], Semicolon: [186, 'ç', 'Ç'], Quote: [222, 'M~', 'M^'], Backslash: [220, ']', '}', 'º'], IntlBackslash: [226, '\\', '|'],
    Comma: [188, ',', '<'], Period: [190, '.', '>'], Slash: [191, ';', ':'], KeyQ: [81, 'q', 'Q', '/'], KeyW: [87, 'w', 'W', '?'], NumpadDecimal: [110, ','] },
  portugal: { ...comum, ...nums(['!', '"', '#', '$', '%', '&', '/', '(', ')', '='], [, '@', '£', '§', '€', , '{', '[', ']', '}']), Backquote: [220, '\\', '|'], Minus: [219, "'", '?'], Equal: [221, '«', '»'],
    BracketLeft: [187, '+', '*', 'M¨'], BracketRight: [186, 'M´', 'M`'], Semicolon: [192, 'ç', 'Ç'], Quote: [222, 'º', 'ª'], Backslash: [191, 'M~', 'M^'], IntlBackslash: [226, '<', '>'],
    Comma: [188, ',', ';'], Period: [190, '.', ':'], Slash: [189, '-', '_'], NumpadDecimal: [110, ','] },
  americano: { ...comum, ...nums([...'!@#$%^&*()']), Backquote: [192, '`', '~'], Minus: [189, '-', '_'], Equal: [187, '=', '+'], BracketLeft: [219, '[', '{'], BracketRight: [221, ']', '}'],
    Semicolon: [186, ';', ':'], Quote: [222, "'", '"'], Backslash: [220, '\\', '|'], Comma: [188, ',', '<'], Period: [190, '.', '>'], Slash: [191, '/', '?'], NumpadDecimal: [110, '.'] },
};
// lidas das tabelas do próprio Windows (KBDGR.DLL e KBDSP.DLL)
LAYOUTS.alemanha = { ...comum,
    Backquote: [220, 'M^', '°'], Minus: [219, 'ß', '?', '\\'], Equal: [221, 'M´', 'M`'], BracketLeft: [186, 'ü', 'Ü'], BracketRight: [187, '+', '*', '~'],
    Semicolon: [192, 'ö', 'Ö'], Quote: [222, 'ä', 'Ä'], Backslash: [191, '#', "'"], IntlBackslash: [226, '<', '>', '|'], Comma: [188, ',', ';'], Period: [190, '.', ':'],
    Slash: [189, '-', '_'], NumpadDecimal: [110, ',', ','], Digit1: [49, '1', '!'], Digit2: [50, '2', "\"", '²'], Digit3: [51, '3', '§', '³'], Digit4: [52, '4', '$'],
    Digit5: [53, '5', '%'], Digit6: [54, '6', '&'], Digit7: [55, '7', '/', '{'], Digit8: [56, '8', '(', '['], Digit9: [57, '9', ')', ']'], Digit0: [48, '0', '=', '}'],
    KeyQ: [81, 'q', 'Q', '@'], KeyE: [69, 'e', 'E', '€'], KeyY: [90, 'z', 'Z'], KeyZ: [89, 'y', 'Y'], KeyM: [77, 'm', 'M', 'µ'] };
LAYOUTS.espanha = { ...comum,
    Backquote: [220, 'º', 'ª', '\\'], Minus: [219, "'", '?'], Equal: [221, '¡', '¿'], BracketLeft: [186, 'M`', 'M^', '['], BracketRight: [187, '+', '*', ']'],
    Semicolon: [192, 'ñ', 'Ñ'], Quote: [222, 'M´', 'M¨', '{'], Backslash: [191, 'ç', 'Ç', '}'], IntlBackslash: [226, '<', '>'], Comma: [188, ',', ';'], Period: [190, '.', ':'],
    Slash: [189, '-', '_'], NumpadDecimal: [110, '.', '.'], Digit1: [49, '1', '!', '|'], Digit2: [50, '2', "\"", '@'], Digit3: [51, '3', '·', '#'], Digit4: [52, '4', '$', 'M~'],
    Digit5: [53, '5', '%', '€'], Digit6: [54, '6', '&', '¬'], Digit7: [55, '7', '/'], Digit8: [56, '8', '('], Digit9: [57, '9', ')'], Digit0: [48, '0', '='],
    KeyE: [69, 'e', 'E', '€'] };
LAYOUTS['americano-int'] = { ...LAYOUTS.americano, Digit6: [54, '6', 'M^'], Backquote: [192, 'M`', 'M~'], Quote: [222, "M'", 'M"', '´'] };
const SINAL = { "'": '\u0301', '"': '\u0308', '´': '\u0301', '`': '\u0300', '~': '\u0303', '^': '\u0302', '¨': '\u0308' };
const junta = (acento, c) => { const r = (c + SINAL[acento]).normalize('NFC'); return /[a-z]/i.test(c) && [...r].length === 1 ? r : null; };
const tipos = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.woff2': 'font/woff2', '.svg': 'image/svg+xml', '.json': 'application/json' };
export async function navegador(dist) {
  const srv = http.createServer((q, s) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u === '/') u = '/index.html'; const p = path.join(dist, u);
    if (u.includes('..') || !fs.existsSync(p)) { s.statusCode = 404; return s.end(); } s.setHeader('Content-Type', tipos[path.extname(p)] ?? 'application/octet-stream'); s.end(fs.readFileSync(p)); });
  await new Promise((r) => srv.listen(0, '127.0.0.1', r));
  const perfil = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-tecla-'));
  const edge = spawn('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', ['--headless=new', '--disable-gpu', '--no-first-run', '--disable-background-networking', '--remote-debugging-port=0', `--user-data-dir=${perfil}`, 'about:blank'], { windowsHide: true, stdio: 'ignore' });
  spawn(process.execPath, [path.join(import.meta.dirname, 'vigiaDoPerfil.mjs'), String(process.pid), String(edge.pid), perfil], { detached: true, windowsHide: true, stdio: 'ignore' }).unref();
  let porta; for (let i = 0; i < 150 && !porta; i++) { await dorme(200); try { porta = fs.readFileSync(path.join(perfil, 'DevToolsActivePort'), 'utf8').split('\n')[0]; } catch {} }
  const alvo = (await (await fetch(`http://127.0.0.1:${porta}/json/list`)).json()).find((t) => t.type === 'page');
  const ws = new WebSocket(alvo.webSocketDebuggerUrl); await new Promise((r) => { ws.onopen = r; }); let n = 0; const espera = new Map();
  ws.onmessage = (m) => { const d = JSON.parse(m.data); espera.get(d.id)?.(d); espera.delete(d.id); };
  const cdp = (method, params = {}) => new Promise((ok, ruim) => { const id = ++n; espera.set(id, (d) => d.error ? ruim(new Error(method + ' ' + d.error.message)) : ok(d.result)); ws.send(JSON.stringify({ id, method, params })); });
  const js = async (e) => { const r = await cdp('Runtime.evaluate', { expression: e, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? 'js'); return r.result.value; };
  await cdp('Emulation.setDeviceMetricsOverride', { width: 1400, height: 900, deviceScaleFactor: 1, mobile: false });
  await cdp('Page.navigate', { url: `http://127.0.0.1:${srv.address().port}/` });
  let morta = null;
  // `modoMorta`: que `key` o Chromium dá à tecla seguinte à morta: 'crua' (a tecla) ou 'composta' (o caractere que saiu)
  const tecla = async (lay, code, nivel = 0, modoMorta = 'crua') => {
    const [vk, ...niveis] = LAYOUTS[lay][code]; let c = niveis[nivel]; const modifiers = nivel === 1 ? 8 : nivel === 2 ? 3 : 0, base = { code, windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk, modifiers };
    const morre = c.length > 1 && c[0] === 'M'; if (morre) c = c[1];
    if (morre && !morta) { morta = c; await cdp('Input.dispatchKeyEvent', { type: 'rawKeyDown', key: 'Dead', ...base }); await cdp('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Dead', ...base }); return; }
    let sai = [c];
    if (morta) { sai = morre ? [morta, c] : c === ' ' ? [morta] : junta(morta, c) ? [junta(morta, c)] : [morta, c]; morta = null; }
    const key = morre ? 'Dead' : modoMorta === 'composta' && sai.length === 1 ? sai[0] : c;
    await cdp('Input.dispatchKeyEvent', { type: 'rawKeyDown', key, ...base });
    for (const t of sai) await cdp('Input.dispatchKeyEvent', { type: 'char', text: t, key, ...base });
    await cdp('Input.dispatchKeyEvent', { type: 'keyUp', key, ...base });
  };
  const onde = (lay, ch) => { for (const [code, [, ...n]] of Object.entries(LAYOUTS[lay])) { const k = n.findIndex((c) => c === ch || c === 'M' + ch); if (k >= 0 && !code.startsWith('Numpad')) return [code, k, n[k][0] === 'M' && n[k].length > 1]; } throw new Error('sem tecla ' + ch); };
const ACENTO = { '\u0301': '´', '\u0300': '`', '\u0303': '~', '\u0302': '^', '\u0308': '¨' };
  const existe = (lay, ch) => { try { return onde(lay, ch); } catch { return null; } };
  const digitar = async (lay, texto, modo) => {
    for (const ch of texto) {
      const [base, sinal] = existe(lay, ch) ? [ch] : [...ch.normalize('NFD')]; // á: a tecla morta e o a
      for (const c of sinal ? [ACENTO[sinal], base] : [base]) {
        const [code, k, morre] = onde(lay, c);
        await tecla(lay, code, k, modo);
        if (morre && !sinal && c !== '^') await tecla(lay, 'Space', 0, modo); // o acento sozinho pede o espaço; o ^ cada prova escreve como quer
      }
    }
  };
  const especial = async (key, vk) => { for (const type of ['rawKeyDown', 'keyUp']) await cdp('Input.dispatchKeyEvent', { type, key, code: key, windowsVirtualKeyCode: vk }); };
  const fim = async () => { try { await cdp('Browser.close'); } catch {} srv.close(); edge.kill(); await dorme(500); try { fs.rmSync(perfil, { recursive: true, force: true, maxRetries: 8, retryDelay: 200 }); } catch {} };
  const temTecla = (lay, ch) => Boolean(existe(lay, ch) || (([b, a]) => a && ACENTO[a] && existe(lay, b) && existe(lay, ACENTO[a])?.[2])([...ch.normalize('NFD')]));
  return { temTecla, cdp, js, tecla, digitar, especial, onde, fim, limparMorta: () => { morta = null; } };
}
