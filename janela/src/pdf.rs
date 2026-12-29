// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// PDF pelo WebView2. PrintToPdf da própria janela, com a folha de estilo de impressão da
// página (sem grade, sem controles, com cabeçalho e rodapé desenhados pela página): PDF vetorial, texto pesquisável,
// tamanho de papel exato. Nada sai do PC. O arquivo temporário fica na pasta de dados e é apagado depois de lido.

use std::sync::mpsc;
use std::time::Duration;
use tauri::WebviewWindow;

pub const MIN_MM: f64 = 50.0;
pub const MAX_MM: f64 = 1200.0;

/// Papel em polegadas (o WebView2 pede polegadas), conferindo os limites.
pub fn papel_em_polegadas(largura_mm: f64, altura_mm: f64) -> Result<(f64, f64), String> {
    for v in [largura_mm, altura_mm] {
        if !v.is_finite() || !(MIN_MM..=MAX_MM).contains(&v) {
            return Err(crate::idioma::diz!("pdf.tamanho_papel_fora_aceito_mm", MIN_MM = MIN_MM, MAX_MM = MAX_MM));
        }
    }
    Ok((largura_mm / 25.4, altura_mm / 25.4))
}

#[cfg(windows)]
pub fn imprimir_em_pdf(janela: &WebviewWindow, destino: std::path::PathBuf, largura_mm: f64, altura_mm: f64)
    -> Result<(), String> {
    use webview2_com::Microsoft::Web::WebView2::Win32::{
        ICoreWebView2Environment6, ICoreWebView2_7, COREWEBVIEW2_PRINT_ORIENTATION_PORTRAIT,
    };
    use webview2_com::PrintToPdfCompletedHandler;
    use windows::core::{Interface, HSTRING};

    let (largura, altura) = papel_em_polegadas(largura_mm, altura_mm)?;
    let (tx, rx) = mpsc::channel::<Result<(), String>>();
    let tx_erro = tx.clone();
    janela.with_webview(move |wv| {
        let resultado = (|| -> Result<(), String> {
            unsafe {
                let core = wv.controller().CoreWebView2().map_err(|e| e.to_string())?;
                let core7: ICoreWebView2_7 = core.cast().map_err(|_| crate::idioma::t("pdf.webview2_antigo_demais_gerar_pdf").to_string())?;
                let env6: ICoreWebView2Environment6 = wv.environment().cast().map_err(|e| e.to_string())?;
                let ajustes = env6.CreatePrintSettings().map_err(|e| e.to_string())?;
                ajustes.SetOrientation(COREWEBVIEW2_PRINT_ORIENTATION_PORTRAIT).map_err(|e| e.to_string())?;
                ajustes.SetPageWidth(largura).map_err(|e| e.to_string())?;
                ajustes.SetPageHeight(altura).map_err(|e| e.to_string())?;
                for f in [ajustes.SetMarginTop(0.0), ajustes.SetMarginBottom(0.0), ajustes.SetMarginLeft(0.0),
                          ajustes.SetMarginRight(0.0)] {
                    f.map_err(|e| e.to_string())?;
                }
                ajustes.SetScaleFactor(1.0).map_err(|e| e.to_string())?;
                ajustes.SetShouldPrintBackgrounds(false).map_err(|e| e.to_string())?;
                ajustes.SetShouldPrintHeaderAndFooter(false).map_err(|e| e.to_string())?; // cabeçalho e rodapé são da página
                let tx_fim = tx.clone();
                let manipulador = PrintToPdfCompletedHandler::create(Box::new(move |hr, ok| {
                    let _ = tx_fim.send(if hr.is_ok() && ok { Ok(()) } else { Err(crate::idioma::t("pdf.nao_webview2_gerou_pdf").into()) });
                    Ok(())
                }));
                core7.PrintToPdf(&HSTRING::from(destino.as_os_str()), &ajustes, &manipulador)
                    .map_err(|e| e.to_string())?;
            }
            Ok(())
        })();
        if let Err(e) = resultado {
            let _ = tx_erro.send(Err(e));
        }
    }).map_err(|e| e.to_string())?;
    rx.recv_timeout(Duration::from_secs(120)).map_err(|_| crate::idioma::t("pdf.pdf_demorou_demais").to_string())?
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn papel_em_polegadas_confere_os_limites() {
        let (l, a) = papel_em_polegadas(210.0, 297.0).unwrap();
        assert!((l - 8.2677).abs() < 1e-4 && (a - 11.6929).abs() < 1e-4);
        let (l, a) = papel_em_polegadas(215.9, 279.4).unwrap();
        assert!((l - 8.5).abs() < 1e-9 && (a - 11.0).abs() < 1e-9);
        assert!(papel_em_polegadas(10.0, 297.0).is_err());
        assert!(papel_em_polegadas(210.0, f64::NAN).is_err());
        assert!(papel_em_polegadas(210.0, 5000.0).is_err());
    }
}
