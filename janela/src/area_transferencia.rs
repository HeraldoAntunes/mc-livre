// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Cópia como imagem pela janela (prova no PC). Pelo navigator.clipboard, o WebView2 regravava o PNG e
// tirava o bloco pHYs: o Word e o próprio MC Livre tomavam a imagem de 300 ou 600 ppp a 96 ppp. Aqui a página manda
// o PNG pronto (com os ppp) e a janela grava na área de transferência do Windows, sem mexer nos bytes: no formato
// registrado "PNG" (o que o Word, o PowerPoint e o navegador leem primeiro) e também como DIB (CF_DIB, para quem só
// lê bitmap), com os mesmos ppp no cabeçalho (biXPelsPerMeter). No DIB, a transparência vira branco (o DIB de 32 bits
// sem máscara não tem alfa para quase ninguém).

/// Maior PNG aceito (bytes) e maior imagem (pixels): a mesma ordem de grandeza do canvas do WebView2.
pub const MAX_PNG: usize = 256 * 1024 * 1024;
pub const MAX_PIXELS: u64 = 270_000_000;

/// O que vai para a área de transferência: o PNG intacto e o DIB (BITMAPINFOHEADER e as linhas de baixo para cima).
pub struct Dados { pub png: Vec<u8>, pub dib: Vec<u8>, pub ppm: Option<(u32, u32)> }

/// PNG da página -> os dois formatos. Confere a assinatura e o tamanho; os ppp vêm do pHYs (unidade metro).
pub fn preparar(png: Vec<u8>) -> Result<Dados, String> {
    if png.len() > MAX_PNG { return Err(crate::idioma::t("area_transferencia.imagem_grande_demais").into()); }
    if !png.starts_with(b"\x89PNG\r\n\x1a\n") { return Err(crate::idioma::t("area_transferencia.nao_chegou_png").into()); }
    let limites = png::Limits { bytes: 1usize << 31 };
    let mut leitor = png::Decoder::new_with_limits(std::io::Cursor::new(&png[..]), limites)
        .read_info().map_err(|e| crate::idioma::diz!("area_transferencia.png_invalido", e = e))?;
    let (w, h) = (leitor.info().width, leitor.info().height);
    if w == 0 || h == 0 || u64::from(w) * u64::from(h) > MAX_PIXELS { return Err(crate::idioma::t("area_transferencia.imagem_grande_demais").into()); }
    let ppm = leitor.info().pixel_dims.filter(|d| d.unit == png::Unit::Meter).map(|d| (d.xppu, d.yppu));
    let mut buf = vec![0u8; leitor.output_buffer_size().ok_or(crate::idioma::t("area_transferencia.imagem_grande_demais"))?];
    let quadro = leitor.next_frame(&mut buf).map_err(|e| crate::idioma::diz!("area_transferencia.png_invalido", e = e))?;
    if quadro.bit_depth != png::BitDepth::Eight { return Err(crate::idioma::t("area_transferencia.png_fora_esperado_profundidade").into()); }
    let canais = match quadro.color_type {
        png::ColorType::Rgba => 4,
        png::ColorType::Rgb => 3,
        _ => return Err(crate::idioma::t("area_transferencia.png_fora_esperado_cor").into()),
    };
    let (wu, hu) = (w as usize, h as usize);
    let mut dib = Vec::with_capacity(40 + wu * hu * 4);
    let (px, py) = ppm.unwrap_or((0, 0));
    for v in [40u32.to_le_bytes(), (w as i32).to_le_bytes(), (h as i32).to_le_bytes()] { dib.extend_from_slice(&v); }
    dib.extend_from_slice(&1u16.to_le_bytes());   // biPlanes
    dib.extend_from_slice(&32u16.to_le_bytes());  // biBitCount
    dib.extend_from_slice(&0u32.to_le_bytes());   // BI_RGB
    dib.extend_from_slice(&((wu * hu * 4) as u32).to_le_bytes());
    dib.extend_from_slice(&(px as i32).to_le_bytes());
    dib.extend_from_slice(&(py as i32).to_le_bytes());
    dib.extend_from_slice(&0u32.to_le_bytes());   // biClrUsed
    dib.extend_from_slice(&0u32.to_le_bytes());   // biClrImportant
    let linha = quadro.line_size;
    for y in (0..hu).rev() {
        let l = &buf[y * linha..y * linha + wu * canais];
        for p in l.chunks_exact(canais) {
            let a = if canais == 4 { u32::from(p[3]) } else { 255 };
            // sobre o branco: c·a + 255·(1 − a)
            let c = |v: u8| ((u32::from(v) * a + 255 * (255 - a) + 127) / 255) as u8;
            dib.extend_from_slice(&[c(p[2]), c(p[1]), c(p[0]), 255]);
        }
    }
    Ok(Dados { png, dib, ppm })
}

