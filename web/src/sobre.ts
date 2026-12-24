// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O que as telas Sobre e Licenças mostram: versão, situação, licença, endereços, créditos, uso de IA, privacidade e
// como citar. A versão tem de ser a mesma do janela/tauri.conf.json (testes/versao-igual.test.mjs confere); os
// endereços do GitHub vêm de PUBLICACAO e só aparecem com o repositório criado. DOI e INPI ficam "em breve" até
// existirem: troque null pelo valor aqui.
import { PUBLICACAO } from './versaoNova.ts';

export const VERSAO = '1.0.0';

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
export const DOI: string | null = null;
export const INPI: string | null = null;

export interface Endereco { rotulo: string; texto: string; url: string | null }

/** As linhas de endereço do Sobre: com link só o que já existe. */
export function enderecos(repositorioExiste: boolean = PUBLICACAO.repositorioExiste): Endereco[] {
  return [
    { rotulo: 'Código e downloads (GitHub)', texto: repositorioExiste ? PAGINA.replace('https://', '') : 'em breve',
      url: repositorioExiste ? PAGINA : null },
    { rotulo: 'DOI (Zenodo)', texto: DOI ?? 'em breve', url: DOI ? `https://doi.org/${DOI}` : null },
    { rotulo: 'Registro no INPI', texto: INPI ?? 'em breve', url: null },
  ];
}

export const AUTOR = 'Heraldo Antunes';
export const LICENCA = 'Software livre, licença MIT: uso, cópia, modificação e distribuição gratuitos, mantendo o aviso de licença. Fornecido "no estado em que se encontra", sem garantia de qualquer tipo.';
export const AVISO_MARCAS = 'As marcas citadas pertencem aos seus donos; o MC Livre é um projeto independente, sem vínculo com elas.';
export const AVISO_IA = 'Desenvolvido por Heraldo Antunes com apoio de assistentes de programação de inteligência artificial (Claude, da Anthropic), usados como ferramenta. A concepção, as decisões, a revisão e os testes são do autor, que responde pelo programa.';
export const PRIVACIDADE = 'Funciona sem internet e não tem conta, anúncio nem coleta de dados: não envia nada. O MC Livre não se conecta sozinho: Ver se há versão nova só abre a página de downloads no navegador. A janela usa o WebView2, da Microsoft, que pode abrir conexão própria. Os memoriais ficam só no seu computador.';
export const CREDITO_EP = 'O MC Livre teve o EngineeringPaper.xyz, de Engineering Paper LLC, sob a licença MIT, como referência de estudo e inspiração (a ideia da folha com unidades e a gramática das fórmulas). Como ele foi usado está em NOTICE-EngineeringPaper.md.';

/** Como citar, no formato de referência (a versão e o endereço vêm daqui). */
export function citacao(): string {
  return `Antunes, H. (2026). MC Livre: memória de cálculo livre (v${VERSAO}) [Software]. ${PAGINA}`;
}

/** [nome, licença, para quê] */
export const CREDITOS: [string, string, string][] = [
  ['EngineeringPaper.xyz', 'MIT', 'referência de estudo e inspiração'],
  ['MathLive', 'MIT', 'editor de fórmulas 2D'],
  ['Fontes KaTeX', 'MIT', 'letras das fórmulas na tela'],
  ['MathJax', 'Apache 2.0', 'fórmulas na cópia como imagem'],
  ['Svelte', 'MIT', 'interface'],
  ['Tauri', 'MIT ou Apache 2.0', 'janela'],
  ['SymPy e mpmath', 'BSD 3 cláusulas', 'cálculo'],
  ['Python', 'PSF', 'motor de cálculo'],
];

/** Tela Licenças: onde estão os textos completos. */
export const ONDE_ESTAO_AS_LICENCAS = 'Os textos completos das licenças vão junto com o programa, na pasta licencas, e os avisos estão em THIRD-PARTY-NOTICES.md e NOTICE-EngineeringPaper.md, ao lado do MCLivre.exe. As cerca de 220 bibliotecas Rust da janela, com as licenças, estão em THIRD-PARTY-NOTICES-JANELA.md, na mesma pasta licencas. O WebView2 é o do Windows e não vai com o programa.';
