// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// a lógica da folha livre (src/folha/modelo.ts e historico.ts), sem janela.; a parte de
// tel fica para a VM.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  novaFolha, tamanhoPagina, criarRegiao, regiaoNoPonto, mover, medir, apagar, copiar, colar, ordemDeCalculo,
  numeroDePaginas, mudarConteudo,
} from '../src/folha/modelo.ts';
import { Historico, JUNTAR_MS } from '../src/folha/historico.ts';

const pos = (f, id) => { const r = f.regioes.find((q) => q.id === id); return [r.pagina, r.x, r.y]; };

test('papéis e orientação', () => {
  assert.deepEqual(tamanhoPagina(novaFolha('A4', 'retrato')), [210, 297]);
  assert.deepEqual(tamanhoPagina(novaFolha('A4', 'paisagem')), [297, 210]);
  assert.deepEqual(tamanhoPagina(novaFolha('Carta', 'retrato')), [215.9, 279.4]);
  assert.equal(novaFolha().grade, 5);
});

test('A01: três cliques criam regiões nos pontos, encaixadas na grade de 5 mm', () => {
  let f = novaFolha();
  let a, b, c;
  [f, a] = criarRegiao(f, 'formula', 1, 31.2, 42.6);
  [f, b] = criarRegiao(f, 'texto', 1, 102.4, 43.9);
  [f, c] = criarRegiao(f, 'formula', 1, 33, 80.1);
  assert.deepEqual(pos(f, a), [1, 30, 45]);
  assert.deepEqual(pos(f, b), [1, 100, 45]);
  assert.deepEqual(pos(f, c), [1, 35, 80]);
  assert.deepEqual([a, b, c], ['r1', 'r2', 'r3']);
  assert.equal(f.regioes.find((r) => r.id === b).tipo, 'texto');
});

test('clique fora da área útil encaixa dentro das margens', () => {
  const [f, a] = criarRegiao(novaFolha(), 'formula', 1, 1, 1);
  assert.deepEqual(pos(f, a), [1, 15, 15]);
});

test('lugar vazio e lugar ocupado', () => {
  const [f] = criarRegiao(novaFolha(), 'formula', 1, 30, 45);
  assert.equal(regiaoNoPonto(f, 1, 50, 50)?.id, 'r1');
  assert.equal(regiaoNoPonto(f, 1, 50, 60), undefined);
  assert.equal(regiaoNoPonto(f, 2, 50, 50), undefined);
});

test('arrastar encaixa na grade e não muda a folha antiga', () => {
  const [f, a] = criarRegiao(novaFolha(), 'formula', 1, 30, 45);
  const g = mover(f, [a], 12.4, 7.8);
  assert.deepEqual(pos(g, a), [1, 40, 55]);
  assert.deepEqual(pos(f, a), [1, 30, 45]);
});

test('arrastar para além do fim da página leva à próxima', () => {
  const [f, a] = criarRegiao(novaFolha(), 'formula', 1, 30, 260);
  const g = mover(f, [a], 0, 30);
  assert.equal(pos(g, a)[0], 2);
  assert.equal(numeroDePaginas(g), 2);
  const h = mover(g, [a], 0, -30);
  assert.deepEqual(pos(h, a), [1, 30, 260]);
});

test('A01: quando uma região cresce, as de baixo descem, em cascata', () => {
  let f = novaFolha();
  let a, b, c, lado;
  [f, a] = criarRegiao(f, 'formula', 1, 20, 20);   // 20..30
  [f, b] = criarRegiao(f, 'formula', 1, 30, 30);   // logo abaixo, encostada
  [f, c] = criarRegiao(f, 'formula', 1, 30, 40);   // abaixo da b
  [f, lado] = criarRegiao(f, 'formula', 1, 120, 50); // ao lado e mais abaixo, sem sobrepor na horizontal
  f = medir(f, a, 40, 25);                         // a cresce: 20..45
  assert.deepEqual(pos(f, b), [1, 30, 45]);
  assert.deepEqual(pos(f, c), [1, 30, 55]);
  assert.deepEqual(pos(f, lado), [1, 120, 60], 'a do lado vinha depois da c, que foi para 55: desce para continuar depois dela');
  assert.deepEqual(pos(f, a), [1, 20, 20], 'a que cresceu fica onde está');
});

