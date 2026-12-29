// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Terceira auditoria externa, adendo da VM, achado 6: a fórmula nova da barra (botão Fórmula ou comando de nova
// fórmula sem ponto de inserção) nascia no último clique, ou no canto de cima, e empurrava as de antes. Três seguidas
// saíam em ordem inversa e, com A já definida, a consulta A= mostrava 4 em vez de 9, sem aviso.
// Regra: o clique explícito (ou o Enter) manda; sem ele, a nova entra logo abaixo da região em edição ou da última
// selecionada; sem isso, logo abaixo da última criada pela folha nesta sessão; sem nada, abaixo da mais baixa.
// Os roteiros do auditor rodam aqui com as funções do modelo e, se o motor do projeto existir (motor/.venv), passam
// pelo `mc_motor servir` de verdade, sem janela.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { spawn } from 'node:child_process';
import { createInterface } from 'node:readline';
import { folhaNova } from '../src/folha/numeros.ts';
import {
  criarRegiao, mudarConteudo, linhaAbaixo, pontoDeInsercao, ordemDeCalculo, lugarDaNova, criarSecao, alternarSecao,
} from '../src/folha/modelo.ts';

const folhaSvelte = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8');

/** A folha com o que a tela guarda entre os comandos: ponto (clique ou Enter), região em edição, seleção e a
 *  última criada. `blur`: o botão da barra tira o foco da fórmula antes do clique (a edição acaba). */
function sessao(folha = folhaNova()) {
  const s = { folha, ponto: null, editId: null, selecao: [], ultima: null };
  s.criar = (exp, { enter = false, blur = false } = {}) => {
    if (blur) s.editId = null;
    const onde = lugarDaNova(s.folha, s.ponto, s.editId ? [s.editId] : s.selecao, s.ultima);
    const [nova, id] = criarRegiao(s.folha, 'formula', ...onde, '');
    s.folha = mudarConteudo(nova, id, exp);
    s.ponto = null; s.selecao = []; s.editId = id; s.ultima = id;
    if (enter) { s.editId = null; s.ponto = linhaAbaixo(s.folha, id); }
    return id;
  };
  s.clicar = (pagina, x, y) => { s.editId = null; s.selecao = []; s.ponto = pontoDeInsercao(s.folha, pagina, x, y); };
  s.ordem = () => ordemDeCalculo(s.folha.regioes).map((r) => r.conteudo);
  return s;
}

/** Os quatro roteiros do adendo (folha nova ou já com A; barra ou Enter), com ou sem a perda do foco no botão. */
function roteiro(anterior, enter, blur = false) {
  const s = sessao();
  if (anterior) {
    s.criar('L:=2', { enter: true });
    s.criar('A:=L^2', { enter: true });
    s.clicar(1, 20, 70); // um clique abaixo delas
  }
  for (const exp of [anterior ? 'L:=3' : 'L:=2', 'A:=L^2', 'A=']) s.criar(exp, { enter, blur });
  return s;
}

const ESPERADA = (anterior) => (anterior ? ['L:=2', 'A:=L^2', 'L:=3', 'A:=L^2', 'A='] : ['L:=2', 'A:=L^2', 'A=']);

for (const anterior of [false, true]) for (const enter of [false, true]) for (const blur of [false, true]) {
  test(`fórmulas seguidas entram na ordem digitada (${anterior ? 'já existe A' : 'folha nova'}, ${enter ? 'Enter' : 'barra'}${blur ? ', o botão tira o foco' : ''})`, () => {
    const s = roteiro(anterior, enter, blur);
    assert.deepEqual(s.ordem(), ESPERADA(anterior));
  });
}

test('três fórmulas pela barra ficam uma embaixo da outra, sem empurrar as de antes para baixo da nova', () => {
  const s = sessao();
  const ids = ['a:=1', 'b:=a+1', 'b='].map((e) => s.criar(e));
  const ys = ids.map((id) => s.folha.regioes.find((r) => r.id === id).y);
  assert.ok(ys[0] < ys[1] && ys[1] < ys[2], `alturas ${ys}`);
});

test('com uma região selecionada no meio, a nova entra logo depois dela', () => {
  const s = sessao();
  const l = s.criar('L:=2', { enter: true });
  s.criar('A:=L^2', { enter: true });
  s.criar('A=', { enter: true });
  s.ponto = null; s.editId = null; s.selecao = [l];
  s.criar('L:=5');
  assert.deepEqual(s.ordem(), ['L:=2', 'L:=5', 'A:=L^2', 'A=']);
});

