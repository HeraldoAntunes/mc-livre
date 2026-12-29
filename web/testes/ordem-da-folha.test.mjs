// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O empurrão automático nunca troca a ordem de leitura, que é a de cálculo: d := 1, um campo, d := 4 ao lado e m*d embaixo davam 5 kg no lugar de 20 quando o d := 4 descia sozinho.
// Folhas sorteadas, com semente fixa, e os casos medidos na tela. No programa: apoio/ordem-no-navegador.mjs.
import test from 'node:test'; import assert from 'node:assert/strict';
import { novaFolha, separarCobertas, cobre, tampa, escondidas, medir, mover, criarRegiao, ordemDeLeitura, respeitarQuebras, inserirQuebra, tamanhoPagina, alternarSecao } from '../src/folha/modelo.ts';
import { folhaParaArquivo, arquivoParaFolha } from '../src/folha/arquivo.ts';

const formula = (id, x, y, w, h, conteudo = '') => ({ id, tipo: 'formula', pagina: 1, x, y, w, h, conteudo });
const folha = (...regioes) => ({ ...novaFolha(), regioes, proximo: regioes.length + 1 });
const lugar = (f, id) => { const r = f.regioes.find((q) => q.id === id); return [r.pagina, r.x, r.y]; };

test('o campo que alarga e encosta no vizinho da mesma linha', () => {
  const f = folha(formula('d1', 20, 10, 20, 8), formula('m', 20, 20, 40, 8), formula('d4', 90, 20, 20, 8), formula('md', 20, 30, 40, 8)), ordem = ordemDeLeitura(f);
  assert.deepEqual(ordem, ['d1', 'm', 'd4', 'md']);
  const g = medir(f, 'm', 120, 8); assert.deepEqual(ordemDeLeitura(g), ordem); assert.deepEqual([lugar(g, 'd1'), lugar(g, 'm')], [[1, 20, 10], [1, 20, 20]]);
  assert.ok(lugar(g, 'md')[2] >= lugar(g, 'd4')[2] + 2.5, 'm*d continua depois do d := 4');
});

test('o resultado que cresce e empurra o vizinho para baixo da conta', () => {
  const f = folha(formula('d1', 20, 20, 20, 8), formula('m', 20, 32, 40, 8), formula('q', 20, 44, 40, 8), formula('d4', 95, 44, 20, 8), formula('md', 20, 56, 40, 8)), ordem = ordemDeLeitura(f);
  assert.deepEqual(ordemDeLeitura(medir(f, 'q', 90, 18)), ordem);
});

/** Sorteio repetível (mulberry32). */
function sorteio(semente) { let a = semente; const n = () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  return { n, de: (lista) => lista[Math.floor(n() * lista.length)], entre: (p, q) => Math.round((p + n() * (q - p)) * 10) / 10 }; }
function sortearFolha(s) {
  const f = { ...novaFolha(), papel: s.de(['A4', 'A4', 'Carta']), orientacao: s.de(['retrato', 'retrato', 'paisagem']) }, [largura, altura] = tamanhoPagina(f), n = 3 + Math.floor(s.n() * 12);
  const regioes = Array.from({ length: n }, (_, k) => {
    const tipo = s.de(['formula', 'formula', 'formula', 'texto', 'grafico', 'imagem']), linha = s.n() < 0.7;
    return { id: `r${k + 1}`, tipo, pagina: s.n() < 0.8 ? 1 : 2, x: linha ? s.de([20, 60, 90, 95, 105, 140]) : s.entre(15, largura - 30), y: linha ? 15 + 5 * Math.floor(s.n() * (altura - 40) / 5) : s.entre(15, altura - 25), w: s.entre(10, 90), h: s.entre(5, 30), conteudo: 'x' };
  });
  if (s.n() < 0.3) regioes.push({ id: `r${n + 1}`, tipo: 'quebra', pagina: 1, x: 15, y: 15 + 5 * Math.floor(5 + s.n() * 30), w: largura - 30, h: 5, conteudo: '' });
  if (s.n() < 0.3) { const y = 15 + 5 * Math.floor(s.n() * 20); regioes.push({ id: 's1', tipo: 'secao', pagina: 1, x: 15, y, w: largura - 30, h: 7, conteudo: 'S', ...(s.n() < 0.5 ? { fechada: true } : {}) });
    for (const r of regioes) if (!['quebra', 'secao'].includes(r.tipo) && r.pagina === 1 && r.y > y && r.y < y + 60 && s.n() < 0.7) r.secao = 's1'; }
  return respeitarQuebras({ ...f, regioes, proximo: 100 });
}
const altura = (f, r) => (r.pagina - 1) * 1000 + r.y;
/** Os pares à vista que ficam um por cima do outro; a região maior que a página não tem para onde ir. */
const cobertas = (f, todas = false) => { const fora = escondidas(f), util = tamanhoPagina(f)[1] - 2 * f.margem, v = f.regioes.filter((r) => !fora.has(r.id) && r.tipo !== 'quebra' && (todas || r.h <= util));
  return v.flatMap((a, k) => v.slice(k + 1).filter((b) => cobre(a, b)).map((b) => `${a.id} ${b.id}`)); };