// Decisão 1 do professor (opção A): a linha desce inteira. O caso da prova A01: texto em cima, e na linha
// de baixo `b := 2` (embaixo do texto) e `c := b + 1` (ao lado, fora da largura do texto).
function folhaA01() {
  let f = novaFolha();
  let t, b, c, longe, acima;
  [f, t] = criarRegiao(f, 'texto', 1, 20, 20, 'texto');      // x 20..80, y 20..30
  [f, b] = criarRegiao(f, 'formula', 1, 20, 30, 'b:=2');      // x 20..60
  [f, c] = criarRegiao(f, 'formula', 1, 100, 30, 'c:=b+1');   // x 100..140, fora da largura do texto
  [f, longe] = criarRegiao(f, 'formula', 1, 150, 60, 'd:=1'); // outra coluna, mais abaixo: nada a empurra
  [f, acima] = criarRegiao(f, 'formula', 1, 100, 20, 'e:=1'); // na linha do texto (o texto não desce)
  return { f, t, b, c, longe, acima };
}

test('decisão 1 (A): a região que cresce empurra a de baixo, e quem está na mesma linha desce junto', () => {
  let { f, t, b, c, longe, acima } = folhaA01();
  const antes = ordemDeCalculo(f.regioes).map((r) => r.id);
  f = medir(f, t, 60, 20); // o texto ganha duas linhas: 20..40
  assert.deepEqual(pos(f, b), [1, 20, 40]);
  assert.deepEqual(pos(f, c), [1, 100, 40], 'c, na linha do b, desce o mesmo tanto');
  assert.deepEqual(pos(f, longe), [1, 150, 60], 'quem está longe, numa coluna que nada empurrou, fica');
  assert.deepEqual(pos(f, acima), [1, 100, 20], 'a linha da que cresceu não desce');
  assert.deepEqual(ordemDeCalculo(f.regioes).map((r) => r.id), antes, 'crescer não muda a ordem de cálculo');
});

test('decisão 1 (A): a linha desce em cascata e leva a linha de baixo de quem desceu junto', () => {
  let { f, t, c } = folhaA01();
  let g;
  [f, g] = criarRegiao(f, 'formula', 1, 100, 40, 'g:=c');    // embaixo do c (não do texto)
  f = medir(f, t, 60, 20);
  assert.deepEqual(pos(f, c), [1, 100, 40]);
  assert.deepEqual(pos(f, g), [1, 100, 50], 'g estava embaixo do c, que desceu com a linha');
});

test('decisão 1 (A): a tolerância é meio passo da grade (topo a menos de 2,5 mm é a mesma linha)', () => {
  let { f, t, c } = folhaA01();
  f = mover(f, [c], 0, 2, false);  // Shift+seta: c a 2 mm abaixo do b, ainda na mesma linha
  assert.deepEqual(pos(f, c), [1, 100, 32]);
  let g = medir(f, t, 60, 20);
  assert.deepEqual(pos(g, c), [1, 100, 42], 'mantém a distância de 2 mm');
  f = mover(f, [c], 0, 1, false);  // 3 mm abaixo: outra linha
  g = medir(f, t, 60, 20);
  assert.deepEqual(pos(g, c), [1, 100, 45], 'não desce o mesmo tanto, mas continua depois do b, que foi para 40');
});

test('decisão 1 (A): na virada de página, a linha passa inteira para a página seguinte', () => {
  let f = novaFolha();
  let t, b, c;
  [f, t] = criarRegiao(f, 'texto', 1, 20, 250);   // x 20..80, y 250..260
  [f, b] = criarRegiao(f, 'formula', 1, 20, 260);  // embaixo do texto
  [f, c] = criarRegiao(f, 'formula', 1, 100, 260); // na linha do b
  const antes = ordemDeCalculo(f.regioes).map((r) => r.id);
  f = medir(f, t, 60, 25);                         // 250..275: o b não cabe mais na página 1
  assert.deepEqual(pos(f, b), [2, 20, 15]);
  assert.deepEqual(pos(f, c), [2, 100, 15]);
  assert.deepEqual(ordemDeCalculo(f.regioes).map((r) => r.id), antes);
});

