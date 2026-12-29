// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Os textos da janela por chave (idiomas/<idioma>/janela.json, dentro do exe) e a escolha do idioma. `t("chave")` devolve o
// texto do idioma em uso; com campos, `diz!("chave", valor = x)`. Falta no idioma: vale o português; falta também nele:
// aparece a chave, para o erro ser visto. Uma frase inteira por chave, nunca pedaços somados (a mesma regra da tela).
//
// Quem decide o idioma é a janela, ao abrir, porque a tela de abertura vem antes do WebView2: a escolha de Exibir → Idioma,
// guardada em `preferencias.json` na pasta de dados; sem ela, o idioma do Windows. A página pergunta pelo comando
// `idioma_da_tela`. O instalador roda antes de tudo e usa só o do Windows. O agente de IA lê sempre em português.
use std::collections::HashMap;
use std::path::Path;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::OnceLock;

/// Os idiomas, na ordem de idiomas/idiomas.json; o primeiro é a fonte. Um idioma novo ganha uma linha aqui.
const CATALOGOS: [(&str, &str); 5] = [
    ("pt-BR", include_str!("../../idiomas/pt-BR/janela.json")),
    ("en", include_str!("../../idiomas/en/janela.json")),
    ("es", include_str!("../../idiomas/es/janela.json")),
    ("zh", include_str!("../../idiomas/zh/janela.json")),
    ("ru", include_str!("../../idiomas/ru/janela.json")),
];
const IDIOMAS: &str = include_str!("../../idiomas/idiomas.json");
/// O português: a fonte dos textos.
pub const PADRAO: usize = 0;
/// O arquivo das preferências que a janela precisa ler antes de a página existir.
pub const ARQUIVO: &str = "preferencias.json";

static ATUAL: AtomicUsize = AtomicUsize::new(PADRAO);

type Catalogo = HashMap<String, String>;

fn catalogos() -> &'static [Catalogo] {
    static LIDOS: OnceLock<Vec<Catalogo>> = OnceLock::new();
    LIDOS.get_or_init(|| CATALOGOS.iter().map(|c| serde_json::from_str::<Catalogo>(c.1).unwrap_or_default()).collect())
}

