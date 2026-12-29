// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// o que o campo do aluno mostra é o que o cálculo usa. Edge sem janela, programa montado e motor de verdade. Não é da suíte rápida.
// Uso: node testes/apoio/campo-no-navegador.mjs [web/dist] [trancada|destrancada]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs';
import { dorme } from './navegador.mjs';

const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-campo-'));
const n = await comMotor(process.argv[2] ?? path.join(import.meta.dirname, '../../dist'));
let ruins = 0, total = 0;
const folha = (trancada, campo, resto = 'F := m * 9,8 [m/s^2]\n:::\n\n::: formula {id=r3 x=20 y=60 w=40 h=10}\nF =') =>
  `mc-livre 1\ntitulo: prova\npapel: A4 retrato\n${trancada ? 'so_campos: sim\n' : ''}\n::: formula {id=r1 x=20 y=20 w=40 h=10}\n${campo}\n:::\n\n::: formula {id=r2 x=20 y=40 w=40 h=10}\n${resto}\n:::\n`;
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
const apaga = async () => { await tecla('a', 'KeyA', 65, 2); await tecla('Backspace', 'Backspace', 8); await dorme(60); };
const enter = () => tecla('Enter', 'Enter', 13), desfaz = () => tecla('z', 'KeyZ', 90, 2);
async function abrir(texto) {
  await n.cdp('Page.reload'); await dorme(900); n.limparMorta();
  await n.js(`(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;window.__fora=0;window.__hora=Date.now();T.invoke=async(c,a)=>{if(c==='calcular_latex')window.__fora++;const r=await i(c,a);if(c==='calcular_latex'){window.__fora--;window.__hora=Date.now();window.__pedido=a.regioes;window.__resposta=(r.resultado??r).blocos;window.__cru=r}return r}})()`);
  n.caixa.proximo = path.join(pasta, 'f.mcl'); fs.writeFileSync(n.caixa.proximo, texto);
  await n.ate(`document.querySelector('.pagina')`); await tecla('o', 'KeyO', 79, 2);
  await n.ate(`document.querySelector('[data-id=r1] :is(.campo-livre,.campo-lista)')`); await dorme(700);
}
const entrar = async () => { await n.clicar(...await n.js(`(()=>{const r=document.querySelector('[data-id=r1] .campo-livre').getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()`), 2); await dorme(350); };
/** mostra: o que está escrito no campo; vai: a definição que o motor recebeu; F: o resultado; aviso: a mensagem do campo */
async function ver() {
  await dorme(700); await n.ate(`window.__cru&&!window.__fora&&Date.now()-window.__hora>250`, 60000).catch(async (e) => { throw new Error(`${e.message} ${await n.js('JSON.stringify([!!window.__cru,window.__fora,Date.now()-window.__hora])')}`); }); // a conta da última mudança já voltou
  return n.js(`(()=>{const c=document.querySelector('[data-id=r1]'),v=document.querySelector('[data-id=r1] .campo-livre math-field'),p=window.__pedido??[],b=window.__resposta??[],f=b[b.length-1]??{};
    return{mostra:v?.value??null,vai:p[0]?.latex??null,F:f.valor??null,u:f.unidade??null,aviso:[...(c?.querySelectorAll('.nota,.nota-do-campo')??[])].map(e=>e.textContent.trim()).join(' / ')}})()`);
}
const certo = (nome, r, ok) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r)); };
const limpa = (t) => (t ?? '').replace(/\\left|\\right|\\mathrm|\\:|[\s{}]/g, '').replaceAll('\\lbrack', '[').replaceAll('\\rbrack', ']');
const mesma = (r, v, u) => limpa(r.mostra) === `${v}[${u}]` && limpa(r.vai) === `m:=${v}[${u}]` && !r.aviso; // o campo e o motor com a mesma escrita
/** o texto continua à vista, a unidade do professor ficou, e a conta saiu sem número, com o aviso */
const recusou = (r, u = 'kg', texto = '[g]') => limpa(r.mostra).includes(texto) && r.F === null && r.vai?.includes('falta preencher') && r.vai.includes(`\\mathrm{${u}}`) && /só o número/.test(r.aviso) && r.aviso.includes(u);
const vale = (r, mostra, F) => r.mostra === mostra && r.F === F && !r.aviso;
// a colagem chega à caixa de texto de dentro do editor (a área de transferência do computador não é tocada)
const colar = (t) => n.js(`(()=>{const d=new DataTransfer();d.setData('text/plain',${JSON.stringify(t)});const m=document.querySelector('[data-id=r1] .campo-livre math-field');(m.shadowRoot.querySelector('[part=keyboard-sink]')??m).dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true,cancelable:true,composed:true}))})()`);
const VAZIO = '"falta preencher" * 1';