test('decisão 1 (A): com o empurrar desligado, nada desce (nem a linha)', () => {
  let { f, t, b, c } = folhaA01();
  f = medir({ ...f, empurrar: false }, t, 60, 20);
  assert.deepEqual(pos(f, b), [1, 20, 30]);
  assert.deepEqual(pos(f, c), [1, 100, 30]);
});

test('a de baixo que passa do fim da página vai para a próxima', () => {
  let f = novaFolha();
  let a, b;
  [f, a] = criarRegiao(f, 'formula', 1, 20, 260);
  [f, b] = criarRegiao(f, 'formula', 1, 20, 270);
  f = medir(f, a, 40, 18);
  assert.deepEqual(pos(f, b), [2, 20, 15]);
});

test('empurrar desligado: nada desce', () => {
  let f = { ...novaFolha(), empurrar: false };
  let a, b;
  [f, a] = criarRegiao(f, 'formula', 1, 20, 20);
  [f, b] = criarRegiao(f, 'formula', 1, 20, 30);
  f = medir(f, a, 40, 25);
  assert.deepEqual(pos(f, b), [1, 20, 30]);
});

test('altura medida fica guardada (mm, uma casa) e diminuir não puxa ninguém para cima', () => {
  let f = novaFolha();
  let a, b;
  [f, a] = criarRegiao(f, 'formula', 1, 20, 20);
  [f, b] = criarRegiao(f, 'formula', 1, 20, 30);
  f = medir(f, a, 40.04, 8.26);
  assert.equal(f.regioes.find((r) => r.id === a).h, 8.3);
  assert.deepEqual(pos(f, b), [1, 20, 30]);
});

test('copiar e colar: ids novos, mesmas distâncias entre as regiões, conteúdo igual', () => {
  let f = novaFolha();
  let a, b;
  [f, a] = criarRegiao(f, 'formula', 1, 20, 20, 'x:=2');
  [f, b] = criarRegiao(f, 'formula', 1, 70, 30, 'x=');
  const guardadas = copiar(f, [a, b]);
  let novas;
  [f, novas] = colar(f, guardadas, 1, 20, 100);
  assert.deepEqual(novas, ['r3', 'r4']);
  assert.deepEqual(pos(f, 'r3'), [1, 20, 100]);
  assert.deepEqual(pos(f, 'r4'), [1, 70, 110]);
  assert.equal(f.regioes.find((r) => r.id === 'r3').conteudo, 'x:=2');
});

test('apagar e ids nunca reaproveitados', () => {
  let [f, a] = criarRegiao(novaFolha(), 'formula', 1, 20, 20);
  f = apagar(f, [a]);
  assert.equal(f.regioes.length, 0);
  let b;
  [f, b] = criarRegiao(f, 'formula', 1, 20, 20);
  assert.equal(b, 'r2');
});

test('ordem de cálculo só pela posição: topos a menos de 2,5 mm são a mesma altura', () => {
  const r = (id, pagina, x, y) => ({ id, tipo: 'formula', pagina, x, y, w: 10, h: 5, conteudo: '' });
  const ordem = ordemDeCalculo([r('d', 1, 80, 20), r('b', 1, 10, 22.4), r('c', 1, 10, 22.5 + 20), r('a', 1, 50, 5),
    r('e', 2, 0, 1)]).map((q) => q.id);
  assert.deepEqual(ordem, ['a', 'b', 'd', 'c', 'e']);
  const separado = ordemDeCalculo([r('x', 1, 80, 20), r('y', 1, 10, 22.5)]).map((q) => q.id);
  assert.deepEqual(separado, ['x', 'y']);
});

