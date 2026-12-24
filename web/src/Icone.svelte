<!--
  MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
  SPDX-FileCopyrightText: 2026 Heraldo Antunes
  SPDX-License-Identifier: MIT
  um ícone próprio de web/icones/, embutido na montagem (nada buscado em tempo de uso).
  A cor segue o texto em volta (currentColor).
-->
<script lang="ts">
  const ARQUIVOS = import.meta.glob("../icones/*.svg", { query: "?raw", import: "default", eager: true }) as Record<string, string>;
  let { nome, tamanho = 18 }: { nome: string; tamanho?: number } = $props();
  const svg = $derived((ARQUIVOS[`../icones/${nome}.svg`] ?? "")
    .replace(/<!--[\s\S]*?-->\s*/g, "")
    .replace(/<title>[^<]*<\/title>/, "")
    .replace('width="24" height="24"', `width="${tamanho}" height="${tamanho}" aria-hidden="true" focusable="false"`));
</script>

<span class="icone">{@html svg}</span>

<style>
  .icone { display: inline-flex; vertical-align: middle; line-height: 0; }
</style>
