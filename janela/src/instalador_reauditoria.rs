// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Segunda auditoria externa (reauditoria), achados 11 e 12, na troca de arquivos do instalador. Triagem em
// docs/RESPOSTA-REAUDITORIA-1.0.md. Só pastas temporárias com arquivos fictícios: nada é instalado, nenhum registro
// muda e nenhuma janela abre.
//
// `#[should_panic(expected = "Rxx")]` é o xfail estrito: o teste passa enquanto o defeito existe (a asserção com o
// id do achado falha) e falha no dia em que ele some, para lembrar de tirar a marca.

use super::*;

struct Rascunho(PathBuf);
impl Rascunho {
    fn novo(nome: &str) -> Self {
        let p = std::env::temp_dir().join(format!("mclivre-reaud-{nome}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&p);
        std::fs::create_dir_all(&p).unwrap();
        Rascunho(p)
    }
}
impl Drop for Rascunho { fn drop(&mut self) { let _ = std::fs::remove_dir_all(&self.0); } }

fn escrever(p: &Path, bytes: &[u8]) {
    std::fs::create_dir_all(p.parent().unwrap()).unwrap();
    std::fs::write(p, bytes).unwrap();
}

/// A instalação de antes: exe, motor com código e um aviso.
fn instalado(r: &Path) -> PathBuf {
    let d = r.join("instalado");
    escrever(&d.join(EXE), b"exe velho");
    escrever(&d.join(MOTOR).join("python").join("python.exe"), b"py velho");
    escrever(&d.join(MOTOR).join("codigo").join("mc_motor").join("__init__.py"), b"velho");
    escrever(&d.join("LEIA-ME.txt"), b"leia velho");
    d
}

// achado 11: a origem tem o Python do motor, mas não o código; a cópia devolvia sucesso, trocava o exe e levava embora o
// código do motor (o motor.rs só acha o motor com `codigo/mc_motor`).
#[test]
fn r11_origem_sem_o_codigo_do_motor_e_recusada_antes_de_mudar_o_destino() {
    let r = Rascunho::novo("r11");
    let destino = instalado(&r.0);
    let z = r.0.join("zip");
    escrever(&z.join(MOTOR).join("python").join("python.exe"), b"py novo");
    escrever(&z.join("Instalar-MCLivre-1.0.0.exe"), b"exe novo");
    let res = copiar_programa(&z.join("Instalar-MCLivre-1.0.0.exe"), &z, &destino);
    assert!(res.as_ref().is_err_and(|e| e.contains("código do motor")), "achado 11: a origem sem codigo/mc_motor foi aceita: {res:?}");
    assert_eq!(std::fs::read(destino.join(EXE)).unwrap(), b"exe velho", "achado 11: o exe mudou");
    assert!(destino.join(MOTOR).join("codigo").join("mc_motor").is_dir(), "achado 11: o código do motor saiu");
}

// A parte do item 19 que o auditor viu funcionar: sem o Python, a origem é recusada e o destino fica igual.
#[test]
fn r11_origem_sem_o_python_continua_recusada() {
    let r = Rascunho::novo("r11b");
    let destino = instalado(&r.0);
    let z = r.0.join("zip");
    escrever(&z.join(MOTOR).join("codigo").join("mc_motor").join("__init__.py"), b"novo");
    escrever(&z.join("Instalar-MCLivre-1.0.0.exe"), b"exe novo");
    assert!(copiar_programa(&z.join("Instalar-MCLivre-1.0.0.exe"), &z, &destino).is_err());
    assert_eq!(std::fs::read(destino.join(EXE)).unwrap(), b"exe velho");
    assert!(destino.join(MOTOR).join("codigo").join("mc_motor").is_dir());
}

// achado 12: uma troca interrompida deixou só `mc-motor.velho` (o motor velho já renomeado, o novo ainda não no lugar).
// A tentativa seguinte apaga o `.velho` antes de saber se a cópia nova termina; a cópia do último item falha e não
// sobra nem o motor ativo nem o de antes.
#[test]
fn r12_retomada_que_falha_nao_apaga_a_unica_copia_de_retorno() {
    let r = Rascunho::novo("r12");
    let d = r.0.join("instalado");
    escrever(&d.join(EXE), b"exe velho");
    let velho = ao_lado(&d.join(MOTOR), "velho");
    escrever(&velho.join("codigo").join("mc_motor").join("__init__.py"), b"velho");
    escrever(&velho.join("python").join("python.exe"), b"py velho");
    let z = r.0.join("zip");
    escrever(&z.join(MOTOR).join("codigo").join("mc_motor").join("__init__.py"), b"novo");
    escrever(&z.join(MOTOR).join("python").join("python.exe"), b"py novo");
    // o último item não existe na origem: a cópia dele falha (como um disco cheio no fim)
    let itens = vec![(z.join(MOTOR), d.join(MOTOR)), (z.join("sumiu.exe"), d.join(EXE))];
    assert!(trocar_conjunto(&itens).is_err());
    assert!(d.join(MOTOR).is_dir() || velho.is_dir(), "achado 12: não sobrou motor nenhum, nem o ativo nem o .velho");
    // a retomada pôs o motor de antes de volta no nome, e a seguinte, sem falha, troca tudo
    assert_eq!(std::fs::read(d.join(MOTOR).join("codigo").join("mc_motor").join("__init__.py")).unwrap(), b"velho");
    escrever(&z.join("sumiu.exe"), b"exe novo");
    trocar_conjunto(&itens).unwrap();
    assert_eq!(std::fs::read(d.join(MOTOR).join("codigo").join("mc_motor").join("__init__.py")).unwrap(), b"novo");
    assert!(!velho.exists() && !ao_lado(&d.join(MOTOR), "novo").exists());
}

// achado 12: o `.velho` de uma troca que terminou mas não limpou (o item novo já no lugar) não impede a seguinte.
#[test]
fn r12_velho_que_sobrou_com_o_item_no_lugar_nao_trava_a_troca() {
    let r = Rascunho::novo("r12c");
    let d = instalado(&r.0);
    let velho = ao_lado(&d.join(MOTOR), "velho");
    escrever(&velho.join("codigo").join("mc_motor").join("__init__.py"), b"antigo");
    let z = r.0.join("zip");
    escrever(&z.join(MOTOR).join("codigo").join("mc_motor").join("__init__.py"), b"novo");
    escrever(&z.join("exe"), b"exe novo");
    let itens = vec![(z.join(MOTOR), d.join(MOTOR)), (z.join("exe"), d.join(EXE))];
    // a cópia falha antes da troca: o `.velho` antigo continua lá (só sai depois das cópias prontas)
    let falha = vec![(z.join(MOTOR), d.join(MOTOR)), (z.join("sumiu.exe"), d.join(EXE))];
    assert!(trocar_conjunto(&falha).is_err());
    assert!(velho.is_dir());
    trocar_conjunto(&itens).unwrap();
    assert_eq!(std::fs::read(d.join(MOTOR).join("codigo").join("mc_motor").join("__init__.py")).unwrap(), b"novo");
    assert_eq!(std::fs::read(d.join(EXE)).unwrap(), b"exe novo");
    assert!(!velho.exists());
}

// A parte que o auditor viu funcionar: com o destino em estado normal, a falha da cópia do último item deixa tudo
// como estava.
#[test]
fn r12_falha_de_copia_no_estado_normal_deixa_o_destino_intacto() {
    let r = Rascunho::novo("r12b");
    let d = instalado(&r.0);
    let z = r.0.join("zip");
    escrever(&z.join(MOTOR).join("codigo").join("mc_motor").join("__init__.py"), b"novo");
    let itens = vec![(z.join(MOTOR), d.join(MOTOR)), (z.join("sumiu.exe"), d.join(EXE))];
    assert!(trocar_conjunto(&itens).is_err());
    assert_eq!(std::fs::read(d.join(MOTOR).join("codigo").join("mc_motor").join("__init__.py")).unwrap(), b"velho");
    assert_eq!(std::fs::read(d.join(EXE)).unwrap(), b"exe velho");
    assert!(!ao_lado(&d.join(MOTOR), "novo").exists());
}

// ---- terceira auditoria externa: a origem tem de trazer o motor inteiro, e a troca interrompida se recompõe ----

/// Uma origem completa (o que a montagem do motor e o zip de instalação trazem), com `v` dentro de cada arquivo.
fn origem_completa(z: &Path, v: &[u8]) {
    let m = z.join(MOTOR);
    for rel in [r"python\python.exe", r"python\python313._pth", r"python\python313.zip",
                r"codigo\mc_motor\__init__.py", r"codigo\mc_motor\__main__.py", r"codigo\mc_motor\cli.py",
                r"codigo\sympy\__init__.py", r"codigo\sympy\core\basic.py",
                r"codigo\mpmath\__init__.py", r"licencas\python-LICENSE.txt", r"licencas\SymPy-LICENSE.txt",
                r"licencas\mpmath-LICENSE.txt"] {
        escrever(&m.join(rel), v);
    }
    for rel in ["LICENSE", "THIRD-PARTY-NOTICES.md", "LEIA-ME.txt", r"licencas\Python-LICENSE.txt",
                r"licencas\THIRD-PARTY-NOTICES-JANELA.md", "Instalar-MCLivre-1.0.0.exe"] {
        escrever(&z.join(rel), v);
    }    inventariar_origem_de_teste(z);
}

/// Retrato da pasta: cada arquivo (caminho relativo) com o conteúdo.
fn retrato(d: &Path) -> Vec<(String, Vec<u8>)> {
    fn andar(base: &Path, p: &Path, out: &mut Vec<(String, Vec<u8>)>) {
        let Ok(lista) = std::fs::read_dir(p) else { return };
        for e in lista.flatten() {
            let c = e.path();
            if c.is_dir() {
                out.push((c.strip_prefix(base).unwrap().display().to_string() + "\\", Vec::new()));
                andar(base, &c, out);
            } else {
                out.push((c.strip_prefix(base).unwrap().display().to_string(), std::fs::read(&c).unwrap()));
            }
        }
    }
    let mut out = Vec::new();
    andar(d, d, &mut out);
    out.sort();
    out
}

// auditoria 3, achado 5: a pasta codigo\mc_motor existia mas vazia e passava (a guarda só via a pasta); a cópia
// devolvia sucesso, trocava o exe e deixava o motor sem código. Cada falta (a pasta vazia, um ponto de entrada, uma
// dependência, um arquivo do ambiente do Python, um aviso obrigatório) é recusada e o destino fica igual; a origem
// completa passa.
#[test]
fn origem_sem_o_motor_inteiro_e_recusada_e_o_destino_fica_igual() {
    let r = Rascunho::novo("motor-inteiro");
    let destino = r.0.join("instalado");
    let a = r.0.join("a");
    origem_completa(&a, b"A");
    copiar_programa(&a.join("Instalar-MCLivre-1.0.0.exe"), &a, &destino).expect("a origem completa passa");
    let antes = retrato(&destino);
    let m = Path::new(MOTOR);
    let faltas: [(&str, Vec<PathBuf>); 8] = [
        ("a pasta do código vazia", vec![m.join(r"codigo\mc_motor\__init__.py"), m.join(r"codigo\mc_motor\__main__.py")]),
        ("o ponto de entrada", vec![m.join(r"codigo\mc_motor\__main__.py")]),
        ("uma dependência", vec![m.join(r"codigo\sympy")]),
        ("o ._pth do Python", vec![m.join(r"python\python313._pth")]),
        ("a biblioteca do Python", vec![m.join(r"python\python313.zip")]),
        ("a licença do Python", vec![m.join(r"licencas\python-LICENSE.txt")]),
        ("a licença do programa", vec![PathBuf::from("LICENSE")]),
        ("os avisos de terceiros", vec![PathBuf::from("THIRD-PARTY-NOTICES.md")]),
    ];
    for (i, (falta, tirar)) in faltas.iter().enumerate() {
        let z = r.0.join(format!("b{i}"));
        origem_completa(&z, b"B");
        for t in tirar { apagar(&z.join(t)); }
        assert!(z.join(MOTOR).join("codigo").join("mc_motor").is_dir());
        let res = copiar_programa(&z.join("Instalar-MCLivre-1.0.0.exe"), &z, &destino);
        assert!(res.as_ref().is_err_and(|e| e.contains("extraia o zip inteiro") && e.contains("não mudou")),
            "origem sem {falta} foi aceita: {res:?}");
        assert!(retrato(&destino) == antes, "origem sem {falta}: o destino mudou");
    }
    let b = r.0.join("b");
    origem_completa(&b, b"B");
    copiar_programa(&b.join("Instalar-MCLivre-1.0.0.exe"), &b, &destino).expect("controle: a origem completa passa");
    assert_eq!(std::fs::read(destino.join(MOTOR).join(r"codigo\mc_motor\__main__.py")).unwrap(), b"B");
    assert_eq!(std::fs::read(destino.join(EXE)).unwrap(), b"B");
}

/// O conjunto instalado é um só (todos os componentes com o mesmo conteúdo e nenhum faltando)? Devolve qual.
fn conjunto_inteiro(d: &Path) -> Option<Vec<u8>> {
    let partes = [EXE, r"mc-motor\codigo\mc_motor\__main__.py", r"mc-motor\codigo\sympy\__init__.py",
        r"mc-motor\python\python.exe", r"mc-motor\licencas\python-LICENSE.txt", r"licencas\Python-LICENSE.txt",
        "LICENSE", "THIRD-PARTY-NOTICES.md", "LEIA-ME.txt"];
    let lidos: Vec<Option<Vec<u8>>> = partes.iter().map(|p| std::fs::read(d.join(p)).ok()).collect();
    let primeiro = lidos[0].clone()?;
    lidos.iter().all(|l| l.as_ref() == Some(&primeiro)).then_some(primeiro)
}

fn sobras_da_troca(d: &Path) -> Vec<String> {
    std::fs::read_dir(d).unwrap().flatten().map(|e| e.file_name().to_string_lossy().into_owned())
        .filter(|n| n.ends_with(".novo") || n.ends_with(".velho") || n.starts_with(".troca")).collect()
}

// auditoria 3, achado 6: a troca interrompida depois de entrar o motor B e antes do exe A sair deixava B em mc-motor e
// A em mc-motor.velho; a tentativa seguinte apagava o .velho (achava que era sobra de uma troca terminada), falhava no
// passo seguinte e dizia "voltou à versão de antes" com o exe A e o motor B. Para cada ponto de interrupção (depois de
// cada renomeação) e cada passo em que a tentativa seguinte falha, o destino fica com A inteiro ou B inteiro; se a
// mensagem diz que voltou, é A; e a tentativa sem falha termina em B sem sobras.
#[test]
fn troca_interrompida_e_tentativa_que_falha_deixam_um_conjunto_inteiro() {
    let r = Rascunho::novo("interrompida");
    let (a, b) = (r.0.join("a"), r.0.join("b"));
    origem_completa(&a, b"A");
    origem_completa(&b, b"B");
    let exe_b = b.join("Instalar-MCLivre-1.0.0.exe");
    let mut casos = 0;
    for apos in 1..=12usize {          // 6 itens, 2 renomeações cada
        for falha in [0usize, 1, 3, 5] {   // o motor, as licenças, um texto, o exe
            let d = r.0.join(format!("d-{apos}-{falha}"));
            copiar_programa(&a.join("Instalar-MCLivre-1.0.0.exe"), &a, &d).unwrap();
            INTERROMPER_APOS.with(|f| f.set(Some(apos)));
            let morreu = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| copiar_programa(&exe_b, &b, &d)));
            INTERROMPER_APOS.with(|f| f.set(None));
            assert!(morreu.is_err(), "a troca foi interrompida depois da renomeação {apos}");
            FALHAR_NA_TROCA.with(|f| f.set(Some(falha)));
            let res = copiar_programa(&exe_b, &b, &d);
            FALHAR_NA_TROCA.with(|f| f.set(None));
            let ficou = conjunto_inteiro(&d);
            assert!(ficou.as_deref() == Some(b"A") || ficou.as_deref() == Some(b"B"),
                "interrompida depois de {apos}, falha no passo {falha}: conjunto misturado ou faltando ({res:?})");
            if res.as_ref().is_err_and(|e| e.contains("voltou à versão de antes")) {
                assert_eq!(ficou.as_deref(), Some(&b"A"[..]), "disse que voltou ({apos}, {falha})");
            }
            copiar_programa(&exe_b, &b, &d).unwrap();
            assert_eq!(conjunto_inteiro(&d).as_deref(), Some(&b"B"[..]), "depois, sem falha ({apos}, {falha})");
            assert!(sobras_da_troca(&d).is_empty(), "({apos}, {falha}): {:?}", sobras_da_troca(&d));
            casos += 1;
        }
    }
    assert_eq!(casos, 48);
}

