// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Campos do aluno. O campo é uma definição comum da folha (`m := 2 [kg]`) marcada com `campo: livre` ou `campo: lista` nas opções da
// região (docs/FORMATO.md 3.1; no motor, mc_motor/campos.py). Com a folha trancada (`so_campos: sim` no cabeçalho), só os campos mudam.
// A trava evita mudança sem querer. Não é segurança de prova: não há senha, e qualquer pessoa destranca.
// Funções puras; testes em testes/campos.test.mjs.
import { t } from '../textos.ts';
import { trocarSinais } from '../naTela.ts';
import { comoSeDigita } from '../unidade.ts';
import { textoCru } from './textoCru.ts';
import { mudarConteudo, type Folha, type Regiao } from './modelo.ts';
import { converter, examinar, unidadeLatex, unidadeConhecida } from './tabelaDados.ts';

export interface Opcao { nome: string; valor: string; unidade: string }
export interface Campo { tipo: 'livre' | 'lista'; opcoes: Opcao[]; escolha: string | null }

/** O valor por preencher: uma conta de texto com número, que falha em toda versão do programa (motor: campos.py). É marca do arquivo, e não
 *  texto da tela: não muda nem com a interface em outra língua (docs/FORMATO.md). */
export const VAZIO = '\\text{"falta preencher"}\\cdot 1';
const EM_BRANCO = /^\\text\s*\{\s*(?:''|``|["“”])\s*falta preencher\s*(?:''|["“”])\s*\}\s*(?:\\cdot|\\times|\*)\s*1$/;
export const AVISO_TRANCADA = t('campos.folha_trancada_so_campos_mudam');
export const NAO_E_SEGURANCA = t('campos.trava_evita_mudanca_sem_querer');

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

/** A conta escrita no campo precisa de parênteses antes da unidade? `6/2` antes de [kg] seria 6/(2 kg), `2+3` seria 2 + 3 kg, e `2·3` antes de [°C], 2 vezes 3 °C,
 *  que passa por kelvin. Um número só, uma fração ou o que já está entre parênteses, não. */
function pedeParenteses(valor: string, unidade: string): boolean {
  let t = valor, antes;
  do { antes = t; t = t.replace(/\{[^{}]*\}|\([^()]*\)/g, ''); } while (t !== antes);
  t = t.replace(/\\left\s*\\right|\\[:;,!]|\s+/g, '').replace(/^[-\u2212]/, '');
  if (/[-+/±\u2212]|\\(?:div|pm|mp)(?![a-zA-Z])/.test(t.replace(/(\d[eE])[-+]/g, '$1'))) return true;
  return /°\s*[CF]|\\degree/.test(unidade) && !/^(?:[\d.,]+(?:[eE]\d+)?|\\[a-zA-Z]+|\p{L})?\^?$/u.test(t);
}

/** O que foi escrito no campo vira a definição. O que o campo mostra é o que o cálculo usa: se o texto não serve, o valor fica por preencher (a conta sai
 *  sem número, nunca com o valor de antes), a unidade da fórmula continua lá e `motivo` diz o que fazer. Vale com a folha trancada e destrancada. */
export function porNoCampo(p: Partes, valor: string): { conteudo: string; motivo: string | null } {
  const recusar = (motivo: string) => ({ conteudo: juntar(p, ''), motivo });
  if (p.unidade && /\\[lr]brack(?![a-zA-Z])|[[\]]/.test(valor)) {
    const u = unidadeEmTexto(p.unidade);
    return recusar(u ? t('campos.escreva_so_numero_unidade_aqui', { u }) : t('campos.escreva_so_numero_unidade_formula'));
  }
  const conteudo = juntar(p, p.unidade && pedeParenteses(valor, p.unidade) ? `\\left(${valor.trim()}\\right)` : valor), q = partes(conteudo);
  if (!q || q.nome !== p.nome || (p.unidade && q.unidade !== p.unidade)) return recusar(t('campos.escreva_so_valor_sem_sem'));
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
export function conferirLista(ops: Opcao[], unidades: ReadonlySet<string> = new Set()): { opcoes: Opcao[]; erro: string | null } {
  const saida: Opcao[] = [], nomes = new Set<string>();
  const parar = (erro: string) => ({ opcoes: saida, erro });
  for (const [k, o] of ops.entries()) {
    const nome = o.nome.replace(/\s+/g, ' ').trim(), digitado = o.valor.trim(), texto = trocarSinais(digitado), unidade = comoSeDigita(o.unidade.trim().replace(/^\[|\]$/g, '').trim());
    if (!nome && !texto && !unidade) continue;
    if (!nome) return parar(t('campos.opcao_falta_nome', { k: k + 1 }));
    if (/[|=]/.test(nome)) return parar(t('campos.nao_opcao_nome_pode_ter', { k: k + 1 }));
    if (nomes.has(nome)) return parar(t('campos.opcao_lista', { k: k + 1, nome }));
    if (/[|[\]]/.test(unidade)) return parar(t('campos.opcao_escreva_so_unidade_como', { k: k + 1 }));
    if (unidade && unidade !== '%' && unidades.size && !unidadeConhecida(unidade, unidades)) return parar(t('campos.opcao_unidade_desconhecida', { k: k + 1, unidade }));
    const e = examinar(texto);
    if (!e.numero) return parar(texto ? t('campos.opcao_2', { k: k + 1, motivo: e.motivo! }) : t('campos.opcao_falta_valor', { k: k + 1 }));
    // aqui o número é digitado, com vírgula ou com ponto, sem milhar: 1.234 teria duas leituras
    // As duas saídas têm de servir: a de milhar sem separador (1234) e a decimal com mais uma casa (1,2340), que não deixa dúvida
    if (e.dubio) {
      const milhar = converter(texto, texto.includes(',') ? '.' : ','), decimal = converter(texto, texto.includes(',') ? ',' : '.');
      return parar(t('campos.opcao_duas_leituras', { k: k + 1, texto: digitado, numero: { numero: milhar.numero! }, numero2: { numero: decimal.numero!.replace(/(?=e|$)/, '0') } }));
    }
    if (/\..*,.*,|,.*\./.test(texto) || (texto.match(/,/g)?.length ?? 0) > 1) {
      const numero = converter(texto, '.').numero;
      return parar(numero ? t('campos.opcao_escrita', { k: k + 1, texto: digitado, numero: { numero } }) : t('campos.opcao_escrita_sem_sugestao', { k: k + 1, texto: digitado }));
    }
    const c = converter(texto, e.prova);
    if (!c.numero) return parar(t('campos.opcao_2', { k: k + 1, motivo: c.motivo }));
    nomes.add(nome);
    saida.push({ nome, valor: c.numero, unidade });
  }
  return saida.length >= 2 ? { opcoes: saida, erro: null } : parar(t('campos.lista_pede_menos_duas_opcoes'));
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
