// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { apagar, colar, copiar } from '../src/folha/modelo.ts';
import { arquivoParaFolha, folhaParaArquivo } from '../src/folha/arquivo.ts';
import { opcoesDoPedido, alternarDesligada, tabelaToda } from '../src/folha/numeros.ts';
import { Historico } from '../src/folha/historico.ts';

const regiao = (id, conteudo, y) => ({ tipo: 'formula', id, conteudo, pagina: 1, x: 20, y, w: 40, h: 10 });
const opcoes = { desligada: true, casas: 3, notacao: 'fixa', substituir: false, complexo: 'polar', angulo: 'radiano' };
const origem = () => arquivoParaFolha({ regioes: [
  regiao('b1', 'a:=2', 20), { ...regiao('b2', 'a:=99', 45), ...opcoes, opcoes_extra: { tabela: 'toda' } }, regiao('b3', 'a=', 90),
] });

test('Recortar e colar não reativa a definição de 99, inclusive ao refazer e reabrir', () => {
  const f = origem(), hist = new Historico(f);
  const copia = copiar(f, ['b2']);
  hist.fazer(apagar(f, ['b2']));
  const [nova, [id]] = colar(hist.atual, copia, 1, 20, 55);
  hist.fazer(nova);
  assert.notEqual(id, 'b2');
  assert.deepEqual(opcoesDoPedido(hist.atual, id), opcoes);
  assert.ok(tabelaToda(hist.atual, id));
  assert.ok(!hist.desfazer().regioes.some(r => r.id === id));
  assert.deepEqual(opcoesDoPedido(hist.desfazer(), 'b2'), opcoes);
  hist.refazer();
  const aberta = arquivoParaFolha(folhaParaArquivo(hist.refazer()));
  assert.deepEqual(opcoesDoPedido(aberta, id), opcoes);
  assert.deepEqual(opcoesDoPedido(aberta, 'b3'), {});
});

test('Por região, no instante da cópia, mesmo com identificadores iguais em outra folha', () => {
  const f = origem(), copia = copiar(f, ['b1', 'b2']);
  const outro = alternarDesligada(origem(), 'b2');
  const [g, ids] = colar(outro, copia, 1, 25, 135);
  assert.deepEqual(opcoesDoPedido(g, ids[0]), {});
  assert.deepEqual(opcoesDoPedido(g, ids[1]), opcoes);
  assert.equal(opcoesDoPedido(g, 'b2').desligada, undefined);
  assert.deepEqual(opcoesDoPedido(outro, ids[1]), {});
  assert.deepEqual(opcoesDoPedido(f, 'b2'), opcoes);
  assert.deepEqual(Object.keys(g.regioes.at(-1)).sort(), Object.keys(f.regioes[1]).sort());
});
