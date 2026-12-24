<!-- MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE) -->
# Arquitetura do MC Livre

Visão técnica para quem quer ler ou mudar o código. O uso está no [Guia de uso](GUIA-DE-USO.md); o formato do
arquivo, em [FORMATO.md](FORMATO.md); o agente de IA, em [MCP.md](MCP.md).

## As três partes

```
MCLivre.exe (janela/, Rust + Tauri 2)
 ├─ WebView2 do Windows ── interface (web/, Svelte 5 + TypeScript + MathLive + MathJax)
 │      │  comandos da janela (invoke): calcular, abrir, salvar, PDF, imagem...
 └─ processo filho ─────── motor (motor/, Python 3.13 embutido + SymPy + mpmath)
          entrada e saída padrão, uma linha JSON por pedido, sem porta de rede
```

- **Interface (`web/`).** A folha livre: regiões de fórmula, texto, imagem e gráfico em qualquer lugar da página,
  editadas com o MathLive (notação 2D). Ela não calcula nada sozinha: manda as regiões, em LaTeX e com a posição, para
  a janela, que repassa ao motor, e desenha a resposta. Peças principais em `web/src/folha/`:
  - `Folha.svelte` (a tela, os menus e os atalhos), `RegiaoFolha.svelte` (cada região) e `modelo.ts` (a folha como
    dado, com o Desfazer em `historico.ts`);
  - `resultado.ts` e `numeros.ts` (o resultado e as casas decimais), `grafico.ts` e `grafico3d.ts` (os desenhos);
  - `impressao.ts`, `copiaImagem.ts` e `formulaSvg.ts` (PDF e cópia como imagem; o MathJax desenha as fórmulas);
  - `cabecalho.ts` (cabeçalho e rodapé), `arquivo.ts` (folha ↔ arquivo `.mcl`);
  - `../menus.ts` (uma tabela só para a barra de menus, os atalhos e a tela de atalhos), `../sobre.ts` e
    `../versaoNova.ts` (Sobre, licenças e onde o programa é publicado).
- **Janela (`janela/`).** O executável. Cria a janela do WebView2 sem os serviços de rede dele (`sem_rede.rs`), abre
  e mantém o motor (`motor.rs`), grava a cópia de recuperação (`recuperacao.rs`), faz o PDF pelo WebView2
  (`pdf.rs`), as caixas de abrir e salvar do Windows (`dialogo.rs`), a cópia como imagem (`area_transferencia.rs`),
  a instalação e a desinstalação sem administrador (`instalador.rs`), a conversa com o agente quando o memorial está
  aberto (`agente.rs`), a exportação com o programa fechado (`exportar.rs`) e a abertura, no
  navegador, das páginas do repositório (`pagina.rs`: endereço fixo e conferido).
- **Motor (`motor/mc_motor/`).** Lê a fórmula (`latex.py` para o LaTeX do editor, `linear.py` para o texto do
  arquivo; gramáticas fechadas, escritas à mão, sem `eval`), calcula de cima para baixo com redefinição
  (`calculo.py`), com unidades (`unidades.py`), matrizes (`matrizes.py`), resultado simbólico (`simbolico.py`),
  estatística (`estatistica.py`) e gráficos (`grafico.py`), e escreve o resultado em texto e LaTeX (`escrita.py`).
  `formato.py` lê e grava o `.mcl`; `cli.py` é a linha de comando (`calcular`, `formatar`, `servir`, `mcp`).
  O servidor MCP do agente fica em `mcp/` (`servidor.py`, as guardas em `guardas.py`, as gravações em
  `memoriais.py`).

## O caminho de uma conta

1. A pessoa digita `V_s := V_e * R_2 / (R_1 + R_2)` numa região; o MathLive guarda o LaTeX.
2. A folha manda todas as regiões, na ordem da página, no comando `calcular_latex` da janela.
3. A janela passa o pedido ao motor numa linha JSON (`{"regioes": [...], "id": n}`).
4. O motor lê cada fórmula, calcula de cima para baixo (uma variável redefinida mais abaixo vale dali em diante),
   converte as unidades e responde com o valor, a unidade, os avisos e o LaTeX do resultado.
5. A folha desenha o resultado ao lado da fórmula, com as casas decimais escolhidas.

## O arquivo `.mcl`

Texto simples em UTF-8, com um cabeçalho de chaves e blocos `::: formula`, `::: texto`, `::: grafico`, `::: secao`
e `::: anexo`. Cada bloco guarda a posição na página. A gravação é canônica (a mesma folha dá sempre o mesmo texto),
o que facilita guardar no Git e comparar versões. Detalhes em [FORMATO.md](FORMATO.md).

## Segurança

- Nenhuma porta de rede: a janela fala com o motor pela entrada e saída padrão, e o agente de IA também (MCP por
  `stdio`).
- A interface tem uma `Content-Security-Policy` rígida (`script-src 'self'`, sem endereços de fora).
- Fórmulas e arquivos passam por gramáticas fechadas, com limites de tamanho; imagens são conferidas pela assinatura.
- O agente só vê a pasta escolhida, por níveis, e nunca apaga de vez.
- O programa não consulta, não baixa e não instala versão nova: o botão do Sobre só abre a página de downloads no
  navegador.

## Testes

- `motor/tests/` (pytest): o cálculo, com casos de referência de fontes públicas em `tests/referencia/`, o formato,
  o servidor MCP e as guardas.
- `web/testes/` (`node --test`, sem janela): a folha, os menus, a cópia como imagem, o PDF, os gráficos, a versão
  igual em todos os lugares.
- `janela/` (`cargo test`): instalação, recuperação, caixas, páginas permitidas e o manifesto do executável.

A montagem do pacote (Python embutido oficial, interface e exe) está em `janela/montar.ps1`,
`motor/empacotar/montar.ps1` e `scripts/montar_porta.py`.
