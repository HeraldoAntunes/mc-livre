# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
#
# Monta o MCLivre.exe para a publicação (conferido no VirusTotal antes): a interface (web/dist), depois o exe em release, sem o
# caminho do PC dentro. O Rust grava o caminho das bibliotecas (pasta do usuário\.cargo) nas mensagens de erro: a
# troca vem do --remap-path-prefix, como no Giz na Tela. Fica aqui, e não num .cargo\config.toml versionado, para não
# gravar caminho nenhum no repositório. No fim, confere o exe e falha se sobrar o caminho do usuário ou do projeto.
# Rodar dentro de janela\: pwsh -NoProfile -File montar.ps1
$ErrorActionPreference = 'Stop'
$janela = $PSScriptRoot
$raiz = Split-Path $janela -Parent
# A cópia files/mN usa a mesma pasta temporária que a raiz e o empacotador.
$destinoCargo = & python -I -B -X utf8 (Join-Path $raiz 'scripts\montar_porta.py') --destino-cargo
if ($LASTEXITCODE -ne 0 -or !$destinoCargo -or ![IO.Path]::IsPathFullyQualified($destinoCargo)) {
  throw 'Não foi possível determinar a pasta de compilação do MC Livre.'
}

Push-Location (Join-Path $raiz 'web')
try {
  $env:IBM_TELEMETRY_DISABLED = 'true'
  # conferência de nomes e tipos da tela (svelte-check): nome que não existe derruba a montagem
  npx svelte-check --tsconfig ./tsconfig.check.json --threshold error --output human
  if ($LASTEXITCODE -ne 0) { throw 'a conferência da interface (svelte-check) achou erro' }
  npx vite build --logLevel error
  if ($LASTEXITCODE -ne 0) { throw 'a montagem da interface falhou' }
} finally { Pop-Location }

Push-Location $janela
try {
  $env:CARGO_ENCODED_RUSTFLAGS = "--remap-path-prefix=$env:USERPROFILE=~$([char]0x1f)--remap-path-prefix=$raiz=.$([char]0x1f)--remap-path-prefix=$destinoCargo=./janela/target"
  # o ícone e a interface entram pelo build.rs: força a releitura
  (Get-Item build.rs).LastWriteTime = Get-Date
  cargo build --release --offline --target-dir "$destinoCargo"
  if ($LASTEXITCODE -ne 0) { throw 'a montagem do exe falhou' }
} finally { Pop-Location; Remove-Item Env:CARGO_ENCODED_RUSTFLAGS -ErrorAction SilentlyContinue }

$exe = Join-Path $destinoCargo 'release\MCLivre.exe'
$bytes = [IO.File]::ReadAllBytes($exe)
$texto = [Text.Encoding]::GetEncoding(28591).GetString($bytes)  # latin-1: um byte, um caractere
foreach ($proibido in @($env:USERPROFILE, $raiz, $destinoCargo, "\$($env:USERNAME)\")) {
  if ($proibido -and $texto.IndexOf($proibido, [StringComparison]::OrdinalIgnoreCase) -ge 0) {
    throw "o exe leva um caminho do PC: $proibido"
  }
}
"MCLivre.exe $((Get-FileHash $exe -Algorithm SHA256).Hash.ToLower()) (sem caminhos do PC)"
