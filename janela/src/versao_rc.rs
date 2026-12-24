// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Versão de teste no VERSIONINFO do Windows (auditoria, achado 18). As montagens
// de teste levam `X.Y.Z-rc.N`. O FILEVERSION do Windows são quatro números, sem texto: o tauri-build põe o sufixo
// nas linhas de texto (FileVersion e ProductVersion), mas o número sairia X.Y.Z.0 para toda candidata, igual ao da
// final. Por isso o build.rs passa ao tauri-build a versão `X.Y.Z-rc.N+N`: o número depois do + vira o quarto campo
// (X.Y.Z.N), e o texto fica `X.Y.Z-rc.N+N` (o +N é metadado de montagem do semver: não muda a ordem das versões).
// Só o recurso do exe muda; o programa, o Sobre e os zips continuam `X.Y.Z-rc.N`. Usado pelo build.rs (#[path]).

/// A versão para o VERSIONINFO: `Some("X.Y.Z-rc.N+N")` para uma candidata; `None` para a final (fica como está).
pub fn versao_do_recurso(versao: &str) -> Option<String> {
    let (base, rc) = versao.split_once("-rc.")?;
    let numeros: Vec<&str> = base.split('.').collect();
    if numeros.len() != 3 || !numeros.iter().all(|n| !n.is_empty() && n.bytes().all(|b| b.is_ascii_digit())) {
        return None;
    }
    let n: u16 = rc.parse().ok()?;
    Some(format!("{versao}+{n}"))
}

/// A versão gravada no tauri.conf.json (o primeiro "version" do arquivo), sem ler JSON inteiro.
pub fn versao_do_conf(texto: &str) -> Option<String> {
    let i = texto.find("\"version\"")?;
    let resto = &texto[i + 9..];
    let abre = resto.find('"')? + 1;
    let fecha = resto[abre..].find('"')? + abre;
    Some(resto[abre..fecha].to_string())
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn candidata_ganha_o_quarto_numero() {
        assert_eq!(versao_do_recurso("1.0.0-rc.1").as_deref(), Some("1.0.0-rc.1+1"));
        assert_eq!(versao_do_recurso("1.2.3-rc.12").as_deref(), Some("1.2.3-rc.12+12"));
    }

    #[test]
    fn final_e_sufixo_estranho_ficam_como_estao() {
        assert_eq!(versao_do_recurso("1.0.0"), None);
        assert_eq!(versao_do_recurso("1.0.0-beta.1"), None);
        assert_eq!(versao_do_recurso("1.0-rc.1"), None);
        assert_eq!(versao_do_recurso("1.0.0-rc.x"), None);
        assert_eq!(versao_do_recurso("1.0.0-rc.70000"), None); // não cabe nos 16 bits do campo
    }

    #[test]
    fn le_a_versao_do_tauri_conf() {
        let conf = include_str!("../tauri.conf.json");
        let v = versao_do_conf(conf).unwrap();
        assert!(v.starts_with(char::is_numeric), "{v}");
        assert_eq!(versao_do_conf("{\n  \"version\": \"1.0.0-rc.2\",\n}").as_deref(), Some("1.0.0-rc.2"));
    }

    #[test]
    fn o_quarto_campo_e_o_numero_depois_do_mais() {
        // o to_winres_version do tauri-build 2.7.6 lê o metadado depois do + como u16 e o põe no quarto campo
        let r = versao_do_recurso("1.0.0-rc.3").unwrap();
        assert_eq!(r.split_once('+').unwrap().1.parse::<u16>().unwrap(), 3);
    }
}
