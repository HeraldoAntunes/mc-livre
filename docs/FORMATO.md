# Formato do arquivo `.mcl` (versão 1)

> Escrito na F10, a partir e. É o contrato do arquivo para gente e para o
> agente de IA. **A versão 1 é legível para sempre.** Versões novas só acrescentam blocos e chaves; chave ou bloco
> desconhecido é guardado sem perda. Mudar o que está aqui quebra compatibilidade: só com pergunta ao professor.
> Implementação: `motor/mc_motor/arquivo.py` (leitura), `formato.py` (folha, gravação canônica e atômica),
> `linear.py` e `escrita.py` (fórmulas).

## 1. Arquivo

- Texto UTF-8, fim de linha LF (CRLF é aceito na leitura). Até 20 MB e 10 000 blocos.
- Primeira linha não vazia: `mc-livre 1` (o número é a versão do formato). Arquivo de versão mais nova que a do
  programa (`mc-livre 2` ou maior) abre **só para leitura, com aviso**, e nunca é regravado como versão 1: a folha que
  o motor devolve no `abrir` traz `somente_leitura: true` e `motivo_somente_leitura` (o texto do aviso), além da
  `versao` lida; o `salvar` de uma folha com `somente_leitura` ou com `versao` maior que a do programa é recusado
  (`erro_arquivo`), e o agente não grava nele. Arquivo da versão 1 abre como antes, sem essas chaves. Achado 13 da
  auditoria externa da 1.0.0.
- Cabeçalho: linhas `chave: valor` até o primeiro bloco. Chaves conhecidas, nesta ordem: `titulo`, `papel` (`A4` ou
  `Carta`, mais `retrato` ou `paisagem`), `criado_por`, `autor` (só quando preenchido). As outras vêm depois, em
  ordem alfabética (as do cabeçalho e rodapé da página estão na seção 10). Uma chave de valor vazio é gravada
  `chave:`, sem espaço depois.
