// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O que as telas Sobre e Licenças mostram: versão, situação, licença, endereços, créditos, uso de IA, privacidade e
// como citar. A versão tem de ser a mesma do janela/tauri.conf.json (testes/versao-igual.test.mjs confere); os
// endereços do GitHub vêm de PUBLICACAO e só aparecem com o repositório criado. O INPI fica "em breve" até
// existir: troque null pelo valor aqui.
import { t } from './textos.ts';
import { PUBLICACAO } from './versaoNova.ts';

export const VERSAO = '1.1.0';

/** Versão de teste (auditoria, achado 18): as montagens de teste levam `-rc.N`
 *  (1.0.0-rc.1, rc.2...) e o Sobre diz "versão de teste"; a publicada é a 1.0.0 limpa. Nada fica gravado à mão. */
export function versaoDeTeste(versao: string = VERSAO): boolean {
  return /^\d+\.\d+\.\d+-rc\.\d+$/.test(versao);
}

export const PAGINA = `https://github.com/${PUBLICACAO.repositorio}`;
export const DOWNLOADS = `${PAGINA}/releases`;
export const ISSUES = `${PAGINA}/issues/new/choose`;
export const AVISOS_TERCEIROS = `${PAGINA}/blob/main/THIRD-PARTY-NOTICES.md`;

/** DOI do Zenodo e número do registro no INPI: null enquanto não existem (a tela mostra "em breve", sem link). */
export const DOI: string | null = '10.5281/zenodo.25613766';
export const INPI: string | null = null;

export interface Endereco { rotulo: string; texto: string; url: string | null }

/** As linhas de endereço do Sobre: com link só o que já existe. */
export function enderecos(repositorioExiste: boolean = PUBLICACAO.repositorioExiste): Endereco[] {
  return [
    { rotulo: t('sobre.codigo_downloads_github'), texto: repositorioExiste ? PAGINA.replace('https://', '') : t('sobre.breve'),
      url: repositorioExiste ? PAGINA : null },
    { rotulo: t('sobre.doi_zenodo'), texto: repositorioExiste && DOI ? DOI : t('sobre.breve'), url: repositorioExiste && DOI ? `https://doi.org/${DOI}` : null },
    { rotulo: t('sobre.registro_inpi'), texto: INPI ?? t('sobre.breve'), url: null },
  ];
}

export const AUTOR = 'Heraldo Antunes';
export const LICENCA = t('sobre.software_livre_licenca_mit_uso');
export const AVISO_MARCAS = t('sobre.marcas_citadas_pertencem_aos_seus');
export const AVISO_IA = t('sobre.desenvolvido_heraldo_antunes_apoio_assistentes');
export const PRIVACIDADE = t('sobre.funciona_sem_internet_conta_anuncio');
export const CREDITO_EP = t('sobre.mc_livre_teve_engineeringpaper_xyz');

/** Como citar, no formato de referência (a versão e o endereço vêm daqui). */
export function citacao(): string {
  return t('sobre.antunes_2026_mc_livre_memoria', { VERSAO, PAGINA });
}

/** [nome, licença, para quê] */
export const CREDITOS: [string, string, string][] = [
  ['EngineeringPaper.xyz', 'MIT', t('sobre.credito.engineeringpaper')],
  ['MathLive', 'MIT', t('sobre.credito.mathlive')],
  [t('sobre.credito.katex_nome'), 'MIT', t('sobre.credito.katex')],
  ['MathJax', 'Apache 2.0', t('sobre.credito.mathjax')],
  ['Svelte', 'MIT', t('sobre.credito.svelte')],
  ['Tauri', t('sobre.credito.licenca_dupla'), t('sobre.credito.tauri')],
  [t('sobre.credito.sympy_nome'), t('sobre.credito.licenca_bsd'), t('sobre.credito.sympy')],
  ['Python', 'PSF', t('sobre.credito.python')],
];

/** Tela Licenças: onde estão os textos completos. */
export const ONDE_ESTAO_AS_LICENCAS = t('sobre.textos_completos_licencas_vao_junto');
