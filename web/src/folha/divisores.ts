// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT

// Somente para conferir o sinal dos divisores nas abscissas da curva.
// O traçado continua a usar exclusivamente os pontos enviados pelo motor.
type Valor = (x: number) => number;
// Grau em relação à variável da curva. Uma função não polinomial ou desconhecida
// que depende da variável recebe Infinity. Parâmetros externos têm grau zero.
type Termo = [valor: Valor, grau: number];
const desconhecido: Valor = () => NaN;
const ordem = new Map([['+',10], ['-',10], ['*',20], ['/',22], ['^',30]]);

/** Subconjunto do texto linear de um gráfico (linear.py). Agrupamento,
 * sinal e precedência importam: 1/(x²-a) tem um divisor, não dois.
 * Nenhum nome é procurado em objetos da página ou no ambiente da folha. */
export function fatoresDaCurva(texto: string, variavel: string) {
  const vazio = { fatores: [] as Valor[], ajuste: false };
  if (texto.length > 10000) return vazio;
  const fonte = texto.replace(/[×·]/g,'*').replace(/−/g,'-').replace(/,/g,'.');
  const partes = fonte.match(/(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?|[\p{L}_][\p{L}\d_]*|\S/gu);
  if (!partes || partes.length > 512) return vazio;
  const termos: string[] = [];
  for (const t of partes) {
    // No gráfico um número seguido do nome da variável pode omitir o *.
    if (/^\p{L}/u.test(t) && /^[\d.]/.test(termos.at(-1) ?? '')) termos.push('*');
    termos.push(t);
  }
  const fatores: Valor[] = [];
  let i = 0, valido = true, chamadaExterna = false, afim = false;

  function divisor(v: Valor, grau: number) {
    if (grau === 0) return; // 1/3, por exemplo, não cria um segundo polo
    fatores.push(v);
    afim = grau === 1;
  }

  function grupo(): Termo {
    const v = expressao(0);
    if (termos[i++] !== ')') valido = false;
    return v;
  }

  function prefixo(): Termo {
    const t = termos[i++];
    if (t === '(') return grupo();
    if (t === '-' || t === '+') {
      const [v,g] = expressao(21);
      return [t === '-' ? x => -v(x) : v,g];
    }
    if (!t) { valido = false; return [desconhecido,0]; }
    if (/^[\d.]/.test(t)) {
      const n = Number(t);
      return [() => n,0];
    }
    if (!/^[\p{L}_]/u.test(t)) { valido = false; return [desconhecido,0]; }
    if (termos[i] !== '(') {
      if (t === variavel) return [x => x,1];
      if (t === 'pi' || t === 'π') return [() => Math.PI,0];
      return [desconhecido,0];
    }
    i++;
    const [arg,g] = grupo();
    return [chamada(t,arg),g ? Infinity : 0];
  }

  function chamada(t: string, arg: Valor): Valor {
    const seno: Valor = x => Math.sin(arg(x)), cos: Valor = x => Math.cos(arg(x));
    switch (t) {
      case 'sin': case 'sen': return seno;
      case 'cos': return cos;
      case 'tan': case 'tg': fatores.push(cos); return x => Math.tan(arg(x));
      case 'sec': fatores.push(cos); return x => 1/cos(x);
      case 'csc': fatores.push(seno); return x => 1/seno(x);
      case 'cot': fatores.push(seno); return x => 1/Math.tan(arg(x));
      case 'exp': return x => Math.exp(arg(x));
      case 'ln': return x => Math.log(arg(x));
      case 'sqrt': return x => Math.sqrt(arg(x));
      case 'abs': return x => Math.abs(arg(x));
      default: chamadaExterna = true; return desconhecido;
    }
  }

  function expressao(minimo: number): Termo {
    let valor = prefixo();
    while (valido) {
      const op = termos[i], p = ordem.get(op);
      if (p === undefined || p < minimo) break;
      i++;
      const [a,ga] = valor, [b,gb] = expressao(op === '^' ? p : p+1);
      switch (op) {
        case '+': valor = [x => a(x)+b(x),Math.max(ga,gb)]; break;
        case '-': valor = [x => a(x)-b(x),Math.max(ga,gb)]; break;
        case '*': valor = [x => a(x)*b(x),ga+gb]; break;
        case '/': divisor(b,gb); valor = [x => a(x)/b(x),gb ? Infinity : ga]; break;
        case '^':
          // Um expoente constante negativo põe a base no denominador.
          if (gb === 0 && b(0) < 0) divisor(a,ga);
          valor = [x => a(x)**b(x),ga || gb ? Infinity : 0];
          break;
      }
    }
    return valor;
  }

  expressao(0);
  if (!valido || i !== termos.length) return vazio;
  // Algumas séries só têm um rótulo. Quando há expressão, uma divisão
  // interna (por exemplo, por x+2) não autoriza um corte no divisor externo.
  const ajuste = fatores.length === 0 ? termos.length === 1 || chamadaExterna : fatores.length === 1 && afim;
  return { fatores, ajuste };
}
