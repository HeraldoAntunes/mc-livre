// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Desfazer e Refazer ilimitados na sessão. Guarda estados inteiros (a folha é imutável, então o
// estado antigo não muda). Digitação seguida na mesma região vira uma entrada só (`chave` igual em menos de
// `JUNTAR_MS`), para o Desfazer voltar uma fórmula inteira e não uma letra.

export const JUNTAR_MS = 1500;

export class Historico<T> {
  private passado: T[] = [];
  private futuro: T[] = [];
  private ultimaChave: string | null = null;
  private ultimaHora = 0;

  atual: T;

  /** `igual`: diz se dois estados são o mesmo para quem usa (a folha compara regiões e página). Uma edição que volta
   *  ao que era antes dela some do histórico, para o Ctrl+Z seguinte não ser um passo vazio. */
  private igual: ((a: T, b: T) => boolean) | null;

  constructor(atual: T, igual: ((a: T, b: T) => boolean) | null = null) {
    this.atual = atual;
    this.igual = igual;
  }

  /** Registra o estado novo. Mesma `chave` logo depois da anterior: troca o atual sem criar entrada nova. A chave
   *  `conteudo:<id>` (a edição de uma região, retorno de 14/12) junta sem prazo, até `cortar()` ou outra ação: ao
   *  sair da fórmula, um Ctrl+Z desfaz a edição inteira. As outras (setas: `teclado:mover`) juntam por tempo. */
  fazer(novo: T, chave: string | null = null, agora: number = Date.now()): T {
    if (novo === this.atual) return this.atual;
    const semPrazo = chave !== null && chave.startsWith('conteudo:');
    const junta = chave !== null && chave === this.ultimaChave && (semPrazo || agora - this.ultimaHora < JUNTAR_MS);
    if (!junta) this.passado.push(this.atual);
    else if (this.igual && this.passado.length && this.igual(novo, this.passado[this.passado.length - 1])) {
      this.atual = this.passado.pop()!; // a edição voltou ao começo: não fica passo vazio
      this.futuro = [];
      this.ultimaChave = null;
      return this.atual;
    }
    this.atual = novo;
    this.futuro = [];
    this.ultimaChave = chave;
    this.ultimaHora = agora;
    return this.atual;
  }

  /** A próxima mudança abre entrada nova, mesmo com a mesma chave (entrar de novo na mesma região). */
  cortar(): void {
    this.ultimaChave = null;
  }

  /** Outro documento (abrir, novo, recuperar): o estado novo sem passado nem futuro. O Ctrl+Z nunca volta a folha de
   *  outro memorial (auditoria B01: o Ctrl+Z seguido de Ctrl+S gravava A no caminho de B). */
  reiniciar(novo: T): T {
    this.passado = [];
    this.futuro = [];
    this.ultimaChave = null;
    this.ultimaHora = 0;
    this.atual = novo;
    return this.atual;
  }

  /** Troca o estado atual sem criar entrada (medida da tela, limpeza de região vazia). */
  substituir(novo: T): T {
    this.atual = novo;
    return this.atual;
  }

  podeDesfazer(): boolean { return this.passado.length > 0; }
  podeRefazer(): boolean { return this.futuro.length > 0; }

  desfazer(): T {
    if (this.passado.length) {
      this.futuro.push(this.atual);
      this.atual = this.passado.pop()!;
    }
    this.ultimaChave = null;
    return this.atual;
  }

  refazer(): T {
    if (this.futuro.length) {
      this.passado.push(this.atual);
      this.atual = this.futuro.pop()!;
    }
    this.ultimaChave = null;
    return this.atual;
  }
}
