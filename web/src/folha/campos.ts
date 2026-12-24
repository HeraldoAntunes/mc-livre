// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Campos do aluno. O campo é uma definição comum da folha (`m := 2 [kg]`) marcada com `campo: livre` ou `campo: lista` nas opções da
// região (docs/FORMATO.md 3.1; no motor, mc_motor/campos.py). Com a folha trancada (`so_campos: sim` no cabeçalho), só os campos mudam.
// A trava evita mudança sem querer. Não é segurança de prova: não há senha, e qualquer pessoa destranca.
// Funções puras; testes em testes/campos.test.mjs.
import { textoCru } from './textoCru.ts';
import { mudarConteudo, type Folha, type Regiao } from './modelo.ts';
import { converter, examinar, unidadeLatex } from './tabelaDados.ts';

export interface Opcao { nome: string; valor: string; unidade: string }
export interface Campo { tipo: 'livre' | 'lista'; opcoes: Opcao[]; escolha: string | null }

/** O valor por preencher: uma conta de texto com número, que falha em toda versão do programa (motor: campos.py). É marca do arquivo, e não
 *  texto da tela: não muda nem com a interface em outra língua (docs/FORMATO.md). */
export const VAZIO = '\\text{"falta preencher"}\\cdot 1';
const EM_BRANCO = /^\\text\s*\{\s*(?:''|``|["“”])\s*falta preencher\s*(?:''|["“”])\s*\}\s*(?:\\cdot|\\times|\*)\s*1$/;
export const AVISO_TRANCADA = 'Esta folha está trancada: só os campos mudam. Para editar o resto, clique em Destrancar.';
export const NAO_E_SEGURANCA = 'A trava evita mudança sem querer. Não é segurança de prova: não há senha, e qualquer pessoa destranca.';

type Opcoes = Record<string, Record<string, any>>;
const opcoesDe = (f: Folha): Opcoes => ((f.extras as any)?.regioes ?? {}) as Opcoes;

// ---------- a definição em partes ----------

export interface Partes { nome: string; valor: string; unidade: string }

/** `m:=2[kg]` -> o nome com o `:=`, o valor (vazio se está por preencher) e a unidade do fim. null: não é definição de um nome (função,
 *  elemento de vetor, resultado com → e consulta não servem de campo). */