test('desfazer e refazer ilimitados; digitação seguida vira uma entrada só', () => {
  let f = novaFolha();
  const h = new Historico(f);
  let a;
  [f, a] = criarRegiao(f, 'formula', 1, 20, 20);
  h.fazer(f);
  for (let i = 0; i < 200; i++) h.fazer(mover(h.atual, [a], 5, 0 * i));
  assert.equal(h.atual.regioes[0].x, Math.min(20 + 200 * 5, 210 - 15 - 40));
  for (let i = 0; i < 200; i++) h.desfazer();
  assert.equal(h.atual.regioes[0].x, 20);
  h.desfazer();
  assert.equal(h.atual.regioes.length, 0);
  assert.equal(h.podeDesfazer(), false);
  h.refazer();
  assert.equal(h.atual.regioes.length, 1);
  // digitação: x, x:, x:= ... na mesma região em pouco tempo
  let t = 1000;
  for (const s of ['x', 'x:=', 'x:=2']) h.fazer(mudarConteudo(h.atual, a, s), `conteudo:${a}`, (t += 200));
  assert.equal(h.atual.regioes[0].conteudo, 'x:=2');
  h.desfazer();
  assert.equal(h.atual.regioes[0].conteudo, '');
  h.refazer();
  h.fazer(mudarConteudo(h.atual, a, 'x:=3'), `conteudo:${a}`, t + JUNTAR_MS + 1);
  // retorno de 14/12: a edição de uma região junta sem prazo, até cortar (entrar de novo nela) ou outra ação
  h.fazer(mudarConteudo(h.atual, a, 'x:=3+1'), `conteudo:${a}`, t + 10 * JUNTAR_MS);
  h.desfazer();
  assert.equal(h.atual.regioes[0].conteudo, 'x:=2', 'pausa longa na mesma edição: um passo só');
  h.refazer();
  h.cortar();
  h.fazer(mudarConteudo(h.atual, a, 'x:=9'), `conteudo:${a}`, t + 11 * JUNTAR_MS);
  h.desfazer();
  assert.equal(h.atual.regioes[0].conteudo, 'x:=3+1', 'depois de cortar, nova entrada');
  assert.equal(h.podeRefazer(), true);
  h.fazer(mover(h.atual, [a], 0, 5));
  assert.equal(h.podeRefazer(), false, 'mudança nova apaga o Refazer');
});

// ---------- (pacote de) ----------
import { regioesNoRetangulo, pontoDeInsercao, moverPonto, linhaAbaixo } from '../src/folha/modelo.ts';

test('seta move um passo da grade; Shift move fino, sem encaixar', () => {
  const [f, a] = criarRegiao(novaFolha(), 'formula', 1, 30, 45);
  assert.deepEqual(pos(mover(f, [a], 5, 0), a), [1, 35, 45]);
  assert.deepEqual(pos(mover(f, [a], 0, 25), a), [1, 30, 70]);
  assert.deepEqual(pos(mover(f, [a], 1, 0, false), a), [1, 31, 45]);
  assert.deepEqual(pos(mover(mover(f, [a], 1, 0, false), [a], 0, -1, false), a), [1, 31, 44]);
});

test('o retângulo seleciona o que toca, só na página dele', () => {
  let f = novaFolha(), a, b, c;
  [f, a] = criarRegiao(f, 'formula', 1, 30, 45);
  [f, b] = criarRegiao(f, 'formula', 1, 120, 45);
  [f, c] = criarRegiao(f, 'formula', 2, 30, 45);
  assert.deepEqual(regioesNoRetangulo(f, 1, 20, 40, 80, 60), [a]);
  assert.deepEqual(regioesNoRetangulo(f, 1, 200, 200, 10, 10).sort(), [a, b].sort());
  assert.deepEqual(regioesNoRetangulo(f, 1, 100, 100, 110, 110), []);
});

test('ponto de inserção na grade e movido pelas setas, passando de página', () => {
  const f = novaFolha();
  assert.deepEqual(pontoDeInsercao(f, 1, 31.2, 42.6), [1, 30, 45]);
  assert.deepEqual(pontoDeInsercao(f, 1, 1, 1), [1, 15, 15]);
  assert.deepEqual(moverPonto(f, [1, 30, 45], 5, 0), [1, 35, 45]);
  assert.deepEqual(moverPonto(f, [1, 30, 45], 1, 0, false), [1, 31, 45]);
  assert.deepEqual(moverPonto(f, [1, 30, 275], 0, 5), [2, 30, 15]);
  assert.deepEqual(moverPonto(f, [2, 30, 15], 0, -5), [1, 30, 275]);
  assert.deepEqual(moverPonto(f, [1, 15, 15], -5, -5), [1, 15, 15]);
});

