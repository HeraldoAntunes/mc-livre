// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// "salvar sempre". A cada mudança, a folha vai para uma cópia de recuperação na pasta
// de dados do programa, por gravação atômica (temporário, flush, troca). Se o programa cair, a próxima abertura
// oferece a cópia. O arquivo do professor só muda quando ele salva.
//
// Auditoria B05: uma cópia por documento da sessão (`recuperacao\<doc>.mcl`, com o nome em `<doc>.nome`), para abrir B
// nunca sobrescrever a cópia de A; a cópia de antes fica em `<doc>.anterior.mcl` (se a última gravação se perder no
// meio, a anterior ainda abre); no máximo `MAX_DOCUMENTOS` documentos, os mais velhos saem. O arquivo único de antes
// (`recuperacao.mcl`, na pasta de dados) ainda é oferecido, como o documento `antiga`.

use std::io::Write;
use std::path::{Path, PathBuf};

pub const NOME: &str = "recuperacao.mcl";
pub const PASTA: &str = "recuperacao";
pub const ANTIGA: &str = "antiga";
pub const MAX_BYTES: usize = 20 * 1024 * 1024;
pub const MAX_DOCUMENTOS: usize = 20;

/// Grava `texto` em `destino` sem nunca deixar meio arquivo: temporário na mesma pasta, flush, fsync e troca.
pub fn gravar_atomico(destino: &Path, texto: &str) -> std::io::Result<()> {
    let pasta = destino.parent().unwrap_or(Path::new("."));
    std::fs::create_dir_all(pasta)?;
    let temporario = pasta.join(format!(".{}.{}.tmp", destino.file_name().and_then(|n| n.to_str()).unwrap_or("mcl"),
                                        std::process::id()));
    {
        let mut f = std::fs::File::create(&temporario)?;
        f.write_all(texto.as_bytes())?;
        f.flush()?;
        f.sync_all()?;
    }
    std::fs::rename(&temporario, destino).inspect_err(|_| { let _ = std::fs::remove_file(&temporario); })
}

/// O identificador do documento: letras minúsculas, algarismos e hífen, até 40 (o mesmo de web/src/folha/documento.ts).
pub fn doc_valido(doc: &str) -> bool {
    !doc.is_empty() && doc.len() <= 40 && doc.bytes().all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'-')
}

/// O arquivo único de antes (só lido e apagado).
pub fn caminho(pasta: &Path) -> PathBuf {
    pasta.join(NOME)
}

fn pasta_das_copias(pasta: &Path) -> PathBuf {
    pasta.join(PASTA)
}

fn arquivo(pasta: &Path, doc: &str, fim: &str) -> PathBuf {
    pasta_das_copias(pasta).join(format!("{doc}{fim}"))
}

pub fn gravar(pasta: &Path, doc: &str, nome: &str, texto: &str) -> Result<(), String> {
    if !doc_valido(doc) || doc == ANTIGA {
        return Err(crate::idioma::t("recuperacao.documento_invalido").into());
    }
    if texto.len() > MAX_BYTES {
        return Err(crate::idioma::t("recuperacao.memorial_grande_demais").into());
    }
    if !texto.starts_with("mc-livre ") {
        return Err(crate::idioma::t("recuperacao.nao_memorial_mcl").into());
    }
    let atual = arquivo(pasta, doc, ".mcl");
    if atual.exists() {
        // a cópia de antes fica: se esta gravação se perder, a anterior ainda abre
        std::fs::rename(&atual, arquivo(pasta, doc, ".anterior.mcl")).map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Gravar))?;
    }
    gravar_atomico(&atual, texto).map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Gravar))?;
    let nome: String = nome.chars().filter(|c| !c.is_control()).take(200).collect();
    gravar_atomico(&arquivo(pasta, doc, ".nome"), &nome).map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Gravar))?;
    aparar(pasta, MAX_DOCUMENTOS);
    Ok(())
}

fn ler_memorial(c: &Path) -> Option<String> {
    if std::fs::metadata(c).ok()?.len() as usize > MAX_BYTES {
        return None;
    }
    std::fs::read_to_string(c).ok().filter(|t| t.starts_with("mc-livre "))
}

