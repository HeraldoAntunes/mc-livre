// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Receita sem rede do WebView2, a mesma do Giz na Tela 1.4.2 e do Giz Livre 1.17.0. O WebView2 abre conexões com a Microsoft por conta própria
// (SmartScreen, atualização de componentes, telemetria). A folha do MC Livre não usa a rede: os serviços de rede dele
// ficam desligados, o que sobrar vai para um proxy que não existe e nenhum nome da internet resolve.

use std::path::{Path, PathBuf};

pub const IDENTIFICADOR: &str = "br.gizlivre.mclivre";

pub const SEM_REDE: &str = "--disable-features=msWebOOUI,msPdfOOUI,msSmartScreenProtection,AutofillServerCommunication,OptimizationHints,MediaRouter,msEdgeTranslate --disable-background-networking --disable-component-update --disable-domain-reliability --disable-sync --no-pings --disable-client-side-phishing-detection --proxy-server=http://127.0.0.1:9 --proxy-bypass-list=<-loopback> --host-resolver-rules=\"MAP * ~NOTFOUND, EXCLUDE 127.0.0.1\"";

/// Pasta de dados do programa (%LOCALAPPDATA%\br.gizlivre.mclivre; MCLIVRE_DADOS a troca nos testes).
pub fn pasta_de_dados() -> Option<PathBuf> {
    match std::env::var_os("MCLIVRE_DADOS").filter(|v| !v.is_empty()) {
        Some(p) => Some(PathBuf::from(p)),
        None => Some(PathBuf::from(std::env::var_os("LOCALAPPDATA")?).join(IDENTIFICADOR)),
    }
}

/// Pasta do perfil do WebView2 deste programa (WEBVIEW2_USER_DATA_FOLDER a troca; os testes usam uma de rascunho).
pub fn perfil_do_webview2() -> Option<PathBuf> {
    let raiz = match std::env::var_os("WEBVIEW2_USER_DATA_FOLDER").filter(|v| !v.is_empty()) {
        Some(p) => PathBuf::from(p),
        None => PathBuf::from(std::env::var_os("LOCALAPPDATA")?).join(IDENTIFICADOR),
    };
    Some(raiz.join("EBWebView"))
}

/// O WebView2 abre sozinho uma conexão com a Microsoft quando o perfil já está registrado no `Local State`
/// (achado em testes). Apagar só esse arquivo antes de abrir a janela evita a conexão; o WebView2 o
/// recria. O MC Livre não guarda nada no WebView2. Só apaga se nenhum WebView2 estiver usando o perfil.
pub fn esquecer_perfil(perfil: &Path) -> bool {
    use std::os::windows::fs::OpenOptionsExt;
    let trava = perfil.join("lockfile");
    if trava.exists() && std::fs::OpenOptions::new().read(true).share_mode(0).open(&trava).is_err() {
        return false;
    }
    std::fs::remove_file(perfil.join("Local State")).is_ok()
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn argumentos_desligam_a_rede() {
        for item in ["--disable-background-networking", "--disable-component-update", "--no-pings",
                     "msSmartScreenProtection", "--proxy-server=http://127.0.0.1:9", "MAP * ~NOTFOUND"] {
            assert!(SEM_REDE.contains(item), "falta {item}");
        }
    }

    #[test]
    fn perfil_segue_a_variavel_de_ambiente() {
        std::env::set_var("WEBVIEW2_USER_DATA_FOLDER", r"C:\rascunho\wv2");
        assert_eq!(perfil_do_webview2().unwrap(), PathBuf::from(r"C:\rascunho\wv2\EBWebView"));
        std::env::remove_var("WEBVIEW2_USER_DATA_FOLDER");
    }

    #[test]
    fn apaga_so_o_local_state() {
        let pasta = std::env::temp_dir().join(format!("mclivre-teste-{}", std::process::id()));
        std::fs::create_dir_all(&pasta).unwrap();
        std::fs::write(pasta.join("Local State"), "{}").unwrap();
        std::fs::write(pasta.join("Preferences"), "{}").unwrap();
        assert!(esquecer_perfil(&pasta));
        assert!(!pasta.join("Local State").exists());
        assert!(pasta.join("Preferences").exists());
        std::fs::remove_dir_all(&pasta).unwrap();
    }

    #[test]
    fn nao_apaga_com_o_perfil_em_uso() {
        use std::os::windows::fs::OpenOptionsExt;
        let pasta = std::env::temp_dir().join(format!("mclivre-teste-uso-{}", std::process::id()));
        std::fs::create_dir_all(&pasta).unwrap();
        std::fs::write(pasta.join("Local State"), "{}").unwrap();
        std::fs::write(pasta.join("lockfile"), "").unwrap();
        let trava = std::fs::OpenOptions::new().read(true).share_mode(0).open(pasta.join("lockfile")).unwrap();
        assert!(!esquecer_perfil(&pasta));
        assert!(pasta.join("Local State").exists());
        drop(trava);
        std::fs::remove_dir_all(&pasta).unwrap();
    }
}