// ---- quarta auditoria externa (files/rodada-4) ----

// B06: a limpeza das cópias do desinstalador no Temp comparava só o começo e o fim do nome e apagava um arquivo alheio
// que só se parece com a cópia (MCLivre-desinstalar-copia-de-teste.exe). Pasta exclusiva com arquivos sintéticos (texto
// qualquer, nunca executados), todos com a data de 601 s atrás: só a cópia com o número do processo sai.
#[test]
fn b06_limpeza_so_apaga_a_copia_com_numero_de_processo() {
    let r = Rascunho::novo("b06");
    let antiga = std::time::SystemTime::now() - Duration::from_secs(601);
    for nome in ["MCLivre-desinstalar-197.exe", "MCLivre-desinstalar-copia-de-teste.exe", "outro.exe",
                 "MCLivre-desinstalar-.exe", "MCLivre-desinstalar-12a.exe", "MCLivre-desinstalar--5.exe",
                 "MCLivre-desinstalar-99999999999999999999.exe"] {
        let p = r.0.join(nome);
        std::fs::write(&p, b"arquivo de teste").unwrap();
        std::fs::File::options().write(true).open(&p).unwrap().set_modified(antiga).unwrap();
    }
    std::fs::create_dir_all(r.0.join("MCLivre-desinstalar-42.exe")).unwrap();   // pasta com o nome certo: fica
    std::fs::write(r.0.join("MCLivre-desinstalar-43.exe"), b"recente").unwrap(); // recente: fica
    assert_eq!(limpar_sobras_em(&r.0, SOBRAS_IDADE), 1, "B06: saiu mais que a cópia própria elegível");
    let mut ficou: Vec<String> = std::fs::read_dir(&r.0).unwrap().flatten()
        .map(|e| e.file_name().to_string_lossy().into_owned()).collect();
    ficou.sort();
    assert_eq!(ficou, ["MCLivre-desinstalar--5.exe", "MCLivre-desinstalar-.exe", "MCLivre-desinstalar-12a.exe",
        "MCLivre-desinstalar-42.exe", "MCLivre-desinstalar-43.exe", "MCLivre-desinstalar-99999999999999999999.exe",
        "MCLivre-desinstalar-copia-de-teste.exe", "outro.exe"], "B06");
    // e marcar_para_apagar segue a mesma regra
    assert!(!marcar_para_apagar(&r.0.join("MCLivre-desinstalar-copia-de-teste.exe")));
}