/// Uma cópia guardada: documento, nome do arquivo de origem e o texto.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Copia { pub doc: String, pub nome: String, pub texto: String }

fn hora(c: &Path) -> std::time::SystemTime {
    std::fs::metadata(c).and_then(|m| m.modified()).unwrap_or(std::time::SystemTime::UNIX_EPOCH)
}

/// Os documentos com cópia, do mais novo para o mais velho (pela hora da última gravação).
fn documentos(pasta: &Path) -> Vec<(String, std::time::SystemTime)> {
    let mut docs: Vec<(String, std::time::SystemTime)> = Vec::new();
    let Ok(lista) = std::fs::read_dir(pasta_das_copias(pasta)) else { return docs };
    for e in lista.flatten() {
        let nome = e.file_name().to_string_lossy().to_string();
        let Some(doc) = nome.strip_suffix(".nome") else { continue };
        if !doc_valido(doc) { continue; }
        let h = [".mcl", ".anterior.mcl"].iter().map(|f| hora(&arquivo(pasta, doc, f))).max().unwrap_or(std::time::SystemTime::UNIX_EPOCH);
        docs.push((doc.to_string(), h));
    }
    docs.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
    docs
}

/// As cópias que dá para oferecer, da mais nova para a mais velha; a atual de cada documento, ou a anterior se a
/// atual não abrir.
pub fn listar(pasta: &Path) -> Vec<Copia> {
    let mut saida = Vec::new();
    for (doc, _) in documentos(pasta) {
        let texto = ler_memorial(&arquivo(pasta, &doc, ".mcl")).or_else(|| ler_memorial(&arquivo(pasta, &doc, ".anterior.mcl")));
        let Some(texto) = texto else { continue };
        let nome = std::fs::read_to_string(arquivo(pasta, &doc, ".nome")).unwrap_or_default();
        saida.push(Copia { doc, nome, texto });
    }
    if let Some(texto) = ler_memorial(&caminho(pasta)) {
        saida.push(Copia { doc: ANTIGA.into(), nome: String::new(), texto });
    }
    saida
}

pub fn descartar(pasta: &Path, doc: &str) {
    if doc == ANTIGA {
        let _ = std::fs::remove_file(caminho(pasta));
        return;
    }
    if !doc_valido(doc) { return; }
    for fim in [".mcl", ".anterior.mcl", ".nome"] {
        let _ = std::fs::remove_file(arquivo(pasta, doc, fim));
    }
}