test('folhas sorteadas: medir, em qualquer sequência, não troca a ordem, não mexe no que vem antes e só desce', () => {
  let desceram = 0, consertadas = 0;
  for (let semente = 1; semente <= 4000; semente++) {
    const s = sorteio(semente); let f = sortearFolha(s); const ordem = ordemDeLeitura(f);
    for (let k = 0; k < 8; k++) {
      const alvo = s.de(f.regioes).id, antes = f, g = medir(f, alvo, s.entre(5, 170), s.entre(5, s.n() < 0.1 ? 400 : 60), s.n() < 0.9);
      if (cobertas(g).some((p) => !cobertas(antes, true).includes(p))) assert.fail(`semente ${semente}, passo ${k}: ${alvo} deixou ${cobertas(g)}`);
      const de = antes.regioes.find((r) => r.id === alvo), foi = g.regioes.find((r) => r.id === alvo), fora = escondidas(antes);
      if (altura(g, foi) > altura(antes, de)) assert.ok(antes.regioes.some((r) => ordem.indexOf(r.id) < ordem.indexOf(alvo) && !fora.has(r.id) && cobre({ ...de, w: foi.w, h: foi.h }, r)), `semente ${semente}: ${alvo} só desce se cobriria quem vem antes`);
      f = s.n() < 0.5 ? respeitarQuebras(g) : g;
      assert.deepEqual(ordemDeLeitura(f), ordem, `semente ${semente}, passo ${k}, ${alvo}`);
      const corte = ordem.indexOf(alvo);
      for (const r of antes.regioes) { const d = f.regioes.find((q) => q.id === r.id); assert.ok(altura(f, d) >= altura(antes, r) - 1e-6 && d.x === r.x, `semente ${semente}: ${r.id} subiu`);
        if (g === f && ordem.indexOf(r.id) < corte) assert.deepEqual([d.pagina, d.y], [r.pagina, r.y], `semente ${semente}: ${r.id} vem antes de ${alvo}`); if (altura(f, d) > altura(antes, r)) desceram++; }
    }
    // salvar, abrir e medir tudo de novo, como a tela faz: a mesma ordem
    let v = arquivoParaFolha(JSON.parse(JSON.stringify(folhaParaArquivo(f)))); assert.deepEqual(ordemDeLeitura(v), ordem, `semente ${semente}: reaberta`);
    for (const r of [...v.regioes].sort(() => s.n() - 0.5)) v = medir(v, r.id, r.w + s.entre(0, 3), r.h + s.entre(0, 3));
    assert.deepEqual(ordemDeLeitura(v), ordem, `semente ${semente}: reaberta e medida`); consertadas++;
  }
  assert.ok(desceram > 5000 && consertadas === 4000, 'o sorteio empurra de verdade');
});

test('folhas sorteadas: a medida repetida se aquieta', () => {
  for (let semente = 1; semente <= 500; semente++) {
    const s = sorteio(semente); let f = sortearFolha(s); const medidas = f.regioes.map((r) => [r.id, s.entre(5, 170), s.entre(5, 60)]);
    for (let k = 0; k < 2; k++) for (const [id, w, h] of medidas) f = medir(f, id, w, h);
    const parada = f; for (const [id, w, h] of medidas) f = medir(f, id, w, h);
    assert.equal(f, parada, `semente ${semente}`);
  }
});

