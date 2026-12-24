// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// a janela da folha nasce no lugar e no tamanho certos, sem pular depois de aberta. O
// lugar da última vez fica em <pasta de dados>\lugar.json (gravado ao fechar); sem ele, ou numa tela que não existe
// mais (projetor desligado), a janela nasce centrada na tela principal, com 1100 x 800 se couber. Mesma ideia do
// Giz Livre (P-ABERTURA A2), com o tamanho de dentro da janela guardado (o de fora cresceria a cada abertura).
use serde_json::{json, Value};
use std::path::{Path, PathBuf};

/// Lugar guardado, em pixels físicos: canto de fora da janela e tamanho de dentro.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Lugar { pub x: i32, pub y: i32, pub w: u32, pub h: u32, pub maximizada: bool }

/// Área de trabalho de uma tela, em pixels físicos, e a escala dela.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Tela { pub x: i32, pub y: i32, pub w: u32, pub h: u32, pub escala: f64 }

/// Onde a janela nasce, em pixels lógicos (os do construtor da janela).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Nascer { pub x: f64, pub y: f64, pub w: f64, pub h: f64, pub maximizada: bool }

pub const LARGURA_PADRAO: f64 = 1100.0;
pub const ALTURA_PADRAO: f64 = 800.0;
pub const LARGURA_MINIMA: f64 = 640.0;
pub const ALTURA_MINIMA: f64 = 480.0;
/// Barra de título e bordas do Windows 10 e 11, em pixels lógicos (para a janela inteira caber na tela).
const MOLDURA_ALTURA: f64 = 39.0;
const MOLDURA_LARGURA: f64 = 16.0;

fn contem(t: &Tela, x: i64, y: i64) -> bool {
    x >= t.x as i64 && x < t.x as i64 + t.w as i64 && y >= t.y as i64 && y < t.y as i64 + t.h as i64
}

/// Centrada na tela `t`, com o tamanho padrão (ou menor, se a tela for pequena).
fn centrada(t: &Tela, maximizada: bool) -> Nascer {
    let (tl, ta) = (t.w as f64 / t.escala, t.h as f64 / t.escala);
    let w = LARGURA_PADRAO.min(tl - MOLDURA_LARGURA).max(LARGURA_MINIMA);
    let h = ALTURA_PADRAO.min(ta - MOLDURA_ALTURA).max(ALTURA_MINIMA);
    let x = t.x as f64 / t.escala + ((tl - w - MOLDURA_LARGURA) / 2.0).max(0.0);
    let y = t.y as f64 / t.escala + ((ta - h - MOLDURA_ALTURA) / 2.0).max(0.0);
    Nascer { x: x.round(), y: y.round(), w: w.round(), h: h.round(), maximizada }
}

/// Onde a janela nasce, dadas as telas, a principal e o lugar guardado.
pub fn ao_nascer(telas: &[Tela], principal: usize, salvo: Option<Lugar>) -> Option<Nascer> {
    if let Some(l) = salvo {
        let (cx, cy) = (l.x as i64 + l.w as i64 / 2, l.y as i64 + l.h as i64 / 2);
        if let Some(t) = telas.iter().find(|t| contem(t, cx, cy)) {
            if l.maximizada { return Some(centrada(t, true)); }
            let e = t.escala;
            let (moldura_l, moldura_a) = ((MOLDURA_LARGURA * e) as i32, (MOLDURA_ALTURA * e) as i32);
            let w = (l.w as i32).min(t.w as i32 - moldura_l).max((LARGURA_MINIMA * e) as i32);
            let h = (l.h as i32).min(t.h as i32 - moldura_a).max((ALTURA_MINIMA * e) as i32);
            let x = l.x.clamp(t.x, (t.x + t.w as i32 - w - moldura_l).max(t.x));
            let y = l.y.clamp(t.y, (t.y + t.h as i32 - h - moldura_a).max(t.y));
            return Some(Nascer { x: (x as f64 / e).round(), y: (y as f64 / e).round(), w: (w as f64 / e).round(),
                h: (h as f64 / e).round(), maximizada: false });
        }
    }
    telas.get(principal).or(telas.first()).map(|t| centrada(t, false))
}

/// O meio de onde a janela vai nascer, em pixels físicos (para a tela de abertura aparecer em cima dela). Sem lugar
/// guardado, nada: a tela de abertura vai para o meio da tela principal, onde a janela nasce.
pub fn centro_guardado(salvo: Option<Lugar>) -> Option<(i32, i32)> {
    salvo.map(|l| (l.x + l.w as i32 / 2, l.y + l.h as i32 / 2))
}

pub fn arquivo(pasta: &Path) -> PathBuf { pasta.join("lugar.json") }

