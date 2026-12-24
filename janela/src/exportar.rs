// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// PDF e imagem pelo agente com o MC Livre fechado. O servidor MCP (motor/mc_motor/mcp/janela.py) abre o MCLivre.exe
// com `--so-exportar`: sem tela de abertura, sem caixa de aviso, sem botão na barra de tarefas, sem tomar o foco e
// com a janela fora de todas as telas. A janela precisa existir e estar "visível" (escondida, o WebView2 recusa a
// criação, 0x80070578); fora das telas, ninguém a vê. A conversa é a mesma da janela aberta (agente.rs, por
// arquivos, sem porta): a página atende um pedido de exportar e fecha o programa. Se algo prender, o prazo fecha.
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::Duration;

pub const ARGUMENTO: &str = "--so-exportar";
/// Prazo do processo inteiro: depois disso ele sai sozinho, aconteça o que acontecer.
pub const PRAZO: Duration = Duration::from_secs(120);
/// Tamanho da janela (pontos lógicos): o bastante para a folha montar como na tela.
pub const LARGURA: f64 = 1100.0;
pub const ALTURA: f64 = 850.0;
/// Folga entre a janela e a tela mais próxima (pontos físicos).
const FOLGA: f64 = 2000.0;
/// Argumentos a mais do WebView2: fora das telas, o Chromium daria a janela por encoberta e pararia a página (os
/// quadros de animação e os relógios, que a folha usa para medir antes do PDF). Entram na mesma lista de
/// `--disable-features` da receita sem rede (com duas listas, o Chromium só lê uma).
pub const SEM_PAUSA: &str = "--disable-backgrounding-occluded-windows --disable-renderer-backgrounding --disable-background-timer-throttling";

static LIGADO: AtomicBool = AtomicBool::new(false);

pub fn pedido_nos_argumentos<I: IntoIterator<Item = String>>(args: I) -> bool {
    args.into_iter().skip(1).any(|a| a == ARGUMENTO)
}

pub fn ligar() { LIGADO.store(true, Ordering::SeqCst); }
pub fn ligado() -> bool { LIGADO.load(Ordering::SeqCst) }

/// Os argumentos do WebView2 no modo de exportar: a receita sem rede com a oclusão desligada.
pub fn argumentos_do_webview(sem_rede: &str) -> String {
    let base = sem_rede.replacen("--disable-features=", "--disable-features=CalculateNativeWinOcclusion,", 1);
    format!("{base} {SEM_PAUSA}")
}

/// Uma tela: canto e tamanho em pontos físicos, e a escala dela (na ordem em que o sistema as lista).
#[derive(Debug, Clone, Copy)]
pub struct Tela { pub x: i32, pub y: i32, pub w: u32, pub h: u32, pub escala: f64 }

type Retangulo = (f64, f64, f64, f64);

fn toca(a: Retangulo, t: &Tela) -> bool {
    let b = (t.x as f64, t.y as f64, t.x as f64 + t.w as f64, t.y as f64 + t.h as f64);
    a.0 < b.2 && a.2 > b.0 && a.1 < b.3 && a.3 > b.1
}

/// Onde a janela vai parar se pedirmos o canto `p` (pontos lógicos), pela regra do tao 0.37 (janela.rs, `init`): ele
/// percorre as telas na ordem, converte o ponto pela escala de cada uma e fica com a primeira que o contém (bordas
/// valem); fora de todas, o Windows escolhe o lugar (CW_USEDEFAULT), em cima da tela. Devolve o retângulo físico, ou
/// nada nesse caso.
pub fn onde_nasce(telas: &[Tela], p: (f64, f64), largura: f64, altura: f64) -> Option<Retangulo> {
    telas.iter().find_map(|t| {
        let (x, y) = ((p.0 * t.escala).round(), (p.1 * t.escala).round());
        let dentro = t.x as f64 <= x && x <= (t.x as f64 + t.w as f64) && t.y as f64 <= y && y <= (t.y as f64 + t.h as f64);
        dentro.then(|| (x, y, x + largura * t.escala, y + altura * t.escala))
    })
}

