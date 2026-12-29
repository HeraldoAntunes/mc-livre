// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// a conversa do agente de IA com a janela aberta, por arquivos: sem porta e sem
// `localhost`. O outro lado é motor/mc_motor/mcp/janela.py.
//
// - `abertos.json` (pasta de dados): uma entrada por janela viva, com o processo, o código de acesso sorteado ao
//   abrir e o memorial aberto (ou nada). A janela anuncia ao abrir, ao abrir ou salvar um memorial e ao fechar.
// - `agente/<pid>/pedidos/<id>.json`: o servidor MCP deixa o pedido, com o código. A janela pega o mais antigo,
//   apaga, confere o código e o prazo, e entrega à página, que faz o trabalho (ler, aplicar, exportar).
// - `agente/<pid>/respostas/<id>.json`: a resposta, gravada inteira (temporário e troca).
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

pub const MAX_PEDIDO: u64 = 40 * 1024 * 1024;

/// O código de acesso desta janela: 128 bits sorteados pelo sistema (as chaves do RandomState vêm do Windows).
pub fn sortear_codigo() -> String {
    use std::hash::{BuildHasher, Hasher};
    let nanos = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_nanos()).unwrap_or(0);
    (0..2u64).map(|i| {
        let mut h = std::collections::hash_map::RandomState::new().build_hasher();
        h.write_u64(i);
        h.write_u128(nanos);
        h.write_u32(std::process::id());
        format!("{:016x}", h.finish())
    }).collect()
}

fn ler_lista(pasta: &Path) -> Vec<serde_json::Value> {
    std::fs::read_to_string(pasta.join("abertos.json")).ok()
        .and_then(|t| serde_json::from_str::<serde_json::Value>(&t).ok())
        .and_then(|v| v.as_array().cloned()).unwrap_or_default()
}

fn gravar_json(destino: &Path, v: &serde_json::Value) -> Result<(), String> {
    let pasta = destino.parent().ok_or(crate::idioma::t("agente.caminho_sem_pasta"))?;
    std::fs::create_dir_all(pasta).map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Gravar))?;
    let nome = destino.file_name().ok_or(crate::idioma::t("agente.caminho_sem_nome"))?.to_string_lossy();
    let tmp = pasta.join(format!(".{nome}.{}.tmp", std::process::id()));
    std::fs::write(&tmp, v.to_string()).map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Gravar))?;
    std::fs::rename(&tmp, destino).map_err(|e| { let _ = std::fs::remove_file(&tmp); crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Gravar) })
}

/// Anuncia esta janela no `abertos.json` (troca a entrada dela, mantém as das outras janelas). A janela aberta só
/// para exportar (exportar.rs) leva `so_exportar`: o servidor não a usa para outro pedido.
pub fn anunciar(pasta: &Path, pid: u32, codigo: &str, caminho: Option<&Path>, so_exportar: bool) -> Result<(), String> {
    let mut lista: Vec<serde_json::Value> = ler_lista(pasta).into_iter()
        .filter(|e| e.get("pid").and_then(|p| p.as_u64()) != Some(pid as u64)).collect();
    let mut entrada = serde_json::json!({ "pid": pid, "codigo": codigo,
        "caminho": caminho.map(|c| c.display().to_string()) });
    if so_exportar { entrada["so_exportar"] = serde_json::Value::Bool(true); }
    lista.push(entrada);
    gravar_json(&pasta.join("abertos.json"), &serde_json::Value::Array(lista))
}

/// Tira esta janela do `abertos.json` e apaga a fila dela (ao fechar).
pub fn retirar(pasta: &Path, pid: u32) {
    let lista: Vec<serde_json::Value> = ler_lista(pasta).into_iter()
        .filter(|e| e.get("pid").and_then(|p| p.as_u64()) != Some(pid as u64)).collect();
    let _ = gravar_json(&pasta.join("abertos.json"), &serde_json::Value::Array(lista));
    let _ = std::fs::remove_dir_all(pasta.join("agente").join(pid.to_string()));
}