test('folhas sorteadas: a pessoa arrasta ou cria uma região, e as outras, entre elas, ficam na mesma ordem', () => {
  for (let semente = 1; semente <= 2000; semente++) {
    const s = sorteio(semente), f = sortearFolha(s), soltas = f.regioes.filter((r) => !r.secao && !['secao', 'quebra'].includes(r.tipo)); if (!soltas.length || f.regioes.some((r) => r.tipo === 'secao')) continue;
    const ordem = ordemDeLeitura(f), alvo = s.de(soltas).id, sem = (g, id) => ordemDeLeitura(g).filter((x) => x !== id);
    assert.deepEqual(sem(mover(f, [alvo], s.entre(-80, 80), s.entre(-80, 80)), alvo), ordem.filter((x) => x !== alvo), `semente ${semente}: arrastar ${alvo}`);
    const [g, id] = criarRegiao(f, 'formula', 1, s.entre(20, 120), s.entre(20, 200)); assert.deepEqual(sem(g, id), ordem, `semente ${semente}: criar`);
  }
});

test('folhas sorteadas: fechar e abrir uma seção não troca a ordem', () => {
  let vistas = 0;
  for (let semente = 1; semente <= 4000; semente++) {
    const s = sorteio(semente); let f = sortearFolha(s); if (!f.regioes.some((r) => r.id === 's1')) continue; const ordem = ordemDeLeitura(f); vistas++;
    for (let k = 0; k < 4; k++) { f = respeitarQuebras(alternarSecao(f, 's1')); assert.deepEqual(ordemDeLeitura(f), ordem, `semente ${semente}, vez ${k}`); }
  }
  assert.ok(vistas > 500);
});

test('a conta ao lado da última linha da seção: fechada, logo abaixo do título; aberta, no lugar de antes', () => {
  const s1 = { id: 's1', tipo: 'secao', pagina: 1, x: 15, y: 30, w: 180, h: 7, conteudo: 'S' }, de = (r) => ({ ...r, secao: 's1' });
  const f = folha(formula('d1', 20, 20, 20, 8), s1, de(formula('m', 20, 42, 40, 8)), de(formula('q', 20, 54, 90, 18)), de(formula('d4', 95, 75, 20, 8)), formula('md', 20, 75, 40, 8), formula('fim', 20, 95, 40, 8));
  const ordem = ordemDeLeitura(f), fechada = alternarSecao(f, 's1'), aberta = alternarSecao(fechada, 's1');
  assert.deepEqual([lugar(fechada, 'md'), lugar(fechada, 'fim')], [[1, 20, 40], [1, 20, 60]], 'a linha da seção vai de 30 a 37');
  assert.deepEqual(aberta.regioes.map((r) => [r.id, r.y]), f.regioes.map((r) => [r.id, r.y])); assert.deepEqual([ordemDeLeitura(fechada), ordemDeLeitura(aberta)], [ordem, ordem]);
  // salva fechada e reaberta, também volta ao lugar; a folha aberta não leva a linha no cabeçalho
  const gravada = JSON.parse(JSON.stringify(folhaParaArquivo(fechada))), v = alternarSecao(arquivoParaFolha(gravada), 's1');
  assert.deepEqual(gravada.cabecalho_extra, { secoes_recuo: 's1 35 40' }); assert.deepEqual(v.regioes.map((r) => [r.id, r.y]), f.regioes.map((r) => [r.id, r.y])); assert.deepEqual(ordemDeLeitura(v), ordem);
  assert.deepEqual(folhaParaArquivo(v).cabecalho_extra, {}); assert.deepEqual(folhaParaArquivo(aberta).cabecalho_extra, {});
  // mexida por uma versão que não conhece a linha, a conta desce para depois do conteúdo
  const mexida = { ...gravada, regioes: gravada.regioes.map((r) => (r.id === 'md' ? { ...r, y: 45 } : r)) }, w = alternarSecao(arquivoParaFolha(mexida), 's1'); assert.ok(lugar(w, 'md')[2] >= 83); assert.deepEqual(ordemDeLeitura(w), ordem);
});