/// Onde pedir a janela ao nascer (pontos lógicos). O tao não aceita um lugar fora das telas (troca pelo lugar que o
/// Windows escolhe, em cima da tela: foi o que a prova mostrou); aceita a borda. Então a janela nasce encostada no
/// canto de baixo à direita de uma tela, por fora, num canto que não toca em nenhuma outra. Nenhum canto serve
/// (telas em volta de todos): nada, e o modo de exportar desiste.
pub fn lugar_ao_nascer(telas: &[Tela], largura: f64, altura: f64) -> Option<(f64, f64)> {
    telas.iter().map(|t| ((t.x as f64 + t.w as f64) / t.escala, (t.y as f64 + t.h as f64) / t.escala))
        .find(|&p| onde_nasce(telas, p, largura, altura).is_some_and(|r| !telas.iter().any(|t| toca(r, t))))
}

/// Para onde levar a janela depois de nascer (pontos físicos; o SetWindowPos não confere telas): à esquerda e acima
/// de todas, com folga.
pub fn longe_das_telas(telas: &[Tela], largura: f64, altura: f64) -> (i32, i32) {
    let esquerda = telas.iter().map(|t| t.x).min().unwrap_or(0).min(0) as f64;
    let topo = telas.iter().map(|t| t.y).min().unwrap_or(0).min(0) as f64;
    let maior = telas.iter().map(|t| t.escala).fold(1.0_f64, f64::max);
    ((esquerda - largura * maior - FOLGA) as i32, (topo - altura * maior - FOLGA) as i32)
}

/// O dono escondido da janela de exportar (prova da 14k: ela aparecia no Alt+Tab nos ~3 s). O Alt+Tab mostra a
/// janela sem dono e a que tem WS_EX_APPWINDOW; a janela com dono, sem esse estilo, fica de fora, e também da barra de
/// tarefas. O dono é uma janela STATIC que nunca aparece: WS_POPUP sem WS_VISIBLE, com WS_EX_TOOLWINDOW (nem ela vai
/// para o Alt+Tab) e WS_EX_NOACTIVATE. Com dono, o tao cria a folha sem WS_EX_APPWINDOW desde o nascimento (não o
/// devolve ao mexer nos estilos depois, como faria com um WS_EX_TOOLWINDOW posto por fora); a folha continua
/// visível, que o WebView2 pede.
pub const ESTILO_DO_DONO: u32 = 0x8000_0000; // WS_POPUP
pub const ESTILO_EX_DO_DONO: u32 = 0x0000_0080 | 0x0800_0000; // WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
#[cfg(test)]
const WS_VISIBLE: u32 = 0x1000_0000;
#[cfg(test)]
const WS_EX_APPWINDOW: u32 = 0x0004_0000;

#[link(name = "user32")]
extern "system" {
    fn CreateWindowExW(ex: u32, classe: *const u16, titulo: *const u16, estilo: u32, x: i32, y: i32, l: i32, a: i32,
        pai: isize, menu: isize, inst: isize, p: *const std::ffi::c_void) -> isize;
}

/// Cria o dono escondido (fica até o processo sair). Nada se o Windows recusar: aí a folha nasce sem dono, como antes.
pub fn dono_escondido() -> Option<isize> {
    let classe: Vec<u16> = "STATIC".encode_utf16().chain(std::iter::once(0)).collect();
    let titulo: Vec<u16> = vec![0];
    let h = unsafe { CreateWindowExW(ESTILO_EX_DO_DONO, classe.as_ptr(), titulo.as_ptr(), ESTILO_DO_DONO, 0, 0, 0, 0, 0, 0,
        0, std::ptr::null()) };
    (h != 0).then_some(h)
}

/// O prazo: o processo sai sozinho depois de `PRAZO`, e tira a entrada dele do `abertos.json`.
pub fn vigiar_prazo() {
    std::thread::spawn(|| {
        std::thread::sleep(PRAZO);
        if let Some(d) = crate::sem_rede::pasta_de_dados() { crate::agente::retirar(&d, std::process::id()); }
        std::process::exit(3);
    });
}

#[cfg(test)]
mod testes {
    use super::*;

