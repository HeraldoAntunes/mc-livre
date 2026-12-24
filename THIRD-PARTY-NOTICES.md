# Componentes de terceiros

Estes componentes não são obra do MC Livre, ficam **fora** do pacote do registro no INPI e mantêm as licenças dos
seus autores. Cópia de cada licença em `licencas/`. Atualizar sempre que entrar ou sair uma biblioteca.

| Componente | Versão | Licença | Onde é usado | Observação |
|---|---|---|---|---|
| EngineeringPaper.xyz (Engineering Paper LLC) | commit `54b4ee3` | MIT | referência de estudo e inspiração: nenhum arquivo do programa é cópia ou modificação do EP desde a reescrita em sala limpa, antes da 1.0.0 (ver `NOTICE-EngineeringPaper.md`); a cópia exata do commit fica só como referência do autor, fora do repositório e do pacote | licença em `licencas/EngineeringPaper-LICENSE.txt` |
| MathLive (Arno Gourdol) | 0.111.4 | MIT | `web/` (editor de fórmula 2D), vai no pacote | `licencas/MathLive-LICENSE.txt` |
| Fontes KaTeX (Khan Academy), dentro do MathLive | as do MathLive 0.111.4 | MIT | `web/dist/mathlive/fonts/`, vão no pacote | `licencas/KaTeX-fontes-LICENSE.txt` (texto do KaTeX 0.16.22) |
| MathJax (mathjax-full, The MathJax Consortium) | 3.2.2 | Apache 2.0 | `web/`: desenha as fórmulas em caminhos SVG para a cópia como imagem; vai no pacote. Só o núcleo, a entrada TeX e a saída SVG, importados direto (sem o carregador, que buscaria arquivos de fora). As dependências que o npm instala junto (speech-rule-engine, mj-context-menu, mhchemparser, esm, xmldom, commander, wicked-good-xpath; Apache 2.0 ou MIT) não entram no pacote | `licencas/MathJax-LICENSE.txt` |
| Svelte | 5.55.1 | MIT | `web/`, o código de execução vai no pacote | `licencas/Svelte-LICENSE.md` |
| clsx (Luke Edwards) | 2.1.1 | MIT | `web/`: dependência do Svelte, a função que junta as classes entra no código da tela, vai no pacote (conferido no `dist`) | `licencas/clsx-LICENSE.txt` |
| esm-env (Benjamin McCann) | 1.2.2 | MIT | `web/`: dependência do Svelte; só as constantes DEV e BROWSER, que a montagem troca pelo valor, vão no pacote | `licencas/esm-env-LICENSE.txt` |
| Vite | 7.3.1 | MIT | só montagem de `web/` (não vai no pacote) | `licencas/Vite-LICENSE.md` |
| @sveltejs/vite-plugin-svelte | 6.2.4 | MIT | só montagem | `licencas/vite-plugin-svelte-LICENSE.txt` |
| svelte-check | 4.8.0 | MIT | só conferência de nomes e tipos da tela, no `npm test` e na montagem (não vai no pacote); traz chokidar 4.0.3, fdir 6.5.0, mri 1.2.0, readdirp 4.1.2, sade 1.8.1 (MIT) e picocolors 1.1.1 (ISC) | `licencas/svelte-check-LICENSE.txt` |
| TypeScript | 5.5.2 | Apache 2.0 | só montagem | `licencas/TypeScript-LICENSE.txt` |
| antlr4 (runtime JavaScript) | 4.12.0 | BSD 3 cláusulas | só testes: roda a gramática do EP como oráculo (teste local, com a cópia de referência); não vai no pacote | `licencas/antlr4-LICENSE.txt` |
| Tauri | 2.12.7 (tauri-build 2.7.6) | MIT ou Apache 2.0 | `janela/` (MCLivre.exe) | lista completa das 223 bibliotecas Rust, com os textos das licenças, em `licencas/THIRD-PARTY-NOTICES-JANELA.md` (gerada por `scripts/avisos_janela.py`; vai no zip de instalação e no portátil, na pasta `licencas`); 5 delas são MPL 2.0 sem mudança (cssparser, selectors e afins, as mesmas do Giz na Tela), com o endereço dos fontes de cada uma na seção "Fontes das bibliotecas MPL 2.0" |
| WebView2 (Microsoft) | o do Windows | do sistema | `janela/` | não é distribuído com o programa |
| SymPy | 1.13.3 | BSD 3 cláusulas | `motor/` (mc-motor), vai no pacote | `licencas/SymPy-LICENSE.txt` |
| mpmath | 1.3.0 | BSD 3 cláusulas | `motor/`, vai no pacote | `licencas/mpmath-LICENSE.txt` |
| Python embutido oficial (python.org) | 3.13.15 | PSF | pacote do motor (`mc-motor\\python\\`), sem PyInstaller | conferido pelo SHA-256 fixado em `motor/empacotar/montar_embutido.py`; o pacote leva `licencas/python-LICENSE.txt`; dependências do pacote fixadas com hash em `motor/empacotar/requirements-build.txt` |
| pytest (e pluggy, iniconfig, packaging, pygments, colorama) | 8.4.2 | MIT (pygments BSD 2, packaging Apache 2.0 ou BSD) | só testes do motor | `licencas/pytest-LICENSE.txt`; versões fixadas em `motor/uv.lock` |

Dependências indiretas da montagem de `web/` (cerca de 40, todas MIT, ISC, BSD 3 cláusulas ou Apache 2.0) estão
fixadas no `web/package-lock.json`; o teste `web/testes/montagem.test.mjs` recusa Carbon, IBM, PWA e Pyodide.
Versões iguais às do EP (commit `54b4ee3`), exceto o MathLive, que é o oficial.
