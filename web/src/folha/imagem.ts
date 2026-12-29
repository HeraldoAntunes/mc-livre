// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// imagem. PNG, JPG ou SVG, conferidos pela assinatura do arquivo (não pelo nome), até 5 MB. O SVG é
// desenhado como imagem (<img src="data:...">, onde nenhum script roda) e nunca entra na página; mesmo assim, SVG com
// script ou com evento é recusado. Testes: testes/imagem.test.mjs.
import { t } from '../textos.ts';
import { numeroEscrito } from '../naTela.ts';

export const MAX_BYTES = 5 * 1024 * 1024;
export type TipoImagem = 'png' | 'jpeg' | 'svg';
const MIME: Record<TipoImagem, string> = { png: 'image/png', jpeg: 'image/jpeg', svg: 'image/svg+xml' };

export function tipoDaImagem(bytes: Uint8Array): TipoImagem | null {
  if (bytes.length >= 8 && [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a].every((b, i) => bytes[i] === b)) return 'png';
  if (bytes.length >= 3 && bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff) return 'jpeg';
  const inicio = new TextDecoder('utf-8', { fatal: false }).decode(bytes.subarray(0, 2048)).replace(/^﻿/, '').trimStart();
  if ((inicio.startsWith('<svg') || inicio.startsWith('<?xml')) && inicio.includes('<svg')) return 'svg';
  return null;
}

/** Confere a imagem e devolve o endereço data: para a tela, ou lança o motivo da recusa (em português). */
export function validarImagem(bytes: Uint8Array): { tipo: TipoImagem; url: string } {
  if (bytes.length > MAX_BYTES) throw new Error(t('imagem.imagem_grande_demais_ate_5'));
  const tipo = tipoDaImagem(bytes);
  if (!tipo) throw new Error(t('imagem.imagem_png_jpg_svg'));
  if (tipo === 'svg') {
    const texto = new TextDecoder('utf-8', { fatal: false }).decode(bytes).toLowerCase();
    if (/<script|javascript:|\son[a-z]+\s*=|<foreignobject|<iframe|<!entity/.test(texto)) throw new Error(t('imagem.svg_script_evento_aceito'));
  }
  let binario = '';
  for (let i = 0; i < bytes.length; i += 0x8000) binario += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return { tipo, url: `data:${MIME[tipo]};base64,${btoa(binario)}` };
}

/** O limite do arquivo .mcl inteiro (o mesmo do leitor e do escritor do motor, arquivo.MAX_BYTES). */
export const MAX_ARQUIVO = 20 * 1024 * 1024;
const DATA_URL = /data:image\/(?:png|jpeg|svg\+xml);base64,([A-Za-z0-9+/=]+)/g;

/** Quanto a folha ocupa no .mcl, por cima (nunca por baixo): cada imagem em base64 vai em linhas de 76 letras, com
 *  a linha do bloco do anexo; o resto conta pelo JSON da folha, que é maior que o texto do arquivo. */
export function bytesNoArquivo(folha: unknown, novaUrl = ''): number {
  let imagens = 0;
  const resto = JSON.stringify(folha ?? null).replace(DATA_URL, (_t, b64: string) => {
    imagens += b64.length + Math.ceil(b64.length / 76) + 160;
    return '';
  });
  for (const m of novaUrl.matchAll(DATA_URL)) imagens += m[1].length + Math.ceil(m[1].length / 76) + 160;
  return imagens + new TextEncoder().encode(resto).length;
}

/** Antes de pôr a imagem na folha: se o arquivo passaria do limite que o motor aceita, lança o motivo (a folha não
 *  muda e o arquivo de antes continua abrindo). Auditoria B03. */
export function conferirTamanhoNoArquivo(folha: unknown, novaUrl: string): void {
  const n = bytesNoArquivo(folha, novaUrl);
  if (n > MAX_ARQUIVO) {
    const mb = (x: number) => (x / (1024 * 1024)).toFixed(1).replace('.', ',');
    throw new Error(t('imagem.imagem_memorial_passaria_limite_arquivo', { n: { numero: mb(n) }, MAX_ARQUIVO: { numero: mb(MAX_ARQUIVO) } }));
  }
}

/** Só endereços data: de imagem aceita chegam ao <img> (nada de endereço de fora). */
export function urlSegura(url: string): string {
  return /^data:image\/(png|jpeg|svg\+xml);base64,[A-Za-z0-9+/=]+$/.test(url) ? url : '';
}

/** Falta para a 1.0: os ppp de fábrica quando o PNG não diz (a tela do Windows a 100 %). */
export const PPP_SEM_INFORMACAO = 96;

/** O tamanho do PNG no papel, em mm: a largura e a altura em pixels (IHDR) pelos ppp gravados no arquivo (pHYs, em
 *  pixels por metro); sem pHYs, 96 ppp. A imagem copiada pelo próprio MC Livre (300 ou 600 ppp) entra no tamanho
 *  em que saiu. Para JPG e SVG, ou PNG estragado, null (fica o tamanho de fábrica). */
export function tamanhoDoPngMm(bytes: Uint8Array): [number, number] | null {
  if (tipoDaImagem(bytes) !== 'png' || bytes.length < 33) return null;
  const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const tipo = (k: number) => String.fromCharCode(bytes[k + 4], bytes[k + 5], bytes[k + 6], bytes[k + 7]);
  if (tipo(8) !== 'IHDR') return null;
  const wpx = dv.getUint32(16), hpx = dv.getUint32(20);
  if (!wpx || !hpx) return null;
  let pppX = PPP_SEM_INFORMACAO, pppY = PPP_SEM_INFORMACAO;
  for (let k = 8; k + 12 <= bytes.length;) {
    const n = dv.getUint32(k);
    const t = tipo(k);
    if (t === 'pHYs' && n === 9 && k + 17 <= bytes.length && bytes[k + 16] === 1) {
      const x = dv.getUint32(k + 8), y = dv.getUint32(k + 12);
      if (x > 0 && y > 0) { pppX = x * 0.0254; pppY = y * 0.0254; }
      break;
    }
    if (t === 'IDAT' || t === 'IEND') break; // o pHYs vem antes dos dados
    k += 12 + n;
  }
  return [wpx / pppX * 25.4, hpx / pppY * 25.4];
}