test('com várias selecionadas, a nova entra depois da última delas na ordem da folha', () => {
  const s = sessao();
  const a = s.criar('a:=1', { enter: true });
  const b = s.criar('b:=2', { enter: true });
  s.criar('c:=3', { enter: true });
  s.ponto = null; s.editId = null; s.selecao = [b, a];
  s.criar('x:=0');
  assert.deepEqual(s.ordem(), ['a:=1', 'b:=2', 'x:=0', 'c:=3']);
});

test('o clique explícito acima continua mandando (disposição livre do autor)', () => {
  const s = sessao();
  s.clicar(1, 20, 60);
  s.criar('x:=1', { enter: true });
  s.criar('y:=2', { enter: true });
  s.clicar(1, 20, 20);
  s.criar('z:=3');
  assert.equal(ordemDeCalculo(s.folha.regioes)[0].conteudo, 'z:=3');
});

test('no fim da página, a seguinte entra no topo da página de baixo', () => {
  const s = sessao();
  s.clicar(1, 20, 270);
  const a = s.criar('a:=1');
  const b = s.criar('b:=a+1');
  const ra = s.folha.regioes.find((r) => r.id === a), rb = s.folha.regioes.find((r) => r.id === b);
  assert.ok(rb.pagina > ra.pagina || rb.y > ra.y, JSON.stringify([ra, rb]));
  assert.deepEqual(s.ordem(), ['a:=1', 'b:=a+1']);
});

test('a última criada dentro de uma seção que fechou: a nova entra abaixo da linha da seção', () => {
  const s = sessao();
  const a = s.criar('a:=1', { enter: true });
  const [comSecao, sid] = criarSecao(s.folha, [a], [1, 15, 15]);
  s.folha = alternarSecao(comSecao, sid);
  s.ponto = null; s.editId = null; s.selecao = [];
  const n = s.criar('b:=2');
  const linha = s.folha.regioes.find((r) => r.id === sid), nova = s.folha.regioes.find((r) => r.id === n);
  assert.ok(nova.y >= linha.y + linha.h - 1e-9, JSON.stringify([linha, nova]));
});

test('desfeita a última criada, a seguinte vai para baixo da mais baixa', () => {
  const s = sessao();
  s.criar('a:=1', { enter: true });
  s.criar('b:=2', { enter: true });
  s.ultima = 'r99'; // não existe mais (Desfazer)
  s.ponto = null; s.editId = null;
  s.criar('c:=3');
  assert.deepEqual(s.ordem(), ['a:=1', 'b:=2', 'c:=3']);
});

test('a tela usa a regra: criarNoPonto não volta para o último clique e guarda a última criada', () => {
  const m = /function criarNoPonto\([^)]*\)[^{]*\{([\s\S]*?)\n {2}\}/.exec(folhaSvelte);
  assert.ok(m, 'criarNoPonto não achada');
  assert.doesNotMatch(m[1], /ponto \?\? ultimoPonto/, 'a nova não pode nascer no último clique já usado');
  assert.match(m[1], /lugarDaNova\(/);
  assert.match(m[1], /ultimaCriada = /);
});

// ---------- com o motor do projeto, sem janela ----------
const raiz = fileURLToPath(new URL('../../', import.meta.url));
const python = `${raiz}motor/.venv/Scripts/python.exe`;

test('com o motor: a consulta dá 4 na folha nova e 9 com A já definida, pela barra e pelo Enter', { skip: existsSync(python) ? false : 'sem motor/.venv' }, async () => {
  const motor = spawn(python, ['-B', '-m', 'mc_motor', 'servir'], { cwd: `${raiz}motor`, stdio: ['pipe', 'pipe', 'ignore'], windowsHide: true });
  const linhas = createInterface({ input: motor.stdout })[Symbol.asyncIterator]();
  const prazo = setTimeout(() => motor.kill(), 240000);
  try {
    let n = 0;
    for (const anterior of [false, true]) for (const enter of [false, true]) for (const blur of [false, true]) {
      const s = roteiro(anterior, enter, blur);
      const regioes = s.folha.regioes.map(({ id, x, y, pagina, conteudo }) => ({ id, x, y, pagina, latex: conteudo }));
      const consulta = s.folha.regioes.find((r) => r.conteudo === 'A=').id;
      motor.stdin.write(JSON.stringify({ id: ++n, regioes }) + '\n');
      const resposta = JSON.parse((await linhas.next()).value);
      assert.equal(resposta.id, n);
      const bloco = resposta.resultado.blocos.find((b) => b.id === consulta);
      assert.equal(bloco.valor, anterior ? '9' : '4', JSON.stringify({ anterior, enter, blur, bloco }));
      assert.equal(bloco.aviso ?? null, null);
    }
  } finally {
    clearTimeout(prazo);
    motor.stdin.end();
  }
});
