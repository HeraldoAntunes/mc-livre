// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Auditoria, achado 21: o que entra no código da tela vindo de fora tem aviso. As dependências que o código de
// execução do Svelte importa (clsx, esm-env) vão junto no pacote: cada uma tem linha no THIRD-PARTY-NOTICES.md e o
// texto da licença em licencas/.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, existsSync } from 'node:fs';

const raiz = new URL('../../', import.meta.url);
const avisos = readFileSync(new URL('THIRD-PARTY-NOTICES.md', raiz), 'utf8');
const svelte = new URL('web/node_modules/svelte/', raiz);

function importadosPeloRuntime() {
  const deps = Object.keys(JSON.parse(readFileSync(new URL('package.json', svelte), 'utf8')).dependencies ?? {});
  const achados = new Set();
  for (const pasta of ['src/internal/client/', 'src/internal/shared/', 'src/internal/flags/']) {
    const url = new URL(pasta, svelte);
    if (!existsSync(url)) continue;
    for (const ent of readdirSync(url, { recursive: true })) {
      if (!String(ent).endsWith('.js')) continue;
      const texto = readFileSync(new URL(String(ent).replaceAll('\\', '/'), url), 'utf8');
      for (const d of deps) if (new RegExp(`from '${d}'`).test(texto)) achados.add(d);
    }
  }
  return [...achados].sort();
}

test('21: as dependências que o runtime do Svelte importa estão nos avisos, com a licença em licencas/', () => {
  const deps = importadosPeloRuntime();
  assert.ok(deps.includes('clsx') && deps.includes('esm-env'), deps.join(', '));
  for (const d of deps) {
    const versao = JSON.parse(readFileSync(new URL(`web/node_modules/${d}/package.json`, raiz), 'utf8')).version;
    assert.match(avisos, new RegExp(`\\| ${d.replace(/[-/]/g, '\\$&')} \\([^)]*\\) \\| ${versao.replaceAll('.', '\\.')} \\|`), d);
    assert.ok(existsSync(new URL(`licencas/${d}-LICENSE.txt`, raiz)), d);
  }
});
