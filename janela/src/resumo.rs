// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Resumo SHA-256 (FIPS 180-4) e o inventário do pacote (quarta auditoria, B04). O instalador confere cada arquivo da
// origem contra um inventário feito na montagem: caminho relativo, tamanho e resumo. Escrito aqui, sem pacote novo,
// porque o build.rs usa o mesmo código para gravar no exe o inventário dos avisos da raiz (licencas\ e os textos).
// Formato de cada linha: `<resumo em hexadecimal>  <tamanho em bytes>  <caminho relativo com />`.
#![allow(dead_code)]

use std::io::Read;
use std::path::Path;

const K: [u32; 64] = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
];

pub struct Sha256 { h: [u32; 8], bloco: [u8; 64], n: usize, total: u64 }

impl Sha256 {
    pub fn novo() -> Self {
        Sha256 { h: [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19],
            bloco: [0; 64], n: 0, total: 0 }
    }

    fn comprimir(&mut self) {
        let mut w = [0u32; 64];
        for (i, c) in self.bloco.chunks_exact(4).enumerate() { w[i] = u32::from_be_bytes([c[0], c[1], c[2], c[3]]); }
        for i in 16..64 {
            let s0 = w[i - 15].rotate_right(7) ^ w[i - 15].rotate_right(18) ^ (w[i - 15] >> 3);
            let s1 = w[i - 2].rotate_right(17) ^ w[i - 2].rotate_right(19) ^ (w[i - 2] >> 10);
            w[i] = w[i - 16].wrapping_add(s0).wrapping_add(w[i - 7]).wrapping_add(s1);
        }
        let [mut a, mut b, mut c, mut d, mut e, mut f, mut g, mut h] = self.h;
        for i in 0..64 {
            let s1 = e.rotate_right(6) ^ e.rotate_right(11) ^ e.rotate_right(25);
            let ch = (e & f) ^ (!e & g);
            let t1 = h.wrapping_add(s1).wrapping_add(ch).wrapping_add(K[i]).wrapping_add(w[i]);
            let s0 = a.rotate_right(2) ^ a.rotate_right(13) ^ a.rotate_right(22);
            let maj = (a & b) ^ (a & c) ^ (b & c);
            let t2 = s0.wrapping_add(maj);
            h = g; g = f; f = e; e = d.wrapping_add(t1); d = c; c = b; b = a; a = t1.wrapping_add(t2);
        }
        for (x, y) in self.h.iter_mut().zip([a, b, c, d, e, f, g, h]) { *x = x.wrapping_add(y); }
    }

    pub fn somar(&mut self, mut dados: &[u8]) {
        self.total = self.total.wrapping_add(dados.len() as u64);
        while !dados.is_empty() {
            let k = (64 - self.n).min(dados.len());
            self.bloco[self.n..self.n + k].copy_from_slice(&dados[..k]);
            self.n += k;
            dados = &dados[k..];
            if self.n == 64 { self.comprimir(); self.n = 0; }
        }
    }

    pub fn fim(mut self) -> [u8; 32] {
        let bits = self.total.wrapping_mul(8);
        self.somar(&[0x80]);
        while self.n != 56 { self.somar(&[0]); }
        self.somar(&bits.to_be_bytes());
        let mut out = [0u8; 32];
        for (i, x) in self.h.iter().enumerate() { out[i * 4..i * 4 + 4].copy_from_slice(&x.to_be_bytes()); }
        out
    }
}

pub fn hex(r: &[u8]) -> String { r.iter().map(|b| format!("{b:02x}")).collect() }

pub fn sha256(dados: &[u8]) -> String {
    let mut s = Sha256::novo();
    s.somar(dados);
    hex(&s.fim())
}

/// Tamanho e resumo de um arquivo, lido aos pedaços (o pacote do motor tem arquivos grandes).
pub fn do_arquivo(p: &Path) -> std::io::Result<(u64, String)> {
    let mut f = std::fs::File::open(p)?;
    let mut s = Sha256::novo();
    let mut buf = vec![0u8; 1 << 16];
    let mut total = 0u64;
    loop {
        let n = f.read(&mut buf)?;
        if n == 0 { break; }
        total += n as u64;
        s.somar(&buf[..n]);
    }
    Ok((total, hex(&s.fim())))
}

