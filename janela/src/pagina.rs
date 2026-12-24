// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Abre no navegador do sistema uma página do repositório do MC Livre no GitHub: a de downloads (Sobre → Ver se há
// versão nova), a de relatar problema e a dos avisos de terceiros. O programa não consulta, não baixa e não instala
// versão nova; quem fala com o GitHub é o navegador, e só depois do clique.

/// O repositório do programa (o mesmo de PUBLICACAO em web/src/versaoNova.ts; testes/versao-nova.test.mjs confere).
const BASE: &str = "https://github.com/HeraldoAntunes/mc-livre";

/// Só a página do repositório e o que vem abaixo dela, sem `..`, espaço, aspas nem nada que o Windows leia como comando.
pub fn pagina_permitida(url: &str) -> bool {
    url == BASE || url.strip_prefix(BASE).is_some_and(|r| r.starts_with('/') && r.len() < 200
        && !r.contains("..") && r.bytes().all(|b| b.is_ascii_alphanumeric() || b"/-_.#?=&".contains(&b)))
}

/// Abre a página no navegador do sistema (o clique é da pessoa; nada roda sozinho).
#[tauri::command]
pub fn abrir_pagina(url: String) -> Result<(), String> {
    if !pagina_permitida(&url) { return Err("Endereço fora da página do programa.".into()); }
    std::process::Command::new("explorer.exe").arg(&url).spawn().map(|_| ())
        .map_err(|e| format!("não consegui abrir o navegador: {}", crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Outra)))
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
        for u in ["https://github.com/HeraldoAntunes/mc-livre-falso", "https://github.com/outro/repo",
                  "http://github.com/HeraldoAntunes/mc-livre", "https://github.com/HeraldoAntunes/mc-livre/../x",
                  "https://github.com/HeraldoAntunes/mc-livre/a b", "https://github.com/HeraldoAntunes/mc-livre/\"x\"", ""] {
            assert!(!pagina_permitida(u), "{u}");
            assert_eq!(abrir_pagina(u.into()).unwrap_err(), "Endereço fora da página do programa.");
        }
    }
}
