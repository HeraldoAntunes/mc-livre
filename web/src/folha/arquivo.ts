// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// a folha da tela <-> a folha do arquivo (o dicionário que o motor grava como .mcl; motor/mc_motor/formato.py).
// Funções puras, testadas em testes/arquivo.test.mjs. O que veio do arquivo e a tela não usa vai em `extras` e
// volta igual na gravação.
import { novaFolha, tamanhoPagina, ALTURA_QUEBRA, ALTURA_SECAO, type Folha, type Regiao, type NomePapel, type Orientacao } from './modelo.ts';
import { lerCabecalhoRodape, limparAutor } from './cabecalho.ts';

const CAMPOS_REGIAO = ['id', 'tipo', 'pagina', 'x', 'y', 'w', 'h', 'conteudo', 'legenda', 'secao', 'fechada', 'trancada'];

export function folhaParaArquivo(f: Folha): Record<string, unknown> {
  const extras = (f.extras ?? {}) as Record<string, any>;
  const sobras = (extras.regioes ?? {}) as Record<string, Record<string, unknown>>;
  return {
    titulo: f.titulo ?? '',
    papel: f.papel,
    orientacao: f.orientacao,
    criado_por: extras.criado_por ?? null,
    // só quando a folha tem (o motor grava só o que difere da fábrica; o autor nunca é deduzido)
    ...(f.autor !== undefined ? { autor: limparAutor(f.autor) } : {}),
    ...(f.cabecalhoRodape ? { cabecalho_rodape: f.cabecalhoRodape } : {}),
    cabecalho_extra: extras.cabecalho_extra ?? {},
    outros_blocos: extras.outros_blocos ?? [],
    regioes: f.regioes.map((r) => ({ ...(sobras[r.id] ?? {}), id: r.id, tipo: r.tipo, pagina: r.pagina, x: r.x,
      y: r.y, w: r.w, h: r.h, conteudo: r.conteudo, ...(r.legenda ? { legenda: r.legenda } : {}),
      ...(r.secao ? { secao: r.secao } : {}), ...(r.fechada ? { fechada: true } : {}), ...(r.trancada ? { trancada: true } : {}) })),
  };
}

export function arquivoParaFolha(d: any): Folha {
  const base = novaFolha((d.papel === 'Carta' ? 'Carta' : 'A4') as NomePapel,
    (d.orientacao === 'paisagem' ? 'paisagem' : 'retrato') as Orientacao);
  const sobras: Record<string, Record<string, unknown>> = {};
  const regioes: Regiao[] = [];
  let maior = 0;
  for (const r of d.regioes ?? []) {
    if (!['formula', 'texto', 'grafico', 'imagem', 'quebra', 'secao'].includes(r.tipo)) continue;
    if (r.tipo === 'secao') { // a linha da seção, na largura útil; o título é o conteúdo
      regioes.push({ id: String(r.id), tipo: 'secao', pagina: Number(r.pagina) || 1, x: Number(r.x), y: Number(r.y),
        w: tamanhoPagina(base)[0] - 2 * base.margem, h: ALTURA_SECAO, conteudo: String(r.conteudo ?? ''),
        ...(r.fechada === true ? { fechada: true } : {}), ...(r.trancada === true ? { trancada: true } : {}) });
    } else if (r.tipo === 'quebra') { // só posição; a faixa tem a largura da área útil
      regioes.push({ id: String(r.id), tipo: 'quebra', pagina: Number(r.pagina) || 1, x: Number(r.x), y: Number(r.y),
        w: tamanhoPagina(base)[0] - 2 * base.margem, h: ALTURA_QUEBRA, conteudo: '' });
    } else {
      regioes.push({ id: String(r.id), tipo: r.tipo, pagina: Number(r.pagina) || 1, x: Number(r.x), y: Number(r.y),
        w: Number(r.w) || 40, h: Number(r.h) || 10, conteudo: String(r.conteudo ?? ''),
        ...(r.legenda ? { legenda: String(r.legenda) } : {}), ...(typeof r.secao === 'string' && r.secao ? { secao: r.secao } : {}) });
    }
    const resto = Object.fromEntries(Object.entries(r).filter(([k]) => !CAMPOS_REGIAO.includes(k)));
    if (Object.keys(resto).length) sobras[String(r.id)] = resto;
    const n = /^r(\d+)$/.exec(String(r.id));
    if (n) maior = Math.max(maior, Number(n[1]));
  }
  return {
    ...base,
    regioes,
    proximo: maior + 1, // ids novos nunca repetem os que vieram do arquivo
    titulo: d.titulo ?? '',
    ...(typeof d.autor === 'string' ? { autor: limparAutor(d.autor) } : {}),
    ...(d.cabecalho_rodape && typeof d.cabecalho_rodape === 'object' ? { cabecalhoRodape: lerCabecalhoRodape(d.cabecalho_rodape) } : {}),
    extras: { criado_por: d.criado_por ?? null, cabecalho_extra: d.cabecalho_extra ?? {},
      outros_blocos: d.outros_blocos ?? [], regioes: sobras },
  };
}