// B04: a origem sem mc-motor\codigo\mc_motor\cli.py (o __main__.py importa dele) era aceita: o exe trocava e o motor não
// abria (ModuleNotFoundError). O mesmo com um arquivo de uma dependência, com a pasta licencas\ da raiz (os avisos da
// janela) e com um arquivo truncado. Cada falta é recusada e o destino fica igual; a origem completa passa.
#[test]
fn b04_origem_sem_um_arquivo_do_pacote_ou_com_um_truncado_e_recusada() {
    let r = Rascunho::novo("b04");
    let destino = r.0.join("instalado");
    let a = r.0.join("a");
    origem_completa(&a, b"A");
    copiar_programa(&a.join("Instalar-MCLivre-1.0.0.exe"), &a, &destino).expect("a origem completa passa");
    let antes = retrato(&destino);
    let m = Path::new(MOTOR);
    let casos: [(&str, PathBuf, bool); 6] = [
        ("o módulo cli.py do motor", m.join(r"codigo\mc_motor\cli.py"), false),
        ("um arquivo de uma dependência", m.join(r"codigo\sympy\core\basic.py"), false),
        ("a pasta licencas da raiz", PathBuf::from("licencas"), false),
        ("o aviso da janela", PathBuf::from(r"licencas\THIRD-PARTY-NOTICES-JANELA.md"), false),
        ("um módulo truncado", m.join(r"codigo\mc_motor\cli.py"), true),
        ("um aviso truncado", PathBuf::from(r"licencas\THIRD-PARTY-NOTICES-JANELA.md"), true),
    ];
    for (i, (caso, alvo, truncar)) in casos.iter().enumerate() {
        let z = r.0.join(format!("b{i}"));
        origem_completa(&z, b"B");
        if *truncar {
            std::fs::File::options().write(true).open(z.join(alvo)).unwrap().set_len(0).unwrap();
        } else {
            apagar(&z.join(alvo));
        }
        let res = copiar_programa(&z.join("Instalar-MCLivre-1.0.0.exe"), &z, &destino);
        assert!(res.as_ref().is_err_and(|e| e.contains("não mudou")), "B04: origem com {caso} foi aceita: {res:?}");
        assert!(retrato(&destino) == antes, "B04: origem com {caso}: o destino mudou");
    }
    let b = r.0.join("b");
    origem_completa(&b, b"B");
    copiar_programa(&b.join("Instalar-MCLivre-1.0.0.exe"), &b, &destino).expect("B04: a origem completa passa");
    assert_eq!(std::fs::read(destino.join(MOTOR).join(r"codigo\mc_motor\cli.py")).unwrap(), b"B");
    assert_eq!(std::fs::read(destino.join(r"licencas\THIRD-PARTY-NOTICES-JANELA.md")).unwrap(), b"B");
}

