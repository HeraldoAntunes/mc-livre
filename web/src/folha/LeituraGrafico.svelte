<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  A leitura das coordenadas por cima do gráfico (leituraGrafico.ts), do tamanho do desenho. Não pega o mouse e não vai para o papel.
-->
<script lang="ts">
  import type { Leitura } from "./leituraGrafico";
  let { leitura, esquerda, topo }: { leitura: Leitura; esquerda: number; topo: number } = $props();
</script>

<svg class="leitura" viewBox="0 0 480 320" width="480" height="320" aria-hidden="true" style="left: {esquerda}px; top: {topo}px">
  <line x1={leitura.px} y1={leitura.py} x2={leitura.px} y2={leitura.quadro.y + leitura.quadro.h} />
  <line x1={leitura.quadro.x} y1={leitura.py} x2={leitura.px} y2={leitura.py} />
  {#if leitura.calculado}<circle cx={leitura.px} cy={leitura.py} r="4.5" />{/if}
  <rect x={leitura.caixa.x} y={leitura.caixa.y} width={leitura.caixa.w} height={leitura.caixa.h} rx="3" />
  {#each leitura.linhas as l, k (k)}<text x={leitura.caixa.x + 6} y={leitura.caixa.y + 17 + k * 16}>{l}</text>{/each}
</svg>

<style>
  .leitura { position: absolute; z-index: 3; pointer-events: none; overflow: visible; font-family: "Segoe UI", sans-serif; }
  line { stroke: #5a5a55; stroke-width: 0.8; stroke-dasharray: 3 3; }
  circle { fill: none; stroke: #1d1d1b; stroke-width: 1.6; }
  rect { fill: #ffffff; fill-opacity: 0.95; stroke: #5a5a55; stroke-width: 0.8; }
  text { font-size: 13px; fill: #1d1d1b; }
  @media print { .leitura { display: none; } }
</style>