    fn casos() -> Vec<Vec<Tela>> {
        vec![
            vec![Tela { x: 0, y: 0, w: 1920, h: 1080, escala: 1.0 }],
            vec![Tela { x: 0, y: 0, w: 2880, h: 1800, escala: 2.0 }],
            // a do PC da prova: três telas lado a lado
            vec![Tela { x: 0, y: 0, w: 1920, h: 1080, escala: 1.0 }, Tela { x: 1920, y: 0, w: 1920, h: 1080, escala: 1.0 },
                 Tela { x: 3840, y: 0, w: 1600, h: 1080, escala: 1.0 }],
            vec![Tela { x: 0, y: 0, w: 1920, h: 1080, escala: 1.25 }, Tela { x: -2560, y: -400, w: 2560, h: 1440, escala: 1.0 }],
            vec![Tela { x: 0, y: 0, w: 1366, h: 768, escala: 1.0 }, Tela { x: 1366, y: 0, w: 3840, h: 2160, escala: 1.5 }],
            // a de baixo à direita da primeira: o canto da primeira toca nela, o da segunda serve
            vec![Tela { x: 0, y: 0, w: 1920, h: 1080, escala: 1.0 }, Tela { x: 1000, y: 1080, w: 1920, h: 1080, escala: 1.0 }],
        ]
    }

    #[test]
    fn janela_nasce_fora_de_todas_as_telas_e_vai_para_longe() {
        for telas in casos() {
            let p = lugar_ao_nascer(&telas, LARGURA, ALTURA).unwrap_or_else(|| panic!("sem canto: {telas:?}"));
            let r = onde_nasce(&telas, p, LARGURA, ALTURA).expect("o tao aceita o canto");
            assert!(!telas.iter().any(|t| toca(r, t)), "a janela toca numa tela: {telas:?} -> {r:?}");
            let (x, y) = longe_das_telas(&telas, LARGURA, ALTURA);
            let longe = (x as f64, y as f64, x as f64 + LARGURA * 2.0, y as f64 + ALTURA * 2.0);
            assert!(!telas.iter().any(|t| toca(longe, t)) && x > -32000 && y > -32000);
        }
    }

    #[test]
    fn fora_das_telas_o_tao_poe_a_janela_em_cima_da_tela() {
        // o que a prova mostrou: pedir (-5000, -5000) não vale; o tao deixa o Windows escolher
        let telas = &casos()[0];
        assert!(onde_nasce(telas, (-5000.0, -5000.0), LARGURA, ALTURA).is_none());
        // a escala muda o canto: na tela de 200 %, o canto lógico é metade do físico
        let dupla = vec![Tela { x: 0, y: 0, w: 2880, h: 1800, escala: 2.0 }];
        assert_eq!(lugar_ao_nascer(&dupla, LARGURA, ALTURA), Some((1440.0, 900.0)));
    }

    #[test]
    fn dono_nunca_aparece_nem_no_alt_tab() {
        assert_eq!(ESTILO_DO_DONO & WS_VISIBLE, 0, "o dono nasce escondido");
        assert_ne!(ESTILO_EX_DO_DONO & 0x80, 0, "WS_EX_TOOLWINDOW: o dono fica fora do Alt+Tab");
        assert_eq!(ESTILO_EX_DO_DONO & WS_EX_APPWINDOW, 0);
        assert_ne!(ESTILO_EX_DO_DONO & 0x0800_0000, 0, "WS_EX_NOACTIVATE: não rouba o foco");
    }

    #[test]
    fn argumento_e_webview() {
        assert!(pedido_nos_argumentos(["MCLivre.exe".into(), ARGUMENTO.into()]));
        assert!(!pedido_nos_argumentos(["MCLivre.exe".into()]));
        assert!(!pedido_nos_argumentos([ARGUMENTO.to_string()]), "o nome do programa não conta");
        let a = argumentos_do_webview(crate::sem_rede::SEM_REDE);
        assert_eq!(a.matches("--disable-features=").count(), 1, "uma lista só");
        assert!(a.contains("--disable-features=CalculateNativeWinOcclusion,msWebOOUI"));
        assert!(a.contains("--proxy-server=http://127.0.0.1:9") && a.contains("--disable-backgrounding-occluded-windows"));
    }
}