test('a quebra de página leva a linha de leitura inteira, também a torta', () => {
  const f = folha(formula('b', 15, 45, 40, 8), formula('c', 90, 43.6, 40, 8), formula('a', 15, 30, 40, 8)); assert.deepEqual(ordemDeLeitura(f), ['a', 'b', 'c']);
  const [g, q] = inserirQuebra(f, 1, 45); assert.deepEqual([lugar(g, 'a')[0], lugar(g, 'b')[0], lugar(g, 'c')[0]], [1, 2, 2]); assert.deepEqual(ordemDeLeitura(g).filter((x) => x !== q), ['a', 'b', 'c']);
  for (let semente = 1; semente <= 8000; semente++) {
    const s = sorteio(semente), h = sortearFolha(s), ordem = ordemDeLeitura(h), [k, id] = inserirQuebra(h, 1, s.entre(20, 250));
    const outras = (l) => l.filter((x) => h.regioes.find((r) => r.id === x)?.tipo !== 'quebra' && x !== id); assert.deepEqual(outras(ordemDeLeitura(k)), outras(ordem), `semente ${semente}`);
  }
});

test('a opção de não empurrar vai no arquivo e volta; ligada, o arquivo fica como sempre', () => {
  const f = folha(formula('r1', 20, 20, 20, 8)), a = folhaParaArquivo({ ...f, empurrar: false });
  assert.deepEqual(a.cabecalho_extra, { empurrar: 'nao' }); assert.equal(arquivoParaFolha(a).empurrar, false);
  assert.deepEqual(folhaParaArquivo(f).cabecalho_extra, {}); assert.equal(arquivoParaFolha(folhaParaArquivo(f)).empurrar, true);
  assert.deepEqual(folhaParaArquivo({ ...arquivoParaFolha(a), empurrar: true }).cabecalho_extra, {}, 'religada, a linha sai');
});

test('a da esquerda um pouco mais baixa que alarga: a da direita desce para baixo dela, com o que vem depois, e a ordem fica', () => {
  const f = folha(formula('c', 20, 61, 60, 8), formula('ab', 110, 60, 30, 12), formula('fim', 110, 75, 30, 8)), ordem = ordemDeLeitura(f), g = medir(f, 'c', 130, 8);
  assert.deepEqual(ordem, ['c', 'ab', 'fim']); assert.deepEqual(ordemDeLeitura(g), ordem); assert.deepEqual(cobertas(g), []);
  assert.deepEqual([lugar(g, 'c'), lugar(g, 'ab')], [[1, 20, 61], [1, 110, 70]]); assert.ok(lugar(g, 'fim')[2] >= 82);
  // o que a pessoa já deixou por cima, e a que cresce para o outro lado, ficam onde estão
  const junto = folha(formula('a', 20, 60, 60, 8), formula('b', 50, 59, 60, 8)); assert.deepEqual(lugar(medir(junto, 'a', 62, 8), 'b'), [1, 50, 59]);
});

test('folhas sorteadas: fechar e abrir uma seção devolve cada região ao lugar, e, depois de salvar fechada, não cobre ninguém', () => {
  let vistas = 0;
  for (let semente = 1; semente <= 6000; semente++) {
    const s = sorteio(semente); let f = sortearFolha(s); if (!f.regioes.some((r) => r.id === 's1' && !r.fechada)) continue;
    for (const r of f.regioes) if (r.pagina === 2 && r.tipo !== 'quebra' && s.n() < 0.4) r.secao = 's1'; // a seção que passa para a outra página
    f = respeitarQuebras(f); const ordem = ordemDeLeitura(f), antes = cobertas(f), fechada = alternarSecao(f, 's1'), aberta = alternarSecao(fechada, 's1'); vistas++;
    assert.deepEqual(aberta.regioes.map((r) => [r.id, r.pagina, r.y]), f.regioes.map((r) => [r.id, r.pagina, r.y]), `semente ${semente}`);
    const v = alternarSecao(arquivoParaFolha(JSON.parse(JSON.stringify(folhaParaArquivo(fechada)))), 's1'); assert.deepEqual(ordemDeLeitura(v), ordem, `semente ${semente}: reaberta`);
    assert.deepEqual(cobertas(v).filter((p) => !antes.includes(p)), [], `semente ${semente}: reaberta`);
  }
  assert.ok(vistas > 600);
});