#[cfg(windows)]
mod sistema {
    #[link(name = "user32")]
    extern "system" {
        fn OpenClipboard(hwnd: isize) -> i32;
        fn CloseClipboard() -> i32;
        fn EmptyClipboard() -> i32;
        fn SetClipboardData(formato: u32, dados: isize) -> isize;
        fn GetClipboardData(formato: u32) -> isize;
        fn RegisterClipboardFormatW(nome: *const u16) -> u32;
    }
    #[link(name = "kernel32")]
    extern "system" {
        fn GlobalAlloc(flags: u32, tam: usize) -> isize;
        fn GlobalLock(h: isize) -> *mut u8;
        fn GlobalUnlock(h: isize) -> i32;
        fn GlobalFree(h: isize) -> isize;
        fn GlobalSize(h: isize) -> usize;
    }
    const CF_DIB: u32 = 8;
    const GMEM_MOVEABLE: u32 = 0x0002;

    fn formato_png() -> u32 {
        let nome: Vec<u16> = "PNG".encode_utf16().chain([0]).collect();
        unsafe { RegisterClipboardFormatW(nome.as_ptr()) }
    }

    /// A área de transferência pode estar aberta por outro programa por um instante: tenta por meio segundo.
    fn abrir(hwnd: isize) -> Result<(), String> {
        for _ in 0..25 {
            if unsafe { OpenClipboard(hwnd) } != 0 { return Ok(()); }
            std::thread::sleep(std::time::Duration::from_millis(20));
        }
        Err(crate::idioma::t("area_transferencia.area_transferencia_ocupada_outro_programa").into())
    }

    fn global_com(bytes: &[u8]) -> Result<isize, String> {
        unsafe {
            let h = GlobalAlloc(GMEM_MOVEABLE, bytes.len());
            if h == 0 { return Err(crate::idioma::t("area_transferencia.sem_memoria_imagem").into()); }
            let p = GlobalLock(h);
            if p.is_null() { GlobalFree(h); return Err(crate::idioma::t("area_transferencia.sem_memoria_imagem").into()); }
            std::ptr::copy_nonoverlapping(bytes.as_ptr(), p, bytes.len());
            GlobalUnlock(h);
            Ok(h)
        }
    }

    /// Grava o PNG e o DIB. `hwnd` é a janela da folha (com dono nulo, o Windows recusa o SetClipboardData).
    pub fn gravar(hwnd: isize, d: &super::Dados) -> Result<(), String> {
        let png = formato_png();
        if png == 0 { return Err(crate::idioma::t("area_transferencia.nao_windows_registrou_formato_png").into()); }
        let hp = global_com(&d.png)?;
        let hd = match global_com(&d.dib) { Ok(h) => h, Err(e) => { unsafe { GlobalFree(hp) }; return Err(e); } };
        if let Err(e) = abrir(hwnd) { unsafe { GlobalFree(hp); GlobalFree(hd); } return Err(e); }
        let r = unsafe {
            EmptyClipboard();
            let a = SetClipboardData(png, hp);
            if a == 0 { GlobalFree(hp); }
            let b = SetClipboardData(CF_DIB, hd);
            if b == 0 { GlobalFree(hd); }
            CloseClipboard();
            (a != 0, b != 0)
        };
        if !r.0 { return Err(crate::idioma::t("area_transferencia.nao_windows_aceitou_imagem_area").into()); }
        Ok(())
    }