test('Enter leva o ponto para a linha de baixo, na grade', () => {
  let [f, a] = criarRegiao(novaFolha(), 'formula', 1, 30, 45);
  f = medir(f, a, 30, 7.3);
  assert.deepEqual(linhaAbaixo(f, a), [1, 30, 55]);
  let [g, b] = criarRegiao(novaFolha(), 'formula', 1, 30, 270);
  g = medir(g, b, 30, 9);
  assert.deepEqual(linhaAbaixo(g, b), [2, 30, 15]);
  assert.equal(linhaAbaixo(f, 'nao'), null);
});

// alinhar e distribuir
import { alinhar as alinharR38 } from '../src/folha/modelo.ts';

function folhaR38() {
  let f = novaFolha();
  const caixas = [[30, 20, 20, 8], [45, 40, 35, 10], [25, 70, 10, 6]];
  f = { ...f, regioes: caixas.map(([x, y, w, h], i) => ({ id: `a${i}`, tipo: 'formula', pagina: 1, x, y, w, h, conteudo: 'x' })) };
  return f;
}
const xy = (f) => f.regioes.map((r) => [r.x, r.y]);

test('alinhar à esquerda, à direita, topo, base e centros', () => {
  const f = folhaR38();
  const ids = ['a0', 'a1', 'a2'];
  assert.deepEqual(xy(alinharR38(f, ids, 'esquerda')), [[25, 20], [25, 40], [25, 70]]);
  assert.deepEqual(xy(alinharR38(f, ids, 'direita')), [[60, 20], [45, 40], [70, 70]]);
  assert.deepEqual(xy(alinharR38(f, ids, 'topo')), [[30, 20], [45, 20], [25, 20]]);
  assert.deepEqual(xy(alinharR38(f, ids, 'base')), [[30, 68], [45, 66], [25, 70]]);
  assert.deepEqual(xy(alinharR38(f, ids, 'centro_h')).map((p) => p[0]), [42.5, 35, 47.5]);
  // só os escolhidos mexem; um só não faz nada
  assert.deepEqual(xy(alinharR38(f, ['a0', 'a2'], 'esquerda')), [[25, 20], [45, 40], [25, 70]]);
  assert.equal(alinharR38(f, ['a0'], 'esquerda'), f);
});

test('distribuir deixa vãos iguais e não mexe nas pontas', () => {
  const f = folhaR38();
  const d = alinharR38(f, ['a0', 'a1', 'a2'], 'distribuir_v');
  const [a, b, c] = d.regioes;
  assert.equal(a.y, 20); assert.equal(c.y, 70);
  assert.equal(Math.round((b.y - (a.y + a.h)) * 10), Math.round((c.y - (b.y + b.h)) * 10));
  assert.equal(alinharR38(f, ['a0', 'a1'], 'distribuir_v'), f, 'distribuir pede três');
});

test('altura só se alinha dentro da mesma página, e nada sai da folha', () => {
  let f = folhaR38();
  f = { ...f, regioes: f.regioes.map((r) => (r.id === 'a2' ? { ...r, pagina: 2, y: 5 } : r)) };
  const t = alinharR38(f, ['a0', 'a1', 'a2'], 'topo');
  assert.deepEqual(t.regioes.map((r) => r.y), [20, 20, 5]);
  const g = { ...folhaR38(), regioes: folhaR38().regioes.map((r) => (r.id === 'a1' ? { ...r, w: 190 } : r)) };
  const dir = alinharR38(g, ['a0', 'a1'], 'direita');
  assert.ok(dir.regioes.every((r) => r.x >= g.margem && r.x + r.w <= 210 - g.margem + 190));
});

// Retorno de 14/12 (print 15): alinhar com a seleção feita de cada jeito
import { regioesNoRetangulo as laco } from '../src/folha/modelo.ts';

test('alinhar pega com Ctrl+A, com Ctrl+clique (qualquer ordem) e com o laço', () => {
  const f = folhaR38();
  const porCtrlA = f.regioes.map((r) => r.id);
  const porCtrlClique = ['a2', 'a0', 'a1'];
  const porLaco = laco(f, 1, 0, 0, 200, 200);
  assert.deepEqual([...porLaco].sort(), porCtrlA);
  for (const ids of [porCtrlA, porCtrlClique, porLaco]) {
    for (const modo of ['esquerda', 'direita', 'topo', 'base', 'centro_h', 'centro_v']) {
      const g = alinharR38(f, ids, modo);
      assert.notEqual(g, f, `${modo} mexeu`);
      const k = { esquerda: (r) => r.x, direita: (r) => r.x + r.w, topo: (r) => r.y, base: (r) => r.y + r.h,
        centro_h: (r) => r.x + r.w / 2, centro_v: (r) => r.y + r.h / 2 }[modo];
      assert.equal(new Set(g.regioes.map((r) => Math.round(k(r) * 10))).size, 1, `${modo} alinhou as três`);
    }
    for (const modo of ['distribuir_v', 'distribuir_h']) assert.notEqual(alinharR38(f, ids, modo), f, modo);
  }
});

