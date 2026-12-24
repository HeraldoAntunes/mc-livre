<!-- MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
SPDX-FileCopyrightText: 2026 Heraldo Antunes
SPDX-License-Identifier: MIT -->

# Limites conhecidos da versão 1.0

Aqui está o que o MC Livre 1.0 ainda não faz, ou faz com aviso. Quase tudo tem uma saída simples, ao lado. Derivadas, integrais, limites e métodos numéricos continuam em aperfeiçoamento: em conta difícil, o programa pode demorar, avisar que não conferiu ou recusar. Quando ele avisar, confira por outro caminho.

## Integrais

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| A integral tripla passa do tempo com `=` | `integral(integral(integral(x*y*z; x; 0; 1); y; 0; 1); z; 0; 1) =` | Use a seta: com `→`, sai 1/8 em cerca de 1 segundo |
| A derivada segunda com `=` não responde quando há módulo, máximo ou `se` | `derivada(derivada(abs(x)^3; x; x); x; 1) =` | Escreva o ramo que vale no ponto: `derivada(derivada(x^3; x; x); x; 1) =` dá 6 |
| A derivada de `max` ou `min` com ângulo em graus ou raiz nos coeficientes pode passar do tempo | `derivada(max(cos(40°)*x^3 - sin(40°)*x; 0); x; 2) =` | Escreva o ramo que vale no ponto: `derivada(cos(40°)*x^3 - sin(40°)*x; x; 2) =` |
| A derivada segunda de exponencial dentro de exponencial, longe da origem, pode sair 0 com o selo "não conferido" | `derivada(derivada(exp(exp(x)); x; x); x; 50) =`; o certo tem perto de 10^21 algarismos | Não use o número com esse selo |
| A derivada de uma integral com `floor`, `mod`, `round` e parecidas é recusada, mesmo fora do salto | `derivada(integral(mod(t; 1); t; 0; x); x; 2,3)` | O valor é o da própria função no ponto: `mod(2,3; 1)` |
| `0^0` dentro da integral vale 1 na derivada dela | `derivada(integral(0^((t - 1)^2); t; 0; x); x; 1)` dá 1 | Tire do integrando a potência de base zero |
| A derivada de uma integral que tem outra integral dentro passa do tempo com `=` | `V(x) := 15 - integral(3; s; 0; x)`, `M(x) := integral(V(s); s; 0; x)` e `derivada(M(x); x; 2) =` | O valor é o da função de dentro no ponto: `V(2) =` dá 9 |
| Com a seta, uma onda pequena somada a outra muito maior, as duas com módulo, pode perder a parte pequena, abaixo de um milionésimo | `integral(1000*abs(sen(x)) + 0,0001*abs(sen(2*x)); x; 0; 2*π) →` dá 4000,0002; o certo é 4000,0004 | Use o `=`, que dá o valor certo |
| Uma onda quadrada num período inteiro, com `=`, é recusada: o certo é 0 | `integral(sign(sen(x)); x; 0; 2*π) =` | Use a seta com `sign`: sai 0 |
| A derivada na borda do arco cosseno ao quadrado sai 0, com o selo "não conferido" | `derivada(acos(x)^2; x; 1) =`; o certo, pela esquerda, é -2 | Peça num ponto de dentro: em `1 - 10^(-12)` sai -2 |
| Algumas integrais duplas passam do tempo com `=`: com raiz quadrada, com módulo ou até o infinito | `integral(integral(sqrt(x)*y; x; 0; 1); y; 0; 1) =` | Use a seta: sai 1/3 |
| O seno retificado, por muitos ciclos ou em frequência alta, pode passar do tempo com `=` | `integral(abs(sin(5*x)); x; 0; 10) =` | Use a seta: sai cos(50)/5 + 31/5. Ou integre meio ciclo e multiplique |
| A seta não resolve o módulo de um seno vezes outra função | `integral(abs(sin(x))*exp(-x); x; 0; 10) →` | Use `=` |
| Até o infinito, a função que oscila sem parar não se confirma com `=` | `integral(sin(x)/x; x; 0; ∞) =` | Use a seta: sai π/2 |
| A função cresce depressa demais numa ponta | `integral(x^(-0,9); x; 0; 1) =` | Guarde a primitiva e subtraia: `F(x) := x^0,1/0,1` e `F(1)-F(0) =` dá 10 |
| Raiz que zera na ponta de cima de um trecho muito comprido | `integral(1/sqrt(10^10-x); x; 0; 10^10) =` | Use a seta: sai 200000 |

## Comparar e arredondar

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| O resultado coincide com um número exato em todos os algarismos conferidos, mas não há prova. A resposta sai como igual, com aviso | `integral(floor(x); x; 0; 5) == 10 =` dá 1 e avisa | Nada: o aviso só diz que falta a prova |
| Dois valores quase iguais, sem prova de que são iguais ou diferentes: a linha recusa | "Não foi possível confirmar o valor com precisão" | Arredonde antes de comparar: `round(x; 10) == round(y; 10)` |