/// Ao sair pelo menu (ou no fim do modo de exportar): tira a entrada; no modo de exportar, deixa a pasta das respostas
/// (a última acabou de ser gravada e o servidor ainda vai ler; : apagar tudo derrubava a resposta).
pub fn retirar_mantendo_respostas(pasta: &Path, pid: u32, manter: bool) {
    if !manter { return retirar(pasta, pid); }
    let lista: Vec<serde_json::Value> = ler_lista(pasta).into_iter()
        .filter(|e| e.get("pid").and_then(|p| p.as_u64()) != Some(pid as u64)).collect();
    let _ = gravar_json(&pasta.join("abertos.json"), &serde_json::Value::Array(lista));
    let _ = std::fs::remove_dir_all(base(pasta, pid).join("pedidos"));
}

fn base(pasta: &Path, pid: u32) -> PathBuf { pasta.join("agente").join(pid.to_string()) }

pub fn id_valido(id: &str) -> bool { id.len() == 32 && id.bytes().all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase()) }

fn agora_ms() -> u64 { SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_millis() as u64).unwrap_or(0) }

/// O pedido mais antigo da fila desta janela, já conferido (código e prazo), ou nada. Pedido com código errado é
/// respondido com recusa; vencido ou ilegível, só sai da fila.
pub fn proximo_pedido(pasta: &Path, pid: u32, codigo: &str) -> Option<serde_json::Value> {
    let dir = base(pasta, pid).join("pedidos");
    let mut lista: Vec<(SystemTime, PathBuf)> = std::fs::read_dir(&dir).ok()?.flatten()
        .filter(|e| e.file_name().to_string_lossy().ends_with(".json") && !e.file_name().to_string_lossy().starts_with('.'))
        .map(|e| (e.metadata().and_then(|m| m.modified()).unwrap_or(UNIX_EPOCH), e.path())).collect();
    lista.sort();
    for (_, p) in lista {
        let tam = std::fs::metadata(&p).map(|m| m.len()).unwrap_or(u64::MAX);
        let texto = if tam <= MAX_PEDIDO { std::fs::read_to_string(&p).ok() } else { None };
        let _ = std::fs::remove_file(&p);
        let Some(v) = texto.and_then(|t| serde_json::from_str::<serde_json::Value>(&t).ok()) else { continue };
        let Some(id) = v.get("id").and_then(|i| i.as_str()).filter(|i| id_valido(i)).map(String::from) else { continue };
        if v.get("codigo").and_then(|c| c.as_str()) != Some(codigo) {
            let _ = responder(pasta, pid, &id, &serde_json::json!({ "recusado": crate::idioma::em_portugues("agente.codigo_acesso_errado") }));
            continue;
        }
        if v.get("ate").and_then(|a| a.as_u64()).is_some_and(|a| a < agora_ms()) { continue; }
        return Some(v);
    }
    None
}

/// Grava a resposta de um pedido.
pub fn responder(pasta: &Path, pid: u32, id: &str, resposta: &serde_json::Value) -> Result<(), String> {
    if !id_valido(id) { return Err(crate::idioma::t("agente.pedido_invalido").into()); }
    if resposta.to_string().len() as u64 > MAX_PEDIDO { return Err(crate::idioma::t("agente.resposta_grande_demais").into()); }
    gravar_json(&base(pasta, pid).join("respostas").join(format!("{id}.json")), resposta)
}

#[cfg(test)]
mod testes {
    use super::*;
    use serde_json::json;

