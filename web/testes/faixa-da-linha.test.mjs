// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Uma linha de leitura junta o que está a menos de 2,5 mm. Uma região a mais ou a menos muda onde a linha começa, e outras duas contas, desalinhadas em 1 ou 2 mm, trocavam de vez sem aviso.
import test from 'node:test';
import assert from 'node:assert/strict';
import * as m from '../src/folha/modelo.ts';

const ordem = (f, fora = []) => m.ordemDeLeitura(f).filter((i) => !fora.includes(i)).join(' ');
const r = (id, x, y, conteudo) => ({ id, tipo: 'formula', pagina: 1, x, y, w: 30, h: 10, conteudo });

test('a conta nova ao lado não troca as outras duas: a = continua 1', () => {
  const f = { ...m.novaFolha(), regioes: [r('r1', 20, 15, 'a:=1'), r('r2', 115, 22, 'a:=2'), r('r3', 65, 23, 'a=')], proximo: 4 }, antes = ordem(f);
  const [g, n] = m.criarRegiao(f, 'formula', 1, 150, 20, '10+5=');
  assert.equal(ordem(g, [n]), antes);
  assert.deepEqual(m.apagar(f, []), f); // nada mudou: ninguém se mexe
});

test('sorteio, com as regiões desalinhadas de 1 em 1 mm: zero trocas entre as que a pessoa não tocou', () => {
  let s = 11; const R = (n) => { s = (s * 1103515245 + 12345) % 2147483648; return Math.floor((s / 2147483648) * n); }, feitas = {};
  const certo = (k, a, b, n) => { feitas[k] = (feitas[k] ?? 0) + 1; assert.equal(a, b, `${k}, folha ${n}`); };
  for (let n = 0; n < 2500; n++) {
    const regioes = [];
    for (let i = 0; i < 3 + R(5); i++) { const x = 20 + 45 * R(3), y = 20 + R(50); if (!regioes.some((q) => Math.abs(q.x - x) < 35 && Math.abs(q.y - y) < 9)) regioes.push({ ...r(`r${i + 1}`, x, y, 'x:=1'), h: 8 }); }
    if (regioes.length < 3) continue;
    const f = { ...m.novaFolha(), empurrar: R(6) > 0, regioes, proximo: 20 }, v = regioes[R(regioes.length)].id, w = regioes[R(regioes.length)].id, x = 20 + 45 * R(4), y = 20 + R(50);
    const [g, nova] = m.criarRegiao(f, 'formula', 1, x, y, 'y:=1'); certo('criar', ordem(g, [nova]), ordem(f), n);
    const [c, ids] = m.colar(f, m.copiar(f, [v, w]), 1, x, y); certo('colar', ordem(c, ids), ordem(f), n);
    certo('apagar', ordem(m.apagar(f, [v])), ordem(f, [v]), n);
    certo('mover', ordem(m.mover(f, [v], 0, R(30) - 15, R(2) > 0), [v]), ordem(f, [v]), n);
    const modo = ['esquerda', 'topo', 'base', 'centro_v', 'distribuir_v'][R(5)], tres = regioes.slice(0, 3).map((q) => q.id); certo('alinhar', ordem(m.alinhar(f, tres, modo), tres), ordem(f, tres), n);
  }
  assert.ok(Object.values(feitas).every((k) => k > 1000), JSON.stringify(feitas));
});