/// O inventário de `rels` (caminhos relativos com /) dentro de `base`, no formato das linhas acima.
pub fn inventariar(base: &Path, rels: &[String]) -> std::io::Result<String> {
    let mut texto = String::new();
    for rel in rels {
        let (tam, r) = do_arquivo(&base.join(rel))?;
        texto.push_str(&format!("{r}  {tam}  {rel}\n"));
    }
    Ok(texto)
}

/// O que está errado numa lista: a chave do texto (idiomas/<idioma>/janela.json) e a linha, quando há. Só a chave: o build.rs
/// usa este arquivo sem o idioma.rs, e quem escreve a frase é o instalador.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Motivo { pub chave: &'static str, pub linha: Option<usize> }
impl Motivo { fn so(chave: &'static str) -> Self { Motivo { chave, linha: None } } }

pub struct Entrada { pub resumo: String, pub tamanho: u64, pub caminho: String }

/// Lê um inventário. Recusa linha fora do formato e caminho que sai da pasta (absoluto, com `..` ou com `:`).
pub fn ler_inventario(texto: &str) -> Result<Vec<Entrada>, Motivo> {
    let mut out = Vec::new();
    for (i, linha) in texto.lines().enumerate() {
        let linha = linha.trim_end_matches('\r');
        if linha.is_empty() { continue; }
        let estranha = || Motivo { chave: "resumo.linha_inventario_fora_formato", linha: Some(i + 1) };
        let (resumo, resto) = linha.split_once("  ").ok_or_else(estranha)?;
        let (tamanho, caminho) = resto.split_once("  ").ok_or_else(estranha)?;
        let tamanho: u64 = tamanho.parse().map_err(|_| estranha())?;
        let resumo = resumo.to_ascii_lowercase();
        if resumo.len() != 64 || !resumo.bytes().all(|c| c.is_ascii_hexdigit()) { return Err(estranha()); }
        let partes: Vec<&str> = caminho.split(['/', '\\']).collect();
        if caminho.is_empty() || caminho.contains(':') || caminho.starts_with(['/', '\\'])
            || partes.iter().any(|p| p.is_empty() || *p == "." || *p == "..") {
            return Err(Motivo { chave: "resumo.linha_inventario_caminho_fora_pasta", linha: Some(i + 1) });
        }
        out.push(Entrada { resumo, tamanho, caminho: caminho.replace('\\', "/") });
    }
    if out.is_empty() { return Err(Motivo::so("resumo.inventario_vazio")); }
    Ok(out)
}

// A linha de fim do inventário do motor (quinta auditoria, C04): `fim  <linhas acima>  <SHA-256 do texto acima>`, a
// última linha do arquivo, com a quebra de linha. Uma lista cortada numa quebra de linha válida, sem a linha de fim ou
// com a contagem ou o resumo que não batem é recusada antes de se ler qualquer entrada (motor/empacotar/montar.ps1
// grava a linha; inventariar_motor faz o mesmo nos testes).
const FIM: &str = "fim";

/// Acrescenta a linha de fim a um inventário (texto com cada linha terminada em \n).
pub fn fechar_inventario(corpo: &str) -> String {
    format!("{corpo}{FIM}  {}  {}\n", corpo.lines().count(), sha256(corpo.as_bytes()))
}

/// Lê um inventário que tem de terminar na linha de fim: confere a contagem e o resumo do texto acima dela e só então
/// lê as entradas (ler_inventario).
pub fn ler_inventario_fechado(texto: &str) -> Result<Vec<Entrada>, Motivo> {
    let cortado = || Motivo::so("resumo.lista_termina_antes_linha_fim");
    let sem_quebra = texto.strip_suffix('\n').ok_or_else(cortado)?;
    let inicio = sem_quebra.rfind('\n').map_or(0, |i| i + 1);
    let (corpo, fim) = (&texto[..inicio], &sem_quebra[inicio..]);
    let campos: Vec<&str> = fim.split("  ").collect();
    let [FIM, linhas, resumo] = campos[..] else { return Err(cortado()) };
    if linhas.parse::<usize>().ok() != Some(corpo.lines().count()) || corpo.split('\n').any(|l| l.ends_with('\r')) {
        return Err(Motivo::so("resumo.linha_fim_confere_numero_linhas"));
    }
    if resumo != sha256(corpo.as_bytes()) {
        return Err(Motivo::so("resumo.linha_fim_confere_resumo_lista"));
    }
    let entradas = ler_inventario(corpo)?;
    if entradas.len() != corpo.lines().count() { return Err(Motivo::so("resumo.lista_linha_vazia")); }
    Ok(entradas)
}

/// Confere cada arquivo do inventário dentro de `base`: existe, tem o tamanho e o resumo. Devolve o primeiro que falta
/// ou não confere (caminho relativo e a chave do porquê).
pub fn conferir(base: &Path, entradas: &[Entrada]) -> Result<(), (String, &'static str)> {
    for e in entradas {
        let p = base.join(&e.caminho);
        if !p.is_file() { return Err((e.caminho.clone(), "resumo.falta")); }
        match do_arquivo(&p) {
            Err(_) => return Err((e.caminho.clone(), "resumo.nao_le")),
            Ok((t, _)) if t != e.tamanho => return Err((e.caminho.clone(), "resumo.incompleto_tamanho_diferente")),
            Ok((_, r)) if r != e.resumo => return Err((e.caminho.clone(), "resumo.diferente_pacote")),
            Ok(_) => {}
        }
    }
    Ok(())
}

#[cfg(test)]
mod testes {
    use super::*;

    // vetores do FIPS 180-4 (exemplos do NIST) e um com mais de um bloco
    #[test]
    fn sha256_confere_com_os_vetores_do_nist() {
        assert_eq!(sha256(b""), "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");
        assert_eq!(sha256(b"abc"), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
        assert_eq!(sha256(b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq"),
            "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1");
        assert_eq!(sha256(&vec![b'a'; 1_000_000]), "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0");
    }

    #[test]
    fn inventario_recusa_caminho_fora_da_pasta_e_linha_estranha() {
        let r = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855";
        assert!(ler_inventario(&format!("{r}  0  codigo/a b.py\n")).is_ok());
        for ruim in [format!("{r}  0  ../fora"), format!("{r}  0  C:/x"), format!("{r}  0  /x"), format!("{r}  x  a"),
                     format!("abc  0  a"), format!("{r} 0 a"), String::new(), format!("{r}  0  a//b")] {
            assert!(ler_inventario(&ruim).is_err(), "{ruim:?}");
        }
    }

    // C04: a linha de fim confere a contagem e o resumo; cortar, tirar a linha de fim ou mexer numa linha recusa
    #[test]
    fn inventario_fechado_recusa_lista_cortada_ou_mudada() {
        let r = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855";
        let corpo = format!("{r}  0  a.py\n{r}  0  b/c.py\n");
        let t = fechar_inventario(&corpo);
        assert!(t.ends_with(&format!("fim  2  {}\n", sha256(corpo.as_bytes()))));
        assert_eq!(ler_inventario_fechado(&t).unwrap().len(), 2);
        let primeira = format!("{r}  0  a.py\n");
        for ruim in [corpo.clone(), primeira.clone(), t[..t.len() - 1].to_string(), t.replace("fim  2", "fim  3"),
                     t.replace("a.py", "x.py"), format!("{primeira}fim  1  {}\n", sha256(corpo.as_bytes())),
                     fechar_inventario(&format!("{r}  0  a.py\n\n")), fechar_inventario(&corpo.replace('\n', "\r\n")),
                     format!("{t}{r}  0  d.py\n"), String::new(), fechar_inventario("")] {
            assert!(ler_inventario_fechado(&ruim).is_err(), "{ruim:?}");
        }
    }
}