    fn pasta(nome: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("mclivre-agente-{nome}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        std::fs::create_dir_all(&d).unwrap();
        d
    }

    #[test]
    fn codigo_sorteado_e_diferente() {
        let (a, b) = (sortear_codigo(), sortear_codigo());
        assert_eq!(a.len(), 32);
        assert!(a.bytes().all(|c| c.is_ascii_hexdigit()));
        assert_ne!(a, b);
    }

    #[test]
    fn anunciar_troca_so_a_propria_entrada_e_retirar_limpa() {
        let d = pasta("anunciar");
        std::fs::write(d.join("abertos.json"), r#"[{"pid": 7, "codigo": "x", "caminho": null}]"#).unwrap();
        anunciar(&d, 42, "abc", None, false).unwrap();
        anunciar(&d, 42, "abc", Some(Path::new(r"C:\m\viga.mcl")), false).unwrap();
        let v = ler_lista(&d);
        assert_eq!(v.len(), 2);
        assert_eq!(v[1], json!({ "pid": 42, "codigo": "abc", "caminho": r"C:\m\viga.mcl" }));
        std::fs::create_dir_all(d.join("agente").join("42").join("pedidos")).unwrap();
        retirar(&d, 42);
        assert_eq!(ler_lista(&d), vec![json!({ "pid": 7, "codigo": "x", "caminho": null })]);
        assert!(!d.join("agente").join("42").exists());
        anunciar(&d, 43, "def", None, true).unwrap();
        assert_eq!(ler_lista(&d)[1], json!({ "pid": 43, "codigo": "def", "caminho": null, "so_exportar": true }));
        responder(&d, 43, &"e".repeat(32), &json!({ "ok": true })).unwrap();
        retirar_mantendo_respostas(&d, 43, true);
        assert_eq!(ler_lista(&d).len(), 1, "a entrada saiu");
        assert!(d.join("agente").join("43").join("respostas").join(format!("{}.json", "e".repeat(32))).is_file(),
            "a resposta fica para o servidor");
        let _ = std::fs::remove_dir_all(&d);
    }

    #[test]
    fn fila_confere_codigo_prazo_e_ordem() {
        let d = pasta("fila");
        let fila = d.join("agente").join("9").join("pedidos");
        std::fs::create_dir_all(&fila).unwrap();
        let id = |c: char| c.to_string().repeat(32);
        let futuro = agora_ms() + 60_000;
        std::fs::write(fila.join("1.json"), json!({ "id": id('a'), "codigo": "errado", "acao": "ler" }).to_string()).unwrap();
        std::thread::sleep(std::time::Duration::from_millis(20));
        std::fs::write(fila.join("2.json"), json!({ "id": id('b'), "codigo": "certo", "acao": "ler", "ate": 1 }).to_string()).unwrap();
        std::thread::sleep(std::time::Duration::from_millis(20));
        std::fs::write(fila.join("3.json"), "não é json").unwrap();
        std::thread::sleep(std::time::Duration::from_millis(20));
        std::fs::write(fila.join("4.json"), json!({ "id": id('c'), "codigo": "certo", "acao": "aplicar", "ate": futuro }).to_string()).unwrap();
        std::fs::write(fila.join(".5.tmp"), "meio gravado").unwrap();
        let p = proximo_pedido(&d, 9, "certo").unwrap();
        assert_eq!(p["acao"], "aplicar");
        assert!(proximo_pedido(&d, 9, "certo").is_none(), "a fila esvaziou (o temporário fica)");
        let recusa: serde_json::Value = serde_json::from_str(&std::fs::read_to_string(
            d.join("agente").join("9").join("respostas").join(format!("{}.json", id('a')))).unwrap()).unwrap();
        assert_eq!(recusa["recusado"], "código de acesso errado");
        responder(&d, 9, &id('c'), &json!({ "ok": true })).unwrap();
        assert!(responder(&d, 9, "../../x", &json!({})).is_err());
        assert!(responder(&d, 9, &"A".repeat(32), &json!({})).is_err());
        assert!(proximo_pedido(&d, 10, "certo").is_none(), "outra janela tem a sua fila");
        let _ = std::fs::remove_dir_all(&d);
    }
}
