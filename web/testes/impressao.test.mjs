// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// regras de impressão e PDF (src/folha/impressao.ts), sem janela. O PDF de verdade é na VM.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { regraDePagina, dataBr, paginasImpressas, nomeDoPdf } from '../src/folha/impressao.ts';
import { deFabrica, faixasDaPagina } from '../src/folha/cabecalho.ts';

test('papel exato e sem margem do navegador', () => {
  assert.equal(regraDePagina(210, 297), '@page { size: 210mm 297mm; margin: 0; }');
  assert.equal(regraDePagina(279.4, 215.9), '@page { size: 279.4mm 215.9mm; margin: 0; }');
});

test('rodapé com data e página N de M', () => {
  assert.equal(dataBr(new Date(2030, 11, 3)), '03/12/2030');
  // o rodapé de fábrica (o de antes, data e página, virou o cabeçalho e rodapé editáveis)
  const fx = faixasDaPagina(deFabrica(), 2, { data: '13/12/2030', paginas: 3, titulo: 'Viga' });
  assert.equal(fx.rodape.partes.centro.map((t) => t.texto).join(''), 'página 2 de 3');
  assert.equal(fx.cabecalho.partes.direita.map((t) => t.texto).join(''), '13/12/2030');
  assert.equal(paginasImpressas(0), 1);
  assert.equal(paginasImpressas(3), 3);
});

test('nome do PDF', () => {
  assert.equal(nomeDoPdf('Divisor: tensão/saída', 'x.mcl'), 'Divisor_ tensão_saída.pdf');
  assert.equal(nomeDoPdf('', 'divisor.mcl'), 'divisor.pdf');
  assert.equal(nomeDoPdf(undefined, 'sem nome'), 'sem nome.pdf');
});

test('a fórmula que passa do papel é reduzida até a margem da folha, e a que já cabia não muda', async () => {
  const { ajustarFormulasNoPapel } = await import('../src/folha/impressao.ts');
  const L = 794, A = 1123, m = { lateral: 20 / 210, base: 20 / 297 };
  const direita = L * (1 - m.lateral), embaixo = A * (1 - m.base);
  for (const zoom of [0.5, 1, 3]) for (const marcas of [0, 60]) { // com e sem as mensagens ao lado da conta
    const nova = (id, left, top, w, h) => {
      const style = new Map(); style.setProperty = style.set; style.removeProperty = style.delete;
      return { dataset: { id }, style, caixa: { left, top, w: w + marcas, h },
        getBoundingClientRect: () => ({ left: left * zoom, top: top * zoom, width: (w + marcas) * zoom, height: h * zoom }) };
    };
    const larga = nova('larga', 70, 80, 1300, 40), justa = nova('justa', 70, 140, direita - 70 - 60, 40),
      naMargem = nova('na margem', 70, 200, L - 70 - 60 - 5, 40), etiqueta = nova('etiqueta', 750, 260, -40 + 20 + 60 - marcas, 20),
      alta = nova('alta', 70, 300, 40, 900), limite = nova('limite', 700, 340, 150, 20);
    const todas = [larga, justa, naMargem, etiqueta, alta, limite];
    const pagina = { getBoundingClientRect: () => ({ right: L * zoom, bottom: A * zoom, width: L * zoom, height: A * zoom }),
      querySelectorAll: () => todas.map((parentElement) => ({ parentElement })) };
    await ajustarFormulasNoPapel([pagina], () => {
      const k = (r) => Number(r.style.get('--escala-papel') ?? 1);
      const fimX = (r) => r.caixa.left + r.caixa.w * k(r), fimY = (r) => r.caixa.top + r.caixa.h * k(r);
      assert.ok(Math.abs(fimX(larga) - direita) < 0.01, `a larga termina na margem: ${fimX(larga)}`);
      assert.ok(Math.abs(fimY(alta) - embaixo) < 0.01, 'a alta também, embaixo');
      for (const r of [justa, naMargem, etiqueta]) assert.equal(r.style.size, 0, `${r.dataset.id} já cabia`);
      assert.ok(k(limite) >= 0.4 && fimX(limite) < L, 'sem espaço até a margem, ainda cabe no papel');
    }, m);
  }
  const { readFileSync } = await import('node:fs');
  const folha = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8');
  assert.match(folha, /ajustarFormulasNoPapel\(paginas\.slice\(0, impressas\), fazer, \{ lateral: folha\.margem \/ largura, base: folha\.margem \/ altura \}\)/);
});

test('Guarda a fórmula inteira com resultado no PDF e restaura a tela mesmo na falha', async () => {
  const { ajustarFormulasNoPapel } = await import('../src/folha/impressao.ts');
  const { readFileSync } = await import('node:fs');
  for (const zoom of [0.5, 1, 1.5, 3]) {
    const regiao = (w, h, id) => ({
      dataset: { id },
      getBoundingClientRect: () => ({ left: 70 * zoom, top: 80 * zoom, width: w * zoom, height: h * zoom }),
      style: Object.assign(new Map(), { left: '18.5mm', top: '21.2mm' }),
    });
    const soma = regiao(1544, 40, 'soma'), curta = regiao(320, 40, 'curta'), alta = regiao(40, 1300, 'alta');
    const caixas = [soma, curta, alta];
    const pagina = {
      getBoundingClientRect: () => ({ right: 794 * zoom, bottom: 1123 * zoom, width: 794 * zoom }),
      querySelectorAll: (seletor) => {
        assert.equal(seletor, '.linha-formula');
        return caixas.map((parentElement) => ({ parentElement }));
      },
    };
    for (const r of caixas) {
      r.style.setProperty = r.style.set;
      r.style.removeProperty = r.style.delete;
    }
    await assert.rejects(ajustarFormulasNoPapel([pagina], () => {
      const fator = Number(soma.style.get('--escala-papel'));
      assert.ok(fator > 0.4 && 70 + fator * 1544 < 794);
      assert.ok(Number(alta.style.get('--escala-papel')) * 1300 + 80 < 1123);
      assert.equal(soma.style.get('--papel-x'), '18.5mm');
      assert.equal(soma.style.get('--papel-y'), '21.2mm');
      assert.equal(curta.style.size, 0);
      throw new Error('impressora indisponível');
    }), /impressora indisponível/);
    assert.ok(caixas.every(r => r.style.size === 0));
    assert.equal(await ajustarFormulasNoPapel([pagina], async () => 3051), 3051);
    caixas.push(regiao(4000, 40, 'gigante'));
    await assert.rejects(ajustarFormulasNoPapel([pagina], () => assert.fail()), /página 1.*gigante.*divida/i);
    assert.equal(soma.style.size, 0);
  }
  const ler = nome => readFileSync(new URL('../src/folha/' + nome + '.svelte', import.meta.url), 'utf8');
  const folha = ler('Folha').split('function comoNoPapel<T>')[1].split('\n  }')[0];
  assert.doesNotMatch(folha, /return fazer\(\)/);
  assert.match(folha, /await ajustarFormulasNoPapel\(/);
  const css = ler('RegiaoFolha').split('@media print')[1];
  // A caixa também deve encolher. Transform sozinho mantém a largura antiga no papel.
  assert.match(css, /zoom: var\(--escala-papel\)/);
  for (const eixo of ['x', 'y']) assert.ok(css.includes('calc(var(--papel-' + eixo + ') / var(--escala-papel))'));
});