// B04: o inventário dos avisos da raiz que vai dentro do exe (build.rs) é o dos arquivos do repositório que o zip de
// instalação leva (licencas\ inteira e os textos de scripts/montar_porta.py), e confere com eles.
#[test]
fn b04_o_exe_leva_o_inventario_dos_avisos_da_raiz() {
    let entradas = crate::resumo::ler_inventario(INVENTARIO_RAIZ).expect("inventário da raiz");
    let nomes: Vec<&str> = entradas.iter().map(|e| e.caminho.as_str()).collect();
    for n in ["licencas/THIRD-PARTY-NOTICES-JANELA.md", "licencas/SymPy-LICENSE.txt", "LICENSE", "THIRD-PARTY-NOTICES.md",
              "NOTICE-EngineeringPaper.md", "AUTORES.md"] {
        assert!(nomes.contains(&n), "falta {n} no inventário da raiz: {nomes:?}");
    }
    let raiz = Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap();
    let no_repo = std::fs::read_dir(raiz.join("licencas")).unwrap().flatten().filter(|e| e.path().is_file()).count();
    assert_eq!(nomes.iter().filter(|n| n.starts_with("licencas/")).count(), no_repo, "licencas\\ inteira");
    assert!(crate::resumo::conferir(raiz, &entradas).is_ok(), "o inventário da raiz não confere com o repositório");
    let porta = std::fs::read_to_string(raiz.join("scripts").join("montar_porta.py")).unwrap();
    assert!(porta.contains(r#"LEVAR = ["LICENSE", "THIRD-PARTY-NOTICES.md", "NOTICE-EngineeringPaper.md", "AUTORES.md"]"#),
        "os textos que o zip leva mudaram: ajustar TEXTOS_DA_RAIZ no build.rs");
}

// B04: a montagem do motor grava mc-motor\INVENTARIO.txt no formato que o instalador lê (resumo, tamanho e caminho com
// /, separados por dois espaços, sem o próprio inventário). Só o texto do script é lido: nada é executado.
#[test]
fn b04_a_montagem_do_motor_grava_o_inventario() {
    let raiz = Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap();
    let s = std::fs::read_to_string(raiz.join("motor").join("empacotar").join("montar.ps1")).unwrap();
    for trecho in ["INVENTARIO.txt", "Get-FileHash", "-Algorithm SHA256", ".Hash.ToLower()", "'{0}  {1}  {2}'",
                   ".Replace('\\', '/')", "-ne $inventario", "UTF8Encoding]::new($false)"] {
        assert!(s.contains(trecho), "montar.ps1 sem {trecho:?}");
    }
}

// B04: o .pyc da __pycache__ é cache (o motor aberto como portátil da pasta do zip o reescreve); mudar um não recusa a
// origem, mas o .py dele continua conferido.
#[test]
fn b04_cache_do_python_mudado_nao_recusa_mas_o_fonte_sim() {
    let r = Rascunho::novo("b04-pyc");
    let z = r.0.join("zip");
    origem_completa(&z, b"B");
    escrever(&z.join(MOTOR).join(r"codigo\mc_motor\__pycache__\cli.cpython-313.pyc"), b"pyc da montagem");
    inventariar_origem_de_teste(&z);
    escrever(&z.join(MOTOR).join(r"codigo\mc_motor\__pycache__\cli.cpython-313.pyc"), b"pyc refeito pelo Python");
    let destino = r.0.join("instalado");
    copiar_programa(&z.join("Instalar-MCLivre-1.0.0.exe"), &z, &destino).expect("cache refeito passa");
    escrever(&z.join(MOTOR).join(r"codigo\sympy\core\basic.py"), b"BB");
    let res = copiar_programa(&z.join("Instalar-MCLivre-1.0.0.exe"), &z, &destino);
    assert!(res.as_ref().is_err_and(|e| e.contains(r"mc-motor\codigo\sympy\core\basic.py") && e.contains("não mudou")), "{res:?}");
}

/// O motor A ainda existe em algum lugar da pasta (no lugar ou numa reserva ao lado)? Devolve onde.
fn onde_esta_o_motor(d: &Path, v: &[u8]) -> Option<String> {
    std::fs::read_dir(d).unwrap().flatten().map(|e| e.file_name().to_string_lossy().into_owned())
        .filter(|n| n == MOTOR || n.starts_with(&format!("{MOTOR}.")))
        .find(|n| std::fs::read(d.join(n).join(r"codigo\mc_motor\__main__.py")).ok().as_deref() == Some(v))
}

// B05: estado deixado por uma troca da rc.1 (que não gravava o marcador). Caso 1: interrompida depois do motor: o
// motor A virou mc-motor.velho, o B está em mc-motor e o exe ainda é o A. A tentativa seguinte apagava o
// mc-motor.velho como sobra, falhava e dizia "voltou à versão de antes" com exe A, motor B e nenhuma cópia do motor A.
// Caso 2: a troca da rc.1 terminou (B inteiro) mas o mc-motor.velho (A) não saiu: reserva que não combina com o ativo.
// Depois da falha: se diz que voltou, é A inteiro; o motor A continua guardado e, se o ativo não é A inteiro, a
// mensagem diz onde e como reparar; no caso 2 o B ativo fica inteiro. A tentativa sem falha termina em B inteiro, sem
// sobras nem reservas.
#[test]
fn b05_estado_da_rc1_sem_marcador_nao_perde_a_reserva() {
    let r = Rascunho::novo("b05");
    let (a, b) = (r.0.join("a"), r.0.join("b"));
    origem_completa(&a, b"A");
    origem_completa(&b, b"B");
    let exe_b = b.join("Instalar-MCLivre-1.0.0.exe");
    for (caso, terminou) in [("interrompida depois do motor", false), ("terminada com o .velho esquecido", true)] {
        for falha in [0usize, 1, 3, 5] {
            let d = r.0.join(format!("d-{terminou}-{falha}"));
            copiar_programa(&a.join("Instalar-MCLivre-1.0.0.exe"), &a, &d).unwrap();
            std::fs::rename(d.join(MOTOR), ao_lado(&d.join(MOTOR), "velho")).unwrap();
            if terminou {
                copiar_pasta(&b.join(MOTOR), &d.join(MOTOR)).unwrap();
                for t in [EXE, "LICENSE", "THIRD-PARTY-NOTICES.md", "LEIA-ME.txt"] {
                    let de = if t == EXE { exe_b.clone() } else { b.join(t) };
                    std::fs::copy(de, d.join(t)).unwrap();
                }
                apagar(&d.join(LICENCAS));
                copiar_pasta(&b.join(LICENCAS), &d.join(LICENCAS)).unwrap();
                assert_eq!(conjunto_inteiro(&d).as_deref(), Some(&b"B"[..]));
            } else {
                copiar_pasta(&b.join(MOTOR), &d.join(MOTOR)).unwrap();
            }
            assert!(!d.join(TROCA_EM_CURSO).exists());
            FALHAR_NA_TROCA.with(|f| f.set(Some(falha)));
            let res = copiar_programa(&exe_b, &b, &d);
            FALHAR_NA_TROCA.with(|f| f.set(None));
            let ficou = conjunto_inteiro(&d);
            if res.as_ref().is_err_and(|e| e.contains("voltou à versão de antes")) {
                assert_eq!(ficou.as_deref(), Some(&b"A"[..]), "B05 ({caso}, falha {falha}): disse que voltou: {res:?}");
            }
            if terminou {
                assert_eq!(ficou.as_deref(), Some(&b"B"[..]), "B05 ({caso}, falha {falha}): o B ativo não ficou inteiro: {res:?}");
            }
            let onde = onde_esta_o_motor(&d, b"A");
            assert!(onde.is_some(), "B05 ({caso}, falha {falha}): a única cópia do motor A sumiu: {res:?}");
            if ficou.as_deref() != Some(b"A") {
                let e = res.as_ref().unwrap_err();
                assert!(e.contains(onde.as_deref().unwrap()) && e.contains("desinstale"),
                    "B05 ({caso}, falha {falha}): a mensagem não diz onde ficou o motor A nem como reparar: {e}");
            }
            copiar_programa(&exe_b, &b, &d).unwrap();
            assert_eq!(conjunto_inteiro(&d).as_deref(), Some(&b"B"[..]), "B05 ({caso}, falha {falha}): depois, sem falha");
            let sobras: Vec<String> = std::fs::read_dir(&d).unwrap().flatten()
                .map(|e| e.file_name().to_string_lossy().into_owned())
                .filter(|n| n.ends_with(".novo") || n.ends_with(".velho") || n.ends_with(".reserva") || n.starts_with(".troca"))
                .collect();
            assert!(sobras.is_empty(), "B05 ({caso}, falha {falha}): {sobras:?}");
        }
    }
}

// ---- quinta auditoria externa (files/rodada-5) ----

// C06: a limpeza aceitava qualquer sequência de algarismos que coubesse num u32 e apagava nomes que a criação nunca
// gera (000197, 0, 000000). Só sai o nome que desinstalar_pela_copia criaria para aquele número de processo
// (decimal sem zeros à esquerda, sem sinal, maior que zero). Pasta exclusiva, arquivos de texto nunca executados.
#[test]
fn c06_limpeza_exige_o_numero_no_formato_da_criacao() {
    let r = Rascunho::novo("c06");
    let antiga = std::time::SystemTime::now() - Duration::from_secs(601);
    let velhos = ["197", "000197", "0", "000000", "copia-de-teste", "+197", "0197", "4294967296"];
    for t in velhos {
        let p = r.0.join(format!("MCLivre-desinstalar-{t}.exe"));
        escrever(&p, b"texto, nunca executar");
        std::fs::File::options().write(true).open(&p).unwrap().set_modified(antiga).unwrap();
    }
    escrever(&r.0.join("MCLivre-desinstalar-198.exe"), b"recente");               // recente: fica
    std::fs::create_dir_all(r.0.join("MCLivre-desinstalar-199.exe")).unwrap();     // pasta: fica
    let n = limpar_sobras_em(&r.0, SOBRAS_IDADE);
    let mut ficou: Vec<String> = std::fs::read_dir(&r.0).unwrap().flatten()
        .map(|e| e.file_name().to_string_lossy().into_owned()).collect();
    ficou.sort();
    assert_eq!((n, ficou.clone()), (1, ["MCLivre-desinstalar-+197.exe", "MCLivre-desinstalar-0.exe",
        "MCLivre-desinstalar-000000.exe", "MCLivre-desinstalar-000197.exe", "MCLivre-desinstalar-0197.exe",
        "MCLivre-desinstalar-198.exe", "MCLivre-desinstalar-199.exe", "MCLivre-desinstalar-4294967296.exe",
        "MCLivre-desinstalar-copia-de-teste.exe"].map(String::from).to_vec()), "C06: saiu nome que a criação não gera");
    // o pedido de remoção no reinício segue o mesmo predicado
    for t in ["000197", "0", "000000", "+197"] {
        assert!(!marcar_para_apagar(&r.0.join(format!("MCLivre-desinstalar-{t}.exe"))), "C06: {t}");
    }
    // e o nome que a criação gera para este processo é aceito
    assert!(sobra_nossa(&format!("MCLivre-desinstalar-{}.exe", std::process::id())));
}

/// Os arquivos do motor de uma origem (caminho relativo com /, em ordem), sem o próprio inventário.
fn lista_do_motor(motor: &Path) -> Vec<String> {
    fn andar(base: &Path, p: &Path, out: &mut Vec<String>) {
        for e in std::fs::read_dir(p).unwrap().flatten() {
            if e.path().is_dir() { andar(base, &e.path(), out); }
            else { out.push(e.path().strip_prefix(base).unwrap().display().to_string().replace('\\', "/")); }
        }
    }
    let mut rels = Vec::new();
    andar(motor, motor, &mut rels);
    rels.retain(|r| r != INVENTARIO);
    rels.sort();
    rels
}

// C04: uma lista do motor cortada numa quebra de linha válida (sem a linha do prazo.py) e sem o prazo.py na origem
// passava: bastava uma linha válida, e o instalador só conferia os arquivos da lista e os da lista mínima. A cópia
// trocava um motor íntegro por um sem o módulo (ModuleNotFoundError). Agora a lista termina numa linha de fim com a
// contagem e o SHA-256 do conteúdo acima dela, e cada módulo do mc_motor que o exe conhece (nome, tamanho e resumo)
// tem de estar na lista e na origem. Em cada caso, o destino fica igual byte a byte; a origem completa passa.
#[test]
fn c04_lista_cortada_ou_sem_um_modulo_nao_troca_o_motor() {
    let r = Rascunho::novo("c04");
    let destino = r.0.join("instalado");
    let prazo = "codigo/mc_motor/prazo.py";
    let completa = |z: &Path, v: &[u8]| {
        origem_completa(z, v);
        escrever(&z.join(MOTOR).join(prazo), v);
        inventariar_origem_de_teste(z);
    };
    let fechar = |corpo: &str, n: usize, resumo: &str| format!("{corpo}fim  {n}  {resumo}\n");
    let a = r.0.join("a");
    completa(&a, b"A");
    let motor_a = a.join(MOTOR);
    let corpo_a = crate::resumo::inventariar(&motor_a, &lista_do_motor(&motor_a)).unwrap();
    std::fs::write(motor_a.join(INVENTARIO), fechar(&corpo_a, corpo_a.lines().count(), &crate::resumo::sha256(corpo_a.as_bytes()))).unwrap();
    let primeira = copiar_programa(&a.join("Instalar-MCLivre-1.0.0.exe"), &a, &destino);
    let antes = retrato(&destino);

    // (caso, inventário a partir da lista e do corpo completos, tirar o prazo.py da origem, mudar o prazo.py)
    type Montar = fn(&[String], &str, &dyn Fn(&str, usize, &str) -> String) -> String;
    let casos: [(&str, Montar, bool, bool); 9] = [
        ("lista cortada antes do prazo.py", |rels, corpo, _| {
            let k = rels.iter().position(|x| x == "codigo/mc_motor/prazo.py").unwrap();
            corpo.lines().take(k).map(|l| format!("{l}\n")).collect() }, false, false),
        ("lista cortada e sem o prazo.py (dois arquivos afetados)", |rels, corpo, _| {
            let k = rels.iter().position(|x| x == "codigo/mc_motor/prazo.py").unwrap();
            corpo.lines().take(k).map(|l| format!("{l}\n")).collect() }, true, false),
        ("lista inteira sem a linha de fim", |_, corpo, _| corpo.to_string(), false, false),
        ("linha de fim com a contagem errada", |_, corpo, f| f(corpo, corpo.lines().count() + 1,
            &crate::resumo::sha256(corpo.as_bytes())), false, false),
        ("linha de fim com o resumo errado", |_, corpo, f| f(corpo, corpo.lines().count(),
            &crate::resumo::sha256(b"outro")), false, false),
        ("lista cortada no último byte", |_, corpo, f| {
            let t = f(corpo, corpo.lines().count(), &crate::resumo::sha256(corpo.as_bytes()));
            t[..t.len() - 1].to_string() }, false, false),
        ("lista fechada sem o prazo.py (módulo fora da lista)", |_, corpo, f| {
            let sem: String = corpo.lines().filter(|l| !l.ends_with("  codigo/mc_motor/prazo.py")).map(|l| format!("{l}\n")).collect();
            f(&sem, sem.lines().count(), &crate::resumo::sha256(sem.as_bytes())) }, false, false),
        ("lista fechada sem o prazo.py e sem o arquivo (dois arquivos afetados)", |_, corpo, f| {
            let sem: String = corpo.lines().filter(|l| !l.ends_with("  codigo/mc_motor/prazo.py")).map(|l| format!("{l}\n")).collect();
            f(&sem, sem.lines().count(), &crate::resumo::sha256(sem.as_bytes())) }, true, false),
        ("prazo.py diferente, com a lista refeita e fechada (resumo errado do módulo)", |_, corpo, f|
            f(corpo, corpo.lines().count(), &crate::resumo::sha256(corpo.as_bytes())), false, true),
    ];
    let mut falhas = Vec::new();
    for (i, (caso, montar, sem_arquivo, mudar)) in casos.iter().enumerate() {
        let z = r.0.join(format!("c{i}"));
        completa(&z, b"B");
        let motor = z.join(MOTOR);
        if *mudar { escrever(&motor.join(prazo), b"B, mas outro"); }
        let rels = lista_do_motor(&motor);
        let corpo = crate::resumo::inventariar(&motor, &rels).unwrap();
        std::fs::write(motor.join(INVENTARIO), montar(&rels, &corpo, &fechar)).unwrap();
        if *sem_arquivo { apagar(&motor.join(prazo)); }
        let res = copiar_programa(&z.join("Instalar-MCLivre-1.0.0.exe"), &z, &destino);
        if !res.as_ref().is_err_and(|e| e.contains("não mudou")) { falhas.push(format!("{caso}: aceita ({res:?})")); }
        if retrato(&destino) != antes { falhas.push(format!("{caso}: o destino mudou")); }
    }
    // controle: a origem completa, com a lista fechada, passa
    let b = r.0.join("b");
    completa(&b, b"B");
    let motor_b = b.join(MOTOR);
    let corpo_b = crate::resumo::inventariar(&motor_b, &lista_do_motor(&motor_b)).unwrap();
    std::fs::write(motor_b.join(INVENTARIO), fechar(&corpo_b, corpo_b.lines().count(), &crate::resumo::sha256(corpo_b.as_bytes()))).unwrap();
    let controle = copiar_programa(&b.join("Instalar-MCLivre-1.0.0.exe"), &b, &destino);
    if primeira.is_err() { falhas.push(format!("a primeira cópia (origem A completa) foi recusada: {primeira:?}")); }
    if controle.is_err() { falhas.push(format!("controle (origem B completa) recusado: {controle:?}")); }
    else if std::fs::read(destino.join(MOTOR).join(prazo)).ok().as_deref() != Some(b"B") { falhas.push("controle: prazo.py não é o B".into()); }
    assert!(falhas.is_empty(), "C04:\n{}", falhas.join("\n"));
}

// C04: a montagem do motor fecha o INVENTARIO.txt com a linha de fim que resumo::ler_inventario_fechado espera (contagem
// das linhas e SHA-256 dos bytes em UTF-8 sem BOM). Só o texto do script é lido: nada é executado.
#[test]
fn c04_a_montagem_do_motor_fecha_o_inventario() {
    let raiz = Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap();
    let s = std::fs::read_to_string(raiz.join("motor").join("empacotar").join("montar.ps1")).unwrap();
    for trecho in ["$corpo = ($linhas -join \"`n\") + \"`n\"", "[Security.Cryptography.SHA256]::HashData($utf8.GetBytes($corpo))",
                   ".ToLower()", "'fim  {0}  {1}' -f $linhas.Count, $resumoCorpo", "($corpo + $fim + \"`n\")",
                   "$utf8 = [Text.UTF8Encoding]::new($false)"] {
        assert!(s.contains(trecho), "montar.ps1 sem {trecho:?}");
    }
}

// C04: a lista dos módulos que vai dentro do exe (build.rs) é a de todos os .py do motor/mc_motor deste repositório, com
// os caminhos que a montagem dá a eles (codigo/mc_motor/...), e confere com os arquivos.
#[test]
fn c04_o_exe_leva_os_modulos_do_motor() {
    let entradas = crate::resumo::ler_inventario(MODULOS_MOTOR).expect("lista dos módulos do motor");
    let nomes: Vec<&str> = entradas.iter().map(|e| e.caminho.as_str()).collect();
    for n in ["codigo/mc_motor/__init__.py", "codigo/mc_motor/__main__.py", "codigo/mc_motor/cli.py",
              "codigo/mc_motor/prazo.py", "codigo/mc_motor/mcp/servidor.py"] {
        assert!(nomes.contains(&n), "falta {n}: {nomes:?}");
    }
    let motor = Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap().join("motor");
    let no_repo = lista_do_motor(&motor.join("mc_motor")).into_iter()
        .filter(|r| r.ends_with(".py") && !r.split('/').any(|p| ["__pycache__", "tests", "testing"].contains(&p))).count();
    assert_eq!(nomes.len(), no_repo, "todos os .py do mc_motor");
    let no_disco: Vec<crate::resumo::Entrada> = entradas.into_iter().map(|e| crate::resumo::Entrada {
        caminho: e.caminho.trim_start_matches("codigo/").to_string(), ..e }).collect();
    assert!(crate::resumo::conferir(&motor, &no_disco).is_ok(), "a lista dos módulos não confere com o repositório");
}

// ---- sexta auditoria externa ----

// D06: a cópia que desinstala herdava a data de escrita do exe instalado (std::fs::copy leva a data junto), e a limpeza
// da abertura seguinte a tirava logo, antes dos 10 minutos de SOBRAS_IDADE. A idade conta a partir da cópia: com origem
// de um dia atrás, a cópia nova fica; aos 599 s fica, a partir dos 600 s sai. Pasta exclusiva, arquivo só de texto.
#[test]
fn d06_copia_do_desinstalador_conta_a_idade_da_copia() {
    let r = Rascunho::novo("d06");
    let origem = r.0.join("origem").join("MCLivre.exe");
    escrever(&origem, b"texto de teste, nunca executar");
    let um_dia = std::time::SystemTime::now() - Duration::from_secs(86_400);
    std::fs::File::options().write(true).open(&origem).unwrap().set_modified(um_dia).unwrap();
    let copia = r.0.join(nome_da_copia(197));
    copiar_para_desinstalar(&origem, &copia).unwrap();
    assert_eq!(std::fs::read(&copia).unwrap(), b"texto de teste, nunca executar");
    let n = limpar_sobras_em(&r.0, SOBRAS_IDADE);
    assert_eq!((n, copia.exists()), (0, true), "D06: a cópia recém-feita saiu com a idade do exe de origem");
    // os limites de SOBRAS_IDADE, contados da hora da cópia
    let agora = std::time::SystemTime::now();
    std::fs::File::options().write(true).open(&copia).unwrap().set_modified(agora - Duration::from_secs(599)).unwrap();
    assert_eq!((limpar_sobras_em(&r.0, SOBRAS_IDADE), copia.exists()), (0, true), "D06: saiu aos 599 s");
    std::fs::File::options().write(true).open(&copia).unwrap().set_modified(agora - Duration::from_secs(600)).unwrap();
    assert_eq!((limpar_sobras_em(&r.0, SOBRAS_IDADE), copia.exists()), (1, false), "D06: ficou aos 600 s");
    // o nome com zeros à esquerda continua de fora, mesmo velho
    let zeros = r.0.join("MCLivre-desinstalar-000197.exe");
    copiar_para_desinstalar(&origem, &zeros).unwrap();
    std::fs::File::options().write(true).open(&zeros).unwrap().set_modified(um_dia).unwrap();
    assert_eq!((limpar_sobras_em(&r.0, SOBRAS_IDADE), zeros.exists()), (0, true), "D06: 000197 saiu");
}

// MC instalado. Um executável antigo não conhece o marcador. Ele nunca pode
// ficar disponível sobre o motor novo. O executável novo sabe recusar a abertura.
#[test]
fn rc4_cada_corte_preserva_o_antigo_inteiro_ou_ja_tem_a_guarda_nova() {
    let r = Rascunho::novo("guarda");
    let (a, b) = (r.0.join("a"), r.0.join("b"));
    origem_completa(&a, b"A");
    origem_completa(&b, b"B");
    let exe = "Instalar-MCLivre-1.0.0.exe";
    for apos in 1..=12 {
        let d = r.0.join(format!("corte-{apos}"));
        copiar_programa(&a.join(exe), &a, &d).unwrap();
        INTERROMPER_APOS.with(|f| f.set(Some(apos)));
        let res = std::panic::catch_unwind(|| copiar_programa(&b.join(exe), &b, &d));
        let falta = INTERROMPER_APOS.with(|f| f.replace(None));
        assert!(res.is_err() && falta.is_none(), "corte {apos}, retorno {res:?}");
        assert!(d.join(TROCA_EM_CURSO).exists());
        if d.join(EXE).exists() {
            let ativo = std::fs::read(d.join(EXE)).unwrap();
            if ativo == b"A" {
                assert_eq!(conjunto_inteiro(&d).as_deref(), Some(&b"A"[..]), "exe antigo parcial após {apos}");
            } else {
                assert_eq!(ativo, b"B");
            }
        }
        copiar_programa(&b.join(exe), &b, &d).unwrap();
        assert_eq!(conjunto_inteiro(&d).as_deref(), Some(&b"B"[..]));
        assert!(sobras_da_troca(&d).is_empty());
    }
}


#[test]
fn rc4_o_marcador_impede_a_abertura_do_programa_mas_nao_o_instalador() {
    let r = Rascunho::novo("marcador-abertura");
    let exe = r.0.join(EXE);
    assert!(!em_troca(&exe));
    escrever(&r.0.join(TROCA_EM_CURSO), b"");
    assert!(em_troca(&exe));
    assert!(!em_troca(&r.0.join("Instalar-MCLivre-1.1.0.exe")));
    assert!(!em_troca(&r.0.join("vizinho").join(EXE)));
}

#[cfg(windows)]
#[test]
fn rc4_marcador_preso_na_retomada_nao_anuncia_sucesso() {
    use std::os::windows::fs::OpenOptionsExt;
    let r = Rascunho::novo("marcador-preso");
    let (a, b, d) = (r.0.join("a"), r.0.join("b"), r.0.join("destino"));
    origem_completa(&a, b"A");
    origem_completa(&b, b"B");
    let exe = "Instalar-MCLivre-1.0.0.exe";
    copiar_programa(&a.join(exe), &a, &d).unwrap();
    let m = d.join(TROCA_EM_CURSO);
    let preso = std::fs::OpenOptions::new().read(true).write(true).create_new(true)
        .share_mode(3).open(&m).unwrap();
    // O bloqueio existe antes de começar. Não se deve iniciar outra troca nem anunciar sucesso.
    assert!(copiar_programa(&b.join(exe), &b, &d).is_err());
    assert_eq!(conjunto_inteiro(&d).as_deref(), Some(&b"A"[..]));
    drop(preso);
    copiar_programa(&b.join(exe), &b, &d).unwrap();
    assert_eq!(conjunto_inteiro(&d).as_deref(), Some(&b"B"[..]));
    assert!(!m.exists());
}

// Um instalador que já está trocando os arquivos não pode ter o marcador
// removido por outro instalador, mesmo no intervalo em que o MC está fechado.
#[test]
fn rc4_segunda_troca_nao_reverte_a_que_esta_em_curso() {
    let r = Rascunho::novo("dupla");
    let (a, d) = (r.0.join("a"), r.0.join("instalado"));
    origem_completa(&a, b"A");
    escrever(&d.join(EXE), b"B");
    escrever(&ao_lado(&d.join(EXE), "velho"), b"A");
    escrever(&d.join(TROCA_EM_CURSO), b"tinha\tMCLivre.exe\n");
    let trava = d.join(".troca-ativa");
    let preso = std::fs::File::create(&trava).unwrap();
    let antes = retrato(&d);
    let instalador = a.join("Instalar-MCLivre-1.0.0.exe");
    assert!(copiar_programa(&instalador, &a, &d).is_err());
    assert_eq!(retrato(&d), antes);
    drop(preso);
    std::fs::remove_file(trava).unwrap();
    copiar_programa(&instalador, &a, &d).unwrap();
    assert_eq!(conjunto_inteiro(&d).as_deref(), Some(&b"A"[..]));
}

#[test]
fn rc4_marcador_antigo_restaura_o_exe_depois_dos_dados() {
    let r = Rascunho::novo("marcador-antigo");
    let d = &r.0;
    escrever(&d.join(TROCA_EM_CURSO), b"tinha\tmc-motor\ntinha\tMCLivre.exe\n");
    escrever(&d.join(EXE), b"B");
    escrever(&ao_lado(&d.join(EXE), "velho"), b"A");
    // Sem o motor e sem sua cópia, deve parar sem reativar o executável antigo.
    assert!(desfazer_troca_marcada(d).is_err());
    assert_eq!(std::fs::read(d.join(EXE)).unwrap(), b"B");
    escrever(&ao_lado(&d.join(MOTOR), "velho").join("arquivo"), b"A");
    desfazer_troca_marcada(d).unwrap();
    assert_eq!(std::fs::read(d.join(EXE)).unwrap(), b"A");
    assert_eq!(std::fs::read(d.join(MOTOR).join("arquivo")).unwrap(), b"A");
}

#[test]
fn rc4_primeira_instalacao_depende_da_origem_antes_do_corte() {
    let r = Rascunho::novo("corte-atalho");
    let z = r.0.join("zip");
    origem_completa(&z, b"B");
    for nova in [true, false] {
        let d = r.0.join(nova.to_string());
        if nova {
            escrever(&d.join(EXE), b"B");
            escrever(&d.join(TROCA_EM_CURSO), b"novo\tMCLivre.exe\n");
        } else {
            escrever(&ao_lado(&d.join(EXE), "velho"), b"A");
            escrever(&d.join(TROCA_EM_CURSO), b"tinha\tMCLivre.exe\n");
        }
        let (_, primeira) = copiar_programa(&z.join("Instalar-MCLivre-1.0.0.exe"), &z, &d).unwrap();
        assert_eq!(primeira, nova);
    }
}
