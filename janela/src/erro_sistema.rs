// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Erro do sistema dito com as nossas palavras (prova da rc.1 na VM, achado 3: a pergunta do fechar mostrava "Acesso
// negado. (os error 5)"). A frase, no idioma da tela, vai na frente; o texto do Windows e o código vão depois de MARCA_DETALHE,
// que a página separa e mostra só num detalhe recolhido (web/src/erroSistema.ts). Nas caixas do Windows do instalador
// fica só a frase.
use std::io::{Error, ErrorKind};

/// Separa a frase do detalhe técnico. A página procura exatamente este texto (web/src/erroSistema.ts).
pub const MARCA_DETALHE: &str = "\n[detalhe] ";

/// O que se tentava fazer: muda a frase do acesso negado.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Acao { Gravar, Substituir, Ler, Outra }

/// A frase no idioma em uso, sem código nem texto do Windows.
pub fn frase(e: &Error, acao: Acao) -> &'static str {
    if acao == Acao::Substituir {
        match e.raw_os_error() {
            Some(32 | 33 | 1224) => return crate::idioma::t("erro_sistema.arquivo_uso_feche_outra_copia"),
            _ if e.kind() == ErrorKind::PermissionDenied =>
                return crate::idioma::t("erro_sistema.windows_recusou_substituicao_arquivo_feche"),
            _ => {}
        }
    }
    match e.raw_os_error() {
        Some(5) => match acao {
            Acao::Gravar => crate::idioma::t("erro_sistema.nao_pasta_permite_gravar"),
            Acao::Ler => crate::idioma::t("erro_sistema.nao_windows_deixou_ler_arquivo"),
            Acao::Outra | Acao::Substituir => crate::idioma::t("erro_sistema.windows_negou_acesso"),
        },
        Some(2) | Some(3) => crate::idioma::t("erro_sistema.arquivo_pasta_existe"),
        Some(32) | Some(33) | Some(1224) => crate::idioma::t("erro_sistema.arquivo_aberto_outro_programa"),
        Some(39) | Some(112) => crate::idioma::t("erro_sistema.disco_cheio"),
        Some(19) => crate::idioma::t("erro_sistema.disco_protegido_contra_gravacao"),
        Some(21) => crate::idioma::t("erro_sistema.nao_disco_pronto"),
        Some(80) | Some(183) => crate::idioma::t("erro_sistema.existe_arquivo_esse_nome"),
        Some(111) | Some(206) => crate::idioma::t("erro_sistema.caminho_longo_demais"),
        Some(123) => crate::idioma::t("erro_sistema.nome_caracteres_windows_aceita"),
        Some(109) | Some(232) | Some(233) => crate::idioma::t("erro_sistema.ligacao_outro_programa_fechou"),
        Some(225) => crate::idioma::t("erro_sistema.antivirus_bloqueou_arquivo"),
        Some(1260) => crate::idioma::t("erro_sistema.regra_windows_bloqueou_programa"),
        Some(193) | Some(216) => crate::idioma::t("erro_sistema.nao_programa_deste_windows_danificado"),
        Some(53) | Some(64) | Some(67) | Some(1231) => crate::idioma::t("erro_sistema.pasta_rede_respondeu"),
        _ => match e.kind() {
            ErrorKind::PermissionDenied if acao == Acao::Gravar => crate::idioma::t("erro_sistema.nao_pasta_permite_gravar"),
            ErrorKind::PermissionDenied => crate::idioma::t("erro_sistema.windows_negou_acesso"),
            ErrorKind::NotFound => crate::idioma::t("erro_sistema.arquivo_pasta_existe"),
            ErrorKind::AlreadyExists => crate::idioma::t("erro_sistema.existe_arquivo_esse_nome"),
            _ => crate::idioma::t("erro_sistema.windows_recusou_operacao"),
        },
    }
}

/// O detalhe técnico: o código e o texto do Windows, como vieram.
pub fn detalhe(e: &Error) -> String {
    match e.raw_os_error() {
        Some(n) => crate::idioma::diz!("erro_sistema.codigo_windows", n = n, e = e),
        None => e.to_string(),
    }
}

/// Frase e detalhe, separados por MARCA_DETALHE, para a página.
pub fn explicar(e: &Error, acao: Acao) -> String {
    format!("{}{MARCA_DETALHE}{}", frase(e, acao), detalhe(e))
}

/// Só a frase de uma mensagem (para as caixas do Windows, que não recolhem o detalhe).
pub fn sem_detalhe(mensagem: &str) -> &str {
    mensagem.split(MARCA_DETALHE).next().unwrap_or(mensagem)
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn acesso_negado_ao_gravar_vira_frase_nossa() {
        let e = Error::from_raw_os_error(5);
        let m = explicar(&e, Acao::Gravar);
        let (frase, det) = m.split_once(MARCA_DETALHE).unwrap();
        assert_eq!(frase, "a pasta não permite gravar");
        assert!(!frase.contains("os error") && !frase.contains('5'), "{frase}");
        assert!(det.starts_with("código 5 do Windows"), "o código fica no detalhe: {det}");
        assert_eq!(sem_detalhe(&m), "a pasta não permite gravar");
    }

    #[test]
    fn os_erros_comuns_tem_frase_e_nenhuma_traz_o_codigo() {
        for (n, esperado) in [(2, "não existe"), (3, "não existe"), (32, "aberto em outro programa"), (112, "cheio"),
                              (39, "cheio"), (19, "protegido"), (206, "longo demais"), (123, "caracteres"),
                              (53, "rede"), (232, "fechou"), (225, "antivírus"), (9999, "recusou")] {
            let f = frase(&Error::from_raw_os_error(n), Acao::Outra);
            assert!(f.contains(esperado), "{n}: {f}");
            assert!(!f.contains("error") && !f.chars().any(|c| c.is_ascii_digit()), "{n}: {f}");
        }
        assert_eq!(frase(&Error::from_raw_os_error(5), Acao::Ler), "o Windows não deixou ler o arquivo");
        assert_eq!(frase(&Error::from(ErrorKind::PermissionDenied), Acao::Gravar), "a pasta não permite gravar");
    }

    #[test]
    fn nenhum_erro_do_sistema_chega_cru_a_tela() {
        // as mensagens que a página mostra passam por explicar: nenhum `e.to_string()` de erro de arquivo
        for (nome, fonte) in [("main.rs", include_str!("main.rs")), ("recuperacao.rs", include_str!("recuperacao.rs")),
                              ("dialogo.rs", include_str!("dialogo.rs")), ("agente.rs", include_str!("agente.rs")),
                              ("pagina.rs", include_str!("pagina.rs")), ("motor.rs", include_str!("motor.rs")),
                              ("instalador.rs", include_str!("instalador.rs"))] {
            for (i, l) in fonte.lines().enumerate() {
                let arquivo = ["std::fs::", "gravar_atomico("].iter().any(|t| l.contains(t));
                let cru = l.contains("map_err(|e| e.to_string())") || l.contains(": {e}\"");
                assert!(!(arquivo && cru), "{nome}:{}: {l}", i + 1);
                assert!(!l.contains("({e})"), "o texto do Windows entre parênteses: {nome}:{}: {l}", i + 1);
            }
        }
    }
}
