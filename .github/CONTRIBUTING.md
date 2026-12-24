<!-- MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE) -->
# Como contribuir

Obrigado pelo interesse! O MC Livre é software livre (MIT), feito para quem escreve memórias de cálculo.

- **Relatar um problema:** abra uma *issue* com a versão (em Ajuda → Sobre), o Windows, o passo a passo e, se
  possível, um memorial `.mcl` pequeno feito só para mostrar o problema. Problemas de segurança vão pelo caminho
  descrito em [SECURITY.md](SECURITY.md).
- **Propor uma melhoria:** descreva o cálculo ou a situação que ela resolve.
- **Enviar código:**
  1. Todo comportamento novo vem com um teste que falha sem a mudança. Toda função de cálculo tem caso de
     referência com a fonte (livro, norma ou tabela pública) em `tests/referencia/` ou nos testes do motor.
  2. Sem dependência nova sem necessidade. O motor usa só SymPy e mpmath; a interface, Svelte, MathLive e MathJax;
     a janela, Tauri.
  3. Antes do *pull request*, rode os testes das três partes (todos devem passar):
     - motor: `cd motor`, `uv sync` e `.venv\Scripts\python.exe -m pytest -q`;
     - interface: `cd web`, `npm ci` e `npm test`;
     - janela: `cd web`, `npm run build`, depois `cd janela` e `cargo test`.
  4. Textos da interface em português do Brasil simples, com acentuação correta. Ícones e textos são desenhados e
     escritos para o MC Livre: nada copiado de outro programa.
  5. Cabeçalho em todo arquivo novo: `// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)` e as linhas
     SPDX (veja qualquer arquivo de `web/src/`).

Ao contribuir, você concorda em licenciar a sua contribuição sob a licença MIT do projeto e em seguir o
[Código de Conduta](CODE_OF_CONDUCT.md).

## Uso de IA generativa

Assistentes de programação de IA podem ser usados como ferramenta, inclusive pelo autor do projeto. A regra segue a
prática de projetos como o kernel do Linux:

- **A responsabilidade é de quem envia.** A pessoa revisa e entende todo o código, confere que nada foi copiado de
  fonte com licença incompatível com a MIT e responde pela contribuição. A IA não é autora nem coautora.
- **Declare o uso no commit**, com a linha final `Assisted-by: <ferramenta>:<modelo>`, por exemplo
  `Assisted-by: Claude:claude-opus-5-5`. Não use `Co-authored-by` para ferramentas: ele é reservado a pessoas.
- **Diga no *pull request*** o que a ferramenta fez e o que foi verificado (testes rodados, comportamento conferido).
  Relato de falha encontrado com ajuda de IA precisa de passo a passo que reproduza o problema.
