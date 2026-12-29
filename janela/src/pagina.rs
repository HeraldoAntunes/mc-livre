// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Abre no navegador do sistema uma página do repositório do MC Livre no GitHub: a de downloads (Sobre → Ver se há
// versão nova), a de relatar problema e a dos avisos de terceiros. O programa não consulta, não baixa e não instala
// versão nova; quem fala com o GitHub é o navegador, e só depois do clique.

/// O repositório do programa (o mesmo de PUBLICACAO em web/src/versaoNova.ts; testes/versao-nova.test.mjs confere).
const BASE: &str = "https://github.com/HeraldoAntunes/mc-livre";
/// O DOI do programa no Zenodo, que o Sobre mostra: só este começo e algarismos.
const DOI: &str = "https://doi.org/10.5281/zenodo.";

/// Só a página do repositório e o que vem abaixo dela, sem `..`, espaço, aspas nem nada que o Windows leia como comando.
pub fn pagina_permitida(url: &str) -> bool {
    url.strip_prefix(DOI).is_some_and(|n| (1..=12).contains(&n.len()) && n.bytes().all(|b| b.is_ascii_digit())) || url == BASE || url.strip_prefix(BASE).is_some_and(|r| r.starts_with('/') && r.len() < 200
        && !r.contains("..") && r.bytes().all(|b| b.is_ascii_alphanumeric() || b"/-_.#?=&".contains(&b)))
}

/// Abre a página no navegador do sistema (o clique é da pessoa; nada roda sozinho).
#[tauri::command]
pub fn abrir_pagina(url: String) -> Result<(), String> {
    if !pagina_permitida(&url) { return Err(crate::idioma::t("pagina.endereco_fora_pagina_programa").into()); }
    std::process::Command::new("explorer.exe").arg(&url).spawn().map(|_| ())
        .map_err(|e| crate::idioma::diz!("pagina.nao_consegui_abrir_navegador", valor = crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Outra)))
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn so_abre_pagina_do_repositorio() {
        assert!(pagina_permitida("https://github.com/HeraldoAntunes/mc-livre"));
        assert!(pagina_permitida("https://github.com/HeraldoAntunes/mc-livre/releases"));
        assert!(pagina_permitida("https://github.com/HeraldoAntunes/mc-livre/issues/new/choose"));
        assert!(pagina_permitida("https://github.com/HeraldoAntunes/mc-livre/blob/main/THIRD-PARTY-NOTICES.md"));
        assert!(pagina_permitida("https://doi.org/10.5281/zenodo.25613766"));
        for u in ["https://doi.org/10.5281/zenodo.", "https://doi.org/10.5281/zenodo.25613766/x", "https://doi.org/10.1000/1", "http://doi.org/10.5281/zenodo.1",
                  "https://doi.org/10.5281/zenodo.1234567890123", "https://github.com/HeraldoAntunes/mc-livre-falso", "https://github.com/outro/repo",
                  "http://github.com/HeraldoAntunes/mc-livre", "https://github.com/HeraldoAntunes/mc-livre/../x",
                  "https://github.com/HeraldoAntunes/mc-livre/a b", "https://github.com/HeraldoAntunes/mc-livre/\"x\"", ""] {
            assert!(!pagina_permitida(u), "{u}");
            assert_eq!(abrir_pagina(u.into()).unwrap_err(), "Endereço fora da página do programa.");
        }
    }
}