/// Deixa só os `max` documentos mais novos.
fn aparar(pasta: &Path, max: usize) {
    for (doc, _) in documentos(pasta).into_iter().skip(max) {
        descartar(pasta, &doc);
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    fn pasta(nome: &str) -> PathBuf {
        let p = std::env::temp_dir().join(format!("mclivre-rec-{nome}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&p);
        p
    }

    fn sobras(p: &Path) -> Vec<String> {
        let mut v: Vec<String> = std::fs::read_dir(pasta_das_copias(p))
            .map(|l| l.flatten().map(|e| e.file_name().to_string_lossy().to_string()).collect()).unwrap_or_default();
        v.sort();
        v
    }

    #[test]
    fn grava_le_e_descarta() {
        let p = pasta("a");
        assert!(listar(&p).is_empty());
        gravar(&p, "d1", "a.mcl", "mc-livre 1\ntitulo: um\n").unwrap();
        gravar(&p, "d1", "a.mcl", "mc-livre 1\ntitulo: dois\n").unwrap();
        assert_eq!(listar(&p), vec![Copia { doc: "d1".into(), nome: "a.mcl".into(), texto: "mc-livre 1\ntitulo: dois\n".into() }]);
        assert_eq!(sobras(&p), vec!["d1.anterior.mcl", "d1.mcl", "d1.nome"], "nada de temporário sobrando");
        assert_eq!(std::fs::read_to_string(arquivo(&p, "d1", ".anterior.mcl")).unwrap(), "mc-livre 1\ntitulo: um\n");
        descartar(&p, "d1");
        assert!(listar(&p).is_empty());
        assert!(sobras(&p).is_empty());
        std::fs::remove_dir_all(&p).unwrap();
    }

    #[test]
    fn um_documento_nao_sobrescreve_o_outro() {
        // B05: abrir B não pode apagar a cópia de A
        let p = pasta("doc");
        gravar(&p, "da", "A.mcl", "mc-livre 1\ntitulo: A\n").unwrap();
        gravar(&p, "db", "B.mcl", "mc-livre 1\ntitulo: B\n").unwrap();
        let l = listar(&p);
        assert_eq!(l.len(), 2);
        assert!(l.iter().any(|c| c.doc == "da" && c.texto.contains("titulo: A") && c.nome == "A.mcl"));
        assert!(l.iter().any(|c| c.doc == "db" && c.texto.contains("titulo: B")));
        descartar(&p, "db");
        assert_eq!(listar(&p).iter().map(|c| c.doc.as_str()).collect::<Vec<_>>(), vec!["da"]);
        std::fs::remove_dir_all(&p).unwrap();
    }

    #[test]
    fn atual_estragada_usa_a_anterior() {
        let p = pasta("anterior");
        gravar(&p, "d1", "a.mcl", "mc-livre 1\ntitulo: um\n").unwrap();
        gravar(&p, "d1", "a.mcl", "mc-livre 1\ntitulo: dois\n").unwrap();
        std::fs::write(arquivo(&p, "d1", ".mcl"), "meio arq").unwrap();
        assert_eq!(listar(&p)[0].texto, "mc-livre 1\ntitulo: um\n");
        std::fs::remove_file(arquivo(&p, "d1", ".mcl")).unwrap();
        assert_eq!(listar(&p)[0].texto, "mc-livre 1\ntitulo: um\n");
        std::fs::remove_dir_all(&p).unwrap();
    }

    #[test]
    fn copia_antiga_ainda_e_oferecida() {
        let p = pasta("antiga");
        std::fs::create_dir_all(&p).unwrap();
        std::fs::write(caminho(&p), "mc-livre 1\ntitulo: velha\n").unwrap();
        assert_eq!(listar(&p), vec![Copia { doc: ANTIGA.into(), nome: String::new(), texto: "mc-livre 1\ntitulo: velha\n".into() }]);
        assert!(gravar(&p, ANTIGA, "", "mc-livre 1\n").is_err(), "a antiga só se lê e se apaga");
        descartar(&p, ANTIGA);
        assert!(listar(&p).is_empty());
        std::fs::remove_dir_all(&p).unwrap();
    }

    #[test]
    fn guarda_no_maximo_os_mais_novos() {
        let p = pasta("aparar");
        for k in 0..(MAX_DOCUMENTOS + 3) {
            let doc = format!("d{k}");
            gravar(&p, &doc, "x.mcl", "mc-livre 1\n").unwrap();
            // a hora do arquivo separa os documentos
            let t = std::time::SystemTime::UNIX_EPOCH + std::time::Duration::from_secs(1_000_000 + k as u64 * 10);
            std::fs::File::options().write(true).open(arquivo(&p, &doc, ".mcl")).unwrap().set_modified(t).unwrap();
        }
        aparar(&p, MAX_DOCUMENTOS);
        let l = listar(&p);
        assert_eq!(l.len(), MAX_DOCUMENTOS);
        assert!(!l.iter().any(|c| c.doc == "d0" || c.doc == "d1" || c.doc == "d2"));
        std::fs::remove_dir_all(&p).unwrap();
    }

    #[test]
    fn recusa_o_que_nao_e_memorial_e_documento_estranho() {
        let p = pasta("b");
        assert!(gravar(&p, "d1", "", "<html>").is_err());
        assert!(gravar(&p, "d1", "", &format!("mc-livre 1\n{}", "x".repeat(MAX_BYTES))).is_err());
        for doc in ["", "..", "a/b", "A", "d\\1", &"x".repeat(41)] {
            assert!(gravar(&p, doc, "", "mc-livre 1\n").is_err(), "{doc}");
        }
        assert!(listar(&p).is_empty());
    }
}