// ---- Arquivo → Recentes (até 10, lembrados entre uma sessão e outra) ----
// A lista (nome e quando) fica no localStorage; a alça do arquivo fica no IndexedDB, com o mesmo nome. Na janela, a
// alça é { caminho, nome } (folha/caixaArquivo.ts), e a janela só reabre memoriais da lista de recentes dela; fora da
// janela, é a do navegador (FileSystemFileHandle), e abrir um recente pede de novo a permissão de leitura.
export interface Recente { nome: string; quando: string }
export const CHAVE_RECENTES = 'mclivre.recentes';
export const MAX_RECENTES = 10;

/** Lista guardada -> lista limpa (o que não for nome de .mcl some; no máximo 10; sem repetir). */
export function lerRecentes(texto: string | null): Recente[] {
  let d: unknown;
  try { d = JSON.parse(texto ?? '[]'); } catch { return []; }
  if (!Array.isArray(d)) return [];
  const vistos = new Set<string>();
  const saida: Recente[] = [];
  for (const r of d) {
    const nome = typeof r?.nome === 'string' ? r.nome.trim() : '';
    if (!nome || nome.length > 255 || /[\\/:*?"<>|]/.test(nome) || vistos.has(nome)) continue;
    vistos.add(nome);
    saida.push({ nome, quando: typeof r?.quando === 'string' ? r.quando.slice(0, 40) : '' });
    if (saida.length === MAX_RECENTES) break;
  }
  return saida;
}

/** O arquivo aberto ou salvo vai para o topo; o mais antigo sai quando passa de 10. */
export function lembrarRecente(lista: Recente[], nome: string, quando: string): Recente[] {
  return [{ nome, quando }, ...lista.filter((r) => r.nome !== nome)].slice(0, MAX_RECENTES);
}

export function esquecerRecente(lista: Recente[], nome: string): Recente[] {
  return lista.filter((r) => r.nome !== nome);
}

const BANCO = 'mclivre-recentes';
function abrirBanco(): Promise<IDBDatabase> {
  return new Promise((ok, falha) => {
    if (typeof indexedDB === 'undefined') { falha(new Error('sem IndexedDB')); return; }
    const p = indexedDB.open(BANCO, 1);
    p.onupgradeneeded = () => p.result.createObjectStore('alcas');
    p.onsuccess = () => ok(p.result);
    p.onerror = () => falha(p.error);
  });
}

/** Guarda a alça do arquivo para reabrir pelo Recentes (fora do WebView2, não faz nada). */
export async function guardarAlca(nome: string, alca: unknown): Promise<void> {
  try {
    const db = await abrirBanco();
    await new Promise<void>((ok, falha) => {
      const t = db.transaction('alcas', 'readwrite');
      t.objectStore('alcas').put(alca, nome);
      t.oncomplete = () => ok();
      t.onerror = () => falha(t.error);
    });
    db.close();
  } catch { /* sem banco: o recente aparece, mas pede o arquivo de novo */ }
}

export async function lerAlca(nome: string): Promise<any | null> {
  try {
    const db = await abrirBanco();
    const alca = await new Promise<any>((ok, falha) => {
      const p = db.transaction('alcas').objectStore('alcas').get(nome);
      p.onsuccess = () => ok(p.result ?? null);
      p.onerror = () => falha(p.error);
    });
    db.close();
    return alca;
  } catch { return null; }
}