- Escolhas da folha, também no cabeçalho, valendo para toda região que não escolher outra coisa:
  `so_campos: sim` (só os campos do aluno mudam; é da tela, sem senha), `empurrar: nao` (a região que cresce não empurra as de baixo; é da tela, e sem a chave ela empurra), `secoes_recuo: s1 35 40` (da tela: quanto subiram as regiões abaixo de uma seção fechada, e o topo da primeira), `casas: 3` e `notacao: engenharia` (seção 3.1) e `substituir: sim` (a escolha "Mostrar a substituição nas
  contas" de Arquivo → Configurar página). Na folha da janela elas ficam em `cabecalho_extra`, como texto
  (`{"casas": "3", "substituir": "sim"}`). Sem a chave, `substituir` vale `nao`; a janela grava `substituir: sim` nas
  folhas novas (proposta que o professor confirma na prova).
- Escolhas do papel, também no cabeçalho e em `cabecalho_extra`: `secoes_pdf: abertas` ou `fechadas` (sem a chave, as
  seções saem como na tela) e `mensagens_pdf: importantes` ou `nenhuma` (sem a chave, ou com outro valor, saem todas as
  mensagens). Só mudam o PDF e a impressão. Um arquivo antigo, sem elas, abre e sai igual.
- Blocos cercados:

```
::: formula {id=b5 x=20 y=55 w=60 h=15 legenda="tensão de saída"}
V_s := V_e * R_2 / (R_1 + R_2)
:::
```

- Atributos `chave=valor`. Valores com espaço, aspas, chaves ou barra vão entre aspas, com `\"` e `\\`. Ordem
  fixa: `id`, `pagina` (só quando não é 1), `x`, `y`, `w`, `h`, `legenda`, `latex`; os desconhecidos em seguida,
  em ordem alfabética.
- Medidas em milímetros, na página, com no máximo uma casa e vírgula decimal (`12,5`). `x` e `y` são o canto de cima
  à esquerda da região; `w` e `h`, a largura e a altura (o motor estima, a janela grava a medida real).
- Uma linha de conteúdo que comece com `:::` ganha `\` na frente na gravação e perde na leitura. A regra vale
  para qualquer número de barras antes do `:::` (com ou sem espaços entre elas e o `:::`): na gravação, a linha que
  começa com zero ou mais `\`, espaços e `:::` ganha mais uma `\`; na leitura, a que começa com uma ou mais `\`,
  espaços e `:::` perde uma. Assim `\::: teste` volta igual (antes ganhava uma barra a cada ida e volta). Achado 22 da
  auditoria externa da 1.0.0. Arquivo antigo com duas ou mais barras antes de `:::`
  gravadas sem o escape (o escritor de antes não escapava essa linha) passa a ser lido com uma barra a menos.

## 2. Blocos

| Bloco | Conteúdo |
|---|---|
| `formula` | uma fórmula em texto linear (seção 3) |
| `texto` | texto formatado (seção 7) |
| `grafico` | linhas `chave: valor` (seção 6) |
| `imagem` | sem conteúdo; o atributo `anexo` aponta o bloco `anexo` da imagem (seção 8) |
| `quebra` | quebra de página manual: só posição (`id`, `pagina`, `x`, `y`), sem conteúdo; o motor não a calcula |
| `secao` | seção recolhível: o título no conteúdo, numa linha; `fechada=sim` e `trancada=sim` nos atributos (seção 9) |
| `anexo` | imagem em base64, linhas de 76 caracteres, no fim do arquivo (seção 8) |
| `lixeira` | o que foi apagado |
| `resultados` | gerado pelo motor; **ignorado na leitura** e refeito |
| outro qualquer | guardado como veio |

**Ordem:** a posição é a única fonte da ordem de cálculo (página; `y` do topo; topos a menos de 2,5 mm contam como
a mesma altura e vão da esquerda para a direita). Na leitura, a ordem dos blocos no arquivo é ignorada; na gravação,
os blocos são escritos já na ordem da posição, e os sem posição (anexo, lixeira, desconhecidos) vão no fim, na
ordem em que estavam.

**Gravação canônica:** a mesma folha gera sempre o mesmo texto (fórmula reescrita pelo escritor linear, atributos e
cabeçalho em ordem fixa, medidas com uma casa). Gravação atômica: temporário na mesma pasta, fsync, troca.

**Fórmula que o motor não entende** (o editor aceitou, o motor não): o bloco vai com o LaTeX do editor no atributo
`latex` e o conteúdo vazio. Nada se perde, e a janela mostra a fórmula como estava.

## 3. Fórmula em texto linear

```
formula   := nome ":=" faixa                     definir
           | faixa "->"                          o resultado simbólico (→; no 2D, \to)
           | nome "_[" expr [";" expr] "]" ":=" expr   atribuir a um elemento
           | nome "(" nome (";" nome)* ")" ":=" faixa  função do usuário
           | faixa "=" [ "[" unidade "]" ]       perguntar (com a unidade da resposta, opcional)
faixa     := expr [ [";" expr] ".." expr ]       0..10 e 0; 0,5..10 (a forma com ";" só no topo e entre parênteses)
expr      := ou
ou        := e (("ou" | "xor") e)*               lógicos: o "e" liga mais forte que o "ou"
e         := não ("e" não)*
não       := "não" não | comparação
comparação:= soma (op soma)?                     < > <= >= == <> (≤ ≥ ≠ ≡), uma por vez
soma      := polar (("+" | "-" | "±") polar)*     ± (gravado ±; ∓ é lido como ±)
polar     := produto ("∠" produto)?              r ∠ θ, a forma polar (2 * 5 ∠ 30° = (2·5)∠30°)
produto   := sinal (("*" | "·" | "×") sinal)*   × é o produto vetorial; entre números, o produto de sempre
sinal     := ("-" | "±") sinal | fração          -2^2 = -(2^2); -a/b = -(a/b); -2*3 = (-2)*3
fração    := potência ("/" potência)*            a fração liga mais forte que o produto
potência  := posfixo ("^" sinal)?                associa à direita: 2^3^2 = 2^(3^2)
posfixo   := primário ("!" | "°" | "%" | "[" unidade "]" | "_[" expr (";" expr)? "]")*     índice
primário  := número | texto | nome | "∞" | nome "(" arg (";" arg)* ")" | "(" faixa ")" | "[" unidade "]" | matriz
texto     := '"' caracteres '"'                  \" é a aspa e \\ a barra; uma linha só, até 1000 caracteres
arg       := expr [".." expr]                    na chamada, a faixa com passo vai entre parênteses
matriz    := "[" linha ("|" linha)* "]"; entre as colunas, | entre as linhas
linha     := expr (";" expr)*
```

- **Número:** vírgula decimal (`4,70`); a gravação usa sempre a vírgula e nunca o ponto de milhar. Na leitura, `1.234,56` e `1.234.567` têm milhar, `2.5` é 2,5, e `1.000` e `1,234.56` são recusados, com a escrita certa na mensagem; notação `1,5e3`.
  O número é guardado exato e escrito como foi digitado (`4,70` continua `4,70`).
- **Nome:** letra (inclui as gregas) seguida de letras e dígitos; subscrito `R_2`, `V_{out}` (`V_out` é o mesmo nome).
  O ponto depois do nome também é subscrito: `v.max` é o mesmo nome que `v_{max}`, e a gravação escreve
  `v_{max}`. Depois de um algarismo, o ponto continua sendo a vírgula decimal (`12.5` é `12,5`).
- **Lógicos:** `e`, `ou`, `xor` entre dois valores e `não` na frente; `≡` é o igual lógico e é gravado `==`.
  Valem dentro e fora do `se`. Uma comparação ou um lógico fora do `se` vale 1 (sim) ou 0 (não): `3 > 2 =` dá 1, e
  `(a > b) + (c > d)` conta quantas são verdade. Onde cabe um valor, `e` continua sendo o número de Euler; entre dois
  valores, é o "e" lógico. No editor 2D, os lógicos são `\operatorname{e}`, `\operatorname{ou}`, `\operatorname{xor}`,
  `\operatorname{não}` e `\equiv` (a leitura também aceita `\land`, `\lor`, `\oplus`, `\neg` e `\lnot`).
- **Argumentos** separados por `;`.
- **Parênteses visíveis e de estrutura:** a árvore guarda os parênteses que o professor vê. Um nível de parênteses em
  volta de **numerador, denominador e expoente** é só de estrutura (no 2D a fração e o expoente já agrupam):
  `(a + b) / c` desenha a fração sem parênteses; `((a + b)) / c` desenha os parênteses.
- **Σ e Π à esquerda de um produto** (ou com `!`, `°`) ganham parênteses, porque no 2D o corpo do Σ vai até o fim do
  produto: `sum(i; 1; n; i) * k` é gravado `(sum(i; 1; n; i)) * k`.
- **Funções com forma especial:** `sqrt(x)`, `root(x; n)` (raiz n-ésima), `abs(x)`, `sum(i; início; fim; corpo)`,
  `prod(...)`, `se(condição; sim; não)`. Lista completa e apelidos em português: `docs/GUIA-DE-USO.md`.
- **Derivada, integral e resolver**, numéricos (mpmath, 30 algarismos) e com unidades:
  `derivada(expr; x; x0)`, `integral(expr; x; a; b)` e `resolver(f(x) = g(x); x; chute)`. A variável `x` é local,
  como o índice do Σ. `derivada(expr; x; x)` é a derivada no valor de `x` definido acima, desenhada `d/dx` no 2D
  (`\frac{\mathrm{d}}{\mathrm{d}x}`, com o corpo até o fim do produto, como o Σ); a integral é desenhada
  `\int_{a}^{b} … \,\mathrm{d}x`. Uma derivada `d/dx` à esquerda de um produto e uma integral na base de uma
  potência ganham parênteses na gravação. Unidade: a derivada tem a unidade da expressão dividida pela de `x`; a
  integral, a da expressão vezes a de `x` (os limites têm a mesma unidade; o zero sem unidade serve para qualquer uma);
  o resolver devolve `x` com a unidade do chute.
- **Espaços** canônicos: `a + b`, `a - b`, `a * b`, `a / b`, `a^b`, `f(x; y)`, `x := 2`, `x =`, `4,7 [kΩ]`,
  `u × w`, `5 ∠ 30°`, `[1; 2 | 3; 4]`, `v_[2]`, `M_[1; 2]`, `0..10`, `0; 0,5..10`, `a ± b`, `±x`, `v_[2] := 5`,
  `sum(n; 1; ∞; 1 / n^2)`, `x^2 ->`, `lim(sin(x) / x; x; 0) =`, `t := "aço 1020"`.

A notação que a tela mostra (decimal, separador de argumentos e milhar) é uma preferência do programa, em Exibir → Números, e não entra no arquivo: aqui o decimal é sempre a vírgula, os argumentos
se separam com `;` e não há separador de milhar. As respostas do motor também seguem esta forma.

### 3.1 Opções da região

Depois da fórmula, uma linha `chave: valor` por opção (uma fórmula nunca tem `nome:` seguido de espaço, então não há
confusão com `x := 2`). Ordem da gravação: `substituir`, `casas`, `notacao`, `complexo`, `angulo`, `simbolico`, `desligada`; as
desconhecidas vêm depois, em ordem alfabética, guardadas como vieram.

```
::: formula {id=b7 x=20 y=80 w=60 h=10}
P = V * I
substituir: sim
casas: 2
notacao: fixa
:::
```

| Chave | Valores | Efeito |
|---|---|---|
| `substituir` | `sim`, `nao` | mostra a linha com os valores no lugar das variáveis (`P = V·I = 12 V·2 A = 24 W`). Vence a escolha da folha |
| `casas` | inteiro de -6 a 15 | casas decimais do resultado e dos valores da substituição |
| `notacao` | `automatica`, `fixa`, `cientifica`, `engenharia` | forma do número (abaixo) |
| `complexo` | `retangular`, `polar` | forma do número complexo no resultado (`3 + 4i` ou `5∠53,13°`) |
| `angulo` | `grau`, `radiano` | o ângulo da forma polar |
| `simbolico` | `exato`, `decimal` | Decisão 4 do professor: como o `→` desta região mostra os números. `exato` (de fábrica; a janela não grava a linha) dá a fração exata (`2,5 * x ->` mostra `5x/2`); `decimal` mostra cada parte só de números em ponto flutuante (`2,5x`; `π` e `√2` viram o número), com as `casas` da região, se houver; o expoente racional fica exato (a raiz continua raiz). Só a forma de mostrar: numa definição (`f(x) := x / 3 ->`), o nome guarda a forma exata. Só da região (não vale no cabeçalho) |
| `desligada` | `sim` | (`Ctrl+Shift+D`): a região fica na folha, mas o motor a pula; o que ela define não vale para baixo. Vale também no gráfico (a linha vai no fim do texto do gráfico) |
| `tabela` | `toda` | Falta para a 1.0: a tabela da faixa desta pergunta aberta inteira ("mostrar tudo"); sem a chave, a tela, o PDF e a imagem mostram as primeiras 50 linhas. Só da tela: o cálculo não lê. Como não está na ordem fixa, vem depois dela, em ordem alfabética, e na folha da janela fica em `opcoes_extra` (`{"tabela": "toda"}`) |
| `dados` | `recolhidos`, `abertos` | A coluna que veio da Tabela de dados: `recolhidos` mostra só os três primeiros valores e o último, com o botão "mostrar tudo"; `abertos` mostra todos. Só da tela, do papel e da imagem: a fórmula guarda todos os valores e o cálculo não lê a chave. Mora em `opcoes_extra`, como a `tabela`. Sem a chave, a fórmula aparece como sempre |
| `campo` | `livre`, `lista` | Campo do aluno: com a folha trancada (`so_campos: sim` no cabeçalho), só o valor destas definições muda. Vale na definição de um nome. Em branco, a fórmula é `m := "falta preencher" * 1` ou `m := "falta preencher" * 1 [kg]`: o nome fica sem valor, mesmo que haja um `m` definido mais acima, e o que depende dele avisa que falta preencher. Uma versão de antes dos campos lê a mesma conta de texto com número, que falha, e também não calcula. **A marca é uma constante do formato:** não muda se a interface for traduzida; o que se traduz é a mensagem da tela |
| `opcoes` | `aço = 7850 [kg/m^3] \| alumínio = 2700 [kg/m^3]` | As opções do campo de lista: nome, `=`, número e unidade, separadas por `\|` |
| `escolha` | um nome da lista | A opção escolhida. A fórmula guarda o valor dela. O motor confere: se a fórmula não é a da opção escolhida, o nome fica sem valor, com aviso, até se escolher de novo |

Notação (sempre com o empate arredondado para longe do zero, como o `round`):
- `automatica` (padrão): sem `casas`, 10 algarismos significativos e potência de 10 fora de 10⁻⁶ a 10¹⁵; com
  `casas`, no máximo essas casas, sem zeros sobrando, e potência de 10 quando o número sumiria (`0,0001` com 2 casas
  vira `1e-4`).
- `fixa`: sempre `casas` casas, com zeros (`2,50`); 2 se não escolheu; casas negativas arredondam dezenas e centenas.
- `cientifica`: mantissa de 1 a 10 com `casas` casas (`1,23e4`); sem `casas`, até 10 algarismos significativos.
- `engenharia`: expoente múltiplo de 3 (`123,46e3`); quando a unidade aceita prefixo, o prefixo vai na unidade
  (`4,7 kΩ`, `47 μF`); sem unidade, o prefixo vem depois de um espaço (`4,7 k`).

Na folha da janela, as opções são campos da região, com tipo: `substituir` e `desligada` (verdadeiro ou falso),
`casas` (número), `notacao`, `complexo`, `angulo` e `simbolico` (texto); o que não se lê fica em `opcoes_extra`. O motor também as recebe assim no
pedido `regioes` da janela, e as da folha em `folha` (`{"casas": 2, "notacao": "fixa", "substituir": true}`).

### 3.2 Números complexos

- `i` e `j` são a unidade imaginária (uma definição do usuário de `i` ou de `j` vale mais, como nas constantes).
  Um número colado a `i` ou `j` vale o produto: `3 + 4i` é lido como `3 + 4 * i`, e a gravação escreve `3 + 4 * i`.
- `r ∠ θ` é a forma polar, `r·e^(iθ)`; o ângulo em radiano, ou em grau com `°` (`230 [V] ∠ 30°`). No editor 2D é
  `\angle`. O `∠` liga mais fraco que o produto e mais forte que a soma.
- Funções: `Re`, `Im`, `arg` (apelido `âng`), `conj`, `abs` (módulo), `polar(r; θ)` (monta o número), `polar(z)` e
  `ret(z)` (devolvem `z` e pedem que o resultado apareça na forma polar ou na retangular).
- Unidade com complexo vale como com número real: `(10 + 5 * i) [Ω]`.
- Comparar complexos: `==` (`≡`) e `<>` (`≠`) valem: iguais quando a parte
  real e a imaginária são iguais. `<`, `>`, `<=`, `>=` dão erro claro.
- `se` com condição complexa, `round`, `floor`, `ceil`, `trunc`, `mod`, `max`, `min` e as outras funções de número
  real dão erro claro com complexo.
- `polar(z)` e `ret(z)` são forma de mostrar: o valor é `z`.
- Opções da região e da folha (seção 3.1): `complexo: polar` (de fábrica, `retangular`) e `angulo: radiano` (de
  fábrica, `grau`, só para a forma polar).

### 3.3 Vetores e matrizes

- **Matriz no texto:** entre colchetes, `;` separa as colunas e `|` separa as linhas: `[1; 2 | 3; 4]` é a matriz
  2×2 de primeira linha 1 e 2. Vetor coluna: `[1 | 2 | 3]`; vetor linha: `[1; 2; 3]`. A matriz de um elemento só se
  escreve `[5;]`. Os elementos são expressões, com unidade cada um (`[1 [V]; 2 [V]]`), e a unidade depois da
  matriz vale para todos (`[1; 2] [V]`).
- **Colchete de matriz e de unidade:** o `[` que tem `;`, `|` ou outro `[` dentro é matriz; sem eles é unidade
  (`[kΩ]`). Uma unidade nunca tem esses sinais, então não há confusão.
- **Índice:** `v_[i]` e `M_[i; j]`, a partir de 1 (o `_[` é o subscrito entre colchetes, igual ao 2D). Vetor aceita
  um índice ou dois; matriz pede dois.
- **No editor 2D (LaTeX):** a matriz é `\begin{bmatrix} 1 & 2 \\ 3 & 4 \end{bmatrix}` (a leitura também aceita
  `pmatrix` e `matrix`; `vmatrix` é o determinante); o índice é um subscrito só com o colchete,
  `v_{\left\lbrack i\right\rbrack}` (a leitura também aceita `v_{[i]}` e `v_{\lbrack i\rbrack}`); com um nome que
  já tem subscrito, a base vai entre chaves: `{R_{2}}_{\left\lbrack 1\right\rbrack}`. Transposta `A^{T}` (a leitura
  também aceita `\top`, `\intercal` e `\mathsf{T}`); produto vetorial `\times`.
- **Operações:** `+` e `-` elemento a elemento (mesmo tamanho); `*` é o produto de matrizes, o produto por número e,
  entre dois vetores da mesma forma, o produto escalar (um resultado 1×1 vira número); `/` por número; `×` é o
  produto vetorial de vetores de 3 elementos; `M^T` é a transposta (sempre, mesmo com um `T` definido acima);
  `M^-1` é a inversa e `M^n` a potência inteira da matriz quadrada.
- **Funções:** `det`, `traço`, `posto`, `norma`, `linhas`, `colunas`, `identidade(n)`, `matriz(m; n; f)` (elemento
  ij = `f(i; j)`, com `f` definida acima), `aumentar(A; B; ...)`, `empilhar(A; B; ...)`,
  `submatriz(M; i1; i2; j1; j2)`, `autovalores(M)` (vetor coluna, da menor parte real para a maior),
  `transposta(M)` e `inversa(M)`.
- **Unidades:** cada elemento tem a sua. O zero sem unidade combina com qualquer unidade dentro da matriz. Determinante
  e inversa pedem unidades que se arrumem por linha e coluna (uma matriz de impedâncias em Ω dá a inversa em S);
  autovalores e norma pedem a mesma unidade em todos os elementos.
- **Limites:** até 10 000 elementos por matriz; potência até 1000. Determinante, inversa e posto exatos com números
  racionais; com raízes ou π, exatos até 4×4; maior, a 30 algarismos (mpmath). O prazo da região vale.

### 3.4 O resultado no JSON (etapas 1 e 2)

Cada bloco calculado traz, além de `valor`, `unidade`, `numero` e `preciso`:

| Campo | Conteúdo |
|---|---|
| `tipo_valor` | `real`, `complexo`, `matriz`, `simbolico` (o →) ou `texto`; vazio quando a região não tem valor: função, texto livre, erro |
| `valor_latex` | o valor pronto em LaTeX, com a unidade: `24\,\mathrm{W}`, `\left(3+4\mathrm{i}\right)\,\mathrm{V}`, `5\angle 53{,}13\degree`, `\begin{bmatrix}1&2\\3&4\end{bmatrix}\,\mathrm{V}` |
| `partes` | complexo: `[parte real, parte imaginária]`, em ponto flutuante, na unidade mostrada |
| `dimensao` | matriz: `[linhas, colunas]` |
| `tabela` | etapa 2, faixa: `{"linhas": n, "colunas": [...]}`. Cada coluna tem `titulo`, `titulo_latex`, `unidade` (a comum, ou vazia), `valores` (texto de cada linha) e `valores_latex`. A primeira coluna é a faixa de onde os valores vieram, quando é outra variável (`y := x^2` traz `x` e `y`); o título do resultado é o nome definido ou a expressão perguntada. O `tipo_valor` continua `matriz` (n×1), com `valor` em linhas |
| `mais_menos` | etapa 2, ±: `true` no vetor de dois valores do ±, para a tela mostrar "x = 2 e x = −3" |
| `valores_latex` | etapa 2, ±: o LaTeX de cada um dos dois valores |

No complexo, `valor` é o texto (`3 + 4i`, `5∠53,13°`) e `numero` fica vazio. Na matriz, `valor` é o texto em linhas
(`[1; 2 | 3; 4]`, com a unidade de cada elemento quando elas não são a mesma) e `unidade` é a unidade comum.

### 3.5 Faixas, ±, ∞, sistemas, estatística e elemento a elemento

- **Faixa:** `x := 0..10` vai de 1 em 1 (de −1 em −1 quando o fim é menor); `x := 0; 0,5..10` usa o segundo
  valor para o passo (passo = segundo − início, como nos programas de base). O último valor não passa do fim
  (`0; 0,3..1` dá 0, 0,3, 0,6 e 0,9). Vírgula ou ponto decimal; `…` é lido como `..`. Com unidade, o passo é
  obrigatório e as unidades combinam (`t := 0 [s]; 0,5 [s]..2 [s]`; o zero sem unidade serve para qualquer uma). Até
  100 000 valores. A faixa é um vetor coluna marcado como faixa. No LaTeX: `0\ldots 10` e `0;0{,}5\ldots 10` (a
  leitura aceita também `..`, `\dots`, `\cdots` e `…`). Dentro de uma chamada, a faixa com passo vai entre
  parênteses: `sum(i; (1; 3..9); i)`.
- **Conta com faixa:** vale valor a valor e dá outra faixa: `y := x^2`, `sin(x)`, `2^x`, `3 [m/s] * t`. Duas faixas
  do mesmo tamanho andam juntas (o k-ésimo com o k-ésimo); de tamanhos diferentes, ou faixa com vetor comum, dão erro
  claro. `se(x > 2; 1; 0)` com faixa é feito valor a valor, e o lado que não vale não é calculado
  (`se(x <> 0; 1/x; 0)` não divide por zero). `v_[i]` com `i` uma faixa dá a faixa dos elementos.
- **Elemento a elemento (regra):** as funções prontas de número (`sin`, `sqrt`, `exp`, `ln`, `round`...) valem
  elemento a elemento em vetor e matriz comuns também (`sin(v)`, `sqrt(M)`); os argumentos que são vetor têm o mesmo
  tamanho, e um número vale para todos (`round(v; 1)`). Exceções: `max`, `min`, `mdc`, `mmc` e `hypot` juntam todos
  os elementos (`max(v)` é o maior, e `max(0; [3 | 7 | 5])` dá 7). Com outro argumento e uma faixa ou um ±, elas valem valor a valor, como no gráfico: com `x := -1..3`,
  `max(0; x)` dá 0, 0, 1, 2 e 3, e `max(x)` sozinho continua o maior; `abs` de vetor comum continua dando erro (use `norma` ou `det`), e de faixa ou
  ± vale por elemento. Operadores: em faixa e ±, todos valem valor a valor; em vetor e matriz comuns continuam as
  regras da seção 3.3 (`*` é o produto de matrizes, `v^2` de vetor dá erro com a dica da faixa, `A^2` de matriz
  quadrada é a potência).
- **Σ e Π com faixa e vetor:** `sum(i; 1..10; i^2)`, `sum(x; v; x^2)` (o índice percorre os valores) e `sum(v)` (a
  soma dos elementos); o mesmo com `prod`. No LaTeX: `\sum_{i\in v}i^{2}` e `\sum v`.
- **±:** `a ± b` é o vetor `[a + b | a − b]`, e `±x` é `[x | −x]`. Vários ± na mesma conta andam juntos (o
  primeiro valor com todos os +). A conta seguinte com ele vale valor a valor (`x^2` dá os dois quadrados). No
  LaTeX, `\pm` (lê também `\mp`). O resultado traz `mais_menos: true` (seção 3.4).
- **∞:** `∞` (LaTeX `\infty`) só vale como limite: `sum(n; 1; ∞; 1 / n^2)` (de `−∞` ou de um inteiro até um
  inteiro ou `∞`), o mesmo no `prod`, e `integral(e^(-x); x; 0; ∞)` (o quad do mpmath). O Σ tenta primeiro o
  SymPy exato quando o termo é feito de soma, produto, potência e fatorial (Σ 1/n² = π²/6), e depois o `nsum` do
  mpmath, conferido com 15 algarismos a mais; a série que vai ao infinito ou não converge dá erro claro. Fora de um
  limite, `∞` dá erro. O `lim` aceita `∞` e `−∞` (seção 3.6).
- **Sistemas e raízes:** `resolverlin(A; b)` é o x de A·x = b, exato (com as unidades da inversa; `b` em linha
  vale como coluna; det = 0 dá erro). `resolver([x^2 + y^2 = 4 | x - y = 0]; [x | y]; [1 | 1])` resolve o sistema
  pelo `findroot` do mpmath; cada incógnita sai na unidade do seu chute, e um elemento sem `=` vale `= 0`. Só no
  primeiro argumento do `resolver` a matriz aceita equações (no LaTeX, `x+y=3` dentro do `bmatrix`).
  `raizes(p; x)` dá o vetor coluna das raízes do polinômio em `x` (com as repetidas): as reais em ordem, depois as
  complexas pela parte real e pela imaginária; exatas até o grau 4 quando a forma é curta, senão a 30 algarismos.
- **Estatística (`motor/mc_motor/estatistica.py`):** `media`, `mediana`, `moda`, `soma`, `desvio` e
  `variancia` (amostra, n − 1), `desviop` e `variancap` (população, n), `quartil(v; q)` (q de 0 a 4) e
  `percentil(v; p)` (p de 0 a 1, ou em `%`), pela interpolação linear entre os dados ordenados (tipo 7 de Hyndman e
  Fan, o mesmo do Estatística Livre), `correlacao(x; y)` (r de Pearson) e `regressao(x; y)`, que devolve
  `[inclinação | intercepto | r²]`. Os dados são todos os elementos dos argumentos (`media(v)`, `media(1; 2; 3)`),
  com a mesma unidade; a moda é o valor que mais se repete (no empate, o menor; sem repetição, erro), e
  valores iguais escritos de formas diferentes contam juntos. Contas exatas com racionais. Apelidos: `média`, `dp`, `var`, `correl` e outros (lista do agente).
- **Atribuir a um elemento:** `v_[2] := 5` e `M_[i; j] := x` são uma redefinição do vetor: o `v` de
  antes continua igual e o de depois tem o elemento trocado. Vetor ainda não definido nasce com zeros até o índice;
  índice fora da faixa faz o vetor (ou a matriz) crescer com zeros (vetor linha cresce para o lado). Cada elemento
  leva a sua unidade (o zero sem unidade combina com qualquer uma). O nome que já é um número ou uma função dá erro.
  No LaTeX: `v_{\left\lbrack 2\right\rbrack}:=5`.
- **Funções do usuário:** qualquer número de argumentos, com unidades, vetores e matrizes como argumento e
  resultado; uma função chama as definidas acima dela. Uma função que chama a si mesma dá erro ("recursão não vale").

### 3.6 O → simbólico e o lim

- **O operador:** `expressão ->` (no editor 2D, `\to`; a leitura também aceita `\rightarrow`, `\longrightarrow` e o
  sinal `→`), pela tecla `Ctrl+.`. O `=` continua numérico. Só no fim da fórmula, no lugar do `=`.
- **O que entra:** um nome definido acima entra com o valor (exato) e a unidade dele; um nome sem definição fica como
  símbolo (no `=`, o mesmo nome dá o aviso de sempre); uma definição que não deu número (`f := t^2 + 1` com `t` sem
  valor, que mostra o aviso) entra com a expressão dela; uma função do usuário entra com o corpo. A unidade entra
  como símbolo: `a := 2 [m]` e `a * x + 3 [m] ->` dão `(2 * x + 3) [m]`. `π`, `e`, `i` e `∞` são os de sempre.
- **Funções:** `simplificar(e)`, `expandir(e)` e `fatorar(e)` (no `=`, valem o próprio argumento);
  `derivada(e; x)` e o `d/dx` do 2D (`derivada(e; x; x)`) derivam em relação ao símbolo `x`, mesmo com `x` definido
  acima (o `=` dá o número no valor de `x`); `derivada(e; x; x0)` é a derivada no ponto; `integral(e; x)` é a
  integral indefinida (no 2D, `\int e\,\mathrm{d}x`, sem limites; a constante não aparece; com casos, como
  `x^n`, fica o caso geral); `integral(e; x; a; b)` é a definida; `lim(e; x; a)`; `sum` e `prod` com símbolos dão
  a forma fechada quando o SymPy a acha. As funções que só calculam com números (estatística, matriz, `resolver`)
  valem no `→` quando todos os nomes delas estão definidos acima. Comparação, lógico, `se` e texto dão
  erro claro no `→`. Faixa e `±` valem valor a valor (`x^2 →`), menos em `max`, `min`, `mdc`, `mmc` e `hypot`, que mandam usar o `=`.
- **Vetor e matriz:** valem no `→` elemento a elemento, com as regras do `=`: `+` e `−` entre
  matrizes do mesmo tamanho, número vezes matriz, produto de matrizes, produto escalar entre dois vetores da mesma
  forma, `×` vetorial, `M^T`, `M^-1` e potência inteira, índice (`v_[2]`), `transposta`, `inversa`, `det` e `traço`;
  as funções de um argumento (`sin`, `simplificar`, `expandir`, `fatorar`) e `derivada`, `integral` e `lim` valem
  em cada elemento. Matriz com número na soma, tamanhos que não combinam e matriz sem inversa dão erro claro. O
  resultado vem com `valor` no linear de matriz (`[2 * x; cos(x) | 3; e^x]`), `valor_latex` num `bmatrix` com as
  expressões (unidade depois de cada uma) e `dimensao` (`[2, 2]`); a matriz 1×1 vira o elemento.
- **→ numa definição:** `f := expr ->` (no 2D, `f:=expr\to`) e `f(x) := expr ->`. A seta fica no fim,
  depois da expressão, como na pergunta; sem ela, a definição é a de sempre. A região mostra a forma simbólica
  (`tipo` `definicao` ou `funcao`, `tipo_valor: simbolico`, `valor` e `valor_latex`) e o nome guarda essa forma:
  - quando a forma dá número com o que está acima (`k := 3` e `y := k^2 + 1 ->`), `f` vale o número no `=` de baixo;
  - quando tem nome sem valor (`f := (x + 1)^2 - 1 ->` com `x` livre), `f` guarda a expressão: vale no `→` de baixo,
    e o `=` avisa que é uma forma simbólica (sem aviso na própria região, que não falhou);
  - na função, os parâmetros ficam símbolos mesmo com o nome definido acima, e o corpo guardado já é a forma
    (`f(x) := derivada(x^3; x) ->` mostra `3 * x^2`, e `f(2) =` dá 12);
  - a derivada em relação a um `x` definido acima mostra a forma em `x` (`h := derivada(x^3; x) ->` com `x := 2`
    mostra `3 * x^2`), e o `h` guarda o número nesse `x` (12), como qualquer conta com os valores de cima.
  - `v_[2] := ... ->` (elemento) não vale. Erro no → deixa o nome com a expressão escrita (como a definição que
    falha), e a região de baixo recebe o aviso ou o erro dela.
- **lim:** `lim(e; x; a)`, no 2D `\lim_{x\to a} e` (o corpo vai até o fim do produto, como o Σ; à esquerda de um
  produto ganha parênteses na gravação). `a` pode ser `∞` ou `−∞`. No `→`, o SymPy dá o limite exato (`e` para
  `(1 + 1/n)^n`, `∞` quando vai ao infinito). No `=`, o valor numérico com unidade (`lim(3 [m/s] * t; t; 2 [s]) =`
  dá 6 m), quando existe: limite infinito, que oscila ou diferente pela esquerda e pela direita dá erro claro.
  Quando a expressão tem função que o SymPy não conhece, o `=` usa os dois lados com passo pequeno e extrapolação
  de Richardson (uns 20 algarismos).
- **Prazo e tamanho** (`motor/mc_motor/simbolico.py`): cada conta simbólica tem 8 s; passou, a região mostra
  "cálculo demorou demais" e as outras calculam. Expressão com mais de 500 partes ou resultado grande demais dão erro.
- **Resultado:** `tipo_valor: simbolico`; `valor` é o texto linear do resultado (`a + 3 * x^2`, `(2 * x + 3) [m]`) e
  `valor_latex` o LaTeX, com a unidade depois do valor, sem colchetes (`\left(2\cdot x+3\right)\,\mathrm{m}`).
  `numero`, `unidade` e `preciso` ficam vazios. O `tipo` da região é `pergunta`.

### 3.7 Texto como valor

- **Não é a região de texto** (seção 7). Aqui o texto é um valor dentro de uma fórmula: `t := "aço 1020"`.
  Uma região sem `:=`, `=` nem `→` continua escrita livre, mesmo com aspas.
- **No texto linear:** entre aspas retas, com `\"` para a aspa e `\\` para a barra; uma linha só, até 1000
  caracteres. Dentro das aspas nada é trocado (o `·` e o `≤` ficam como estão).
- **No LaTeX:** `\text{"aço 1020"}` (as aspas mostram que é texto e não um nome; `\text{e}` sem aspas continua sendo o
  "e" lógico). Dentro, os sinais especiais vão escapados: `\{ \} \$ \& \# \_ \%`, `\textbackslash{}`,
  `\textasciicircum{}`, `\textasciitilde{}` e `\textquotedbl{}` (a aspa). A leitura aceita também as aspas curvas
  `“…”` e as do TeX, `''…''`, que o editor 2D (MathLive) grava dentro do `\text`.
- **Funções** (`motor/mc_motor/textos.py`): `juntar(a; b; ...)` (só textos), `comprimento(t)`, `maiusculas(t)`,
  `minusculas(t)`, `trocar(t; de; para)` (todas as vezes), `texto(x; casas)` (número com a unidade, vírgula
  decimal; com casas, na notação fixa: `texto(2,5 [m]; 2)` é `"2,50 m"`) e `numero(t)` (só número, sinal e unidade
  entre colchetes: `numero("4,7 [kΩ]")`). Apelidos: `maiúsculas`, `minúsculas`, `número`, `concatenar`, `concat`,
  `tamanho`.
- **Comparação:** `==` (`≡`) e `<>` entre dois textos, dentro e fora do `se`. Texto com número, `<`, `>`, conta de
  número, função de número, vetor e matriz dão erro claro. Um `se` pode devolver texto.
- **Resultado:** `tipo_valor: texto`, `valor` é o texto (sem aspas) e `valor_latex` o `\text{"..."}`. Se `texto()` escreveu uma vírgula decimal nele, vem também
  `texto_com_ponto`, com os dois escritos com ponto, para a tela em inglês e em chinês. Comparar, contar, trocar e gravar usam sempre a vírgula.

## 4. Unidade

```
unidade := termo (("*" | "/") termo)*            esquerda para a direita: kg*m/s^2 = (kg*m)/(s^2)
termo   := fator ("^" expoente)?
fator   := nome | "(" unidade ")" | "1"
expoente:= "-"? número | "(" "-"? número ("/" número)? ")"
```

- Nomes da tabela de `motor/mc_motor/unidades.py`, com prefixos de p a T (µ ou u para micro). `°C` e `°F` só sozinhos
  (temperatura absoluta, regra T1); diferenças em `K`, `Δ°C`, `Δ°F`.
- Na unidade não há parênteses visíveis: a gravação põe só os que a conta precisa (`kg*m^2/(s^3*A)`).

## 5. Ida e volta com o editor 2D

O editor manda LaTeX; o motor lê para a mesma árvore do texto linear e escreve os dois. A gravação usa o texto
linear; a abertura devolve LaTeX ao editor. Garantias testadas (`motor/tests/test_ida_e_volta.py`,
`test_formato.py`): LaTeX → linear → LaTeX dá a mesma árvore; linear → LaTeX → linear dá o mesmo texto canônico;
árvores e folhas sorteadas com semente fixa; gravar duas vezes a mesma folha dá o mesmo texto.

## 6. Gráfico

```
::: grafico {id=g1 x=20 y=140 w=130 h=90}
titulo: Tensão de saída
variavel: R_2
de: 1 [kΩ]
ate: 10 [kΩ]
pontos: 101
curva: V_e * R_2 / (R_1 + R_2)
ponto: 4,7 [kΩ]; 3,84 [V]
unidade_x: kΩ
unidade_y: V
escala_x: linear
escala_y: linear
:::
```

- `curva:` (até 10) é uma expressão na `variavel`, que vai de `de` até `ate` em `pontos` pontos (2 a 2000; 101 se
  faltar), com o passo exato. Usa o que foi definido acima do gráfico na folha.
- `ponto: x; y` (até 500) desenha pontos soltos.
- `escala_x` e `escala_y`: `linear` ou `log`. `unidade_x` e `unidade_y`: a unidade dos eixos (sem elas, a do SI).
- Eixos: `x_min`, `x_max`, `y_min`, `y_max` são números na unidade do eixo (vírgula ou ponto);
  cada um que faltar fica automático. `rotulo_x` e `rotulo_y` trocam o nome do eixo (a unidade continua entre
  colchetes). `grade: nao` tira as linhas da grade e deixa só os tracinhos. `mesma_escala: sim` põe a mesma escala
  nos dois eixos quando os limites são automáticos (o círculo sai redondo); sem a chave, igualam as escalas o gráfico
  com `polar:` e o de curva paramétrica. `mesma_escala: nao` desliga também ali.
- Estilo: numa linha logo abaixo de uma `curva:`, vale para ela; abaixo de um `ponto:`, vale para os pontos.
  `cor: #c00000` (ou `azul`, `vermelho`, `verde`, `preto`, `laranja`, `roxo`, `cinza`), `traco: tracejado`
  (`continuo`, `tracejado`, `pontilhado`), `espessura: 2,5` (0,5 a 6), `marcador: quadrado` (`nenhum`, `circulo`,
  `quadrado`, `triangulo`). O painel do gráfico na janela escreve essas mesmas linhas.

- Legenda: `nome: texto` (até 80 caracteres) numa linha logo abaixo de uma `curva:` ou de um
  `ponto:` dá o nome da série; o motor o devolve no campo `legenda` da série, e a janela desenha a caixa da legenda
  quando há um nome ou mais (na tela, no PDF e na cópia como imagem).

```
curva: x^2
nome: Parábola
cor: vermelho
traco: tracejado
x_min: 0
x_max: 5
rotulo_y: Altura
grade: nao
```

- Chave desconhecida é guardada como veio. As linhas ficam como foram escritas.

### 6.1 Paramétrico, polar e por vetores

Além da `curva: y(x)`, o gráfico tem três tipos de traço. Todos aceitam o estilo e o `nome:` na linha
logo abaixo, e os limites, os rótulos, a grade, as escalas e as unidades dos eixos valem para todos. Até 10 traços,
somando os quatro tipos.

```
variavel: t
de: 0
ate: 2 * π
pontos: 73
curva: (2 * cos(t); 2 * sin(t))
nome: círculo
polar: 1 + cos(θ)
cor: vermelho
pontos: vx; vy
marcador: quadrado
```

- **Paramétrico:** `curva: (x(t); y(t))`, um parêntese que envolve tudo, com um `;` no meio (fora de outros
  parênteses e colchetes). `t` é a `variavel`, de `de` até `ate`, em `pontos` pontos, sempre com o passo linear (a
  escala log do eixo x só muda o espaçamento da curva y(x)). `(t + 1) * (t - 1)` continua sendo uma curva y(x).
- **Polar:** `polar: r(θ)`, com x = r·cos θ e y = r·sin θ. O ângulo é a `variavel` (sem ela, `θ`); sem `de` e `ate`,
  uma volta inteira, com 361 pontos se `pontos` faltar. Número sem unidade em `de` e `ate` conta na unidade de
  ângulo da folha (ou da região), `angulo: grau` (de fábrica) ou `radiano`; com unidade (`90°`, `[°]`, `[rad]`), já
  vem convertido. **π como radiano**: se o `de` ou o `ate` usa o π (`π` ou `pi`,
  na própria expressão ou na definição de um nome dela, como `a := π / 2` e `ate: 2 * a`), os dois números sem
  unidade contam em radiano, qualquer que seja a unidade de ângulo da folha: `de: 0` e `ate: 2 * π` dão a volta
  inteira. Um `π` redefinido na folha é um nome como outro. `r` pode ter unidade, e os dois eixos ficam com ela. Com polar, o motor manda `mesma_escala: true`
  e a janela iguala a escala dos eixos quando os limites são automáticos (o círculo sai redondo).
- **Por vetores:** `pontos: vx; vy`, dois vetores (linha ou coluna), faixas (seção 3.5) ou contas com faixa
  (`pontos: x; x^2`), do mesmo tamanho. Cada elemento pode ter unidade, que tem de ser a mesma no eixo. Saem como
  pontos (marcador círculo); com `traco:` logo abaixo, os pontos se ligam por uma linha. `pontos: 101`, com um número
  só, continua sendo o número de pontos das curvas.
- **Função de faixa:** `variavel: x` sem `de` e `ate`, com `x` definido acima como faixa (`x := 0; 0,5..10`) ou
  vetor: os pontos da `curva` (e do paramétrico e do polar) são os valores dela. No polar, os números da faixa
  contam na unidade de ângulo da folha, ou em radiano se a faixa usa o π (`θ := 0; π / 2..2 * π`); a faixa escrita com unidade (`θ := 0 [°]; 10 [°]..360 [°]`, `90°`, `[rad]`,
  ela mesma ou nos nomes de que é feita) já vem convertida (falta 1.0). Uma curva cuja conta dá um vetor (`curva: y` com `y` faixa) avisa para usar
  `pontos: x; y`.
- **Uma variável por traço** (falta 1.0): com duas linhas `variavel:` ou mais no bloco, a que vem logo abaixo de uma
  `curva`, de um `polar` ou de uma `curva3d` (no meio do estilo dela, se houver) vale só para esse traço, e os `de` e
  `ate` logo abaixo dela também. Sem `de` e `ate` próprios, o traço usa os do gráfico; o polar, uma volta inteira (ou a
  faixa). Com **uma** linha `variavel:` só, ela vale para o gráfico todo, esteja onde estiver: os arquivos de antes
  continuam iguais. Abaixo da `superficie` e dos `pontos: vx; vy`, a `variavel` é sempre a do gráfico. No painel, cada
  traço tem o campo "variável" (vazio: a do gráfico).

```
variavel: x
de: 0
ate: 5
curva: x^2
polar: 1 + cos(θ)
variavel: θ
curva: (cos(t); sin(t))
variavel: t
de: 0
ate: π
```

- **Ordem do estilo:** o painel e o motor contam os traços na ordem em que aparecem (`curva`, `polar` e `pontos` com
  `;`); o estilo dos `ponto:` soltos continua à parte.
- **No resultado:** cada série traz `tipo` (`funcao`, `parametrica`, `polar`, `vetores` ou `pontos`). O nome do eixo
  x é a `variavel` quando há curva y(x); só com vetores, a expressão de `vx`; senão, `x`.

### 6.2 Gráfico 3D

Uma superfície `z(x; y)` em malha e, se quiser, curvas 3D paramétricas, no mesmo bloco `grafico`. O 3D não se
mistura com os traços 2D (`curva`, `polar`, `pontos: vx; vy`, `ponto`): o motor explica o erro.

```
titulo: Paraboloide
superficie: x^2 + y^2
nome: tigela
variavel: x
de: -2 [m]
ate: 2 [m]
variavel_y: y
de_y: -2 [m]
ate_y: 2 [m]
malha: 41; 21
unidade_z: m^2
rotulo_z: Altura
curva3d: (cos(t) [m]; sin(t) [m]; 1 [m^2])
cor: vermelho
variavel_t: t
de_t: 0
ate_t: 2 * π
vista: -60; 40
z_max: 6
```

- **Superfície:** `superficie: z(x; y)` (uma por gráfico). O eixo x é a `variavel`, de `de` até `ate`; o eixo y é a
  `variavel_y`, de `de_y` até `ate_y`; as duas variáveis têm de ser diferentes. Os pontos seguem o passo exato.
- **Malha:** `malha: n` (o mesmo nas duas direções) ou `malha: nx; ny`, de 2 a 80 em cada uma (31 se faltar). Até
  80 × 80 contas cabem no prazo de sempre de uma região.
- **Curva 3D:** `curva3d: (x(t); y(t); z(t))`, três expressões num parêntese que envolve tudo. O parâmetro é a
  `variavel_t`, de `de_t` até `ate_t`; sem eles e sem superfície, valem `variavel`, `de` e `ate`. O número de pontos
  é o `pontos` (101 se faltar). Até 10 traços, somando a superfície e as curvas.
- **Eixos:** `unidade_x`, `unidade_y` e `unidade_z`, e `rotulo_x`, `rotulo_y` e `rotulo_z`, como no 2D; sem a
  unidade, a do SI. `titulo` e `grade: nao` valem.
- **Corte na altura:** `z_min` e `z_max` (números na unidade do eixo z, vírgula ou ponto; cada um sozinho vale)
  cortam a superfície e as curvas 3D: o que passa fica de fora, com o corte reto no meio da face, e a caixa e a barra
  de cores vão de `z_min` a `z_max`. `z_min` tem de ser menor que `z_max`. O motor manda a malha inteira; quem corta é
  a janela.
- **Limites de x e y:** `x_min`, `x_max`, `y_min` e `y_max` (os mesmos do 2D) também valem no 3D, do mesmo jeito:
  cortam a superfície e as curvas 3D (reto no meio da face), e a caixa e os números dos eixos vão até eles. A malha
  continua de `de` a `ate` (e de `de_y` a `ate_y`): um limite fora do domínio só deixa espaço vazio na caixa. Cada
  um sozinho vale, e o mínimo tem de ser menor que o máximo. A altura automática (a caixa no z e a barra de cores) conta só o que
  sobra dentro dos limites de x e y (falta 1.0).
- **Escala:** `escala_x`, `escala_y` e `escala_z`, `linear` (de fábrica) ou `log`. Com `escala_x: log` (ou
  `escala_y`), a malha da superfície segue o passo no logaritmo, e `de` e `ate` (ou `de_y` e `ate_y`) têm de ser
  maiores que zero. Num eixo log, um valor menor ou igual a zero dá erro claro, com o ponto (`escala logarítmica no
  eixo z: a superfície em (0; 0) dá z = 0; ...`); com um `x_min`, `y_min` ou `z_min` maior que zero no eixo, o valor
  abaixo dele é corte, não erro. `z_min`, `z_max` e `escala_z` num gráfico 2D dão erro.
- **Estilo:** `nome:` logo abaixo da `superficie` ou da `curva3d` (legenda); `cor:` e `espessura:` logo abaixo da
  `curva3d`. A superfície se pinta pela altura, numa escala de cor própria, com a barra de cores ao lado. A parte
  da curva 3D que fica atrás da superfície não aparece (a janela confere a profundidade de cada pedacinho dela).
- **Vista:** `vista: azimute; elevação`, em graus (de fábrica, `35; 25`). O azimute dá a volta (370 vira 10); a
  elevação vai de −90 a 90. Ao girar com o mouse, a janela reescreve esta linha.
- **No resultado:** `tres_d: true`, `superficie` (`x` com nx valores, `y` com ny, `z[j][i] = z(x_i; y_j)`, `null`
  onde a conta falhou), `curvas3d` (cada uma com `x`, `y`, `z` e o estilo), `unidade_z`, `nome_y`, `rotulo_z` e
  `vista: [azimute, elevação]`, `escala_x`, `escala_y` e `escala_z`, e `x_min` a `z_max` quando escritos; `series`
  vem vazio.
- **Legenda:** com um `nome:` ou mais, a janela desenha a caixa da legenda do 2D no canto que menos cobre a
  superfície, as curvas e os números dos eixos.

## 7. Texto formatado

Markdown pequeno, com atributos entre chaves para o que o Markdown não tem. Uma linha é um parágrafo.

| Escrita | Efeito |
|---|---|
| `# Título`, `## Subtítulo`, `### Título 3` | títulos de nível 1, 2 e 3 (o nível 3 entrou com a) |
| `- item`, `1. item` | lista e lista numerada (linhas seguidas formam a lista) |
| `**negrito**`, `*itálico*` | negrito e itálico (podem se cruzar: `**a *b* c**`) |
| `[texto]{sublinhado cor=#c00000 fonte=serif tamanho=14}` | sublinhado, cor (hexadecimal), fonte (lista fechada) e tamanho em pt (6 a 72) |
| `... {alinhar=centro}` no fim da linha | alinhamento: `esquerda`, `centro`, `direita`, `justificado` |
| `\*`, `\[`, `\]`, `\{`, `\}`, `\\` | o sinal em si |
| `[LaTeX]{formula}` | fórmula em linha dentro do parágrafo (abaixo) |

Fontes aceitas: serif, sans-serif, monospace, Times New Roman, Arial, Courier New, Segoe UI, Georgia, Verdana,
Cambria, Calibri. Atributo fora da lista é descartado. A gravação é canônica (`web/src/folha/texto.ts`).

### 7.1 Fórmula em linha (falta para a 1.0)

`[LaTeX]{formula}` é uma fórmula pequena dentro do texto. O de dentro é o LaTeX do editor, com os escapes da
marcação (`\` antes de `\`, `*`, `[`, `]`, `{` e `}`); nenhum estilo vale para ela. Exemplo:

```
::: texto {id=t1 x=20 y=40 w=150 h=10}
Com [b:=2\\cdot a]{formula} o dobro dá [b=]{formula}, e **R$ 10** fica texto.
:::
```

- Ela calcula como as outras e mostra o resultado depois dela (pode ser só a pergunta, `b =`). O que ela define vale
  para baixo.
- **Ordem:** todas as fórmulas de um texto ficam na posição dele (página, x e y), na ordem em que aparecem no texto,
  cada uma 0,001 mm à direita da anterior: calculam logo antes de qualquer região que comece à direita do texto na
  mesma altura, e depois das de cima e das da esquerda (a ordem da folha, seção 2).
- **Id:** `<id do texto>~f<k>`, com k a partir de 1 (`t1~f2` é a segunda fórmula de `t1`). Só existe no pedido e nos
  resultados; não vai para o arquivo.
- LaTeX que vem colado de fora perde os comandos de endereço, de HTML e de estilo (`\href`, `\url`, `\html...`,
  `\class`, `\cssId`, `\style`, `\includegraphics`, `\data`), e fica com até 2000 sinais.
- Tela, PDF e impressão mostram a fórmula em 2D; a cópia como imagem também (MathJax, no tamanho da letra).
- Leitura: `web/src/folha/texto.ts` (tela) e `motor/mc_motor/texto_formulas.py` (motor, cálculo do arquivo).

## 8. Imagem

```
::: imagem {id=r7 x=20 y=60 w=80 h=50 legenda="Figura 1: circuito" anexo=a_r7}
:::

::: anexo {id=a_r7 tipo=png}
iVBORw0KGgoAAAANSUhEUgAA...
:::
```

- `tipo`: `png`, `jpeg` ou `svg`, conferido pela assinatura do arquivo (não pelo nome); até 5 MB.
- SVG é desenhado como imagem e nunca entra na página; SVG com script, evento, `foreignObject` ou entidade é recusado.
- Nada de endereço de fora: só imagem embutida. Uma imagem recusada não entra no arquivo.

## 9. Seção recolhível

```
::: secao {id=s1 x=15 y=40 w=180 h=7 fechada=sim trancada=sim}
Dados do circuito
:::

::: formula {id=b2 x=15 y=50 w=40 h=10 secao=s1}
V := 12 [V]
:::
```

- O bloco `secao` é a linha do título: `x`, `y`, `w` e `h` são os dela. O título fica no conteúdo, numa linha só
  (até 200 caracteres; espaços repetidos viram um).
- `fechada=sim`: a seção está recolhida na tela. `trancada=sim`: o que está dentro não se edita, não se move e não se
  apaga. Sem o atributo, vale aberta e destrancada.
- Cada região de dentro leva o atributo `secao=<id da seção>` e guarda a posição que tem com a seção **aberta**. Com
  a seção fechada, as regiões de baixo já estão gravadas na posição subida, e podem ficar por cima do lugar do
  conteúdo.
- **Ordem de cálculo e de gravação:** vale para a linha da seção e para as regiões soltas; o conteúdo da seção
  entra no lugar da linha dela, na ordem da própria posição. Assim a seção fechada calcula igual à aberta, e o que vem
  abaixo usa as variáveis de dentro. Na gravação, os blocos de dentro vêm logo depois do bloco `secao`.
- Região com `secao=` de uma seção que não existe vale como solta. Seção dentro de seção não há (o atributo `secao`
  num bloco `secao` é descartado).
- O motor lê, escreve e calcula o conteúdo da seção fechada. Implementação: `ordem_com_secoes` em
  `motor/mc_motor/calculo.py`; leitura e escrita em `formato.py`.

## 10. Cabeçalho e rodapé da página (o arquivo; a tela é)

Chaves do cabeçalho do arquivo, todas opcionais. **Sem a chave, vale o modelo de fábrica**, então uma folha de
fábrica não ganha linha nenhuma (e as folhas antigas abrem iguais). Só se grava o que difere da fábrica.

| Chave | Valores | De fábrica |
|---|---|---|
| `autor` | texto de uma linha (até 200 caracteres), que o usuário preenche | vazio (não gravado); o programa nunca deduz o autor |
| `cabecalho_rodape` | `sim`, `nao`: liga ou desliga o cabeçalho e o rodapé | `sim` |
| `primeira_diferente` | `sim`, `nao`: a primeira página usa as partes `primeira_...` | `nao` |
| `cabecalho_esquerda`, `cabecalho_centro`, `cabecalho_direita` | as três partes do cabeçalho | `{titulo}`, vazio, `{data}` |
| `rodape_esquerda`, `rodape_centro`, `rodape_direita` | as três partes do rodapé | vazio, `página {pagina} de {paginas}`, vazio |
| `primeira_cabecalho_esquerda` ... `primeira_rodape_direita` | as seis partes da primeira página, quando ela é diferente | as mesmas da fábrica de cima |
| `logo` | o `id` do bloco `anexo` da imagem (a gravação usa `logo_cabecalho`) | sem logo |
| `logo_lugar` | `esquerda`, `centro`, `direita`: onde o logo fica no cabeçalho | `esquerda` |

- **Cada parte** é um texto de uma linha (a quebra de linha vira espaço), até 300 caracteres, com a formatação
  do mesmo Markdown pequeno do bloco de texto (seção 7): `**negrito**`, `*itálico*`,
  `[texto]{sublinhado cor=#c00000 tamanho=9}`. A parte vazia que a fábrica preenche é gravada `chave:`.
- **Campos**, trocados pela tela ao desenhar cada página: `{titulo}` (o título da folha), `{arquivo}` (o nome do
  arquivo), `{data}` (a data do dia, dd/mm/aaaa), `{pagina}`, `{paginas}` (o total) e `{autor}`. Campo
  desconhecido fica como está; `\{` é a chave escrita. O motor tem a mesma troca em `formato.preencher_campos`.
- **Logo:** PNG, JPEG ou SVG embutido num bloco `anexo` (como as imagens, seção 8), conferido pela assinatura, até
  256 KB. Imagem inválida, grande demais ou endereço de fora não entram.

```
mc-livre 1
titulo: Viga V1
papel: A4 retrato
criado_por: professor
autor: Pessoa Fictícia
cabecalho_direita:
logo: logo_cabecalho
logo_lugar: direita
primeira_cabecalho_centro: **Memorial de cálculo** {titulo}
primeira_diferente: sim

::: anexo {id=logo_cabecalho tipo=png}
iVBORw0KGgo...
:::
```

- **Na folha da janela** (pedidos `abrir` e `salvar` do `servir`): `autor` (texto, `""` de fábrica) e
  `cabecalho_rodape`, sempre completo ao abrir:
  `{"ligado": true, "primeira_diferente": false, "cabecalho": {"esquerda", "centro", "direita"}, "rodape": {...},
  "primeira": {"cabecalho": {...}, "rodape": {...}}, "logo": null ou "data:image/png;base64,...",
  "logo_lugar": "esquerda"}`. Ao salvar, uma folha sem `cabecalho_rodape` grava as chaves que vierem em
  `cabecalho_extra` como estão; com ele, o dicionário vale. Implementação: `motor/mc_motor/formato.py`.