    /// O PNG que está agora na área de transferência (para a prova: os ppp precisam estar lá).
    pub fn ler_png(hwnd: isize) -> Result<Option<Vec<u8>>, String> {
        let png = formato_png();
        abrir(hwnd)?;
        let r = unsafe {
            let h = GetClipboardData(png);
            if h == 0 { None } else {
                let p = GlobalLock(h);
                if p.is_null() { None } else {
                    let v = std::slice::from_raw_parts(p, GlobalSize(h)).to_vec();
                    GlobalUnlock(h);
                    Some(v)
                }
            }
        };
        unsafe { CloseClipboard() };
        Ok(r)
    }
}
#[cfg(windows)]
pub use sistema::{gravar, ler_png};

/// Os ppp de um PNG (pHYs em metro), arredondados; None sem o bloco.
pub fn ppp_do_png(png: &[u8]) -> Option<(u32, u32)> {
    let leitor = png::Decoder::new(std::io::Cursor::new(png)).read_info().ok()?;
    let d = leitor.info().pixel_dims?;
    (d.unit == png::Unit::Meter).then(|| (((d.xppu as f64) * 0.0254).round() as u32, ((d.yppu as f64) * 0.0254).round() as u32))
}

#[cfg(test)]
mod testes {
    use super::*;

    fn png_de_teste(w: u32, h: u32, cor: png::ColorType, ppm: Option<u32>, px: &[u8]) -> Vec<u8> {
        let mut saida = Vec::new();
        {
            let mut e = png::Encoder::new(&mut saida, w, h);
            e.set_color(cor);
            e.set_depth(png::BitDepth::Eight);
            if let Some(m) = ppm { e.set_pixel_dims(Some(png::PixelDimensions { xppu: m, yppu: m, unit: png::Unit::Meter })); }
            let mut g = e.write_header().unwrap();
            g.write_image_data(px).unwrap();
        }
        saida
    }

    // o PNG vai intacto (com o pHYs) e o DIB leva os mesmos ppp, de baixo para cima, em BGRA, sobre o branco
    #[test]
    fn png_intacto_e_dib_com_os_ppp() {
        for ppp in [300u32, 600] {
            let ppm = (ppp as f64 / 0.0254).round() as u32;
            // 2 x 2: vermelho, verde / azul, transparente
            let px = [255, 0, 0, 255, 0, 255, 0, 255, 0, 0, 255, 255, 10, 20, 30, 0];
            let png = png_de_teste(2, 2, png::ColorType::Rgba, Some(ppm), &px);
            let d = preparar(png.clone()).unwrap();
            assert_eq!(d.png, png, "o PNG não é regravado");
            assert_eq!(ppp_do_png(&d.png), Some((ppp, ppp)));
            assert_eq!(d.ppm, Some((ppm, ppm)));
            let le = |i: usize| i32::from_le_bytes(d.dib[i..i + 4].try_into().unwrap());
            assert_eq!((le(0), le(4), le(8)), (40, 2, 2));
            assert_eq!((le(24), le(28)), (ppm as i32, ppm as i32), "biXPelsPerMeter e biYPelsPerMeter");
            assert_eq!(d.dib.len(), 40 + 2 * 2 * 4);
            // a primeira linha do DIB é a de baixo: azul, depois o transparente (branco)
            assert_eq!(&d.dib[40..48], &[255, 0, 0, 255, 255, 255, 255, 255]);
            assert_eq!(&d.dib[48..56], &[0, 0, 255, 255, 0, 255, 0, 255]);
        }
    }

    #[test]
    fn rgb_sem_ppp_e_recusas() {
        let png = png_de_teste(1, 1, png::ColorType::Rgb, None, &[1, 2, 3]);
        let d = preparar(png.clone()).unwrap();
        assert_eq!(d.ppm, None);
        assert_eq!(ppp_do_png(&png), None);
        assert_eq!(&d.dib[40..44], &[3, 2, 1, 255]);
        assert!(preparar(b"GIF89a".to_vec()).is_err());
        assert!(preparar(png[..png.len() - 20].to_vec()).is_err());
        let cinza = png_de_teste(1, 1, png::ColorType::Grayscale, None, &[7]);
        assert!(preparar(cinza).is_err());
    }
}