/// O texto da chave num idioma.
pub fn em(idioma: usize, chave: &'static str) -> &'static str {
    let todos = catalogos();
    todos.get(idioma).and_then(|c| c.get(chave)).or_else(|| todos[PADRAO].get(chave)).map(|s| s.as_str()).unwrap_or(chave)
}

/// O texto da chave no idioma em uso.
pub fn t(chave: &'static str) -> &'static str { em(atual(), chave) }

/// O texto em português, para o que o agente de IA lê.
pub fn em_portugues(chave: &'static str) -> &'static str { em(PADRAO, chave) }

/// Põe os campos no texto: `{nome}` vira o valor. Campo que ninguém passou fica escrito, e o valor não é lido de novo.
pub fn montar(modelo: &str, campos: &[(&str, String)]) -> String {
    let mut saida = String::with_capacity(modelo.len());
    let mut resto = modelo;
    while let Some(i) = resto.find('{') {
        saida.push_str(&resto[..i]);
        resto = &resto[i..];
        let achado = resto.find('}').and_then(|fim| {
            let nome = &resto[1..fim];
            campos.iter().find(|c| c.0 == nome).map(|c| (fim, c.1.as_str()))
        });
        match achado {
            Some((fim, valor)) => { saida.push_str(valor); resto = &resto[fim + 1..]; }
            None => { saida.push('{'); resto = &resto[1..]; }
        }
    }
    saida.push_str(resto);
    saida
}

/// `diz!("main.nao_consegui_ler", valor = x)`: o texto da chave no idioma em uso, com os campos.
macro_rules! diz {
    ($chave:literal $(, $campo:ident = $valor:expr)+) => {
        $crate::idioma::montar($crate::idioma::t($chave), &[$((stringify!($campo), $valor.to_string())),+])
    };
}
pub(crate) use diz;

// ---- a escolha ----

pub fn atual() -> usize { ATUAL.load(Ordering::Relaxed) }
pub fn usar(idioma: usize) { if idioma < CATALOGOS.len() { ATUAL.store(idioma, Ordering::Relaxed); } }
/// O identificador do idioma ("pt-BR", "en"), o mesmo da tela.
pub fn id(idioma: usize) -> &'static str { CATALOGOS[idioma].0 }
pub fn indice(id: &str) -> Option<usize> { CATALOGOS.iter().position(|c| c.0 == id) }

/// O que idiomas.json diz de um idioma.
fn dados(idioma: usize) -> &'static serde_json::Value {
    static LISTA: OnceLock<serde_json::Value> = OnceLock::new();
    let lista = LISTA.get_or_init(|| serde_json::from_str(IDIOMAS).unwrap_or_default());
    &lista["idiomas"][id(idioma)]
}
fn publicado(idioma: usize) -> bool { dados(idioma)["publicado"].as_bool() == Some(true) }

/// Um nome do Windows de mesma língua que não abre neste idioma: `zh-TW` e `zh-Hant`, porque o chinês daqui é o simplificado.
fn exceto(idioma: usize, nome: &str) -> bool {
    let nome = format!("{}-", nome.to_lowercase().replace('_', "-"));
    dados(idioma)["exceto"].as_array().is_some_and(|l| l.iter().filter_map(|x| x.as_str())
        .any(|x| nome.starts_with(&format!("{}-", x.to_lowercase()))))
}

fn lingua(nome: &str) -> String { nome.split(['-', '_']).next().unwrap_or("").to_lowercase() }

/// O idioma da primeira vez, pelos do Windows ("pt-PT", "en-US"), com a mesma regra de web/src/idioma.ts: português para
/// qualquer pt; dos outros, o publicado de mesma língua; sem ele, inglês.
pub fn do_sistema(preferidos: &[String]) -> usize {
    let primeiro = preferidos.first().map(|p| p.as_str()).unwrap_or("");
    let quer = lingua(primeiro);
    (0..CATALOGOS.len()).find(|&i| publicado(i) && lingua(id(i)) == quer && !exceto(i, primeiro)).or_else(|| indice("en")).unwrap_or(PADRAO)
}

#[link(name = "kernel32")]
extern "system" {
    fn GetUserPreferredUILanguages(flags: u32, quantos: *mut u32, nomes: *mut u16, tam: *mut u32) -> i32;
}

/// A lista do Windows: os nomes, cada um terminado em zero.
fn separar(nomes: &[u16]) -> Vec<String> {
    nomes.split(|&c| c == 0).filter(|p| !p.is_empty()).map(|p| String::from_utf16_lossy(p)).collect()
}

/// Os idiomas de interface do Windows, do preferido em diante (vazia se o Windows não disser).
fn preferidos_do_windows() -> Vec<String> {
    let (mut quantos, mut tam) = (0u32, 0u32);
    // 0x8: MUI_LANGUAGE_NAME ("pt-BR"); a primeira chamada só diz o tamanho
    if unsafe { GetUserPreferredUILanguages(0x8, &mut quantos, std::ptr::null_mut(), &mut tam) } == 0 || tam == 0 { return Vec::new(); }
    let mut nomes = vec![0u16; tam as usize];
    if unsafe { GetUserPreferredUILanguages(0x8, &mut quantos, nomes.as_mut_ptr(), &mut tam) } == 0 { return Vec::new(); }
    separar(&nomes)
}

/// O idioma do Windows (o instalador, e o programa enquanto ninguém escolheu outro).
pub fn usar_o_do_windows() { usar(do_sistema(&preferidos_do_windows())); }

/// O idioma escolhido em Exibir → Idioma, se houver. Sem escolha, continua o do Windows.
pub fn usar_o_guardado(pasta_de_dados: Option<&Path>) {
    if let Some(i) = pasta_de_dados.and_then(guardado) { usar(i); }
}

fn preferencias(pasta: &Path) -> serde_json::Map<String, serde_json::Value> {
    let texto = std::fs::read_to_string(pasta.join(ARQUIVO)).unwrap_or_default();
    match serde_json::from_str(texto.trim_start_matches('\u{feff}')) {
        Ok(serde_json::Value::Object(m)) => m,
        _ => serde_json::Map::new(),
    }
}

/// O idioma guardado; o que não for um idioma conhecido vale como nada escolhido. Aceita também o que ainda não está no
/// menu (o revisor de uma língua nova escreve o identificador dela no arquivo).
pub fn guardado(pasta: &Path) -> Option<usize> {
    preferencias(pasta).get("idioma").and_then(|v| v.as_str()).and_then(indice)
}

/// Guarda a escolha, inteira ou nada; o que mais houver no arquivo fica.
pub fn guardar(pasta: &Path, idioma: usize) -> std::io::Result<()> {
    let mut tudo = preferencias(pasta);
    tudo.insert("idioma".to_string(), serde_json::Value::String(id(idioma).to_string()));
    crate::recuperacao::gravar_atomico(&pasta.join(ARQUIVO), &serde_json::Value::Object(tudo).to_string())
}

// Os testes não trocam o idioma em uso (`usar`): eles rodam em paralelo, e os outros leem as frases em português.
#[cfg(test)]
mod testes {
    use super::*;

    fn campos(texto: &str) -> std::collections::BTreeSet<String> {
        texto.split('{').skip(1).filter_map(|p| p.split_once('}')).map(|(c, _)| c.to_string()).collect()
    }

    #[test]
    fn os_catalogos_tem_as_mesmas_chaves_e_os_mesmos_campos() {
        let lista: serde_json::Value = serde_json::from_str(IDIOMAS).unwrap();
        assert_eq!(lista["padrao"], id(PADRAO));
        assert_eq!(lista["idiomas"].as_object().unwrap().len(), CATALOGOS.len(), "idioma na lista sem o catálogo no exe");
        let fonte = &catalogos()[PADRAO];
        assert!(fonte.len() > 170, "{}", fonte.len());
        for (i, c) in catalogos().iter().enumerate() {
            assert!(lista["idiomas"][id(i)].is_object(), "{}", id(i));
            assert_eq!(c.len(), fonte.len(), "{}", id(i));
            for (k, texto) in fonte {
                let outro = c.get(k).unwrap_or_else(|| panic!("{}: falta {k}", id(i)));
                assert!(!outro.trim().is_empty(), "{}: {k} vazio", id(i));
                assert_eq!(campos(outro), campos(texto), "{}: {k}", id(i));
            }
        }
    }

    /// Toda chave escrita no código existe. A conferência dos campos e das frases soltas é a de
    /// web/testes/janela-no-catalogo.test.mjs, que lê os mesmos arquivos.
    #[test]
    fn toda_chave_usada_existe() {
        let fontes = [include_str!("main.rs"), include_str!("abertura.rs"), include_str!("agente.rs"), include_str!("area_transferencia.rs"),
            include_str!("dialogo.rs"), include_str!("erro_sistema.rs"), include_str!("instalador.rs"), include_str!("motor.rs"),
            include_str!("pagina.rs"), include_str!("pdf.rs"), include_str!("recuperacao.rs")];
        let mut vistas = 0;
        for fonte in fontes {
            for marca in ["idioma::t(\"", "idioma::em_portugues(\"", "diz!(\""] {
                for pedaco in fonte.split(marca).skip(1) {
                    let chave = pedaco.split('"').next().unwrap();
                    assert!(catalogos()[PADRAO].contains_key(chave), "falta {chave}");
                    vistas += 1;
                }
            }
        }
        assert!(vistas > 150, "{vistas}");
    }

    #[test]
    fn campos_no_texto() {
        assert_eq!(montar("a {x} e {y}", &[("x", "1".to_string()), ("y", "{x}".to_string())]), "a 1 e {x}", "o valor não é lido de novo");
        assert_eq!(montar("{z} e { solta", &[("x", "1".to_string())]), "{z} e { solta", "campo que ninguém passou fica escrito");
        assert_eq!(diz!("motor.motor_fechou", valor = "x"), "o motor fechou: x");
        assert_eq!(em(1, "main.pedido_invalido"), "invalid request");
        assert_eq!(em(1, "nao.existe"), "nao.existe");
    }

    #[test]
    fn o_idioma_da_primeira_vez() {
        let quer = |p: &[&str]| id(do_sistema(&p.iter().map(|x| x.to_string()).collect::<Vec<_>>()));
        assert_eq!(quer(&["pt-PT"]), "pt-BR");
        assert_eq!(quer(&["pt-BR", "en-US"]), "pt-BR");
        assert_eq!(quer(&["en-US", "pt-BR"]), "en");
        assert_eq!(quer(&["fr-FR", "pt-BR"]), "en");
        assert_eq!(quer(&[]), "en");
        for simplificado in ["zh-CN", "zh-Hans-CN", "zh-SG"] { assert_eq!(quer(&[simplificado]), if publicado(3) { "zh" } else { "en" }, "{simplificado}"); }
        for tradicional in ["zh-TW", "zh-Hant-TW", "zh-HK", "zh-MO", "zh_TW"] { assert_eq!(quer(&[tradicional]), "en", "{tradicional}"); }
        for (i, c) in CATALOGOS.iter().enumerate() {
            assert_eq!(quer(&[c.0]), if publicado(i) { c.0 } else { "en" }, "só o publicado entra sozinho");
        }
        assert_eq!(separar(&"pt-BR\0en-US\0\0".encode_utf16().collect::<Vec<u16>>()), ["pt-BR", "en-US"]);
        assert!(!preferidos_do_windows().is_empty(), "o Windows diz o idioma dele");
    }

    #[test]
    fn a_escolha_fica_no_arquivo_e_o_resto_dele_tambem() {
        let d = std::env::temp_dir().join(format!("mclivre-idioma-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        assert_eq!(guardado(&d), None, "sem arquivo");
        guardar(&d, 1).unwrap();
        assert_eq!(guardado(&d).map(id), Some("en"));
        std::fs::write(d.join(ARQUIVO), "\u{feff}{\"idioma\": \"ru\", \"outra\": 7}").unwrap();
        assert_eq!(guardado(&d).map(id), Some("ru"));
        guardar(&d, PADRAO).unwrap();
        assert_eq!(guardado(&d), Some(PADRAO));
        assert!(std::fs::read_to_string(d.join(ARQUIVO)).unwrap().contains("\"outra\":7"));
        for ruim in ["", "x", "[]", "{\"idioma\": 3}", "{\"idioma\": \"fr\"}"] {
            std::fs::write(d.join(ARQUIVO), ruim).unwrap();
            assert_eq!(guardado(&d), None, "{ruim}");
        }
        let _ = std::fs::remove_dir_all(&d);
    }
}
