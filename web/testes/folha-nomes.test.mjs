// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
// Retorno de 14/12 (print 15): o alinhar parou porque a função dele sumiu numa edição, e a montagem (Vite, sem
// conferência de tipos) não acusou. Este teste lê Folha.svelte e confere que toda função chamada pelos comandos
// (o switch de executar) existe no arquivo ou vem de um import.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const arq = join(dirname(fileURLToPath(import.meta.url)), '..', 'src', 'folha', 'Folha.svelte');
const texto = readFileSync(arq, 'utf8').replace(/\r/g, '');

test('toda função chamada nos comandos da folha existe', () => {
  const ini = texto.indexOf('function executar(');
  const fim = texto.indexOf('\n  }\n', ini);
  const corpo = texto.slice(ini, fim);
  const chamadas = new Set([...corpo.matchAll(/(?:return |; |: )([a-zA-Z_]\w*)\(/g)].map((m) => m[1]));
  const definidas = new Set([...texto.matchAll(/function ([a-zA-Z_]\w*)\(/g)].map((m) => m[1]));
  const importadas = new Set([...texto.matchAll(/import\s*\{([^}]*)\}/g)].flatMap((m) => m[1].split(',').map((n) => n.trim().replace(/^type\s+/, '').split(/\s+as\s+/).pop())));
  const faltam = [...chamadas].filter((n) => !definidas.has(n) && !importadas.has(n) && !['Math', 'String', 'Number'].includes(n));
  assert.ok(chamadas.has('alinharSelecao'), 'o teste enxerga as chamadas');
  assert.deepEqual(faltam, []);
});

test('os oito botões de alinhar chamam um comando que existe', () => {
  for (const cmd of ['alinhar_esquerda', 'alinhar_direita', 'alinhar_topo', 'alinhar_base', 'centralizar_h', 'centralizar_v', 'distribuir_v', 'distribuir_h']) {
    assert.ok(texto.includes(`case "${cmd}": return alinharSelecao(`), cmd);
  }
});

// todo item de menu aceso tem comando na folha. A lista abaixo guardava os que esperavam a
// etapa 4 (quebra de página, substituição e região desligada); a etapa 4 ligou os três e ela ficou vazia.
import { todosOsItens } from '../src/menus.ts';
const PARA_A_ETAPA_4 = [];

test('todo item de menu aceso tem um caso em executar (menos os da etapa 4)', () => {
  const ini = texto.indexOf('function executar(');
  const corpo = texto.slice(ini, texto.indexOf('\n  }\n', ini));
  const faltam = todosOsItens().filter((i) => !i.emBreve && !i.doEditor && !PARA_A_ETAPA_4.includes(i.id))
    .filter((i) => !/^(idioma|notacao)_/.test(i.id) && !corpo.includes(`case "${i.id}"`)).map((i) => i.id);
  assert.deepEqual(faltam, []);
  assert.match(corpo, /const outroIdioma = idiomaDoComando\(id\);\s*if \(outroIdioma\) \{ trocarIdioma\(outroIdioma\); return true; \}/); // Exibir → Idioma
  assert.match(corpo, /const notacao = notacaoDoComando\(id\);\s*if \(notacao\) \{[^\n]*trocarIdioma\(t\.idioma, notacao\); return true; \}/); // Exibir → Números
  for (const id of PARA_A_ETAPA_4) assert.ok(!corpo.includes(`case "${id}"`), `${id} já foi ligado: tire da lista`);
});

// `"` e `@` no ponto de inserção e o Procurar que rola até a região achada
test('a folha liga as teclas do ponto de inserção e rola até o que o Procurar achou', () => {
  assert.match(texto, /comecarNoPonto\(e\.key\)/);
  const ini = texto.indexOf('function comecarNoPonto(');
  const corpo = texto.slice(ini, texto.indexOf('\n  }\n', ini));
  assert.match(corpo, /comandoNoPonto\(texto\)/);
  assert.ok(corpo.indexOf('comandoNoPonto') < corpo.indexOf('criarNoPonto("formula", texto)'), 'antes de virar fórmula');
  assert.match(texto, /<BarraProcurar .*rolarAte\(id\)/);
});