pub fn ler_de(arq: &Path) -> Option<Lugar> {
    let texto = std::fs::read_to_string(arq).ok()?;
    if texto.len() > 1000 { return None; }
    let v: Value = serde_json::from_str(&texto).ok()?;
    let (w, h) = (v["w"].as_u64()?, v["h"].as_u64()?);
    if w == 0 || h == 0 || w > 100_000 || h > 100_000 { return None; }
    Some(Lugar { x: v["x"].as_i64()?.clamp(-100_000, 100_000) as i32, y: v["y"].as_i64()?.clamp(-100_000, 100_000) as i32,
        w: w as u32, h: h as u32, maximizada: v["maximizada"].as_bool().unwrap_or(false) })
}

pub fn gravar_em(arq: &Path, l: &Lugar) -> std::io::Result<()> {
    if let Some(p) = arq.parent() { std::fs::create_dir_all(p)?; }
    let tmp = arq.with_extension("json.tmp");
    std::fs::write(&tmp, json!({ "x": l.x, "y": l.y, "w": l.w, "h": l.h, "maximizada": l.maximizada }).to_string())?;
    std::fs::rename(&tmp, arq)
}

#[cfg(test)]
mod testes {
    use super::*;

    const FHD: Tela = Tela { x: 0, y: 0, w: 1920, h: 1040, escala: 1.0 };
    const NOTE: Tela = Tela { x: 0, y: 0, w: 1920, h: 1032, escala: 1.5 };   // 1280 x 688 lógicos
    const PROJETOR: Tela = Tela { x: 1920, y: 0, w: 1024, h: 728, escala: 1.0 };

    #[test]
    fn sem_lugar_nasce_centrada_na_principal() {
        let n = ao_nascer(&[FHD, PROJETOR], 0, None).unwrap();
        assert_eq!(n, Nascer { x: 402.0, y: 101.0, w: 1100.0, h: 800.0, maximizada: false });
        // notebook a 150 %: a janela padrão não cabe em altura e encolhe para caber com a moldura
        let n = ao_nascer(&[NOTE], 0, None).unwrap();
        assert_eq!((n.w, n.h), (1100.0, 649.0));
        assert!(n.y >= 0.0 && n.y + n.h + 39.0 <= 688.0 + 0.5);
        assert!(ao_nascer(&[], 0, None).is_none());
    }

    #[test]
    fn com_lugar_nasce_onde_estava() {
        let l = Lugar { x: 100, y: 50, w: 900, h: 700, maximizada: false };
        assert_eq!(ao_nascer(&[FHD], 0, Some(l)).unwrap(), Nascer { x: 100.0, y: 50.0, w: 900.0, h: 700.0, maximizada: false });
        // no projetor, que continua ligado
        let p = Lugar { x: 2000, y: 10, w: 800, h: 600, maximizada: false };
        assert_eq!(ao_nascer(&[FHD, PROJETOR], 0, Some(p)).unwrap().x, 2000.0);
        // maximizada: nasce maximizada naquela tela
        let m = Lugar { x: 1912, y: -8, w: 1040, h: 700, maximizada: true };
        let n = ao_nascer(&[FHD, PROJETOR], 0, Some(m)).unwrap();
        assert!(n.maximizada && n.x >= 1920.0);
    }

    #[test]
    fn tela_que_sumiu_ou_lugar_grande_demais() {
        // o projetor foi desligado: volta para a principal
        let p = Lugar { x: 2000, y: 10, w: 800, h: 600, maximizada: false };
        assert_eq!(ao_nascer(&[FHD], 0, Some(p)).unwrap(), ao_nascer(&[FHD], 0, None).unwrap());
        // maior que a tela: encolhe e fica inteira dentro dela
        let g = Lugar { x: -2000, y: -1000, w: 5000, h: 3000, maximizada: false };
        let n = ao_nascer(&[FHD], 0, Some(g)).unwrap();
        assert!(n.x >= 0.0 && n.y >= 0.0 && n.x + n.w + 16.0 <= 1920.0 && n.y + n.h + 39.0 <= 1040.0, "{n:?}");
    }

    #[test]
    fn centro_para_a_tela_de_abertura() {
        assert_eq!(centro_guardado(None), None);
        assert_eq!(centro_guardado(Some(Lugar { x: 100, y: 50, w: 900, h: 700, maximizada: false })), Some((550, 400)));
    }

    #[test]
    fn grava_e_le_de_volta() {
        let pasta = std::env::temp_dir().join(format!("mclivre-lugar-{}", std::process::id()));
        let arq = arquivo(&pasta);
        assert_eq!(ler_de(&arq), None);
        let l = Lugar { x: -1200, y: 40, w: 1000, h: 760, maximizada: true };
        gravar_em(&arq, &l).unwrap();
        assert_eq!(ler_de(&arq), Some(l));
        std::fs::write(&arq, "lixo").unwrap();
        assert_eq!(ler_de(&arq), None);
        std::fs::write(&arq, r#"{"x":0,"y":0,"w":0,"h":10}"#).unwrap();
        assert_eq!(ler_de(&arq), None);
        std::fs::remove_dir_all(&pasta).unwrap();
    }
}
