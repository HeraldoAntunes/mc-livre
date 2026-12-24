// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Auditoria, achados 17 e 23: o README não promete o que a versão ainda não faz. Enquanto o repositório público não
// existe (PUBLICACAO.repositorioExiste falso), o Relatar problema está desligado, e o README diz isso; no dia em que
// ligar, este teste pede para tirar o aviso.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { PUBLICACAO } from '../src/versaoNova.ts';

const leia = readFileSync(new URL('../../README.md', import.meta.url), 'utf8').replace(/\s+/g, ' ');

test('README e SECURITY: o programa não se conecta sozinho, só abre a página; o aviso do WebView2 fica', () => {
  const seguranca = readFileSync(new URL('../../.github/SECURITY.md', import.meta.url), 'utf8').replace(/\s+/g, ' ');
  assert.match(leia, /O MC Livre não se conecta sozinho\. \*\*Ver se há versão nova\*\*, no Sobre, abre a página de downloads no seu navegador: o programa não consulta, não baixa e não instala nada\./);
  assert.match(leia, /baixe o zip de instalar e instale por cima; os memoriais ficam/);
  assert.match(leia, /WebView2, componente da Microsoft que pode abrir conexão própria/);
  assert.match(seguranca, /não se conecta sozinho e não baixa nem instala versão nova/);
  assert.match(seguranca, /WebView2 ainda pode abrir uma conexão própria com a Microsoft/);
  for (const t of [leia, seguranca]) assert.doesNotMatch(t, /nunca se conecta|Procurar versão nova|clica em Procurar|consulta (?:o|a página do programa no) GitHub/);
});

test('23: Relatar problema só é anunciado como pronto quando o item do menu está ligado', async () => {
  const { todosOsItens } = await import('../src/menus.ts');
  const relatar = todosOsItens().find((i) => i.id === 'relatar');
  assert.ok(relatar);
  assert.equal(Boolean(relatar.emBreve), !PUBLICACAO.repositorioExiste);
  const trecho = leia.slice(leia.indexOf('Ajuda → Relatar problema'), leia.indexOf('Ajuda → Relatar problema') + 120);
  if (relatar.emBreve) assert.match(trecho, /aparece "em breve"/);
  else assert.doesNotMatch(trecho, /em breve/, 'o item ligou: tire o aviso do README');
});

test('Programas Livres: versão 2.1 (três subtítulos sem emoji, tabelas HTML, a linha do MC Livre com o ícone local)', () => {
  const bruto = readFileSync(new URL('../../README.md', import.meta.url), 'utf8').replace(/\r\n/g, '\n');
  const secao = bruto.slice(bruto.indexOf('## Programas Livres'));
  assert.deepEqual([...secao.matchAll(/^### (.+)$/gm)].map((m) => m[1]),
    ['Para dar aula', 'Para engenharia e cálculo', 'Utilidades']);
  assert.equal((secao.match(/<table>/g) ?? []).length, 3);
  assert.doesNotMatch(secao, /^\|/m, 'sem a tabela Markdown da versão 1');
  assert.match(secao, /<img src="docs\/img\/icone\.png" alt="" width="36"><\/td><td width="150"><b>MC&nbsp;Livre<\/b><\/td><td width="480"><b>Folha de cálculo de engenharia: fórmulas com unidades, matrizes, gráficos e memorial em PDF · você está aqui<\/b>/);
  const linhas = secao.match(/^<tr>.*$/gm) ?? [];
  assert.equal(linhas.length, 6);
  for (const l of linhas) {
    assert.deepEqual([...l.matchAll(/<td( width="\d+")?>/g)].map((m) => m[1] ?? ''),
      [' width="44"', ' width="150"', ' width="480"', ' width="150"'], 'versão 2.1: larguras fixas nas 4 colunas');
  }
  assert.match(bruto, /<a href="#programas-livres-">/, 'a âncora do título continua');
});