export function partes(conteudo: string): Partes | null {
  if (textoCru(conteudo) !== null) return null;
  const i = conteudo.search(/(?<!\\):=/);  // o espaço antes do igual chega como \\:=
  if (i <= 0) return null;
  const nome = conteudo.slice(0, i + 2), resto = conteudo.slice(i + 2);
  if (/\\left|\\lbrack|[([]/.test(nome) || resto.includes(':=') || /\\(to|rightarrow)(?![a-zA-Z])\s*$/.test(resto.trim())) return null;
  // a unidade só sai do valor quando é um colchete só, no fim: em `2[kg]+3[g]` ela faz parte da conta
  const m = /^([\s\S]*?)((?:\\left\s*)?\\lbrack(?:(?!\\lbrack)[\s\S])*?(?:\\right\s*)?\\rbrack\s*)$/.exec(resto);
  const unidade = m && !m[1].includes('\\lbrack') ? m[2] : '';
  const valor = (unidade ? m![1] : resto).trim();
  return { nome, valor: EM_BRANCO.test(valor) || valor === '\\placeholder{}' ? '' : valor, unidade };
}

export function juntar(p: Partes, valor: string): string {
  return p.nome + (valor.trim() || VAZIO) + p.unidade;
}

/** A unidade como se lê na tela: `\left\lbrack \mathrm{kg/m^3}\right\rbrack` -> kg/m^3. Vazio: não dá para escrever numa linha. */
export function unidadeEmTexto(latex: string): string {
  const t = latex.replace(/\\left|\\right|\\lbrack|\\rbrack|\\[:;,!]/g, '').replace(/\\Omega(?![a-zA-Z])\s*/g, 'Ω').replace(/\\mu(?![a-zA-Z])\s*/g, 'µ').replace(/\\cdot(?![a-zA-Z])\s*/g, '·')
    .replace(/\\%/g, '%').replace(/\\(?:mathrm|text|operatorname)\s*\{([^{}]*)\}/g, '$1').replace(/\^\s*\{([^{}]*)\}/g, '^$1').replace(/\\frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}/g, '$1/$2').replace(/\s+/g, '');
  return /[\\{}]/.test(t) ? '' : t;
}

/** Há uma divisão em linha solta, fora de chaves e de parênteses? */
function divideEmLinha(valor: string): boolean {
  let t = valor, antes;
  do { antes = t; t = t.replace(/\{[^{}]*\}|\([^()]*\)/g, ''); } while (t !== antes);
  return /\/|\\div(?![a-zA-Z])/.test(t);
}

/** O que foi escrito no campo vira a definição. O que o campo mostra é o que o cálculo usa: se o texto não serve, o valor fica por preencher (a conta sai
 *  sem número, nunca com o valor de antes), a unidade da fórmula continua lá e `motivo` diz o que fazer. Vale com a folha trancada e destrancada. */
export function porNoCampo(p: Partes, valor: string): { conteudo: string; motivo: string | null } {
  const recusar = (motivo: string) => ({ conteudo: juntar(p, ''), motivo });
  if (p.unidade && /\\[lr]brack(?![a-zA-Z])|[[\]]/.test(valor)) {
    const u = unidadeEmTexto(p.unidade);
    return recusar(u ? `escreva só o número; a unidade aqui é ${u}` : 'escreva só o número; a unidade já está na fórmula');
  }
  // colado, `6/2` antes de [kg] seria 6/(2 kg): a divisão em linha vai entre parênteses. Digitada, ela já é uma fração
  const conteudo = juntar(p, p.unidade && divideEmLinha(valor) ? `\\left(${valor.trim()}\\right)` : valor), q = partes(conteudo);
  if (!q || q.nome !== p.nome || (p.unidade && q.unidade !== p.unidade)) return recusar('escreva só o valor, sem := e sem →');
  return { conteudo, motivo: null };
}

/** O campo que nasceu sem unidade na fórmula: a que o aluno escreve faz parte do valor, e fica dentro da caixa. */
export function comUnidadeDentro(p: Partes): Partes {
  return p.valor && p.unidade ? { nome: p.nome, valor: p.valor + p.unidade, unidade: '' } : p;
}

// ---------- ler e gravar ----------

/** `aço = 7850 [kg/m^3] | alumínio = 2700 [kg/m^3]`, o mesmo texto que o motor lê. */
export function lerLista(texto: string): Opcao[] {
  return texto.split('|').map((p) => /^\s*([^=]+?)\s*=\s*([^\s[]+)\s*(?:\[([^\]]*)\])?\s*$/.exec(p)).filter((m): m is RegExpExecArray => !!m)
    .map((m) => ({ nome: m[1], valor: m[2], unidade: (m[3] ?? '').trim() }));
}
export function escreverLista(ops: Opcao[]): string {
  return ops.map((o) => `${o.nome} = ${o.valor}${o.unidade ? ` [${o.unidade}]` : ''}`).join(' | ');
}

export function campoDaRegiao(f: Folha, id: string): Campo | null {
  const o = opcoesDe(f)[id]?.opcoes_extra ?? {}, tipo = String(o.campo ?? '').trim();
  if (tipo !== 'livre' && tipo !== 'lista') return null;
  const r = f.regioes.find((q) => q.id === id);
  if (r?.tipo !== 'formula' || !partes(r.conteudo)) return null;
  const opcoes = tipo === 'lista' ? lerLista(String(o.opcoes ?? '')) : [], escolha = String(o.escolha ?? '').trim();
  return { tipo, opcoes, escolha: opcoes.some((q) => q.nome === escolha) ? escolha : null };
}

function comOpcoes(f: Folha, id: string, mudar: Record<string, string | undefined>): Folha {
  const todas = { ...opcoesDe(f) }, r = todas[id] ?? {}, extra: Record<string, unknown> = { ...(r.opcoes_extra ?? {}) };
  for (const [k, v] of Object.entries(mudar)) { if (v === undefined) delete extra[k]; else extra[k] = v; }
  const { opcoes_extra: _, ...resto } = r;
  const novo = Object.keys(extra).length ? { ...resto, opcoes_extra: extra } : resto;
  if (Object.keys(novo).length) todas[id] = novo; else delete todas[id];
  return { ...f, extras: { ...f.extras, regioes: todas } };
}

/** Escolher uma opção da lista: a fórmula recebe o valor e a unidade dela. null deixa em branco. */
export function escolher(f: Folha, id: string, nome: string | null): Folha {
  const c = campoDaRegiao(f, id), r = f.regioes.find((q) => q.id === id), p = r && partes(r.conteudo);
  if (!c || !p) return f;
  const o = c.opcoes.find((q) => q.nome === nome);
  const conteudo = o ? p.nome + o.valor.replace(',', '{,}') + unidadeLatex(o.unidade) : p.nome + VAZIO;
  return comOpcoes(mudarConteudo(f, id, conteudo), id, { escolha: o?.nome });
}

/** Marca, muda ou desmarca (null) o campo. `emBranco`: tira o valor, para o aluno preencher. */
export function marcarCampo(f: Folha, id: string, campo: Pick<Campo, 'tipo' | 'opcoes'> | null, emBranco: boolean): Folha {
  const r = f.regioes.find((q) => q.id === id), p = r && partes(r.conteudo);
  if (!p) return f;
  if (!campo) return comOpcoes(f, id, { campo: undefined, opcoes: undefined, escolha: undefined });
  if (campo.tipo === 'livre') {
    const g = comOpcoes(f, id, { campo: 'livre', opcoes: undefined, escolha: undefined });
    return emBranco ? mudarConteudo(g, id, juntar(p, '')) : g;
  }
  const antes = campoDaRegiao(f, id)?.escolha ?? null;
  const g = comOpcoes(f, id, { campo: 'lista', opcoes: escreverLista(campo.opcoes), escolha: undefined });
  return escolher(g, id, emBranco ? null : campo.opcoes.some((o) => o.nome === antes) ? antes : campo.opcoes[0]?.nome ?? null);
}

/** O que impede a lista (null: serve). Os valores voltam no jeito do MC, com vírgula decimal. */
export function conferirLista(ops: Opcao[]): { opcoes: Opcao[]; erro: string | null } {
  const saida: Opcao[] = [], nomes = new Set<string>();
  const parar = (erro: string) => ({ opcoes: saida, erro });
  for (const [k, o] of ops.entries()) {
    const nome = o.nome.replace(/\s+/g, ' ').trim(), texto = o.valor.trim(), unidade = o.unidade.trim().replace(/^\[|\]$/g, '').trim();
    if (!nome && !texto && !unidade) continue;
    if (!nome) return parar(`Opção ${k + 1}: falta o nome.`);
    if (/[|=]/.test(nome)) return parar(`Opção ${k + 1}: o nome não pode ter | nem =.`);
    if (nomes.has(nome)) return parar(`Opção ${k + 1}: "${nome}" já está na lista.`);
    if (/[|[\]]/.test(unidade)) return parar(`Opção ${k + 1}: escreva só a unidade, como kg/m^3.`);
    const e = examinar(texto);
    if (!e.numero) return parar(`Opção ${k + 1}: ${texto ? e.motivo : 'falta o valor'}.`);
    // aqui o número é digitado, com vírgula ou com ponto, sem milhar: 1.234 teria duas leituras
    if (e.dubio) return parar(`Opção ${k + 1}: ${texto} tem duas leituras. Escreva ${converter(texto, ',').numero} ou ${converter(texto, '.').numero}${texto.includes(',') ? '0' : ''}.`);
    if (/\..*,.*,|,.*\./.test(texto) || (texto.match(/,/g)?.length ?? 0) > 1) return parar(`Opção ${k + 1}: ${texto} não está na escrita brasileira. Escreva ${converter(texto, '.').numero ?? 'com uma vírgula só, para a parte decimal'}.`);
    const c = converter(texto, e.prova);
    if (!c.numero) return parar(`Opção ${k + 1}: ${c.motivo}.`);
    nomes.add(nome);
    saida.push({ nome, valor: c.numero, unidade });
  }
  return saida.length >= 2 ? { opcoes: saida, erro: null } : parar('A lista pede ao menos duas opções.');
}

// ---------- a trava ----------

export function folhaTrancada(f: Folha): boolean {
  return String((f.extras as any)?.cabecalho_extra?.so_campos ?? '').trim().toLowerCase() === 'sim';
}
export function comTrava(f: Folha, ligar: boolean): Folha {
  const { so_campos: _, ...resto } = ((f.extras as any)?.cabecalho_extra ?? {}) as Record<string, unknown>;
  return { ...f, extras: { ...f.extras, cabecalho_extra: ligar ? { ...resto, so_campos: 'sim' } : resto } };
}

/** Só mudou o que o aluno pode mudar? É a regra da trava, conferida em toda mudança da folha: na dúvida, não. */
export function soMudaCampos(antes: Folha, depois: Folha): boolean {
  const { regioes: a, extras: ea, ...resto } = antes, { regioes: d, extras: ed, ...restoDepois } = depois;
  if (a.length !== d.length || JSON.stringify(resto) !== JSON.stringify(restoDepois)) return false;
  const semEscolha = (e: Folha['extras'], ids: Set<string>) => {
    const { regioes = {}, ...outras } = (e ?? {}) as Record<string, any>;
    return JSON.stringify([outras, Object.entries(regioes as Opcoes).filter(([, r]) => Object.keys(r).length).sort(([x], [y]) => (x < y ? -1 : 1)).map(([id, r]) => {
      if (!ids.has(id) || !r.opcoes_extra) return [id, r];
      const { escolha: _, ...extra } = r.opcoes_extra;
      return [id, { ...r, opcoes_extra: extra }];
    })]);
  };
  const listas = new Set<string>();
  for (let k = 0; k < a.length; k++) {
    const r = a[k], s = d[k];
    const campo = campoDaRegiao(antes, r.id);
    if (campo?.tipo === 'lista') listas.add(r.id);
    if (r === s) continue;
    const { conteudo: ca, ...ra } = r, { conteudo: cd, ...rd } = s;
    if (JSON.stringify(ra) !== JSON.stringify(rd)) return false;
    if (ca !== cd && !(campo && mesmoCampo(campo, ca, cd))) return false;
  }
  return ea === ed || semEscolha(ea, listas) === semEscolha(ed, listas);
}

function mesmoCampo(c: Campo, antes: string, depois: string): boolean {
  const p = partes(antes), q = partes(depois);
  if (!p || !q || p.nome !== q.nome) return false;
  if (c.tipo === 'livre') return p.unidade === '' || p.unidade === q.unidade;
  return q.valor === '' && !q.unidade || c.opcoes.some((o) => depois === p.nome + o.valor.replace(',', '{,}') + unidadeLatex(o.unidade));
}

/** O campo seguinte na ordem da folha, para o Enter (null: era o último). */
export function campoSeguinte(f: Folha, ordem: Regiao[], id: string): string | null {
  const ids = ordem.map((r) => r.id), k = ids.indexOf(id);
  return ids.slice(k + 1).find((i) => campoDaRegiao(f, i)?.tipo === 'livre') ?? null;
}

/** Os comandos que mudam a folha: com ela trancada, só respondem o aviso. (A regra que vale é soMudaCampos, em toda mudança.) */
export const PARADOS_NA_TRAVA: ReadonlySet<string> = new Set(['recortar', 'colar', 'apagar', 'alinhar_esquerda', 'alinhar_direita', 'alinhar_topo',
  'alinhar_base', 'centralizar_h', 'centralizar_v', 'distribuir_v', 'distribuir_h', 'inserir_formula', 'inserir_texto', 'inserir_imagem',
  'inserir_grafico', 'inserir_grafico3d', 'tabela_dados', 'quebra_pagina', 'inserir_secao', 'trancar_secao', 'campo_aluno', 'simplificar', 'casas',
  'mostrar_substituicao', 'desligar_regiao', 'configurar_pagina', 'simbolico']);
