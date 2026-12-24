// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT

// Entrada de compatibilidade para os roteiros históricos que chamam o desenho
// só com uma matriz de pontos, sem passar pelo MC. O aplicativo, a impressão
// e a cópia importam desenhoGrafico.ts diretamente. Este código da rc.11
// não faz parte do programa distribuído nem é usado com trechos do motor.
import { fatoresDaCurva } from './divisores.ts';
import { desenharGrafico as desenhar, type Serie, type DadosGrafico } from './desenhoGrafico.ts';
export * from './desenhoGrafico.ts';

/** Um fator muda de sinal dentro do passo e as duas inclinações externas
 * se opõem à ligação. A segunda condição evita cortar parcelas canceladas. */
function cruzaPolo(s: Serie, k: number, fatores: ((x: number) => number)[]): boolean {
  if (!fatores.length || k < 2 || k+1 >= s.x.length) return false;
  const x0 = s.x[k-1], x1 = s.x[k];
  const a = s.y[k-2], b = s.y[k-1], c = s.y[k], d = s.y[k+1];
  if (x0 === null || x1 === null || a === null || b === null || c === null || d === null) return false;
  if (!((a < b && b > c && c < d) || (a > b && b < c && c > d))) return false;
  return fatores.some(f => Math.sign(f(x0))*Math.sign(f(x1)) < 0);
}

/** Para y = A + B*x + C/(x-p), retiramos a reta que passa pelos dois
 * pontos do passo. Em coordenadas t de 0 a 1, t*(t-1)/(y-reta) é uma reta
 * que zera em p. Exigir o mesmo zero nos vizinhos, à precisão dos dados.
 * Para a tangente, conferir a fase contínua módulo π antes de separar. */
function poloEntre(s: Serie, k: number, racional: boolean, tangente: boolean): boolean {
  if (s.tipo !== 'funcao' || !k || !(racional || tangente)) return false;
  const b = s.x[k-1], c = s.x[k], v = s.y[k-1], w = s.y[k];
  if (b === null || c === null || v === null || w === null || b === c || v === w) return false;
  const fase = tangente ? Math.atan(v) : 0;
  const salto = tangente ? Math.atan(w)-fase : 0;
  const passo = salto - Math.sign(salto)*Math.PI;
  tangente = Math.abs(salto) > Math.PI/2 && Math.abs(passo) > 1e-10;
  const inicio = Math.max(0, Math.min(k-3, s.x.length-6));
  let provas = 0, t0 = 0, z0 = 0, inclinacao = 0;
  const fim = Math.min(inicio+6, s.x.length);
  // Começar pelas extremidades reduz o erro se o polo quase coincidir com uma amostra.
  for (let i = 0; i < fim-inicio; i++) {
    const j = i === 0 ? inicio : i === 1 ? fim-1 : inicio+i-1;
    if (j === k-1 || j === k) continue;
    const x = s.x[j], y = s.y[j];
    if (x === null || y === null) continue;
    const t = (x-b)/(c-b);
    if (!Number.isFinite(t) || (t >= 0 && t <= 1)) return false;
    if (tangente) {
      const volta = (Math.atan(y)-fase-t*passo)/Math.PI;
      tangente = Math.abs(volta-Math.round(volta)) <= 128*Number.EPSILON*(1+Math.abs(t));
    }
    if (racional) {
      const resto = (1-t)*(y-v)+t*(y-w);
      const z = t*(t-1)/resto;
      const escala = Math.abs(y)+Math.abs((1-t)*v)+Math.abs(t*w);
      if (Math.abs(resto) <= 64*Number.EPSILON*escala || !Number.isFinite(z) || z === 0) racional = false;
      else if (!provas) { t0 = t; z0 = z; }
      else if (provas === 1) {
        inclinacao = (z-z0)/(t-t0);
        const p = t0-z0/inclinacao;
        racional = p > 0 && p < 1;
      } else {
        const estimado = z0 + inclinacao*(t-t0);
        const erro = 256*Number.EPSILON*(Math.abs(z0)+Math.abs(estimado)+Math.abs(z));
        racional = Math.abs(estimado-z) <= erro;
      }
    }
    if (!racional && !tangente) return false;
    provas++;
  }
  return provas >= 3;
}

export function desenharGrafico(d: DadosGrafico, largura = 480, altura = 320): string {
  if (d.tres_d) return desenhar(d,largura,altura);
  const series = d.series.map(s => {
    if (s.tracado || s.tipo !== 'funcao' || s.modo === 'pontos') return s;
    const { fatores, ajuste } = fatoresDaCurva(s.nome,d.nome_x || 'x');
    const tangente = /(?:^|[^\p{L}\d_])(?:tan|tg)\s*\(/u.test(s.nome);
    const trechos: [number,number][] = [];
    let inicio = 0;
    for (let k=1; k<s.x.length; k++) {
      if ((!d.unidade_x && cruzaPolo(s,k,fatores)) || poloEntre(s,k,ajuste,tangente)) {
        if (k-inicio>1) trechos.push([inicio,k-1]);
        inicio=k;
      }
    }
    if (s.x.length-inicio>1) trechos.push([inicio,s.x.length-1]);
    return {...s,tracado:{trechos}};
  });
  return desenhar({...d,series},largura,altura);
}