try {
  for (const tranca of { trancada: [true], destrancada: [false] }[process.argv[3]] ?? [true, false]) {
    const T = tranca ? 'trancada: ' : 'destrancada: ', q = (nome, r, ok) => certo(T + nome, r, ok);
    const kg = folha(tranca, `m := ${VAZIO} [kg]\ncampo: livre`), livre = folha(tranca, `m := ${VAZIO}\ncampo: livre`);
    await abrir(kg);
    await entrar(); await n.digitar('abnt2', '250 [g]'); q('250 [g] em edição', await ver(), recusou(await ver()));
    await enter(); q('250 [g] e Enter', await ver(), recusou(await ver()));
    await entrar(); await apaga(); await n.digitar('abnt2', '250'); q('apagar e escrever 250', await ver(), vale(await ver(), '250', '2450'));
    await apaga(); await n.digitar('abnt2', '5 [g]'); await enter(); q('5 [g] depois de 250', await ver(), recusou(await ver()));
    await dorme(400); await n.js('document.activeElement?.blur()'); await desfaz(); { const r = await ver(); q('desfazer', r, recusou(r) || (r.mostra === '250' && r.F === '2450') || (r.mostra === '' && r.F === null)); }
    await entrar(); await apaga(); await colar('250 [g]'); q('colar 250 [g]', await ver(), recusou(await ver()));
    await apaga(); await colar('6/2'); { const r = await ver(); q('colar 6/2', r, r.F === '29,4' && r.u === 'N' && !r.aviso); }
    await apaga(); await n.digitar('abnt2', '10^ 2'); q('10^2', await ver(), vale(await ver(), '10^2', '980'));
    await apaga(); await n.digitar('abnt2', '50%'); { const r = await ver(); q('50%', r, r.vai?.includes('50\\%') && (r.F === null || r.F === '4,9')); }
    await apaga(); { const r = await ver(); q('apagar tudo', r, r.mostra === '' && r.F === null && r.vai.includes('falta preencher')); }
    await n.digitar('abnt2', '2+3 [g]'); q('2+3 [g]', await ver(), recusou(await ver()));
    await apaga(); await n.digitar('abnt2', '3+2'); { const r = await ver(); q('3+2 num campo em kg são 5 kg', r, r.F === '49' && r.u === 'N' && !r.aviso); }
    await apaga(); await n.digitar('abnt2', '3:4'); { const r = await ver(); q('dois-pontos no campo', r, r.F === null && /só o valor/.test(r.aviso)); }
    // salvar e reabrir com a unidade recusada: fica por preencher
    await apaga(); await n.digitar('abnt2', '250 [g]'); await enter(); await dorme(500); n.caixa.gravado = {}; await tecla('s', 'KeyS', 83, 2); for (let k = 0; k < 80 && !Object.keys(n.caixa.gravado).length; k++) await dorme(120);
    const texto = Object.values(n.caixa.gravado).at(-1) ?? ''; q('salvo', { m: /m :=.*/.exec(texto)?.[0] }, /m := "falta preencher" \* 1 \[kg\]/.test(texto));
    if (texto) { await abrir(texto); const r = await ver(); q('reaberto', r, r.mostra === '' && r.F === null); }
    // o caso da auditoria: a conta com 250 já saiu quando chega a unidade. Desfazer volta ao 250, no campo e na conta
    await abrir(kg);
    await entrar(); await n.digitar('abnt2', '250'); q('250', await ver(), vale(await ver(), '250', '2450'));
    await enter(); await entrar(); await tecla('End', 'End', 35); await n.digitar('abnt2', ' [g]'); await enter(); q('250, pausa, [g]', await ver(), recusou(await ver()));
    await n.js('document.activeElement?.blur()'); await dorme(200); await desfaz(); q('desfazer volta ao 250', await ver(), vale(await ver(), '250', '2450'));
    // sem unidade na fórmula, a do aluno vale
    await abrir(livre);
    await entrar(); await n.digitar('abnt2', '250 [kg]'); { const r = await ver(); q('sem unidade: 250 [kg]', r, mesma(r, 250, 'kg') && r.F === '2450'); }
    await apaga(); await n.digitar('abnt2', '250 [g]'); { const r = await ver(); q('sem unidade: troca para [g]', r, mesma(r, 250, 'g') && r.F === '2,45'); }
    await enter(); await dorme(300); await entrar(); await apaga(); await n.digitar('abnt2', '3 [mg]'); { const r = await ver(); q('sem unidade: volta e escreve 3 [mg]', r, mesma(r, 3, 'mg') && r.F === '0,0000294'); }
    await apaga(); await n.digitar('abnt2', '7'); { const r = await ver(); q('sem unidade: 7', r, r.vai === 'm:=7' && r.mostra === '7'); }
    // sugestão do autocompletar no campo
    await abrir(folha(tranca, `m := ${VAZIO} [kg]\ncampo: livre`)); await entrar(); await n.digitar('abnt2', 'sq'); await dorme(300);
    await tecla('Tab', 'Tab', 9); { const r = await ver(); q('autocompletar', r, r.vai?.startsWith('m:=') && r.vai.includes('\\mathrm{kg}') && r.F === null); }
    // lista
    await abrir(folha(tranca, 'm := 2 [kg]\ncampo: lista\nescolha: a\nopcoes: a = 2 [kg] | b = 300 [g]'));
    await n.js(`(()=>{const s=document.querySelector('.campo-lista');s.value='b';s.dispatchEvent(new Event('change',{bubbles:true}))})()`); { const r = await ver(); q('lista: escolher b', r, r.F === '2,94'); }
  }
} finally { await n.fim(); fs.rmSync(pasta, { recursive: true, force: true }); }
console.log(`campo do aluno: ${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