// quebra de página manual (Ctrl+Enter)
import { inserirQuebra, respeitarQuebras, ALTURA_QUEBRA } from '../src/folha/modelo.ts';

test('a quebra manda o que está abaixo dela para a página seguinte, e as páginas de depois descem uma', () => {
  let f = novaFolha();
  let a, b, c;
  [f, a] = criarRegiao(f, 'formula', 1, 20, 20);
  [f, b] = criarRegiao(f, 'formula', 1, 20, 100);
  [f, c] = criarRegiao(f, 'texto', 2, 20, 30);
  const [g, q] = inserirQuebra(f, 1, 60);
  const quebra = g.regioes.find((r) => r.id === q);
  assert.equal(quebra.tipo, 'quebra');
  assert.deepEqual([quebra.pagina, quebra.x, quebra.y, quebra.w, quebra.h], [1, 15, 60, 180, ALTURA_QUEBRA]);
  assert.deepEqual(pos(g, a), [1, 20, 20], 'o de cima fica');
  assert.deepEqual(pos(g, b), [2, 20, 55], 'o de baixo começa na página seguinte, no mesmo vão');
  assert.deepEqual(pos(g, c), [3, 20, 30], 'a página que vinha depois desce uma');
  assert.equal(numeroDePaginas(g), 3);
});

test('o que for parar abaixo de uma quebra desce de página; quebra no topo não quebra nada', () => {
  let f = novaFolha();
  let a, b;
  [f, a] = criarRegiao(f, 'formula', 1, 20, 20);
  [f] = inserirQuebra(f, 1, 50);
  [f, b] = criarRegiao(f, 'formula', 2, 20, 15);
  const g = respeitarQuebras(mover(f, [a], 0, 80)); // arrastou para baixo da quebra
  assert.equal(g.regioes.find((r) => r.id === a).pagina, 2);
  const naPagina2 = g.regioes.filter((r) => r.pagina === 2).sort((x, y) => x.y - y.y).map((r) => r.id);
  assert.equal(new Set(naPagina2).size, 2);
  const ra = g.regioes.find((r) => r.id === a), rb = g.regioes.find((r) => r.id === b);
  assert.ok(ra.y + ra.h <= rb.y || rb.y + rb.h <= ra.y, 'as duas não se cobrem');
  // sem quebra, a mesma folha
  const h = novaFolha();
  assert.equal(respeitarQuebras(h), h);
  // quebra no topo da página não faz nada
  const [k] = criarRegiao(novaFolha(), 'formula', 1, 20, 40);
  const topo = { ...k, regioes: [...k.regioes, { id: 'q', tipo: 'quebra', pagina: 1, x: 15, y: 15, w: 180, h: 4, conteudo: '' }] };
  assert.equal(respeitarQuebras(topo), topo);
});

test('a medida da tela não muda a largura da quebra', () => {
  const [f, q] = inserirQuebra(novaFolha(), 1, 40);
  assert.equal(medir(f, q, 190, 6), f);
});

// Prova com janela no PC: a medida da tela (com a borda e o recuo da região) virava a largura da
// imagem, que desenhava a imagem maior, que media maior... e a imagem colada crescia sem parar.
test('medir não muda a largura da imagem, só a altura', () => {
  const [f, id] = criarRegiao(novaFolha(), 'imagem', 1, 20, 20, 'data:image/png;base64,AAAA');
  const antes = f.regioes.find((r) => r.id === id);
  const g = medir(f, id, antes.w + 2.5, 47);
  const depois = g.regioes.find((r) => r.id === id);
  assert.equal(depois.w, antes.w);
  assert.equal(depois.h, 47);
  const h = medir(g, id, depois.w + 2.5, 47);
  assert.equal(h, g, 'a mesma medida não troca a folha');
});