## Somas

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| Com a taxa mensal tirada da anual, a soma das parcelas a valor presente menos o valor financiado é recusada a partir de 12 parcelas | `i := (1 + 12%)^(1/12) - 1` e `sum(k; 1; 12; PMT/(1 + i)^k) - 1000` | Peça só a soma, que dá 1000, ou o saldo final: `1000*(1 + i)^12 - PMT*((1 + i)^12 - 1)/i` dá 0 |
| `0^0` não tem valor, nem no primeiro termo de uma série de potências | com `x := 0`, `sum(k; 0; 3; x^k)` | Escreva o primeiro termo à parte: `1 + sum(k; 1; 3; x^k)` |

## Números muito grandes

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| Inteiro com dezenas de milhões de algarismos passa do tempo | `3^(10^8) =` | Trabalhe com o logaritmo: `10^8*log(3) =` dá 47712125,47: o número tem 47712126 algarismos |

## Temperatura e rotação

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| Somar ou multiplicar temperaturas passa a conta para kelvin, e o resultado não volta sozinho para °C | `Tm := (T1 + T2)/2` e `Tm = [°C]` | Peça `Tm - 0 [°C] = [Δ°C]`: com 80 °C e 20 °C, dá 50 |
| Não há a unidade rpm, porque `2·π·n` contaria duas vezes o 2π | `n := 1750 [rpm]` | Escreva `ω := (1750*2*π/60) [rad/s]` ou `f := (1750/60) [Hz]` |

## Escrita

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| Um ponto só, seguido de três algarismos, é recusado, porque pode ser milhar ou decimal | `1.000` | Escreva `1000` (mil) ou `1,000` (um) |
| O expoente depois da unidade é recusado, porque tem duas leituras | `5 [m]^2` | Escreva `5 [m^2]` ou `(5 [m])^2` |
| Na faixa com passo dentro de uma função, faltam os parênteses: sem eles, o primeiro número é outro argumento | `soma(0; 0,5..2)` dá 2 | Escreva `soma((0; 0,5..2))`, que dá 5 |
| `root(x; 3)` com letra não sai na resposta com a seta | `derivada(root(x; 3); x) →` | Escreva `x^(1/3)`, ou dê o ponto: `derivada(root(x; 3); x; 8) →` |
| Na tabela colada, a vírgula no fim da linha faz todas as vírgulas valerem como separador | Colar `1,5,` e `2,5,` dá duas colunas, uma com 1 e 2 e outra com 5 e 5 | Tire a vírgula do fim: com `1,5` e `2,5`, o quadro pergunta se a vírgula é do número |
| Colunas separadas por vírgula, sem título e com `%` ou unidade no fim da linha, entram como uma coluna só, com aviso | `795,50%` e `743,42%` viram 795,50 e 743,42, em %; podiam ser 795 e 50% | Ponha o título com a unidade e tire o `%` das células: `Lote,Umidade (%)` e `795,50` dão duas colunas |
| No campo do aluno sem unidade na fórmula, o aluno escreve a dele. Depois de salvar e reabrir, essa unidade faz parte da fórmula, e no campo só o número muda | O aluno escreveu `250 [g]`, salvou e queria `250 [kg]` | Escreva o valor na unidade que está lá: com `[g]`, 250 kg são 250000. Ou destranque a folha, selecione a definição, use Inserir → Campo do aluno → Deixar de ser campo e escreva a definição de novo |
| No campo do aluno com unidade na fórmula, a soma sem parênteses é recusada, porque a unidade fica só com o último número | `3+2`, num campo em kg | Escreva `(3+2)` ou `5` |
| Com o quadro da fórmula de um texto aberto, o Ctrl+S salva a folha sem o que está no quadro | Mudar `a+3=` para `a+10=` no quadro e apertar Ctrl+S: o arquivo fica com `a+3=` | Aperte Enter, que fecha o quadro, e depois Ctrl+S |
| `45°30` na tela é lido como 45° vezes 30 | `sen(45°30)` | Some os minutos: `sen(45° + (30/60)°)` |
| Autovalores que diferem menos de uma parte em 10¹⁶ podem sair fora de ordem | a matriz com 1 e 1 + 10⁻²⁰ na diagonal | Os valores estão certos; só a ordem pode trocar |
| Os autovalores de uma matriz 5×5 ou maior com determinante zero são recusados com `=` | `A := [2;-1;0;0;-1\|-1;2;-1;0;0\|0;-1;2;-1;0\|0;0;-1;2;-1\|-1;0;0;-1;2]` e `autovalores(A) =` | Use a seta: `autovalores(A) →` dá os cinco. O zero sai como um número perto de 10⁻⁴⁰ |
| Função sem parênteses com número colado é recusada, e a mensagem mostra as duas leituras | `cos 2x` | Escreva `cos(2x)` ou `cos(2)·x` |

## Tempo

Cada conta tem até 35 segundos, e a folha inteira, até 90. Uma integral ou derivada tem até 25 segundos de processador. Num computador lento ou ocupado, uma conta que costuma responder pode passar do tempo: calcule de novo com menos programas abertos.
O processo que calcula usa no máximo 1 GB de memória. Se uma conta pede mais, ela para e a linha avisa, sem travar o computador.

## Agente de IA

O uso do MC Livre por um agente de IA é experimental na 1.0. Confira na folha o que o agente escrever.
