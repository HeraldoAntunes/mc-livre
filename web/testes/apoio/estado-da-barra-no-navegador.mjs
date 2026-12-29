// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Edge sem janela, motor real. Uso: node testes/apoio/estado-da-barra-no-navegador.mjs [dist] [ru,en,...]
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
import { comMotor } from './comMotor.mjs';
import { dorme } from './navegador.mjs';

const [dist = path.join(import.meta.dirname, '../../dist'), linguas = 'ru,pt-BR,en,es,zh'] = process.argv.slice(2);
const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-estado-'));
const arquivo = path.join(pasta, 'tranca.mcl');
fs.writeFileSync(arquivo, `mc-livre 1
titulo: Barra
papel: A4 retrato

::: formula {id=a x=20 y=20 w=35 h=9}
q := 12
:::

::: formula {id=b x=20 y=35 w=35 h=9}
r := 3
:::

::: secao {id=s x=15 y=55 w=35 h=9 trancada=sim}
S
:::

::: formula {id=u x=20 y=105 w=35 h=9 secao=s}
r * q =
:::
`);
const n = await comMotor(dist);
const larguras = [1000, 1152, 1250, 1366, 1536, 1920, 1300]; // digitar e salvar a 1.300
const largura = width => n.cdp('Emulation.setDeviceMetricsOverride', { width, height: 850, deviceScaleFactor: 1, mobile: false });
let falhas = 0, total = 0;

// A entrada no estado de cálculo é real. Reter a resposta do F9 até medir todas as larguras.
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{
  const t = window.__TAURI_INTERNALS__, original = t.invoke;
  t.invoke = async (c,a) => {
    if (c === 'idioma_da_tela') return window.name;
    if (c === 'calcular_latex') window.calculos = (window.calculos || 0) + 1;
    const r = await original(c,a);
    if (c === 'calcular_latex') {
      if (window.reter) await new Promise(ok => window.soltar = ok);
      window.blocos = r.resultado.blocos;
      window.calculos--;
      window.terminou = Date.now();
    }
    if (c === 'gravar_arquivo') window.gravou = true;
    return r;
  };
})()` });

async function medir(estilo, estado, etapas) {
  const medidas = [];
  for (const w of larguras) {
    await largura(w);
    const m = await n.js(`(async()=>{
      await new Promise(requestAnimationFrame);
      const q = s => document.querySelector(s), rect = e => e.getBoundingClientRect();
      const b = q('.barra-aula') || q('.barra'), e = q('.barra .estado-doc[role=status]');
      const visivel = e?.checkVisibility(), botoes = [...b.querySelectorAll('button')];
      return {
        pos: [rect(b).top, rect(b).height, rect(q('.pagina')).top, rect(q('[data-id=u]')).top, scrollY],
        rotulo: visivel ? e.innerText.trim() : '',
        legivel: !visivel || (e.matches('.${estado}') && e.scrollWidth <= e.clientWidth && rect(e).right <= rect(q('.documento')).right),
        acessivel: botoes.length > 0 && botoes.every(x => rect(x).width && rect(x).height) &&
          (b.scrollWidth <= b.clientWidth || ['auto','scroll'].includes(getComputedStyle(b).overflowX))
      };
    })()`);
    assert.equal(Boolean(m.rotulo), estilo === 'profissional', estilo + ' ' + estado);
    assert.ok(m.legivel && m.acessivel, JSON.stringify({ estilo, estado, w, m }));
    medidas.push(m.pos);
    etapas.rotulos.add(m.rotulo);
  }
  etapas.dados.push({ estado, medidas });
}

async function recalcular(estilo, etapas) {
  await n.js('window.reter = true');
  await n.especial('F9', 120);
  await n.ate('!!window.soltar');
  await medir(estilo, 'calculando', etapas);
  await n.js('window.reter = false; window.soltar(); window.soltar = null');
}

function conferir(lingua, estilo, etapas) {
  console.log(lingua, estilo, [...etapas.rotulos], 'alturas por estado', JSON.stringify(etapas.dados.map(d => [d.estado, d.medidas.map(p => p[1])])));
  for (const [i, w] of larguras.entries()) {
    total++;
    const posicoes = etapas.dados.map(d => d.medidas[i]);
    if (new Set(posicoes.map(p => JSON.stringify(p))).size !== 1) {
      falhas++;
      console.error('MUDOU', lingua, estilo, w, JSON.stringify(posicoes));
    }
  }
}

async function ponto(x, y) {
  const xy = await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return [r.x+r.width*${x}/210,r.y+r.width*${y}/210]})()`);
  await n.clicar(...xy);
  await dorme(150);
}

try {
  await largura(1300);
  for (const lingua of linguas.split(',')) for (const estilo of ['profissional', 'classica']) {
    n.caixa.comando = { caminho: arquivo, nome: path.basename(arquivo) };
    await n.js(`window.name=${JSON.stringify(lingua)}; localStorage.setItem('mclivre.estilo','${estilo}')`);
    await n.cdp('Page.reload');
    await dorme(500);
    await n.ate(`document.documentElement.lang === '${lingua}' && document.querySelector('html.estilo-${estilo} [data-id=u]') && window.blocos?.some(b => b.id === 'u' && b.valor === '36')`);
    await n.js('document.fonts.ready.then(()=>true)');
    await n.ate('!window.calculos && Date.now()-window.terminou > 600');
    const etapas = { dados: [], rotulos: new Set() };
    await medir(estilo, 'salvo', etapas);
    await ponto(110, 80);
    await n.digitar('abnt2', '8');
    await n.ate("document.querySelector('.lugar-da-nota [role=status]')?.innerText");
    assert.equal(await n.js("document.querySelectorAll('.regiao[data-id]').length"), 4);
    await medir(estilo, 'salvo', etapas);
    await ponto(80, 140);
    await n.digitar('abnt2', '12+7=');
    await n.especial('Enter', 13);
    await n.ate("window.blocos?.some(b => b.valor === '19')");
    await n.ate('!window.calculos && Date.now()-window.terminou > 600');
    await medir(estilo, 'pendente', etapas);
    await recalcular(estilo, etapas);
    for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key: 's', code: 'KeyS', windowsVirtualKeyCode: 83, modifiers: 2 });
    await n.ate('window.gravou');
    assert.ok(n.caixa.gravado[arquivo]);
    await medir(estilo, 'salvo', etapas);
    conferir(lingua, estilo, etapas);
    if (estilo === 'profissional') {
      // O segundo botão do grupo de saída, ao lado do PDF, entra no Modo aula.
      await n.js(`[...document.querySelectorAll('.barra .nome')].find(e=>e.textContent==='PDF').parentElement.nextElementSibling.click()`);
      await n.ate("document.querySelector('.barra-aula .sair')");
      await n.js("scrollTo({top:0,behavior:'instant'})");
      const aula = { dados: [], rotulos: new Set() };
      await medir('aula', 'salvo', aula);
      await recalcular('aula', aula);
      await medir('aula', 'salvo', aula);
      conferir(lingua, 'aula', aula);
    }
  }
} finally {
  await n.fim();
  fs.unlinkSync(arquivo);
  fs.rmdirSync(pasta);
}
console.log(`Estado da barra: ${total} combinações, ${falhas} com deslocamento.`);
process.exitCode = falhas ? 1 : 0;
