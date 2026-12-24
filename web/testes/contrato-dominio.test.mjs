// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {markdownSimples} from '../src/ajuda.ts';

for (const nome of ['README.md','docs/GUIA-DE-USO.md']) {
  const texto=readFileSync(new URL('../../'+nome,import.meta.url),'utf8');
  test(nome+' diz o que o selo garante e o que não garante, e as situações em que a continuidade não foi confirmada',()=>{
    const t=markdownSimples(texto).replace(/<[^>]+>/g,'').replace(/\s+/g,' ');
    assert.ok(t.includes('O que o selo conferido garante') && t.includes('O que o selo não garante'));
    assert.ok(t.includes('todos os algarismos que aparecem') && t.includes('não tem como provar'));
    assert.ok(t.includes('Continuidade incerta') && t.includes('Só pontos'));
  });
}