test('ao abrir, a conta que já vinha coberta desce; a anotação na figura, o texto com texto e o que não se cobre ficam', () => {
  const de = (r, tipo) => ({ ...r, tipo }), igual = (f) => assert.equal(separarCobertas(f), f);
  const f = folha(formula('d', 20, 61, 120, 8), formula('e', 110, 60, 30, 12), formula('fim', 20, 100, 30, 8)), ordem = ordemDeLeitura(f), g = separarCobertas(f);
  assert.deepEqual(ordemDeLeitura(g), ordem); assert.deepEqual(cobertas(g), []); assert.deepEqual([lugar(g, 'd'), lugar(g, 'e'), lugar(g, 'fim')], [[1, 20, 61], [1, 110, 70], [1, 20, 100]]);
  igual(folha(de(formula('i', 20, 40, 100, 80), 'imagem'), formula('nota', 40, 60, 30, 8))); // a fórmula escrita por cima da figura
  assert.deepEqual(cobertas(separarCobertas(folha(formula('nota', 40, 60, 30, 8), de(formula('i', 20, 40, 100, 80), 'imagem')))), []); // a figura que esconde a fórmula
  igual(folha(de(formula('t', 60, 51.2, 40, 10), 'texto'), de(formula('u', 70, 50.5, 40, 12), 'texto'))); igual(folha(formula('a', 20, 40, 60, 8), formula('b', 80, 40, 30, 8)));
  igual({ ...f, empurrar: false });
});

test('folhas sorteadas: separar ao abrir não troca a ordem, só desce, e a segunda vez não muda nada', () => {
  let mexeu = 0;
  for (let semente = 1; semente <= 4000; semente++) {
    const f = sortearFolha(sorteio(semente)), g = separarCobertas(f), util = tamanhoPagina(f)[1] - 2 * f.margem, tipo = new Map(f.regioes.map((r) => [r.id, r.h <= util && r.tipo === 'formula'])); if (g !== f) mexeu++;
    assert.deepEqual(ordemDeLeitura(g), ordemDeLeitura(f), `semente ${semente}`); for (const r of f.regioes) assert.ok(altura(g, g.regioes.find((q) => q.id === r.id)) >= altura(f, r) - 1e-6);
    const v = g.regioes.filter((r) => tipo.get(r.id) && !escondidas(g).has(r.id)); assert.ok(!v.some((a, k) => v.slice(k + 1).some((b) => tampa(a, b))), `semente ${semente}`);
    assert.deepEqual(separarCobertas(g).regioes.map((r) => [r.id, r.pagina, r.y]), g.regioes.map((r) => [r.id, r.pagina, r.y]), `semente ${semente}: segunda vez`);
  }
  assert.ok(mexeu > 500);
});

test('ao abrir, a conta logo abaixo de outra, só com as folgas das caixas uma na outra, fica onde está', () => {
  // as caixas da linha simples têm 9 mm, e a letra uns 5: com 4 mm uma na outra, lê-se tudo
  for (const dy of [5, 6, 7, 9]) { const f = folha(formula('a', 20, 40, 60, 9), formula('b', 20, 40 + dy, 60, 9), formula('c', 90, 40 + dy, 30, 9)); assert.equal(separarCobertas(f), f, String(dy)); }
  for (const dy of [2.5, 3]) { const f = folha(formula('a', 20, 40, 60, 9), formula('b', 20, 40 + dy, 60, 9)); assert.notEqual(separarCobertas(f), f, String(dy)); }
  const alta = folha(formula('a', 20, 40, 60, 14), formula('b', 20, 50, 60, 9)); assert.notEqual(separarCobertas(alta), alta, 'a fração enche a caixa');
});
