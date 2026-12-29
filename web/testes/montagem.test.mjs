// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// a interface monta localmente, sem servidor, sem Carbon, sem PWA e sem rede.
// Roda com `npm test` (node --test), sem abrir janela nem navegador.
import { test, before } from 'node:test';
import assert from 'node:assert/strict';
import { execSync } from 'node:child_process';
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const raiz = join(dirname(fileURLToPath(import.meta.url)), '..');
const dist = join(raiz, 'dist');

// Lista fechada: só estes endereços podem aparecer no pacote, e só como TEXTO. Qualquer outro
// derruba o teste. Os dois que o MathLive traz em mensagens de erro (esm.run e npmjs.com) saem na montagem.
const ENDERECOS_PERMITIDOS = new Map([
  ['http://www.w3.org', 'nome de espaço do SVG e do MathML (createElementNS), não é acesso'],
  ['https://svelte.dev', 'link de documentação dentro de mensagens de erro do Svelte'],
  ['http://ipc.localhost', 'canal interno do Tauri (só na CSP)'],
  ['https://doi.org', 'DOI do programa, mostrado no Sobre e aberto no navegador (abrir_pagina)'],
  ['https://github.com', 'endereço do repositório, mostrado no Sobre e aberto no navegador (abrir_pagina)'],
]);

const PROIBIDOS = ['serviceWorker', 'workbox', 'carbon', '@ibm/telemetry', 'pyodide', 'engineeringpaper.xyz',
  'cdn.jsdelivr.net/npm', 'unpkg.com'];

function arquivosJs() {
  return readdirSync(join(dist, 'assets')).filter((n) => n.endsWith('.js')).map((n) => join(dist, 'assets', n));
}

before(() => {
  execSync('npx vite build --logLevel error', { cwd: raiz, stdio: 'inherit' });
});

test('index.html usa caminhos relativos e CSP sem rede', () => {
  const html = readFileSync(join(dist, 'index.html'), 'utf8');
  assert.match(html, /<html lang="pt-BR">/);
  const csp = html.match(/Content-Security-Policy" content="([^"]+)"/);
  assert.ok(csp, 'falta a CSP');
  assert.match(csp[1], /default-src 'self'/);
  assert.doesNotMatch(csp[1], /https?:\/\/(?!ipc\.localhost)/, 'a CSP não pode liberar endereço de fora');
  assert.doesNotMatch(csp[1], /unsafe-eval|wasm-unsafe-eval/);
  assert.match(html, /src="\.\/assets\//, 'o script deve ser relativo (sem servidor)');
  assert.doesNotMatch(html.replace(/<!--[\s\S]*?-->/g, ""), /rel="manifest"|serviceworker/i);
});

test('o respiro das matrizes com fração está no pacote', () => {
  assert.equal(arquivosJs().filter((a) => /\.cells\.some\(/.test(readFileSync(a, 'utf8'))).length, 1);
});

test('sons do MathLive dentro do pacote', () => {
  const sons = readdirSync(join(dist, 'mathlive', 'sounds'));
  assert.ok(sons.includes('plonk.wav') && sons.includes('keypress-standard.wav'));
});

test('fontes do MathLive dentro do pacote', () => {
  const fontes = readdirSync(join(dist, 'mathlive', 'fonts')).filter((n) => n.endsWith('.woff2'));
  assert.ok(fontes.length >= 20, `só ${fontes.length} fontes`);
  assert.ok(fontes.includes('KaTeX_Main-Regular.woff2'));
});

test('nenhum endereço de fora além dos textos conhecidos', () => {
  const achados = new Set();
  const todos = [...arquivosJs(), join(dist, 'index.html'), ...readdirSync(join(dist, 'assets'))
    .filter((n) => n.endsWith('.css')).map((n) => join(dist, 'assets', n))];
  for (const f of todos) {
    for (const m of readFileSync(f, 'utf8').matchAll(/https?:\/\/[a-zA-Z0-9.-]+/g)) achados.add(m[0]);
  }
  const estranhos = [...achados].filter((e) => !ENDERECOS_PERMITIDOS.has(e));
  assert.deepEqual(estranhos, [], `endereços novos no pacote: ${estranhos.join(', ')}`);
});

test('sem Carbon, PWA, telemetria nem Pyodide no pacote', () => {
  for (const f of arquivosJs()) {
    const txt = readFileSync(f, 'utf8');
    for (const p of PROIBIDOS) assert.ok(!txt.includes(p), `"${p}" apareceu em ${f}`);
  }
});

test('dependências instaladas: nenhuma do Carbon, da IBM ou da PWA', () => {
  const lock = JSON.parse(readFileSync(join(raiz, 'package-lock.json'), 'utf8'));
  const nomes = Object.keys(lock.packages).filter(Boolean);
  const ruins = nomes.filter((n) => /carbon|@ibm|workbox|vite-plugin-pwa|wrangler|pyodide/.test(n));
  assert.deepEqual(ruins, []);
  assert.ok(!existsSync(join(raiz, 'node_modules', '@ibm')));
});

test('versões fixadas no package.json (sem ^ nem ~)', () => {
  const pkg = JSON.parse(readFileSync(join(raiz, 'package.json'), 'utf8'));
  for (const [nome, v] of Object.entries({ ...pkg.dependencies, ...pkg.devDependencies })) {
    assert.match(v, /^\d+\.\d+\.\d+$/, `${nome} não está fixado: ${v}`);
  }
});

// Prova com janela no PC: com "./mathlive/fonts", o MathLive procurava as fontes em assets/mathlive/fonts
// (relativo ao script, não à página) e a janela desenhava as fórmulas com a fonte do sistema.
test('fontes e sons do MathLive a partir da página, não do script', () => {
  const campo = readFileSync(join(raiz, 'src', 'MathField.svelte'), 'utf8');
  assert.match(campo, /fontsDirectory = new URL\("mathlive\/fonts", document\.baseURI\)\.href/);
  assert.match(campo, /soundsDirectory = new URL\("mathlive\/sounds", document\.baseURI\)\.href/);
  assert.doesNotMatch(campo, /Directory = "\.\//);
});
