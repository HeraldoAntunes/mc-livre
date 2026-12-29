// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Vale o caractere que o Windows entrega, nunca a posição da tecla. O MathLive compara os atalhos dele pelo código físico
// (`code`) e só conhece alguns teclados: no brasileiro, a tecla do `]` tem o código que no americano é o da `\`, e a do `;`, o da `/`.
// Aqui a tecla passa a dizer o código do caractere que ela produziu, no teclado que o MathLive usa como base. Não há tabela por
// país. Testes: testes/teclado.test.mjs.

/** Só o que é preciso ler do evento. */
export interface Tecla {
  key: string; code?: string; ctrlKey?: boolean; metaKey?: boolean; altKey?: boolean; shiftKey?: boolean; isComposing?: boolean;
  getModifierState?(nome: string): boolean;
}

// caractere -> [código, com Shift?], no teclado de base do MathLive (o americano)
const BASE = new Map<string, [string, boolean]>();
const linha = (codigos: string[], normais: string, comShift: string) => codigos.forEach((codigo, i) => {
  BASE.set(normais[i], [codigo, false]);
  BASE.set(comShift[i], [codigo, true]);
});
linha([...'1234567890'].map((c) => `Digit${c}`), '1234567890', '!@#$%^&*()');
linha([...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'].map((c) => `Key${c}`), 'abcdefghijklmnopqrstuvwxyz', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ');
linha(['Backquote', 'Minus', 'Equal', 'BracketLeft', 'BracketRight', 'Backslash', 'Semicolon', 'Quote', 'Comma', 'Period', 'Slash'],
  "`-=[]\\;',./", '~_+{}|:"<>?');
BASE.set(' ', ['Space', false]);

const umCaractere = (e: Tecla) => [...e.key].length === 1;
/** No teclado numérico, a tecla já é o que o MathLive espera, menos o separador, que cada país troca. */
const DO_NUMERICO = /^Numpad(\d|Add|Subtract|Multiply|Divide)$/;

/** A tecla veio com AltGr e produziu um caractere? O Windows a mostra como Ctrl+Alt, e ela não é atalho. */
export function comAltGr(e: Tecla): boolean {
  if (!umCaractere(e)) return false;
  return Boolean(e.getModifierState?.('AltGraph')) || Boolean(e.ctrlKey && e.altKey && !/^[a-z0-9]$/i.test(e.key));
}

/** A tecla sem o Ctrl+Alt do AltGr, para as regras que perguntam se há atalho. */
export function semAltGr<T extends Tecla>(e: T): T | Tecla {
  return comAltGr(e) ? { key: e.key, ctrlKey: false, altKey: false, metaKey: false, shiftKey: e.shiftKey } : e;
}

/** O que a tecla deve dizer que é: { code, shiftKey, ctrlKey, altKey }, ou null se já está certo ou não produz caractere. */
export function codigoDoCaractere(e: Tecla): { code: string; shiftKey: boolean; ctrlKey: boolean; altKey: boolean } | null {
  if (!umCaractere(e) || DO_NUMERICO.test(e.code ?? '')) return null;
  const altGr = comAltGr(e), atalho = !altGr && Boolean(e.ctrlKey || e.metaKey || e.altKey);
  const [code, shift] = BASE.get(e.key) ?? ['', false]; // ç, º, §: sem código, o MathLive não acha atalho e escreve o caractere
  const certo = { code, shiftKey: atalho ? Boolean(e.shiftKey) : shift, ctrlKey: !altGr && Boolean(e.ctrlKey), altKey: !altGr && Boolean(e.altKey) };
  const igual = certo.code === e.code && certo.shiftKey === Boolean(e.shiftKey) && certo.ctrlKey === Boolean(e.ctrlKey)
    && certo.altKey === Boolean(e.altKey);
  return igual ? null : certo;
}

/** Põe no próprio evento o código do caractere: quem o ler depois, com a mesma instância, vê a tecla certa. */
export function acertarTecla(e: KeyboardEvent): void {
  const certo = codigoDoCaractere(e);
  if (certo) for (const [nome, value] of Object.entries(certo)) Object.defineProperty(e, nome, { value, configurable: true });
}

/** 'morta': o acento espera a tecla seguinte. 'depois-da-morta': o que foi escrito chega como texto (um caractere, como ê, ou dois,
 *  como ^2), e não por esta tecla. 'normal': a tecla vale por si. */
export type PapelDaTecla = 'morta' | 'depois-da-morta' | 'normal';

// O Windows guarda o acento entre uma tecla e outra, ainda que o foco mude da folha para o editor: há uma memória só.
let pendente = false;
let esperando = false;
const vistas = new WeakMap<object, PapelDaTecla>();

// O keydown da tecla morta só diz `Dead`: não diz qual é o acento. O navegador conta o que cada tecla escreve sem o Shift, e isso basta para saber qual delas é o circunflexo; o que já se viu sair dela vale mais.
let disposicao: { get(code: string): string | undefined } | null = null;
const aprendidas = new Map<string, boolean>();
let ultimaMorta: string | null = null;
let sobra = false;
export function conhecerTeclado(mapa: { get(code: string): string | undefined } | null): void { disposicao = mapa; aprendidas.clear(); }
const teclado = (globalThis.navigator as any)?.keyboard, lerTeclado = () => teclado?.getLayoutMap?.().then(conhecerTeclado, () => {});
lerTeclado();
teclado?.addEventListener?.('layoutchange', lerTeclado);

const daTecla = (e: Tecla): string => `${e.code}|${Boolean(e.shiftKey)}|${comAltGr(e)}`;
/** A tecla morta que acabou de descer é o circunflexo? ABNT2 e Portugal: Shift com a do til; Espanha: Shift com a do acento grave; Alemanha e França: a própria tecla; americano internacional: Shift+6. */
export function morreEmCircunflexo(e: Tecla): boolean {
  const visto = aprendidas.get(daTecla(e));
  if (visto !== undefined) return visto;
  const base = disposicao?.get(e.code ?? '');
  if (!base || comAltGr(e)) return false;
  if (base === '^') return !e.shiftKey;
  return Boolean(e.shiftKey) && (base === '6' || e.code !== 'Backquote' && (base === '~' || base === '`'));
}

export function papelDaTecla(e: Tecla): PapelDaTecla {
  const visto = vistas.get(e);
  if (visto) return visto;
  const papel = calcular(e);
  vistas.set(e, papel);
  return papel;
}

function calcular(e: Tecla): PapelDaTecla {
  // o Shift do segundo caractere, e a composição de outro sistema, não gastam o acento
  if (e.isComposing || ['Shift', 'Control', 'Alt', 'AltGraph', 'CapsLock', 'Meta', 'Process', 'Unidentified'].includes(e.key)) return 'normal';
  const antes = pendente;
  esperando = sobra = false;
  if (e.key === 'Dead' && !antes) { pendente = true; ultimaMorta = daTecla(e); return 'morta'; }
  pendente = false;
  sobra = antes && e.key !== 'Dead' && !umCaractere(e);
  if (!antes || !(e.key === 'Dead' || umCaractere(e)) || (e.ctrlKey || e.metaKey) && !comAltGr(e)) return 'normal';
  esperando = true;
  return 'depois-da-morta';
}

/** O texto de um `keypress` que veio depois de uma tecla morta, ou null (a tecla já foi tratada no `keydown`). */
export function caractereDepoisDaMorta(e: { charCode: number }): string | null {
  if (!esperando || e.charCode < 32) return null;
  const texto = String.fromCodePoint(e.charCode);
  if (ultimaMorta) { aprendidas.set(ultimaMorta, texto === '^' || texto.normalize('NFD').includes('\u0302')); ultimaMorta = null; }
  return texto;
}

/** O acento que o Windows solta sozinho quando a tecla seguinte é Backspace, Enter ou uma seta: não é o que a pessoa escreveu. */
export function sobraDaMorta(e: { charCode: number }): boolean { return sobra && e.charCode >= 32; }

/** Para os testes: esquece o acento pendente. */
export function esquecerAcento(): void { pendente = esperando = sobra = false; ultimaMorta = null; aprendidas.clear(); }
