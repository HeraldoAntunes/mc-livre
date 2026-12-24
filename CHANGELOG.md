# Histórico de versões

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e numeração em
[Versionamento Semântico](https://semver.org/lang/pt-BR/). Escrito para quem usa o programa.

## [1.0.0] · pré-lançamento

### Adicionado
- **Modelos prontos**, no menu Arquivo: circuito RC, viga biapoiada e medidas de laboratório, com dados inventados.
- **Coordenadas no gráfico**: passe o mouse para ler o x e o y dos pontos da curva, com a unidade.
- **O gráfico diz por que um pedaço ficou vazio**: de onde até onde a conta não tem valor, e a causa quando ela é certa. Diz também quando a curva está fora do quadro.
- **Mensagens no PDF e na impressão**, em Arquivo → Configurar página: todas, só as importantes ou nenhuma. Sem mensagens,
  o programa diz antes quantos erros e resultados não conferidos vão sair sem marca. A tela mostra sempre tudo.
- Conferência de derivadas e integrais por duas vias, com o contrato na Ajuda e no README. A folha,
  o PDF, a cópia como imagem e o agente mantêm a indicação de confiança junto do valor.
- **Três estilos de interface**, em Exibir → Estilo da interface: **Clássica** (a de sempre) e **Profissional**
  (nome do arquivo e estado do documento à vista: Salvo, Alterações pendentes, Calculando ou Erro; barra com grupos,
  PDF e Modo aula; menu Calcular; alinhar num submenu; paleta em abas). Instalação nova abre na Profissional; quem
  já usava o programa continua na Clássica. Os comandos e os atalhos são os mesmos nos dois.
- **Modo aula**, que substitui o modo projetor: volta exatamente ao ponto de onde saiu, anda pelas seções da folha e
  mostra a substituição dos valores seção por seção, sem mexer no arquivo nem no Desfazer. `Esc` sai.
- Menus pelo teclado: setas, `Enter` e `Esc` (o foco volta para onde estava).

- **Tabela de dados**, em Inserir: cole as células do Excel ou abra um CSV, e cada coluna vira um vetor com nome e unidade (ou tudo vira uma matriz). Número de leitura
  duvidosa vira pergunta, e o que não é número é recusado com a linha. Coluna comprida aparece resumida na folha.
- **Ajuste de curva**: reta, parábola e exponencial, com os coeficientes, o R² e os pontos no gráfico, no quadro Tabela de dados ou pelas funções `ajusteparabola` e
  `ajusteexp` (a reta continua na `regressao`).
- **Campos para o aluno**, em Inserir: uma definição vira um valor para preencher ou uma lista de opções, e Trancar tudo, menos os campos, protege o resto da folha de
  mudança sem querer. Não é segurança de prova: não há senha.
- **Isolar uma letra**: `isolar(F = m·a; a) →` mostra `a = F/m`, se `m ≠ 0`. Dá todas as soluções, inclusive as famílias de ângulos.
- **`isolar` em sistemas lineares**, com duas ou três letras: `isolar([x + y = S | x - y = D]; [x | y]) →`. Mostra a condição do determinante e recusa o que não é linear.
- **Selo de conferido em mais contas**, como a integral de `sen(x)` de 0 a π e a derivada em letras de `x³·sen(x)`.
- A resposta em letras usa o nome de função escrito na conta: `sen` continua `sen`, e `tg` continua `tg`.
- A tabela de `f(x) =`, com `x` uma faixa, traz também a coluna de `x`.
- A curva paramétrica já vem com a mesma escala nos dois eixos: o círculo sai redondo. A caixa ficou no começo do painel do gráfico.
- **Porcentagem sem colchetes**: `8%` vale 0,08, e `1250·(1 + 8%)` dá 1350. `200 + 8%` é a soma, 200,08; a Ajuda mostra como se escreve o aumento. `8 [%]` continua valendo.

- **Hectare**, `[ha]`, e **°C dentro de unidade composta**, como no livro: `4,186 [J/(g·°C)]`, `[W/(m²·°C)]`, `[1/°C]`.
- `[rpm]` continua sem existir, e a mensagem mostra as duas saídas: `(1750*2*π/60) [rad/s]` ou `(1750/60) [Hz]`.

### Alterado
- **Ver se há versão nova**, no Sobre, abre a página de downloads no navegador. O programa não baixa nem instala nada sozinho: baixe o zip de instalar e instale por cima; os memoriais ficam.
- O `=` digitado dentro do expoente ou da fração, e `10:2`, ganharam mensagem com o que fazer.
- **Folha em cadeia muito mais rápida** quando a conta de baixo repete a de cima várias vezes: numa folha de teste, de 45 s para 1 s de processador, com os mesmos algarismos.
  Vetor montado elemento a elemento, com 60: de 12 s para 2,5 s. Cadeia de 80 raízes: de 6,6 s para 2,3 s.
- **As mensagens de erro ensinam**, com um exemplo curto: separar os argumentos com `;`, pôr a unidade entre colchetes, escrever a potência com `^` e o nome certo
  da função. `3 kg` responde "A unidade leva colchetes: 3 [kg]".
- O colchete da matriz com frações cobre a fração de cima e a de baixo.

### Corrigido
- O `=` digitado logo depois de um expoente, de uma fração ou de uma raiz com um termo só vale para a conta toda: `2^3 =`, `1/2 =` e `e^2 =` respondem sem a seta → do teclado. O mesmo vale para `<`, `>`, `->` e para o `;`, como em `lim(sen(x)/x; x; 0) =`. Com conta dentro, como em `2^3+1 =` digitado sem a seta, o programa recusa e lembra a seta.
- A derivada com `=` de polinômio com constantes irracionais, como `derivada(cos(40°)*x^3 + sin(40°)*x^2 + tan(35°)*x + 3; x; 2)`, responde na hora: passava do tempo. A derivada segunda aceita ângulo em graus e constante como `sqrt(3)` guardada num nome: era recusada.
- Tabela de dados: num computador lento, o quadro aberto antes de as unidades carregarem aceitava unidade que não existe (`rpm`). Agora ele espera, e diz se não conseguiu carregá-las.
- **Gráfico de integral que não existe em parte do intervalo**: a curva de `integral(1/(x+t); x; 0; 1)` mostrava um número em cada ponto de `t` de −1 a 0, onde a área não tem fim. Agora o trecho fica vazio,
  com o motivo escrito nele. O `=` já recusava, e passou a dizer em que ponto a expressão cresce sem limite.
  Vale para o denominador que se anula em qualquer lugar do intervalo, dentro de módulo, de `se` ou de função da folha: o programa prova que não há polo antes de desenhar o número.
- **Integral dupla** de polinômio, como `integral(integral(x*y; y; 0; 1); x; 0; 1)`, levava de 7 a 10 s ou passava do prazo. Agora leva perto de 1 s. Com `exp`, `sen` ou fração, também responde mais.
- Integral num trecho que atravessa muitas potências de 10, como a de `1/x²` a partir de 5·10⁻⁶⁰, era recusada e agora responde.
- **A seta confere a fórmula em todo o intervalo.** `integral(1/(x+b); x; 0; 1) →` mostrava a fórmula sem dizer que ela não vale com `b` entre −1 e 0. Agora a condição sai ao lado:
  `b + x ≠ 0 para x de 0 a 1`. Vale para divisão, raiz e `ln`, na integral e no somatório. Se a fórmula não bate com a conta direta em valores sorteados, a linha recusa.
- **Guardar com a seta não sabe menos que mostrar.** `P(a; b) := integral(1/x²; x; a; b) →` e `v := P(-1; 1) →`: `v =` dava −2, sem aviso, e a integral não existe. Se a conta direta recusa,
  o nome fica sem número, e a linha diz por quê. `integral(sin(x)/x; x; 0; ∞) →` continua valendo π/2, agora com uma segunda conta de prova.
- O gráfico de função guardada com a seta, com integral ou soma, voltou a ser rápido: usa a fórmula já conferida, só onde a condição vale.
- **Séries de Fourier** e outras com seno, cosseno, `(−1)^k` ou `mod`: a soma parava nos termos nulos. `sum(k; 1; ∞; sin(k·π/2)/k)` dava 0,802, e o certo é π/4; a rc.23 recusava
  `(1−cos(k·π))/k²`. Agora saem provadas, com qualquer ângulo. Série em que o termo não vai a zero, como `(−1)^k`, recusa; antes dava −0,5, com aviso.
- **Série até ∞ e o último algarismo**: `sum(k; -∞; ∞; k²/3^abs(k))` vale 3, mas guardava 2,9999999999999999, e `s == 3` dava 0, sem aviso. A série com `|k|` ou com fatorial agora sai
  exata quando há forma fechada. As outras levam o próprio erro até o fim da folha: se a diferença, a divisão ou a comparação cai dentro dele, a linha recusa.
- **Sinal de menos no meio da conta**: na fórmula em texto (arquivo `.mcl` escrito à mão e agente de IA), `2^-1/4` dava 0,8409, como se fosse `2^(-1/4)`; o certo é 0,125. No texto e na
  tela, com `÷`, `6 ÷ −2 ÷ 3` dava −9; o certo é −1.
- **Série que diverge**: `sum(k; 1; ∞; (1+(-1)^k)/k)`, `mod(k; 3)/k` e outras de termo que oscila davam um número, com aviso de aproximação. Agora recusam. As que convergem, como
  `|sen(k·π/2)|/k²`, saem certas, e a geométrica com `exp`, como `exp(-k/5)`, sai provada, sem aviso.
- **`mod`, `floor`, `ceil`, `trunc`, `div` e `round` de número muito grande**: com raiz, π ou exponencial acima de 10⁴², davam um número errado, sem aviso. `mod(exp(100); 2)` vale 0,7737, e dava
  173496616300. Agora a conta usa os algarismos que a parte inteira pedir.
- **Integral, raiz, derivada e série que dão um número exato**: com `u` a integral de `3x²` de 0 a 2, `u`, `u == 8`, `u < 8`, `floor(u)`, `ceil(u)`, `mod(u; 8)` e `1/(u-8)` agora partem todos de
  8 exato e não se contradizem. Se há prova, não há aviso; sem ela, a linha diz que os dois valores coincidem em todos os algarismos conferidos.
- **Diferença muito pequena entre uma integral ou raiz e um número exato**: com `u` a integral de `9x² + 3·10⁻³⁵` de 0 a 1, `u-3` saía certo, mas `sign(u-3)`, `max(u-3; 0)` e `floor(3-u)` davam 0, sem
  aviso, e `1/(u-3)` dizia divisão por zero. Agora todos usam a mesma diferença.
- **Integral com a seta do módulo de um seno**: por mais de um período, só o primeiro contava, sem aviso. `integral(abs(sin(x)); x; 0; 4·π) →` dava 4, e o certo é 8. O mesmo com `max(sin(x); 0)`,
  `sign(sin(x))` e parecidas. Agora sai a soma dos períodos, conferida por outra conta; o que não se confere é recusado.
- **Integral dupla entre duas curvas que se encontram**, como x de `y²` a `y`: dava "não consegui calcular (ValueError)". Agora responde.
- **Espaço antes do igual**: digitar `3 [m] =`, com o espaço, derrubava o motor, e a folha inteira parava de calcular e de salvar. Agora responde. E uma fórmula que o programa não entende não
  atinge mais as outras.
- **Uma conta com a seta que passa do tempo não leva as outras junto**: as contas com `→` de baixo saíam todas com "cálculo demorou demais", até `derivada(x^3; x) →`. Agora só a demorada é recusada.
- **Letra grega como primeira palavra da fórmula**: `theta: 60°` ficava escrito em letras, e o `cos(θ)` de baixo dizia que θ não estava definido. Agora vira θ, como no resto da fórmula.
- **Campo do aluno**: `250 [g]` escrito num campo em kg era calculado como 250 kg, sem aviso. Agora a conta usa o que o campo mostra: outra unidade dá aviso, e a conta espera a correção.
- **Desfazer e Refazer** com o cursor na fórmula ou no texto mudam a tela junto com a conta; antes, a tela mostrava uma fórmula e o cálculo usava outra. `x == 3` escrito com espaços funciona, e `Ctrl+.` também depois de um `=` com espaço.
- **Aviso de coincidência nas funções de lista e de matriz**: quando um valor só coincide com um número exato, sem prova de igualdade, `desvio`, `moda`, `mediana`, `correlacao`, `det`, `raizes` e as outras agora avisam, como `max` e a subtração já faziam.
- **Fórmula dentro de um texto**: o clique nela, com o texto aberto, volta a abrir o quadro para mudar. E `1.234,5` escrito ali aparece como 1234,5, igual à fórmula comum; antes, a tela e o papel mostravam 1,234,5.
- **Milhar com espaço**: `12 500 [N]` valia 12 vezes 500, sem aviso. Agora vale 12500, a escrita do Inmetro, na fórmula, no texto, no gráfico e na tabela colada. `2 3` é recusado, com as duas leituras.
- **Números na escrita brasileira, em todo lugar.** `1.234,56` e `1.234.567` são lidos com o milhar. `1.000` é recusado, e a linha mostra as duas leituras: `1000` (mil) ou `1,000` (um); antes valia 1, sem aviso.
  `1,234.56` é recusado, com a sugestão `1234,56`. O ponto que só pode ser decimal, como em `2.5`, continua aceito e aparece com vírgula. Resultados, gráficos e mensagens saem sempre com vírgula e sem ponto de milhar.
- **Integral de função por partes** (`se`, módulo, máximo, mínimo): onda quadrada, PWM, triangular, carga em degraus e curva de carga saem exatas, em décimos de segundo. Antes levavam de 4 a 10 segundos, e algumas eram
  recusadas por tempo, como o valor médio de um retificador.
- **Função da folha dentro da integral**: o coeficiente de Fourier de uma onda quadrada, o valor eficaz com harmônicos e o de meia onda com `max`, com `v(t)` definida acima, passavam do tempo ou levavam
  de 3 a 8 segundos. Agora respondem, quase sempre em menos de 1. E `1/(t-1)` dentro de um `se` é recusado na hora, com o ponto em que a expressão cresce sem limite.
- **Máximos e mínimos com o `resolver`**: `resolver(derivada(A(x); x; x) = 0; x; 0,06)`, com A(x) = x·(0,3 − 2x), era recusado, e com 0,5 no lugar de 0,3 respondia. Agora responde com qualquer número,
  com unidade e com a derivada guardada numa função. O `= 0` sem unidade vale para qualquer unidade.
- **Comprimento de arco e integral com a derivada dentro**: `integral(sqrt(1+derivada(f(x); x; x)^2); x; 0; 4)`, com f(x) = x^1,5, era recusada, e as outras levavam de 2 a 9 segundos. Agora saem em décimos.
- **Integral dupla polar**: `integral(integral(r*e^(-r^2); r; 0; 1); θ; 0; 2*π)` tinha ficado três vezes mais lenta e passava do tempo. A parte que não depende da variável de fora agora se calcula uma vez só.
- **Derivada que vale zero no ponto**: `derivada(ln(x)^2; x; 1)`, `derivada(x*ln(x); x; e^-1)` e parecidas eram recusadas. Agora dão 0, provado pela expressão; a derivada pequena de verdade, como 10⁻⁴⁵,
  continua com o valor dela. `derivada(x^x; x; 1)` responde 1, em vez de passar do tempo.
- **Prazos**: a integral e a derivada têm até 25 segundos de processador (eram 10 de relógio), cada conta, até 35 (eram 15), e a folha, até 90 (eram 60). Com o computador ocupado, uma conta que costuma
  responder deixa de sair "tempo esgotado".
- **Integral com raiz que zera na ponta**: `integral(sqrt(0,3^2 - x^2); x; 0; 0,3)` era recusada, e com 0,5 no lugar de 0,3 respondia. Agora responde com qualquer raio.
- **Derivada segunda com `=`**: `derivada(derivada(x^3; x; x); x; 2)` dizia que a derivada não convergia ou não existia. Agora dá 12, também com unidade e com função da folha.
- **`5*10^-1 [%]` em texto**: o `%` e o `°` iam para o expoente, sem aviso. Agora a linha recusa e mostra as duas escritas. Arquivo já gravado continua com a leitura de antes.
- **Tabela colada com `%` ou unidade em cada número** (`1,5%`, `1,5 V`): a coluna era partida na vírgula. Agora o número fica inteiro, e a unidade vai para a coluna.
- **Integral que vale zero**: `integral(sin(2*π*t); t; 0; 1)` e outras de seno num período inteiro eram recusadas. Agora dão 0, com prova.
- **Função da folha com a seta**: `g(x) := integral(x*t; t; 0; 1)` e `derivada(g(t); t) →` dava 0, sem aviso, porque a letra de dentro se confundia com a de fora. Agora dá 1/2.
- **Saldo final de um financiamento** com a taxa mensal tirada da anual, `(1 + 12%)^(1/12) - 1`, passava do tempo. Agora dá 0 na hora, com 12, 24 ou 360 parcelas.
- **Unidade que não existe**: `[M]` mandava usar metro, `[G]`, grama, e `[Nm]`, nanômetro. Agora a mensagem aponta `[mol/L]`, `[T]` e `[N*m]`, e ensina também `[pol]`, `[tf]`, `[mca]`, `[cP]`, `[m²]` e outras.
- **Derivada de uma integral por partes**, como a velocidade a partir da posição ou a carga a partir do cortante, responde com o valor da própria função no ponto.
- **A letra e sem engano**: `2E-3` é sempre potência de 10, também numa folha que define `E` ou `e`. Quando há dúvida, como em `2e+1`, a linha diz como leu e como se escreve a outra. `2e + 1` em texto dava 1, e agora é recusado, com a escrita certa.
- **Fórmula escrita à mão no arquivo que o programa não lê**, como `2x^10 =`, aparece como texto, com o motivo; antes, a tela calculava 0. O texto se corrige num campo de letras, e vira fórmula ao sair. x²E − 10, sem o sinal de vezes, não junta mais o 2 com o E. E o número depois de uma potência de 10, `1E3 500`, não some mais.
- **Integral com a seta de uma onda pequena sobre um valor grande**, como 101325 + 0,02·|sen x|, contava só parte dos períodos.
- **Autovalores de matriz 3×3 e 4×4**, como tensões principais, eram recusados. Agora respondem.
- **Derivada de integral e integral de derivada com `=`**, como a cortante a partir do momento, respondem.
- **`2E1` numa folha que define `E1`** valia 20, a notação científica, sem aviso. Agora a linha recusa e mostra `2*E1` e `2*10^1`.
- **Tabela de dados: número em notação científica com vírgula**, como `1,50E+03`, entrava sem a potência, e valia 1,50. Agora entra inteiro. O CSV com unidade nos títulos, como `Tempo (s),Distância (m)`, não junta mais as colunas.
- **Tabela de dados: o texto depois do número não some.** `3,5 mil`, `1,5 rpm` e `3,50 R$` perdiam a palavra, e o quadro dizia que ela tinha ido para a coluna. Agora o quadro recusa e diz a saída, ou pergunta.
  Viram pergunta também a vírgula no título, as colunas separadas por espaço, o número inteiro com uma letra só (em `7 A`, A é ampère ou turma?), a linha de total no fim e o canto vazio com anos ao lado.
  O quadro aceita `ml`, `l/min`, `ohm` e `ºC`, e na matriz a unidade das colunas vai junto.
- **Derivada com `=` de uma reta com inclinação irracional**: a velocidade horizontal do lançamento, com `x(t) := 2 [m] + v_0*cos(40°)*t`, era recusada. Agora responde, também com módulo ou `se`, fora do bico.
- **Aviso de coincidência em `ln`, `log`, `acosh`, `sen`, `tg` e no limite**: quando o zero sai de um valor que só coincide com um número exato, sem prova, a linha avisa.
- **Selo "conferido" com unidade**: a integral e a derivada com unidade, com nomes ou com funções da folha saíam sempre com "não conferido", mesmo certas. Agora passam pela mesma prova das outras.
  O valor conferido, guardado num nome, não leva mais o aviso para as contas de baixo.
- **Comparação perto do empate**: `<`, `>`, `≤` e `≥` com uma integral, uma raiz ou uma derivada podiam responder pelo ruído do último algarismo. `s < ln(2) + 10^-40`, com `s` a integral de
  `1/x` de 1 a 2, dava 0. Agora saem certos ou recusam.
- **Somatório de −∞ a ∞ em que os dois lados se anulam**: `sum(k; -∞; ∞; k³/3^abs(k))` dava −1,9·10⁻¹⁵, e `1/s` dava um número enorme. Agora dá zero, com prova. Se sobra pouco, a conta se refaz com
  mais algarismos; sem prova de que é zero, a linha recusa.
- `sum(k; -1; ∞; k/2^k)`, que é zero, saía com um aviso de aproximação a mais.
- Integral que quase se cancela com x perto de 10⁻⁷ ou 10⁻⁶ saía muito errada, só com "não conferido". A conta agora é feita na escala de x sempre que ele fica longe de 1.
- `isolar(x^n = 9; x)` com `n` par dava só a solução positiva, sem dizer. Agora a fórmula mostra `x > 0`, e com `n := 2` a linha pede o número no expoente.
- **O resultado de uma linha não depende mais das outras.** Depois de `floor(b − 10⁻¹¹)` ou de uma integral de `floor`, o `floor(b)` da linha seguinte podia mudar de valor, sem aviso: 9 no lugar de 10.
  Valia também para `ceil`, `trunc`, `round`, `mod` e `div`. O que o motor prova num ponto vale agora só naquele lugar da conta (`docs/MEMORIAS-DO-MOTOR.md`).
- **`d/dt` com `d` e `dt` na folha é a divisão.** `d/dt − v_0` virava a derivada de `−v_0` e dava 0. A derivada da paleta e da tecla `?` leva agora o d reto; sem ele, vale o que tem sentido com os nomes
  da folha, e o que tem duas leituras é recusado com a explicação. O mesmo no fim da integral: `∫ de + x dx`, com um nome `de`, dava a integral de 1.
- **Função sem parênteses com mais de um fator**: `cos 2x` calculava cos(2)·x. Agora é recusada, e a mensagem mostra as duas leituras: `cos(2x)` ou `cos(2)·x`. O mesmo em `cos x/2` e `cos 2·x`.
  `cos x` e `cos 2` continuam valendo, e a fórmula de livro `F·cos θ·d` é `F·cos(θ)·d`: com o sinal de vezes escrito depois de um nome ou de um ângulo, o produto fica fora da função.
- **Expoente depois da unidade**: `5 [m]^2` dava 25 m². Agora é recusado, com as duas escritas: `5 [m^2]` ou `(5 [m])^2`. Vale também depois de `%` e de `°`, e na folha antiga.
- Se alguma fórmula de um arquivo fosse voltar diferente ao gravar, a folha abre só para leitura e diz qual é.
- **A fórmula da seta (`→`) sai com a condição dela.** `integral(exp(-b·x); x; 0; ∞) →` mostra `1/b`, se `b > 0`; o mesmo em soma, produto e integral sem limites (`x^n`, com `n ≠ −1`).
  Guardada numa função, a fórmula respondia calada fora da condição: a de `1/(x²+b²)` com `b = −1` dava −1,57, e o certo é 1,57. Agora o `=` usa a conta escrita, e não a fórmula pronta.
  Também `f(x) := x/x →` recusa em `f(0)`. Se a resposta tem casos demais, a linha pede o valor das letras. Antes de aparecer, a fórmula é comparada com a conta direta.
- Um erro inesperado numa linha não para mais o cálculo das outras, qualquer que seja o erro.
- **Integral com raiz na ponta**: `integral(1/sqrt(x); x; 0; 10^3)` e a mesma conta em trechos muito compridos ou muito curtos, de 10⁻²⁰⁰ a 10²⁰⁰, eram recusadas, e em 10¹³⁰ saíam com
  erro de até 0,9%, com o aviso de não conferido. Agora saem certas. A raiz na ponta de cima, como `1/sqrt(10^10-x)` de 0 a 10¹⁰, continua recusada em trecho comprido.
- **"A integral não existe"** só aparece quando isso é certo. `sin(1/x)/x` de 0 a 1 existe, e agora a linha diz só que não conseguiu confirmar.
- O gráfico de uma integral guardada com a seta, como `f(t) := integral(1/(t-x); x; 0; 1) →`, volta a desenhar a curva.
- **Expoente enorme**: `(1-x)^(10^7)` integrado de 0 a 1 podia tomar toda a memória, e `(1/3)^(10^8)` ou `(1+1/n)^n` com `n` de um milhão passavam do prazo; agora respondem logo.
- `raiz quadrada` e `log natural`, digitados numa região vazia, voltam a virar texto. A recusa de `cos x/2L` mostra `cos(x)/2·L`.
- **Teto de memória no cálculo**: uma conta que pedisse memória sem fim podia travar o computador antes de o prazo acabar. Agora o processo que calcula tem 1 GB, perto de dez vezes o que usa uma folha
  pesada; a linha que passa disso é recusada, e as outras calculam.
- **Somatório até ∞ com termo nulo em `k = 0` e começo negativo**: `sum(k; -2; ∞; k²/2^k)` dava 18 e agora dá 24. Toda forma fechada de série passou a ser conferida contra a soma direta;
  se as duas não batem, vale a direta, ou a linha recusa.
- **Somatório e produtório até ∞ começando em número negativo**, com `abs`, `sign`, `max`, `min` ou `sqrt(k²)`: a parte de índice negativo entrava como se fosse positiva.
  `sum(k; -3; ∞; 1/(k²+abs(k)+1))` dava 3,27 e agora dá 2,35. Com `fact(abs(k))` ou `floor`, a soma podia parar no termo zero.
- Série com um termo que não existe, como `(k−3)/((k−3)·k²)` em `k = 3`, agora recusa e diz qual é o termo, como a soma finita já fazia.
- `lim(exp(-b·x); x; ∞) →`, com `b` sem valor, parava a folha inteira. Agora a linha diz que o limite depende de `b`, e o resto da folha é calculado.
- **`isolar` com letra que vale um número complexo** respondia errado, sem aviso: com `a := 3·i`, `isolar(x = abs(a)²+1; x)` dava −8, e o certo é 10. Agora recusa e diz qual é a letra.
  A fórmula em letras continua aparecendo, com a condição escrita.
- **Fórmula do `isolar` guardada num nome ou numa função** perdia a condição: com `f(a) := isolar(sqrt(x) = a; x)`, `f(-2)` dava 4, e a equação não tem solução. A condição agora vale onde a fórmula for usada.
- **Fração seguida de unidade, `%`, `°` ou `!`**, montada no editor: ½ `[m]` dava 0,5 1/m, ½ `[%]` dava 50 e 6/2 seguida de `!` dava 3. O que vinha depois ficava só com o denominador. Vinha desde a rc.20,
  pelo menos. Agora todo bloco da tela entra protegido, e uma tabela de 4.105 combinações, com o valor certo calculado fora do motor, confere cada construção com cada coisa que pode vir depois.
- `5!=` virava `5 ≠` ao digitar, e o fatorial era recusado. Agora `!=` é sempre o fatorial e o sinal de igual. `a!=b` é recusado, na tela e no texto, e a mensagem mostra o ≠, que vem do menu ou de `<>`.
- `sen θ` e `tg x`, digitados com espaço, são a função e o argumento, também no começo da linha, onde viravam texto. `cos theta` escreve θ.
- Comparar uma derivada calculada num número grande, como em `v == 3`, podia ser recusado.
- `5+-3` digitado virava 5 ± 3. Agora é 5 + (−3) = 2, e o ± vem do menu.
- Potência seguida de `°` ou `!`, como 3²!, era recusada.
- `lim` e a seta aceitavam fatorial de metro e de número quebrado, que o `=` recusa: `lim(x [m]!; x; 3)` dava 6.
- **Definição com erro invalida o nome dali para baixo.** Com `m := 5` e depois `m := 2+`, `m =` respondia 5 sem dizer nada. Agora quem usa o nome diz de que região veio o
  erro, na folha, no meio de um texto e para o agente. Vale para variável, função e elemento de vetor.
- **`mod`, `div`, `floor`, `ceil`, `round` e `sign` em cima do múltiplo exato**, com os dois números irracionais: `mod(60°·12·cos(π/3); 360°)` dava 360° em vez de 0.
- **Nome de função digitado letra a letra**: `autovalores`, `inversa` e outros tinham pedaços trocados por símbolo (`or`, `in`). O colchete logo depois do parêntese,
  como em `inversa([1; 2 | 3; 4])`, virava índice.
- `1/5` e outras frações de um algarismo eram recusadas quando montadas com a barra.
- Digitar `:=` inteiro punha `:==`.
- `Esc` depois de abrir uma fórmula com clique duplo e digitar depressa: a edição não fechava, e o campo ia para o modo LaTeX.
- Curva com elemento de vetor, como `v[1]·x`, saía só em pontinhos no gráfico. Agora sai em linha.
- Determinante com coluna nula e número irracional era recusado.
- **`resolver` com números muito pequenos** (produto de solubilidade, cargas, constantes físicas): saía um número errado sem aviso, e até equação sem raiz ganhava
  resposta. Agora o número só sai se a raiz se prova: a função é contínua num trecho estreito em volta dela e troca de sinal. Muitas contas que
  eram recusadas passam a responder, e a raiz com o sinal contrário ao do chute sai com aviso.
- **Integral até ∞ com a variável muito pequena ou muito grande**: com `k := 10^(-80)`, `integral(exp(-(x/k)^2); x; 0; ∞)/k` dava 0,7468 sem aviso. Agora dá
  0,8862, e contas com `x` perto de 10¹⁰, que eram recusadas, respondem.
- **Número inteiro escrito com raiz, seno ou logaritmo** vale como inteiro onde a conta pede um: `root(-8; 6·sqrt(2)·sqrt(18)/12)` dava um número complexo em vez
  de −2, e o índice, o fatorial e os limites do Σ e do Π eram recusados.
- Diferença exata muito pequena: `arg(p - q)` podia dar 0 em vez de π, e `1/(p - q)` com 15 casas parava com erro.
- Contas curtas com `sin(500)`, `tanh` e raiz, que não acabavam, respondem na hora.
- `floor`, `ceil`, `round`, `mod` e parecidos: quando o valor está perto demais de um salto, o programa prova de que lado ele está, ou avisa.
- Séries até ∞: o que falta depois da soma tem limite provado. Sem ele, o valor sai com aviso. Termos em 10⁻⁷⁰ davam os últimos algarismos errados.
- `lim` numérico: um salto de 10⁻⁹ passava por limite, `1/x²` em 0 dava um número, e `mod(x; 1)` no infinito dava 0.
- `posto`, inversa e `resolverlin` com linhas ou colunas de tamanhos muito diferentes; `raizes` com raiz repetida, muito pequena ou muito grande.
- Integral de função muito pequena, que era recusada.
- **Teclado brasileiro, na fórmula**: `]` abria o modo LaTeX, `;` montava uma fração, `/` não montava, e o `^` seguido de espaço sumia: `2^3` virava `23` sem
  aviso. Vale agora o caractere que o Windows entrega, em qualquer teclado.
- Digitar depressa logo depois de clicar na folha: o `^`, a `/` e as teclas com AltGr se perdiam ou mudavam de efeito enquanto a fórmula abria.
- Com `e`, `π` ou uma função com outro sentido na folha, a forma guardada pela seta trocava de valor: com `e := 3`, `s := exp(2) →` e `s =`
  davam 9. Agora dão 7,389; quando não há como escrever a resposta sem confundir, o programa diz o motivo.
- O MC compara cada resultado com uma segunda conta, feita com o dobro de algarismos ou mais. Antes, uma
  diferença que era só arredondamento, como `ln(8)/ln(2) - 3`, podia virar um número minúsculo ao passar por um quadrado, um
  desvio ou `sign`. Agora sai o valor certo, ou o aviso de que não foi possível confirmar.
- A perda de algarismos que acontece aos poucos também é percebida quando passa por uma função, uma soma de lista ou uma
  integral. O MC refaz a conta com mais algarismos e mostra o valor certo.
- O MC reconhece valores iguais escritos de formas diferentes: `moda([ln(6); ln(2)+ln(3); 1])` dá ln(6), e com
  `x := ln(8)/ln(2)`, `x == 3` dá 1 e `sign(x-3)` dá 0. Vale para logaritmos, raízes, potências, exponenciais e trigonometria,
  em `==`, `se`, `sign`, `max`, `min`, variância, desvio e `moda`. Antes, saía só um aviso. Valores que diferem, mesmo em 10⁻¹⁰⁰, continuam
  diferentes.
- Somar uma comparação a uma raiz, um seno ou um logaritmo, como `(5 > 1) + ln(6)`, dá o valor. Antes, dava erro.
- Desinstalar com um arquivo do programa aberto em outro lugar (o LEIA-ME, por exemplo) termina o serviço: tira os atalhos e o
  cadastro e diz qual arquivo ficou. Antes, parava no meio, com os atalhos apontando para um programa que já não existia.
- Quando falta a prova de que dois valores são iguais, a `moda` conta como iguais os que coincidem em 1000 algarismos, e avisa.
- Se o tempo acaba antes de o MC conferir um valor, ele aparece com o aviso "O tempo acabou antes de conferir este valor." O aviso
  segue para as contas que usam esse valor, e sai na tela, no papel, na imagem e para o agente.
- O aviso de uma conta aparece também na ficha da variável e na imagem de um gráfico. Antes, saía só o valor.
- O nome que não pôde ser confirmado deixa de alimentar as contas de baixo, que avisam de onde veio o problema.
- `ceil`, `floor` e as outras funções de arredondar enxergam uma diferença muito pequena: `ceil` de 3 mais 10⁻⁴⁰ dá 4 também
  quando o 3 vem de uma conta com logaritmo.
- `raizes` de um polinômio com coeficiente irracional dá todos os algarismos. Antes, só os 17 primeiros estavam certos, o que
  aparecia ao subtrair um valor próximo.
- A integral de uma função muito pequena, abaixo de 10⁻³⁹, dá todos os algarismos. Antes, só os 10 primeiros eram garantidos.
- O algarismo de baixo de uma fração, a ponta de um colchete e a base de uma raiz aparecem inteiros, na tela e no PDF. Antes,
  uma fatia fina da base saía cortada. Nada muda de lugar nem de tamanho.
- Numa matriz com frações, as linhas ganharam um respiro: o denominador de uma linha encostava no numerador da linha de baixo, na
  tela e no papel. As matrizes só de números não mudaram.
- A fórmula escrita dentro de um texto mostra o motivo quando não dá resultado, na tela, no PDF, na impressão e na imagem. Antes, um
  nome sem valor ou uma unidade que não combina deixava só o sinal de igual.
- Dividir por um desvio, uma média ou uma soma de lista grande com senos, raízes ou logaritmos deixa de ser recusado.
  Vale até cerca de 500 valores, conforme a conta. Acima disso, a mensagem diz a causa e como contornar.
- Quando uma conta tem termos demais para ser conferida sem arredondar, como 1/desvio de uma lista grande de senos, a
  mensagem diz isso e como contornar. Antes ela falava em logaritmo.
- No PDF e na impressão, a conta larga demais para o papel é reduzida até a margem da folha, e não até quase a borda. Quem
  já cabia não muda.
- Uma integral que vale zero, como a de cos(x) de 0 a π, mostra 0, e não um resíduo como 4·10⁻⁴³. Uma integral pequena de
  verdade continua com o número. Se não der para distinguir uma coisa da outra, sai o aviso de inconclusivo.
- O instalador confere se o Windows aceita o cadastro antes de trocar qualquer arquivo. Se não aceitar, nada muda e a
  mensagem traz o código do Windows. Se um atalho ou o cadastro falhar depois, ele diz o que faltou e como completar.
  Na instalação silenciosa, o código de saída é 1 (nada mudou) ou 2 (instalado, mas incompleto), e o motivo fica em
  `MCLivre-instalacao.txt`, na pasta temporária.
- O SVG da folha e da cópia como imagem abre com as fórmulas e os gráficos no lugar também nos leitores que ignoram um
  desenho dentro de outro. A imagem é a mesma nos que já abriam certo.
- Uma integral até o infinito que não converge, como a de 1 ou a de x, deixa de mostrar um número enorme e avisa que
  não convergiu.
- Integrais com `se` ficam várias vezes mais rápidas. As de pulsos distantes deixam de esbarrar no limite de tempo.
- Em computador lento, o Ctrl+S dado logo ao entrar numa fórmula não precisa mais ser repetido. O pedido fica
  pendente, a barra avisa, e a gravação acontece quando a fórmula termina de receber as teclas.
- Uma sequência de somas e subtrações que perde poucos algarismos em cada passo volta à expressão original antes
  de sobrar só ruído, mesmo quando passa por variáveis, produtos e unidades.
- `soma`, `media` e as outras funções estatísticas dão o mesmo valor que o `sum` e o resto da folha. Quando
  as parcelas se anulam, a conta volta à expressão original, e uma parcela pequena não some mais. Vale também para
  desvio, variância, correlação, regressão, mediana, quartil, percentil, máximo e mínimo.
- A `moda` conta por igualdade matemática. O número 1 e uma conta que vale 1 são o mesmo valor, e dois números
  diferentes que aparecem iguais na tela continuam separados. Se não der para decidir, sai um aviso.
- O `sum` percebe a perda de algarismos que acontece aos poucos, ao longo de várias parcelas.
- Ao trocar de região logo depois de abrir o memorial, a primeira edição agora entra no histórico
  e fica pendente de gravação. A recuperação também acompanha a alteração.
- Somas de vetores, produtos de matrizes, determinantes e cálculos com fasores preservam parcelas
  pequenas em cancelamentos. A conversão dos resultados verifica a precisão antes de mostrar o número.
- Ao calcular com números complexos, o MC preserva a origem dos valores quando há cancelamento.
  Isso evita resultados errados ou um erro de conversão em contas que voltam a ter resultado real.
- Ao editar uma fórmula com dois cliques, as primeiras correções, como apagar um algarismo, entram
  na ordem digitada mesmo em folhas grandes. A gravação aguarda a edição em curso.
- Ao entrar em uma fórmula com clique duplo, o MC guarda as primeiras teclas até o campo receber o foco.
- A subtração de valores próximos volta à expressão de origem quando uma aproximação dentro
  de um produto compromete a precisão. Isso preserva o valor exibido e o usado nas contas seguintes.
- Em integrais por trechos, comparações repetidas com o mesmo limite
  reaproveitam a verificação da constante para evitar perder a resposta por demora.
- O `se` usa a mesma comparação dentro e fora de outras contas. Um divisor
  nulo obtido por uma identidade não produz valor para as linhas seguintes.
  As derivadas de logaritmos preservam a precisão de trabalho ao somar uma
  constante ou ao mudar de base.
- O MC confere a base do logaritmo antes de arredondar as contas intermediárias.
  Uma base válida muito próxima de 1 conserva a diferença. Se faltar precisão,
  a folha explica o que conferir. Os gráficos reais excluem os trechos em que
  o logaritmo original não existe, mesmo quando uma simplificação oculta a restrição.
- O logaritmo com base zero ou um avisa o erro antes de produzir um número. Na curva
  de base variável, o motor separa os ramos mesmo quando o argumento é constante.
- Os gráficos preservam a reta no patamar central de truncamento e comparam os limites
  dos dois lados antes de interromper uma função definida por trechos. Na escala
  logarítmica, a exigência de valores positivos vale também no ponto de troca.
- O motor gráfico verifica o domínio na ordem da folha e indica os trechos que podem ser
  unidos na tela, na impressão e na imagem. Considera parâmetros e funções definidos acima.
  Uma incerteza de continuidade aparece no gráfico com orientação para dividir o intervalo.
- Na cópia e no SVG, o selo fica ao lado do resultado quando há espaço. Ao mudar de
  documento, a falha de gravação anterior deixa de aparecer. Se a troca do arquivo falhar,
  o aviso orienta a conferir o destino e usar Salvar como.
- A Ajuda e o README explicam a faixa de expoentes usada nos pontos e limites.
- Os gráficos separam os ramos nos casos verificados com parênteses repetidos, frações,
  dois polos e secante. Uma curva contínua conserva a passagem pelo zero também quando
  o recíproco é escrito como potência negativa ou há uma divisão dentro de outra.
- Para conferir uma derivada ou integral, o MC aplica os limites dos expoentes também aos
  coeficientes escritos como potências. O número calculado permanece visível com o selo adequado.
- O gráfico preserva a passagem pelo zero nas curvas contínuas verificadas e separa os ramos
  da tangente e de hipérboles somadas a uma reta.
- A conferência de derivadas e integrais respeita a escala dos termos que se cancelam.
- O gráfico de uma função separa os ramos quando as amostras indicam um polo entre dois pontos,
  inclusive na cópia e no PDF.
- Refazer voltou a funcionar quando Desfazer recupera uma fórmula apagada.
- O selo reconhece o zero exato de polinômios do contrato mesmo quando há cancelamento de termos.
- Recortar e colar preservam as opções da região. Uma simplificação antiga não substitui uma edição nova.
- A impressão ajusta a fórmula à página ou indica qual região precisa de espaço. Marcas de gráfico próximas
  ficam distintas. A prévia de casas decimais conserva os dígitos do número.
- A seleção das sugestões fica visível. Letras gregas abre a categoria certa. Menus cabem na janela estreita.
  O quadro de constantes contém o teclado. O guia preserva as matrizes e distingue os dois estilos.
- Divisão por zero e dimensões incompatíveis recebem instruções de correção.
- A derivada distingue a oscilação perto de um ponto, as condições em intervalos muito pequenos
  e os degraus que escondiam uma mudança de inclinação. Curvas suaves com escalas extremas deixam
  de ser confundidas com saltos ou bicos nos casos verificados.
- A integral separa os patamares de `floor` e `ceil` com argumento linear e os limites de condições
  com frações e logaritmos. Um pulso de 100 W durante 0,01 s volta a fornecer 1 J. Se não houver
  precisão para distinguir as bordas, aparece um aviso sem resultado numérico.
- A tela de abertura ganha prioridade sobre a manutenção da instalação. A primeira abertura pode
  reaproveitar a compilação do motor mesmo quando a extração do ZIP muda as datas dos arquivos.
- A fórmula nova criada pela barra (ou pelo menu, sem clicar antes na folha) entra logo abaixo da que está em edição,
  da selecionada ou da última criada, na ordem em que foram escritas. Antes ela podia nascer acima das anteriores, e
  uma consulta lia o valor de antes sem aviso.
- Reabrir o memorial enquanto ele ainda era salvo, ou editar enquanto outro abria, não perde mais a mudança.
- Derivada com inclinação infinita (tangente vertical) não vira mais um número; integral de um pico estreito escrito
  com raiz de quadrado ou com parábola não dá mais zero.
- O instalador confere o motor inteiro antes de trocar, e uma troca interrompida volta a um conjunto completo.
- O desinstalador não deixa processo nenhum aberto depois do OK; a cópia temporária sai no reinício ou na próxima
  abertura do programa.
- Resposta incompleta do motor não libera PDF, imagem, cópia nem impressão.
- Uma mudança pedida pelo agente de IA para um memorial não é mais aplicada em outro que foi aberto enquanto ela
  era preparada: o agente recebe uma recusa e lê de novo.
- Derivada em ponto onde o quociente chega devagar demais ao limite diz "inconclusivo" em vez de mostrar um número
  errado.
- Integral de pico estreito escrito com raiz do quadrado, ou de curva lisa e estreita, não dá mais zero.
- O instalador confere cada arquivo do motor e dos avisos pelo tamanho e pelo resumo SHA-256 antes de trocar, e
  recusa uma origem incompleta sem mexer no que já está instalado.
- Uma troca interrompida numa versão de teste anterior não perde mais a cópia de reserva: se a nova tentativa
  falhar, a mensagem diz onde ela está e pede para desinstalar e instalar de novo.
- A limpeza da pasta temporária só apaga a cópia do desinstalador que o próprio programa criou.
- Derivada e integral numéricas só aparecem como número quando dois cálculos independentes concordam; senão, a
  resposta é "inconclusivo", com o motivo. Somar uma parcela de derivada zero não libera mais um número errado, e uma
  potência quase linear não é mais chamada de bico.
- Integral com `se` que guarda um pico estreito, ou com vários picos estreitos somados, não dá mais zero.
- Número perto de uma fração simples não aparece mais como a fração (0,3333333343 não vira 1/3), e número muito
  pequeno (abaixo de 10^-30) não aparece mais como 0.
- O instalador recusa uma lista do motor cortada ou sem um módulo, sem mexer no que já está instalado.
- A limpeza da pasta temporária só apaga a cópia do desinstalador com o nome exato que o programa cria.
- Somar uma constante a uma função não muda mais a derivada (a de `10^50+x` em 0 é 1, não 0), e um bico com uma
  constante enorme somada não recebe mais um número: quando o arredondamento cobre a inclinação, a conta é refeita
  com mais algarismos ou a resposta é "inconclusivo".
- Integral de um pico estreito na raiz de um polinômio (como `x^2-1/3`) não perde mais a área do pico.
- Integral até o infinito de uma função que só é diferente de zero num trecho (um triângulo, por exemplo) não dá mais
  zero.
- Uma resposta do cálculo de antes não aparece mais por um instante logo depois de uma edição.
- A cópia temporária do desinstalador conta a idade a partir da hora em que foi feita, e não sai antes dos 10 minutos.
- A derivada distingue uma quina de uma curva suave mesmo perto de frações como 1/3 ou com coeficientes muito
  grandes. Quando o cálculo é inconclusivo, a folha avisa.
- A integral preserva os limites de integração ao deslocar a origem e confere os trechos em que a função muda
  de regra. Antes, podia perder a área de um pico estreito ou de um retângulo.
- Simplificar uma expressão com expoente muito grande respeita o prazo de cálculo.
- Se houver uma falha ao montar a tela, o programa mostra um aviso com o botão **Tentar novamente**.

### Mudado
- O modo projetor virou o Modo aula e não fica mais ligado de uma vez para outra: o programa sempre abre fora dele.
- Cada derivada ou integral numérica tem até 25 s de processador; passou disso, a resposta é "inconclusivo (tempo esgotado)", e as
  outras fórmulas da folha seguem calculando.
- Editar a folha durante uma conta lenta cancela essa conta e calcula a folha nova, sem esperar a antiga terminar.
- Durante uma conta lenta, o Cancelar, o PDF, ler e gravar arquivos e a própria tela não esperam mais a conta
  terminar, mesmo com várias contas na fila.

### Limites conhecidos
- Durante uma conta lenta (até 35 s), Salvar, Abrir, Simplificar e o menu IA esperam a conta terminar.
- Editar várias vezes seguidas durante uma conta lenta pode fazer a folha refazer contas já superadas antes de
  mostrar a última. Melhora na próxima versão.

## Primeira montagem de teste da 1.0.0

Primeira versão pública, marcada como pré-lançamento no GitHub para os testes em máquina virtual e em aula. As
montagens de teste levam o sufixo `-rc` (1.0.0-rc.1, rc.2...) e o programa mostra "versão de teste" em
Ajuda → Sobre; a versão publicada é a 1.0.0, sem sufixo.

A primeira candidata, **1.0.0-rc.1**, já leva o que está em "Não publicado" (os três estilos de interface e o
Modo aula) e vai para os testes em máquina virtual antes da publicação.

A segunda candidata, **1.0.0-rc.2**, corrige o que a terceira auditoria e a prova em máquina virtual da rc.1
acharam (ver "Corrigido").

A terceira candidata, **1.0.0-rc.3**, corrige o que a quarta auditoria achou (ver "Corrigido").

A quarta candidata, **1.0.0-rc.4**, corrige o que a quinta auditoria achou e só mostra derivada ou integral
numérica confirmada (ver "Corrigido" e "Mudado").

A quinta candidata, **1.0.0-rc.5**, corrige o que a sexta auditoria achou na derivada, na integral, na resposta
depois de uma edição e na cópia do desinstalador (ver "Corrigido").

A sexta candidata, **1.0.0-rc.6**, corrige os cálculos da sétima auditoria e melhora a resposta da janela
durante contas demoradas. Os limites da fila de cálculos estão em "Limites conhecidos".

Antes de sair, a 1.0.0 passou por uma auditoria externa. O que ela pediu e foi corrigido está em "Corrigido" e em
"Mudado", junto com as outras mudanças.

### Adicionado
- Botão **Cancelar** no cálculo longo: depois de um segundo calculando, a barra mostra "Calculando… Cancelar".
  Cancelar para a conta, deixa a folha e os resultados como estavam e avisa; o motor continua pronto para a próxima.
- Quadro de constantes: cada constante diz se é exata, medida, nominal ou convenção; as medidas (CODATA 2022) mostram
  a incerteza relativa, com a incerteza padrão na dica. A conta usa o valor central, como antes.
- Ver se há versão nova segue o canal da cópia instalada: quem usa uma versão de teste recebe as de teste e as
  finais; quem usa uma versão final recebe só as finais (1.0.0-rc.2 vem antes de 1.0.0, que vem antes de
  1.0.1-rc.1). A busca continua desligada até a página de downloads existir. (Saiu na 1.0.0: hoje só abre a página.)
- Cópia de recuperação por memorial, feita logo depois de cada mudança; ao abrir, o programa oferece as cópias uma a
  uma. Ao trocar de memorial ou fechar com mudança não salva, ele pergunta Salvar, Não salvar ou Cancelar (o título
  mostra um `*` enquanto há mudança).
- Os arquivos de cada versão publicada no GitHub ganham uma assinatura do Sigstore (`.sigstore.json`) e um atestado
  de origem, para conferir que vieram deste repositório.
- Cabeçalho e rodapé editados na própria página: clique duas vezes neles para escrever ali mesmo, com a barrinha de
  formatação e o botão "Inserir campo" (título, data, "página X de Y", autor, arquivo e logo). "Remover cabeçalho" e
  "Remover rodapé" tiram cada um sozinho, com um `Ctrl+Z` para voltar; o botão direito abre Editar, Remover e
  Configurar página; na margem vazia, uma dica discreta (só na tela) diz como pôr um.
- Resultado simbólico em decimal: no quadro de Casas decimais e notação da região, "Resultado simbólico (→)" escolhe
  entre a fração exata (de fábrica, `2,5·x → 5x/2`) e o decimal (`2,5x`, com as casas escolhidas). Fica salvo no
  memorial.
- Números complexos se comparam com `=` e `≠` (e o `≡`), também dentro do `se`. `<`, `>`, `≤` e `≥` continuam com
  erro claro.
- Agente de IA no memorial aberto (nível 4): o agente lê e muda o memorial que está na tela; a mudança aparece na
  hora e se desfaz com um `Ctrl+Z`. Ele espera se você estiver editando uma região, e o selo no canto da folha pausa
  o agente. Nos níveis 1 a 3, o memorial aberto não muda.
- O agente gera o PDF e a imagem de um memorial com o MC Livre aberto (a sua folha não muda) e também com ele
  fechado: abre o programa por alguns segundos numa janela fora da tela, sem aparecer, sem botão na barra de tarefas,
  fora do Alt+Tab e sem tirar o foco do que você está usando, e fecha sozinho.
- Nas linhas do gráfico, o número colado a um nome multiplica: `ate: 2π`, `curva: 3x`.
- Menu IA: a pasta dos memoriais é escolhida pela caixa do Windows.
- Exibir → Nível básico ou completo: o básico esconde o avançado dos menus e da paleta (matrizes, complexos,
  sistemas, estatística, simbólico, 3D, seções, menu IA); Exibir → Barras compactas deixa menus, barra e paleta
  menores. As duas escolhas ficam lembradas.
- Exibir → Régua: régua em mm em cima e à esquerda de cada página, com a região escolhida marcada.
- Fórmula no texto: uma fórmula pequena dentro do parágrafo (botão da barrinha ou `Ctrl+Shift+F`), que calcula e
  mostra o resultado como as outras, sai em 2D no PDF e na imagem e fica salva no memorial.
- Botão 3D da paleta aceso (insere uma superfície) e botão ÷.
- Procurar acha o que está dentro de uma seção fechada e abre a seção; o autocompletar lista as funções `f(x)`
  definidas acima; `[` depois de `R_2` abre o índice.
- Tabela de faixa longa continua na página seguinte no PDF e na impressão; o "mostrar tudo" fica salvo.
- Imagem colada entra no tamanho certo, pelos pontos por polegada do PNG.
- O quadro do painel do gráfico abre por cima quando não cabe embaixo; memorial antigo não encolhe mais o gráfico ao
  abrir; o logo do centro do cabeçalho fica encostado no texto na cópia como imagem.
- Folha nova no jeito de trabalhar: o clique no vazio põe um ponto de inserção e a fórmula nasce ao digitar; Enter
  passa para a linha de baixo; clique seleciona e arrasta, retângulo seleciona vários, setas movem, Ctrl+rodinha
  amplia; fórmula sem moldura, com o resultado colado no "=".
- Autocompletar desde a primeira letra, com ficha de cada unidade, função, constante e variável.
- Paleta compacta e mais completa (teclado, gregas maiúsculas, comparações; matrizes e programação "em breve").
- Quadro de constantes por área, com 57 constantes e a fonte de cada uma (SI, CODATA 2022, IAU 2015); valores de
  costume (água e ar) marcados como convenção.
- Alinhar e distribuir as regiões selecionadas (botões na barra e menu Editar).
- Gráfico editável: limites, escala, rótulos e grade dos eixos; cor, traço, espessura e marcador de cada curva.
- Mostrar a substituição: numa conta com variáveis, a fórmula aparece também com os valores no lugar, antes do
  resultado (`P = V·I = 12 V·2 A = 24 W`), por região ou na folha toda; ligada nas folhas novas.
- Funções novas: `mdc`, `mmc`, `div`, `hypot`, `mround`, `nCr`, `nPr`, `log10`, `log2`, `graus`, `rad`, gama, `erf`,
  `erfc` e Bessel `J` e `Y`; lógicos `e`, `ou`, `xor`, `não` e o igual lógico `≡`; comparação solta dá 1 ou 0.
- Derivada no ponto, integral definida e resolver uma equação, numéricos e com unidades (teclas `?` e `&`).
- Teclas novas na fórmula: `\` raiz, `Ctrl+\` raiz n-ésima, `Ctrl+G` letra grega, `Ctrl+=` `≡`, `'` unidade,
  `Ctrl+E` lista de funções, `Ctrl+Espaço` autocompletar; o `.` depois de uma letra abre o índice (`v.max`).
- No ponto de inserção, `"` começa um texto e `@` um gráfico.
- Casas decimais e notação (automática, fixa, científica e engenharia), por região ou na folha toda.
- Quebra de página manual (`Ctrl+Enter`), que aparece na tela e não sai no papel.
- Desligar o cálculo de uma região (`Ctrl+Shift+D`): ela fica em cinza e não vale para as contas de baixo.
- Procurar (`Ctrl+F`), Recentes e modo projetor.
- Legenda no gráfico, com o nome de cada curva ou série de pontos.
- Ajuda: Guia de uso (`F1`), Funções prontas e Unidades dentro do programa; "Ver se há versão nova", que só se
  conecta ao GitHub quando você clica em Procurar e confere o SHA-256 do pacote antes de instalar. (Saiu na 1.0.0.)
- Seções recolhíveis: juntam regiões sob um título, fecham com um clique na seta e continuam calculando fechadas;
  mover, apagar e copiar levam o conteúdo; seção trancada contra edição; no PDF e na impressão, abertas ou fechadas.
- Texto: título de nível 3, `Ctrl+B`, `Ctrl+I` e `Ctrl+U` dentro do texto e barrinha de formatação com ícones novos.
- Números complexos: `i` e `j`, forma polar com `∠`, `Re`, `Im`, `arg`, `conj`, `polar` e `ret`, com unidades;
  resultado na forma retangular ou polar, em grau ou radiano.
- Vetores e matrizes: `Ctrl+M` abre o quadro de linhas e colunas; índice com `[`; produto, produto vetorial,
  transposta, inversa, `det`, `traço`, `posto`, `norma`, `autovalores` e mais; unidade por elemento.
- Faixas (`x := 0; 0,5..10`): a conta com faixa mostra uma tabela de valores; Σ, Π e gráfico aceitam faixa.
- `±` dá os dois valores; `∞` vale nos limites do Σ, do Π, da integral e do lim.
- Sistemas e raízes: `resolverlin`, `resolver` com várias incógnitas e `raizes` de polinômio.
- Estatística: média, mediana, moda, desvios, variâncias, quartil, percentil, correlação e regressão.
- Resultado simbólico com `→` (`Ctrl+.`): `simplificar`, `expandir`, `fatorar`, derivada, integral indefinida e
  `lim`; o `=` continua numérico.
- Texto como valor, entre aspas, com `juntar`, `comprimento`, `maiusculas`, `minusculas`, `trocar`, `texto` e
  `numero`.
- Gráfico paramétrico, polar e por vetores, e "Mesma escala" nos dois eixos.
- Gráfico 3D: superfície z(x; y) em malha, pintada pela altura, com curva 3D opcional; gira com o mouse, e a
  vista fica salva no arquivo; corte na altura (`z_min` e `z_max`) e nos lados (`x_min`, `x_max`, `y_min` e
  `y_max`, com os eixos até eles), escala logarítmica em cada eixo e a caixa de legenda do 2D.
- Cabeçalho e rodapé editáveis, com campos automáticos (título, arquivo, data, página, total e autor), logo e
  primeira página diferente; na tela, no PDF, na impressão e na imagem da página.
- Tela de abertura própria: aparece logo no clique, com o ícone, a versão e o que está sendo preparado, segue o tema
  claro ou escuro do Windows e some suave quando a folha está pronta; se algo falha, fica um aviso claro.

### Mudado
- Cinco arquivos que tinham trechos do EngineeringPaper.xyz (a configuração da montagem, a página inicial, a
  abertura da tela, o editor de fórmula e a tabela de unidades) foram reescritos do zero. Nenhum arquivo do programa
  vem mais do EngineeringPaper, que segue nos créditos como referência de estudo e inspiração; a licença do MC
  Livre ficou só com o MIT do autor.
- Quando uma região cresce, a linha desce inteira: as regiões que começam na mesma linha da que foi empurrada descem
  juntas, mesmo fora da largura da que cresceu, e passam de página juntas. Crescer nunca muda a ordem das contas (um
  texto que ganhava linhas fazia a conta ao lado vir antes da definição e mostrar "ainda não foi definido").
- Gráfico polar: o ângulo sem unidade com π conta em radiano (`de: 0` e `ate: 2 * π` dão a volta inteira); sem π,
  continua na unidade de ângulo da folha.
- `Ctrl+M` passou a ser a matriz; a fórmula nova nasce clicando e digitando, como sempre.
- A janela abre no lugar e no tamanho em que foi fechada, já na cor da folha, sem piscar branco.
- O rodapé fixo do PDF deu lugar ao cabeçalho e rodapé editáveis.
- `Ctrl+U` só põe unidade dentro da fórmula; no texto, sublinha.
- Só vira conta o que tem `:=` ou `=`; o resto fica escrito, sem o aviso "falta :=". Palavra e espaço num lugar
  vazio viram texto.
- A seleção é só um tracejado fino, sem caixa nem fundo.
- A paleta já vem aberta ao lado da folha, e a barra tem o botão Paleta. O botão da paleta sempre insere: na
  fórmula aberta, no ponto verde, no fim da fórmula selecionada ou numa fórmula nova abaixo da última. Os botões
  apagados dizem por que ainda não funcionam.
- Barra de ferramentas arrumada: uma linha, por grupos, só ícones com dica (nomes opcionais em Exibir); o que é raro
  foi para os menus; papel e orientação em Arquivo → Configurar página; nome do arquivo na barra de título.
- Paleta de funções (Exibir → Paleta de funções, `Ctrl+Shift+P`): botões que inserem na fórmula operadores, funções,
  constantes, letras gregas, unidades por grandeza e a condição `se`; presa ao lado da folha ou solta, flutuando.
- Barra de menus em português (Arquivo, Editar, Inserir, Fórmula, Exibir, IA, Ajuda) com os atalhos do Windows e do
  Office, tela "Atalhos do teclado" e "Sobre" com a versão, a licença, o endereço do repositório e os créditos.
- Menu IA: ligar os agentes, escolher o nível e a pasta; ver as mudanças do agente e desfazer cada uma; ver o registro.
- Ícones próprios na barra e nos menus, com folha de conferência; três opções do ícone do programa para escolher.
- Copiar como imagem em alta definição (`Ctrl+Shift+C`): as regiões selecionadas, ou a folha toda, vão para a área
  de transferência como PNG de 300 ou 600 ppp, com fundo branco ou transparente. "Salvar como imagem" grava PNG ou
  SVG vetorial. A imagem é montada das regiões (fórmulas em traço vetorial, com índices e legenda), não é foto da tela.
- O agente de IA já pode pedir `exportar_imagem` (nível 2); por enquanto o programa confere o pedido e pede para
  abrir o MC Livre.
- Página de prova do editor de fórmulas, com as teclas combinadas (fração, potência, subscrito, raiz, Σ, Π, `:=`,
  vírgula decimal), sem internet.
- Janela própria do MC Livre, que abre sem conexão com a internet.
- Motor de cálculo à parte, de cima para baixo, com redefinição de variáveis e aviso só na fórmula com problema;
  calcula um memorial pela linha de comando.
- Folha de teste: a fórmula digitada em 2D é calculada e o resultado aparece em 2D ao lado; a fórmula guardada no
  arquivo continua como foi escrita.
- Somatório, produtório e raiz de qualquer índice.
- Conta que demora demais avisa só na fórmula dela; as outras calculam.
- Folha livre: páginas A4 ou Carta com grade, clique em qualquer lugar para escrever, arraste para mover, copie e
  cole; quando uma fórmula cresce, as de baixo descem. Desfazer e Refazer sem limite.
- Funções prontas com nomes em português (sen, tg, raiz...), condicional `se`, fatorial, ângulo em grau e o botão
  Simplificar.
- Arredondamento meio para longe do zero (2,5 vira 3), também com casas.
- Unidades de medida com conversão, prefixos de pico a tera e aviso quando as unidades não combinam; temperatura em
  °C e °F do jeito combinado; constantes físicas do CODATA 2022.
- Arquivo `.mcl` em texto legível: Abrir, Salvar e Salvar como; a gravação nunca deixa o arquivo pela metade, e uma
  cópia de recuperação é guardada a cada mudança.
- Agente de IA por MCP (desligado de fábrica), com níveis de permissão, só na pasta escolhida, gravação tudo ou nada,
  histórico para desfazer e lixeira.
- Gráfico 2D de funções e de pontos, com unidades nos eixos e escala logarítmica.
- Exportar PDF e imprimir, com título, data e número de página; a grade não aparece no papel.
- Texto com negrito, itálico, sublinhado, cor, fonte, tamanho, títulos, listas e alinhamento.
- Imagem (PNG, JPG ou SVG) por botão, colando ou arrastando, com tamanho ajustável e legenda; a imagem vai dentro do
  próprio arquivo.

### Corrigido
- Abrir outro memorial, Novo e Recuperar começam um histórico novo: um `Ctrl+Z` seguido de Salvar não grava mais o
  memorial de antes no arquivo do novo.
- Copiar como imagem, Salvar imagem, PDF e Imprimir esperam o cálculo da folha de agora: não saem mais com o
  resultado de antes da última edição.
- O PDF que o agente pede para outro memorial não leva mais o nome nem as edições do memorial da tela.
- Uma imagem que faria o memorial passar do limite do arquivo (20 MB) é recusada antes de entrar na folha, com o
  tamanho; antes, o memorial salvo não abria mais.
- Derivada numa quina (`abs(x)` em 0, `max(x; 0)` em 0) diz que a derivada não existe no ponto, em vez de dar um
  número.
- Integral com quina ou salto no meio do intervalo calcula: `∫ abs(x)` de −1 a 2 dá 2,5 (antes, "não convergiu").
  Polo continua com o aviso.
- O histórico e a lixeira do agente não misturam mais memoriais de nomes parecidos (`A B.mcl`, `A_B.mcl`, `A/B.mcl`),
  e desfazer uma mudança do agente não grava por cima do que você editou depois.
- Arquivo de uma versão mais nova do formato abre só para leitura e nunca é regravado como versão 1.
- Uma linha de texto que começa com barras antes de `:::` volta igual depois de salvar e abrir.
- A folha inteira tem prazo de cálculo, além do de cada região, e a janela não espera para sempre por um motor que
  não responde.
- Atualização interrompida no meio volta à versão de antes por inteiro, sem misturar arquivos de duas versões.
- Os avisos de licença das bibliotecas Rust e do código da tela (clsx, esm-env) vão junto nos pacotes.
- No texto, um `*` sozinho (sem outro que feche) fica escrito: antes sumia na tela e no PDF, lido como ênfase.
- `Ctrl+Z` logo depois de abrir um arquivo (que volta ao memorial de antes) não mostra mais, por um instante, os
  resultados do memorial novo nas regiões de mesmo nome interno.
- Abrir outro memorial não empurra mais regiões para a página seguinte: o resultado do memorial de antes (uma
  tabela longa, por exemplo) aparecia por um instante na região de mesmo nome do memorial novo.
- O autocompletar mostra as funções da folha de nome com duas letras ou mais (`fq(x)`, não só `f(x)`).
- O PDF que o agente gera de um memorial fechado parte a tabela longa nas páginas e põe cabeçalho e rodapé em todas;
  a resposta diz o número certo de páginas.
- O aviso "O agente de IA mudou este memorial" não conta mais o PDF e a imagem que o agente só exportou.
- O selo do agente de IA fica no canto de baixo à esquerda: à direita, cobria o botão 3D da paleta.
- O agente de IA não lista nem procura mais memoriais de fora da pasta escolhida por uma junção do Windows.
- No nível básico, o painel do gráfico não oferece mais os tipos 3D.
- Editar um gráfico não empurra mais a região de baixo para a página seguinte: o painel abre num quadro por cima,
  logo abaixo do gráfico, e a folha fica igual ao entrar e ao sair da edição.
- No gráfico 3D, os números das pontas dos eixos x e y não se encostam mais no canto, em nenhuma vista.
- As cópias do desinstalador que ficavam na pasta temporária saem sozinhas na abertura seguinte.
- Numa janela estreita (por exemplo, o modo projetor numa janela de 1100 px), a paleta presa não sai mais pela direita: ela fica recolhida numa aba na borda e abre por cima da folha, com rolagem.
- `Ctrl+M` digitado logo depois de começar a fórmula (por exemplo, `M:` e `Ctrl+M` bem rápido) abre a matriz nessa fórmula, e não mais numa fórmula nova embaixo.
- O traço da seção aberta não passa mais por cima da primeira letra da fórmula que começa junto da seção.
- Na cópia como imagem, o texto quebra as linhas nos mesmos lugares da tela (a largura das palavras vem da própria fonte).
- A cópia como imagem chega na área de transferência com os ppp escolhidos (300 ou 600): o Word e o próprio MC Livre colam no tamanho certo. A imagem vai como PNG e também como bitmap, para os programas que só leem bitmap.
- Abrir, salvar, PDF e imagem usam a caixa do próprio Windows, com título em português ("Salvar memória de cálculo", "Salvar em PDF"...). Salvar numa pasta dentro de AppData funciona; antes, a caixa ficava presa até fechar o programa, sem aviso.
