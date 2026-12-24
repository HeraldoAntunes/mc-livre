// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE). Preparo do Tauri (ícone, permissões e manifesto)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
// o manifesto completo (mclivre.manifest) no lugar do mínimo do Tauri, que só traz os
// controles comuns 6. O nosso é o de um programa comum do Windows: roda como o usuário (asInvoker, sem pedir
// administrador), declara o Windows 10 e 11 e a escala por tela (a tela de abertura nativa nasce antes da janela do
// Tauri e precisa sair nítida em 125 % e 150 %); os controles comuns 6 continuam. O arquivo é só ASCII, sem
// comentário: um acento dentro dele quebra a abertura do exe ("configuração lado a lado incorreta", erro 14001); o
// teste testes_manifesto, em main.rs, confere. Sem app_manifest de comandos próprio (no Giz Livre, ele pesava no
// alerta do APEX no VirusTotal de).
// Versão de teste (achado 18): numa candidata `X.Y.Z-rc.N`, o VERSIONINFO recebe `X.Y.Z-rc.N+N` pela variável
// TAURI_CONFIG do próprio preparo, para o FILEVERSION sair X.Y.Z.N (src/versao_rc.rs explica e testa).
#[path = "src/versao_rc.rs"]
mod versao_rc;
// Inventário dos avisos da raiz (quarta auditoria, B04): o exe leva o caminho, o tamanho e o resumo de cada arquivo de
// licencas\ e dos textos que o zip de instalação traz ao lado dele (scripts/montar_porta.py, LEVAR), tirados do
// próprio repositório no momento da montagem; o instalador recusa uma origem sem um deles ou com um diferente.
#[path = "src/resumo.rs"]
#[allow(dead_code)]
mod resumo;

const TEXTOS_DA_RAIZ: [&str; 4] = ["LICENSE", "THIRD-PARTY-NOTICES.md", "NOTICE-EngineeringPaper.md", "AUTORES.md"];

fn inventario_da_raiz() {
    let raiz = std::path::Path::new("..");
    println!("cargo:rerun-if-changed=../licencas");
    let mut rels: Vec<String> = std::fs::read_dir(raiz.join("licencas")).expect("pasta licencas")
        .flatten().filter(|e| e.path().is_file())
        .map(|e| format!("licencas/{}", e.file_name().to_string_lossy())).collect();
    rels.sort();
    for t in TEXTOS_DA_RAIZ {
        println!("cargo:rerun-if-changed=../{t}");
        rels.push(t.to_string());
    }
    for r in &rels { println!("cargo:rerun-if-changed=../{r}"); }
    let texto = resumo::inventariar(raiz, &rels).expect("inventário dos avisos da raiz");
    let saida = std::path::PathBuf::from(std::env::var_os("OUT_DIR").expect("OUT_DIR")).join("inventario_raiz.txt");
    std::fs::write(saida, texto).expect("gravar o inventário dos avisos da raiz");
}

// Módulos do motor (quinta auditoria, C04): o exe leva o caminho, o tamanho e o resumo de cada .py do mc_motor (o que
// motor/empacotar/montar_embutido.py copia para codigo\mc_motor, sem __pycache__, tests e testing), tirados do mesmo
// repositório da montagem; o instalador recusa uma origem em que um deles falte na lista do motor ou na pasta, ou não
// confira. O exe e o motor têm de sair do mesmo commit.
fn modulos_do_motor() {
    fn andar(base: &std::path::Path, p: &std::path::Path, out: &mut Vec<String>) {
        for e in std::fs::read_dir(p).expect("pasta do mc_motor").flatten() {
            let c = e.path();
            let nome = e.file_name().to_string_lossy().into_owned();
            if c.is_dir() {
                if !["__pycache__", "tests", "testing"].contains(&nome.as_str()) { andar(base, &c, out); }
            } else if nome.ends_with(".py") {
                out.push(c.strip_prefix(base).unwrap().display().to_string().replace('\\', "/"));
            }
        }
    }
    let motor = std::path::Path::new("../motor");
    println!("cargo:rerun-if-changed=../motor/mc_motor");
    let mut rels = Vec::new();
    andar(motor, &motor.join("mc_motor"), &mut rels);
    rels.sort();
    for r in &rels { println!("cargo:rerun-if-changed=../motor/{r}"); }
    let texto = resumo::inventariar(motor, &rels).expect("inventário dos módulos do motor");
    let texto: String = texto.lines().map(|l| {
        let (antes, rel) = l.rsplit_once("  ").unwrap();
        format!("{antes}  codigo/{rel}\n")
    }).collect();
    let saida = std::path::PathBuf::from(std::env::var_os("OUT_DIR").expect("OUT_DIR")).join("modulos_motor.txt");
    std::fs::write(saida, texto).expect("gravar o inventário dos módulos do motor");
}

fn main() {
    inventario_da_raiz();
    modulos_do_motor();
    println!("cargo:rerun-if-changed=mclivre.manifest");
    println!("cargo:rerun-if-changed=tauri.conf.json");
    if std::env::var_os("TAURI_CONFIG").is_none() {
        let conf = std::fs::read_to_string("tauri.conf.json").expect("tauri.conf.json");
        if let Some(recurso) = versao_rc::versao_do_conf(&conf).as_deref().and_then(versao_rc::versao_do_recurso) {
            std::env::set_var("TAURI_CONFIG", format!("{{\"version\": \"{recurso}\"}}"));
        }
    }
    let janelas = tauri_build::WindowsAttributes::new().app_manifest(include_str!("mclivre.manifest"));
    tauri_build::try_build(tauri_build::Attributes::new().windows_attributes(janelas)).expect("preparo do Tauri falhou");
}
