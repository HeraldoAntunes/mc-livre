// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Alguns campos só entregam o que se digitou ao perder o foco: os do painel do gráfico, a legenda da imagem, o título da seção, o cabeçalho, o rodapé e a
// fórmula dentro de um texto. Antes de salvar, trocar de folha, exportar, imprimir ou fechar, `confirmarCampos` faz a entrega, e o cursor fica no lugar.
// Testes: testes/confirmar.test.mjs; no programa, testes/apoio/confirmar-no-navegador.mjs.

/** Quem edita fora de um <input> (EdicaoFaixa, TextoRico) ouve este evento na janela e entrega o que tem. */
export const CONFIRMAR = 'mclivre-confirmar';

type Campo = EventTarget & { value: string; type?: string; isConnected: boolean };
let mexido: Campo | null = null; // digitado, e ainda sem o "change" do navegador
const entregue = new WeakMap<EventTarget, string>();
const daFolha = new WeakMap<EventTarget, string>(); // o que a folha guardou, quando não é letra por letra o que está no campo: ela apara os espaços

/** Digitou num campo. Caixa de marcar e botão de opção entregam na hora. */
export function digitouNoCampo(e: Event) {
  const c = e.target as Campo;
  if (typeof c?.value === 'string' && /^(INPUT|TEXTAREA|SELECT)$/.test((c as any).tagName) && !/^(checkbox|radio|file)$/.test(c.type ?? '')) mexido = c;
}
/** O "change" do navegador. O que `confirmarCampos` já entregou não entra outra vez: seria um passo a mais no Desfazer, e a folha salva voltaria a "não salva". */
export function mudouOCampo(e: Event) {
  if (!e.isTrusted) return;
  const c = e.target as Campo;
  if (mexido === c) mexido = null;
  if (entregue.get(c) === c.value) e.stopImmediatePropagation();
  entregue.delete(c);
}
export function saiuDoCampo(e: Event) {
  const c = e.target as Campo, guardado = daFolha.get(c);
  if (guardado !== undefined && entregue.get(c) === c.value) c.value = guardado; // sem digitar mais nada, o campo mostra o que ficou
  daFolha.delete(c);
  entregue.delete(c);
  if (mexido === e.target) mexido = null;
}

/** `pintar`: põe na tela o que mudou na folha, já. O campo não muda debaixo de quem digita: o espaço do fim, em "Viga ", continua lá, com o cursor. */
export function confirmarCampos(janela: EventTarget = globalThis.window, pintar: () => void = () => {}) {
  const c = mexido;
  mexido = null;
  if (c?.isConnected) {
    const escrito = c.value, i = c as unknown as HTMLInputElement;
    let cursor: [number | null, number | null, any] | null = null;
    try { cursor = [i.selectionStart, i.selectionEnd, i.selectionDirection]; } catch { /* a cor e o número não têm cursor */ }
    entregue.set(c, escrito);
    c.dispatchEvent(new Event('change', { bubbles: true }));
    pintar();
    if (c.value !== escrito) {
      daFolha.set(c, c.value);
      c.value = escrito;
      if (cursor?.[0] != null) i.setSelectionRange(cursor[0], cursor[1], cursor[2]);
    }
  }
  janela.dispatchEvent(new Event(CONFIRMAR));
}

/** Quanto tempo sem digitar até o campo aberto ir para a cópia de recuperação. Menos que isso pegaria o número pela metade. */
export const PAUSA_MS = 3000;
/** Liga a vigia. `pausou`: a pessoa parou de digitar, com o cursor ainda no campo. Devolve quem a desliga. */
export function vigiarCampos(janela: EventTarget = globalThis.window, pausou: () => void = () => {}): () => void {
  let espera: ReturnType<typeof setTimeout> | undefined;
  const esperar = () => { clearTimeout(espera); espera = setTimeout(pausou, PAUSA_MS); };
  const pares = [['input', digitouNoCampo], ['input', esperar], ['change', mudouOCampo], ['focusout', saiuDoCampo]] as const;
  for (const [nome, f] of pares) janela.addEventListener(nome, f, true);
  return () => { clearTimeout(espera); for (const [nome, f] of pares) janela.removeEventListener(nome, f, true); };
}
