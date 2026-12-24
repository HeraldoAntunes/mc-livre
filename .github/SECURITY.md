<!-- MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE) -->
# Segurança e privacidade

## Como o MC Livre protege os memoriais e o computador

- **Funciona sem internet e não envia nada.** Não tem conta, telemetria, anúncios nem rastreamento. O programa
  não se conecta sozinho e não baixa nem instala versão nova: Ajuda → Sobre → **Ver se há versão nova** só abre a
  página de downloads no navegador. Os links da Ajuda e do Sobre só abrem páginas do próprio repositório no GitHub.
- **A janela não usa a rede.** A interface roda no WebView2 com uma `Content-Security-Policy` rígida (só os scripts
  do próprio programa, sem endereços de fora) e com os serviços de rede do WebView2 desligados. O WebView2 ainda
  pode abrir uma conexão própria com a Microsoft, que o programa não consegue cortar.
- **O motor de cálculo roda no computador**, num Python embutido oficial, conversando com a janela pela entrada e
  saída padrão: sem porta de rede, sem servidor HTTP.
- **Agente de IA desligado de fábrica.** Ligado no menu IA, o agente (pelo protocolo MCP, também sem rede) só vê a
  pasta escolhida, só faz o que o nível permite, não segue junções nem atalhos para fora dela e nunca apaga de vez:
  o que sai vai para uma lixeira, e cada mudança fica num registro com cópia para desfazer.
- **Arquivos conferidos.** O `.mcl` é texto simples, lido por um leitor com gramática fechada (nada de `eval`); as
  fórmulas usam uma lista fechada de funções; tamanhos têm limite.
- **Arquivo conferível.** Cada versão traz o `SHA256SUMS.txt` dos pacotes.

## O que o programa não garante

O MC Livre ajuda a escrever e conferir memórias de cálculo, mas não substitui a revisão de quem assina o projeto.
Confira os resultados, as unidades e as hipóteses antes de usá-los num projeto real.

## Versões com suporte

Só a versão mais recente recebe correções de segurança. A versão em uso aparece em **Ajuda → Sobre**.

## Como relatar uma vulnerabilidade

Não abra uma *issue* pública com os detalhes da falha, e **nunca anexe um memorial com dados reais**. Use o aviso
privado do GitHub: no repositório, aba **Security**, botão **Report a vulnerability**. Informe a versão, o Windows,
o passo a passo para reproduzir (com um memorial feito só para o teste) e o impacto.

O que esperar:
- confirmação de recebimento em até 7 dias;
- avaliação e plano de correção em até 30 dias;
- a correção sai numa versão nova, com a falha descrita no CHANGELOG e no aviso de segurança publicado depois da
  correção (divulgação coordenada). Quem relatou recebe crédito, se quiser.

Correções de segurança têm prioridade sobre qualquer outro trabalho no projeto.
