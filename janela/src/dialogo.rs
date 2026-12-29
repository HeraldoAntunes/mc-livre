// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Caixas de abrir e salvar do próprio Windows, pela janela (prova no PC). As do WebView2
// (showOpenFilePicker e showSaveFilePicker) tinham dois defeitos: o título era o do WebView2, um aviso em inglês ou
// em português de navegador, e numa pasta "de sistema" (dentro de AppData) o seletor ficava preso até fechar o
// programa, sem aviso nenhum, porque o WebView2 não mostra a mensagem que o Chrome mostra. Aqui o título é nosso, no
// idioma da tela, e qualquer pasta da conta serve.
//
// A página nunca escolhe caminho: ela pede a caixa (o tipo e o nome sugerido) e recebe o caminho que a pessoa
// escolheu. A janela só lê ou grava caminhos que passaram por uma caixa nesta sessão, ou memoriais (.mcl) da lista
// de recentes da janela (guardada na pasta de dados, para o Arquivo → Recentes abrir de novo depois de fechar).
use std::path::{Path, PathBuf};
use std::sync::Mutex;

/// O que a caixa mostra para cada tipo: título de abrir, título de salvar, nome do filtro e extensões.
pub struct Tipo { pub abrir: &'static str, pub salvar: &'static str, pub filtro: &'static str, pub extensoes: &'static [&'static str] }

pub fn tipo(nome: &str) -> Option<Tipo> {
    Some(match nome {
        "mcl" => Tipo { abrir: crate::idioma::t("dialogo.abrir_memoria_calculo"), salvar: crate::idioma::t("dialogo.salvar_memoria_calculo"),
            filtro: crate::idioma::t("dialogo.memoria_calculo_mc_livre_mcl"), extensoes: &["mcl"] },
        "pdf" => Tipo { abrir: crate::idioma::t("dialogo.abrir_pdf"), salvar: crate::idioma::t("dialogo.salvar_pdf"), filtro: crate::idioma::t("dialogo.pdf_pdf"), extensoes: &["pdf"] },
        "png" => Tipo { abrir: crate::idioma::t("dialogo.abrir_imagem"), salvar: crate::idioma::t("dialogo.salvar_como_imagem"), filtro: crate::idioma::t("dialogo.imagem_png_png"), extensoes: &["png"] },
        "svg" => Tipo { abrir: crate::idioma::t("dialogo.abrir_imagem"), salvar: crate::idioma::t("dialogo.salvar_como_imagem"), filtro: crate::idioma::t("dialogo.imagem_svg_svg"), extensoes: &["svg"] },
        "imagem" => Tipo { abrir: crate::idioma::t("dialogo.inserir_imagem"), salvar: crate::idioma::t("dialogo.salvar_como_imagem"), filtro: crate::idioma::t("dialogo.imagem_png_jpg_svg"),
            extensoes: &["png", "jpg", "jpeg", "svg"] },
        "tabela" => Tipo { abrir: crate::idioma::t("dialogo.abrir_tabela_dados"), salvar: crate::idioma::t("dialogo.salvar_tabela_dados"),
            filtro: crate::idioma::t("dialogo.tabela_texto_csv_txt_tsv"), extensoes: &["csv", "txt", "tsv", "xlsx"] },
        _ => return None,
    })
}

/// O nome sugerido, limpo: sem pasta, sem caractere que o Windows recusa, com no máximo 120 letras.
pub fn nome_sugerido(s: &str) -> String {
    let limpo: String = s.chars().filter(|c| !c.is_control() && !r#"\/:*?"<>|"#.contains(*c)).take(120).collect();
    limpo.trim().trim_start_matches('.').to_string()
}

/// A extensão do caminho é uma das do tipo?
pub fn extensao_do_tipo(caminho: &Path, t: &Tipo) -> bool {
    caminho.extension().and_then(|e| e.to_str()).map(|e| e.to_ascii_lowercase())
        .is_some_and(|e| t.extensoes.contains(&e.as_str()))
}

// ---- caminhos liberados ----

pub const MAX_RECENTES: usize = 30;
const ARQUIVO_RECENTES: &str = "recentes-caminhos.json";

/// Os caminhos que a pessoa escolheu nesta sessão (qualquer tipo) e os memoriais recentes (de outras sessões).
#[derive(Default)]
pub struct Liberados(Mutex<Vec<PathBuf>>);

fn chave(p: &Path) -> String { p.display().to_string().to_lowercase() }

impl Liberados {
    pub fn liberar(&self, p: &Path) {
        let mut l = self.0.lock().unwrap_or_else(|e| e.into_inner());
        if !l.iter().any(|q| chave(q) == chave(p)) { l.push(p.to_path_buf()); }
    }
    pub fn liberado(&self, p: &Path, pasta_dados: Option<&Path>) -> bool {
        if self.0.lock().unwrap_or_else(|e| e.into_inner()).iter().any(|q| chave(q) == chave(p)) { return true; }
        // de outra sessão: só memorial, e só os da lista de recentes da janela
        p.extension().and_then(|e| e.to_str()).is_some_and(|e| e.eq_ignore_ascii_case("mcl"))
            && pasta_dados.is_some_and(|d| ler_recentes(d).iter().any(|q| chave(q) == chave(p)))
    }
}

pub fn ler_recentes(pasta_dados: &Path) -> Vec<PathBuf> {
    let Ok(t) = std::fs::read_to_string(pasta_dados.join(ARQUIVO_RECENTES)) else { return vec![] };
    let Ok(serde_json::Value::Array(v)) = serde_json::from_str::<serde_json::Value>(&t) else { return vec![] };
    v.iter().filter_map(|x| x.as_str()).map(PathBuf::from).filter(|p| p.is_absolute()).take(MAX_RECENTES).collect()
}

/// O memorial aberto ou salvo vai para o topo da lista de recentes da janela.
pub fn lembrar(pasta_dados: &Path, p: &Path) -> Result<(), String> {
    let mut l = ler_recentes(pasta_dados);
    l.retain(|q| chave(q) != chave(p));
    l.insert(0, p.to_path_buf());
    l.truncate(MAX_RECENTES);
    std::fs::create_dir_all(pasta_dados).map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Gravar))?;
    let texto = serde_json::Value::Array(l.iter().map(|p| serde_json::Value::String(p.display().to_string())).collect()).to_string();
    let tmp = pasta_dados.join(format!("{ARQUIVO_RECENTES}.tmp"));
    std::fs::write(&tmp, texto).map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Gravar))?;
    std::fs::rename(&tmp, pasta_dados.join(ARQUIVO_RECENTES)).map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Gravar))
}

/// A folha que veio na linha de comando (o "Abrir com" do Windows, ou o arquivo solto em cima do programa): o caminho inteiro, ou o motivo de não abrir. `aqui`: de onde vale um caminho relativo.
/// None: o programa foi aberto sem folha.
pub fn folha_dos_argumentos(args: impl IntoIterator<Item = std::ffi::OsString>, aqui: &Path) -> Option<Result<PathBuf, String>> {
    let pedido = args.into_iter().skip(1).find(|a| !a.is_empty() && !a.to_string_lossy().starts_with("--") && !a.eq_ignore_ascii_case("/S"))?;
    let p = aqui.join(&pedido); // um caminho inteiro fica como está
    let nome = p.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_else(|| pedido.to_string_lossy().into_owned());
    if !p.extension().is_some_and(|e| e.eq_ignore_ascii_case("mcl")) {
        return Some(Err(format!("{nome}: {}", crate::idioma::diz!("main.escolha_arquivo_tipo", valor = "*.mcl"))));
    }
    if !p.is_file() { return Some(Err(format!("{nome}: {}", crate::idioma::t("main.nao_arquivo_la")))); }
    Some(Ok(p))
}

/// O pedido de gravação chega num corpo só: 4 bytes com o tamanho do caminho (little-endian), o caminho em UTF-8 e
/// os bytes do arquivo.
pub fn partir_pedido(corpo: &[u8]) -> Result<(PathBuf, &[u8]), String> {
    let n = corpo.get(..4).map(|b| u32::from_le_bytes([b[0], b[1], b[2], b[3]]) as usize).ok_or(crate::idioma::t("dialogo.pedido_invalido"))?;
    if n == 0 || n > 4096 || corpo.len() < 4 + n { return Err(crate::idioma::t("dialogo.pedido_invalido").into()); }
    let caminho = std::str::from_utf8(&corpo[4..4 + n]).map_err(|_| crate::idioma::t("dialogo.pedido_invalido"))?;
    Ok((PathBuf::from(caminho), &corpo[4 + n..]))
}

/// Grava inteiro ou nada: num temporário ao lado, depois troca (o arquivo velho só some quando o novo está pronto).
pub fn gravar_inteiro(destino: &Path, bytes: &[u8]) -> Result<(), String> {
    let pasta = destino.parent().ok_or(crate::idioma::t("dialogo.caminho_sem_pasta"))?;
    let nome = destino.file_name().ok_or(crate::idioma::t("dialogo.caminho_sem_nome"))?.to_string_lossy();
    let tmp = pasta.join(format!(".{nome}.{}.tmp", std::process::id()));
    std::fs::write(&tmp, bytes).map_err(|e| crate::idioma::diz!("dialogo.nao_consegui_gravar", valor = crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Gravar)))?;
    if let Err(e) = std::fs::rename(&tmp, destino) {
        let _ = std::fs::remove_file(&tmp);
        return Err(crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Substituir));
    }
    Ok(())
}

// ---- a caixa do Windows ----

/// Mostra a caixa e devolve o caminho escolhido (None: cancelou). Roda numa linha de execução própria (COM de
/// apartamento único), presa à janela da folha (`dono`), que fica parada enquanto a caixa está aberta.
#[cfg(windows)]
/// A pasta onde toda caixa começa, se MCLIVRE_PASTA_CAIXA apontar para uma pasta que existe (prova com janela);
/// senão None, e a caixa abre onde o Windows lembrar.
pub fn pasta_da_caixa() -> Option<PathBuf> {
    std::env::var_os("MCLIVRE_PASTA_CAIXA").filter(|v| !v.is_empty()).map(PathBuf::from).filter(|p| p.is_dir())
}

pub fn escolher(dono: isize, salvar: bool, t: Tipo, sugerido: String) -> Result<Option<PathBuf>, String> {
    std::thread::spawn(move || unsafe { caixa(dono, salvar, &t, &sugerido) })
        .join().map_err(|_| crate::idioma::t("dialogo.caixa_arquivo_falhou").to_string())?
}

#[cfg(windows)]
unsafe fn caixa(dono: isize, salvar: bool, t: &Tipo, sugerido: &str) -> Result<Option<PathBuf>, String> {
    use windows::core::{HSTRING, PCWSTR};
    use windows::Win32::Foundation::HWND;
    use windows::Win32::System::Com::{CoCreateInstance, CoInitializeEx, CoTaskMemFree, CoUninitialize, CLSCTX_INPROC_SERVER,
        COINIT_APARTMENTTHREADED, COINIT_DISABLE_OLE1DDE};
    use windows::Win32::UI::Shell::Common::COMDLG_FILTERSPEC;
    use windows::Win32::UI::Shell::{FileOpenDialog, FileSaveDialog, IFileDialog, IFileOpenDialog, IFileSaveDialog,
        FOS_FILEMUSTEXIST, FOS_FORCEFILESYSTEM, FOS_NOCHANGEDIR, FOS_OVERWRITEPROMPT, FOS_PATHMUSTEXIST, FOS_STRICTFILETYPES,
        SIGDN_FILESYSPATH};
    use windows::core::Interface;

    let iniciou = CoInitializeEx(None, COINIT_APARTMENTTHREADED | COINIT_DISABLE_OLE1DDE).is_ok();
    let r = (|| -> Result<Option<PathBuf>, String> {
        let e = |x: windows::core::Error| crate::idioma::diz!("dialogo.caixa_arquivo_falhou_2", valor = x.message());
        let caixa: IFileDialog = if salvar {
            CoCreateInstance::<_, IFileSaveDialog>(&FileSaveDialog, None, CLSCTX_INPROC_SERVER).map_err(e)?.cast().map_err(e)?
        } else {
            CoCreateInstance::<_, IFileOpenDialog>(&FileOpenDialog, None, CLSCTX_INPROC_SERVER).map_err(e)?.cast().map_err(e)?
        };
        let padrao = HSTRING::from(t.extensoes.iter().map(|x| format!("*.{x}")).collect::<Vec<_>>().join(";"));
        let filtro = HSTRING::from(t.filtro);
        let espec = [COMDLG_FILTERSPEC { pszName: PCWSTR(filtro.as_ptr()), pszSpec: PCWSTR(padrao.as_ptr()) }];
        caixa.SetFileTypes(&espec).map_err(e)?;
        caixa.SetFileTypeIndex(1).map_err(e)?;
        caixa.SetDefaultExtension(&HSTRING::from(t.extensoes[0])).map_err(e)?;
        caixa.SetTitle(&HSTRING::from(if salvar { t.salvar } else { t.abrir })).map_err(e)?;
        let mut op = caixa.GetOptions().map_err(e)? | FOS_FORCEFILESYSTEM | FOS_PATHMUSTEXIST | FOS_NOCHANGEDIR | FOS_STRICTFILETYPES;
        op |= if salvar { FOS_OVERWRITEPROMPT } else { FOS_FILEMUSTEXIST };
        caixa.SetOptions(op).map_err(e)?;
        if salvar && !sugerido.is_empty() { caixa.SetFileName(&HSTRING::from(sugerido)).map_err(e)?; }
        // prova com janela: MCLIVRE_PASTA_CAIXA faz toda caixa começar na pasta de rascunho, e não
        // na última pasta que o Windows lembra para o programa (que pode ser uma pasta da pessoa)
        if let Some(pasta) = pasta_da_caixa() {
            let item: windows::Win32::UI::Shell::IShellItem =
                windows::Win32::UI::Shell::SHCreateItemFromParsingName(&HSTRING::from(pasta.as_os_str()), None).map_err(e)?;
            caixa.SetFolder(&item).map_err(e)?;
        }
        let dono = (dono != 0).then(|| HWND(dono as *mut core::ffi::c_void));
        if let Err(x) = caixa.Show(dono) {
            // 0x800704C7: a pessoa cancelou
            if x.code().0 as u32 == 0x800704C7 { return Ok(None); }
            return Err(e(x));
        }
        let item = caixa.GetResult().map_err(e)?;
        let p = item.GetDisplayName(SIGDN_FILESYSPATH).map_err(e)?;
        let caminho = p.to_string().map_err(|_| crate::idioma::t("dialogo.caminho_letras_invalidas").to_string());
        CoTaskMemFree(Some(p.0 as *const _));
        Ok(Some(PathBuf::from(caminho?)))
    })();
    if iniciou { CoUninitialize(); }
    r
}

/// As opções da caixa de pasta: só pastas de verdade do disco, que existam.
#[cfg(windows)]
pub fn opcoes_de_pasta(base: windows::Win32::UI::Shell::FILEOPENDIALOGOPTIONS) -> windows::Win32::UI::Shell::FILEOPENDIALOGOPTIONS {
    use windows::Win32::UI::Shell::{FOS_FORCEFILESYSTEM, FOS_NOCHANGEDIR, FOS_PATHMUSTEXIST, FOS_PICKFOLDERS};
    base | FOS_PICKFOLDERS | FOS_FORCEFILESYSTEM | FOS_PATHMUSTEXIST | FOS_NOCHANGEDIR
}

/// Menu IA → Pasta dos memoriais (falta para a 1.0): a caixa de escolher pasta do Windows, em vez de colar o caminho.
/// Mostra a caixa de escolher pasta e devolve a pasta escolhida (None: cancelou). `inicial`: onde começa (a pasta de
/// agora, se houver); MCLIVRE_PASTA_CAIXA, na prova, vale mais.
#[cfg(windows)]
pub fn escolher_pasta(dono: isize, inicial: Option<PathBuf>) -> Result<Option<PathBuf>, String> {
    std::thread::spawn(move || unsafe { caixa_de_pasta(dono, inicial) })
        .join().map_err(|_| crate::idioma::t("dialogo.caixa_pasta_falhou").to_string())?
}

#[cfg(windows)]
unsafe fn caixa_de_pasta(dono: isize, inicial: Option<PathBuf>) -> Result<Option<PathBuf>, String> {
    use windows::core::HSTRING;
    use windows::Win32::Foundation::HWND;
    use windows::Win32::System::Com::{CoCreateInstance, CoInitializeEx, CoTaskMemFree, CoUninitialize, CLSCTX_INPROC_SERVER,
        COINIT_APARTMENTTHREADED, COINIT_DISABLE_OLE1DDE};
    use windows::Win32::UI::Shell::{FileOpenDialog, IFileOpenDialog, SIGDN_FILESYSPATH};

    let iniciou = CoInitializeEx(None, COINIT_APARTMENTTHREADED | COINIT_DISABLE_OLE1DDE).is_ok();
    let r = (|| -> Result<Option<PathBuf>, String> {
        let e = |x: windows::core::Error| crate::idioma::diz!("dialogo.caixa_pasta_falhou_2", valor = x.message());
        let caixa: IFileOpenDialog = CoCreateInstance(&FileOpenDialog, None, CLSCTX_INPROC_SERVER).map_err(e)?;
        caixa.SetOptions(opcoes_de_pasta(caixa.GetOptions().map_err(e)?)).map_err(e)?;
        caixa.SetTitle(&HSTRING::from(crate::idioma::t("dialogo.pasta_memoriais_agente_ia_pode"))).map_err(e)?;
        caixa.SetOkButtonLabel(&HSTRING::from(crate::idioma::t("dialogo.escolher_pasta"))).map_err(e)?;
        if let Some(pasta) = pasta_da_caixa().or(inicial.filter(|p| p.is_dir())) {
            let item: windows::Win32::UI::Shell::IShellItem =
                windows::Win32::UI::Shell::SHCreateItemFromParsingName(&HSTRING::from(pasta.as_os_str()), None).map_err(e)?;
            caixa.SetFolder(&item).map_err(e)?;
        }
        let dono = (dono != 0).then(|| HWND(dono as *mut core::ffi::c_void));
        if let Err(x) = caixa.Show(dono) {
            if x.code().0 as u32 == 0x800704C7 { return Ok(None); }
            return Err(e(x));
        }
        let item = caixa.GetResult().map_err(e)?;
        let p = item.GetDisplayName(SIGDN_FILESYSPATH).map_err(e)?;
        let caminho = p.to_string().map_err(|_| crate::idioma::t("dialogo.caminho_letras_invalidas").to_string());
        CoTaskMemFree(Some(p.0 as *const _));
        Ok(Some(PathBuf::from(caminho?)))
    })();
    if iniciou { CoUninitialize(); }
    r
}

#[cfg(test)]
mod testes {
    use super::*;

    #[cfg(windows)]
    #[test]
    fn caixa_de_pasta_so_escolhe_pasta_do_disco() {
        use windows::Win32::UI::Shell::{FILEOPENDIALOGOPTIONS, FOS_FORCEFILESYSTEM, FOS_PATHMUSTEXIST, FOS_PICKFOLDERS};
        let o = opcoes_de_pasta(FILEOPENDIALOGOPTIONS(0));
        assert!(o.contains(FOS_PICKFOLDERS) && o.contains(FOS_FORCEFILESYSTEM) && o.contains(FOS_PATHMUSTEXIST));
    }

    #[test]
    fn titulos_em_portugues_e_filtros() {
        let m = tipo("mcl").unwrap();
        assert_eq!((m.abrir, m.salvar), ("Abrir memória de cálculo", "Salvar memória de cálculo"));
        assert_eq!(tipo("pdf").unwrap().salvar, "Salvar em PDF");
        assert_eq!(tipo("imagem").unwrap().abrir, "Inserir imagem");
        assert_eq!(tipo("tabela").unwrap().abrir, "Abrir tabela de dados");
        assert!(extensao_do_tipo(Path::new(r"C:\a\dados.CSV"), &tipo("tabela").unwrap()));
        assert!(extensao_do_tipo(Path::new(r"C:\a\dados.xlsx"), &tipo("tabela").unwrap()));
        assert!(!extensao_do_tipo(Path::new(r"C:\a\dados.xls"), &tipo("tabela").unwrap()));
        assert!(tipo("exe").is_none() && tipo("").is_none());
        assert!(extensao_do_tipo(Path::new(r"C:\a\conta.MCL"), &m));
        assert!(!extensao_do_tipo(Path::new(r"C:\a\conta.mcl.exe"), &m));
        assert!(!extensao_do_tipo(Path::new(r"C:\a\conta"), &m));
    }

    #[test]
    fn pasta_da_caixa_so_se_existir() {
        let tmp = std::env::temp_dir();
        std::env::set_var("MCLIVRE_PASTA_CAIXA", &tmp);
        assert_eq!(pasta_da_caixa(), Some(tmp.clone()));
        std::env::set_var("MCLIVRE_PASTA_CAIXA", tmp.join("nao-existe-mclivre-r63"));
        assert_eq!(pasta_da_caixa(), None, "pasta que não existe: a caixa abre como sempre");
        std::env::remove_var("MCLIVRE_PASTA_CAIXA");
        assert_eq!(pasta_da_caixa(), None);
    }

    #[test]
    fn nome_sugerido_sem_pasta_nem_caractere_proibido() {
        assert_eq!(nome_sugerido("Divisor de tensão.mcl"), "Divisor de tensão.mcl");
        assert_eq!(nome_sugerido(r"..\..\Windows\x.mcl"), "Windowsx.mcl");
        assert_eq!(nome_sugerido("a:b*c?.pdf"), "abc.pdf");
        assert_eq!(nome_sugerido(&"x".repeat(500)).len(), 120);
    }

    // só o que passou por uma caixa nesta sessão, ou memorial da lista de recentes da janela
    #[test]
    fn a_folha_da_linha_de_comando() {
        let d = std::env::temp_dir().join(format!("mclivre-comando-{}", std::process::id()));
        std::fs::create_dir_all(&d).unwrap();
        let f = d.join("aula 1.MCL");
        std::fs::write(&f, "mc-livre 1\n").unwrap();
        std::fs::write(d.join("nota.txt"), "x").unwrap();
        let com = |a: &[&str]| folha_dos_argumentos(std::iter::once("MCLivre.exe").chain(a.iter().copied()).map(Into::into), &d);
        assert_eq!(com(&[]), None);
        assert_eq!(com(&["--abrir-qualquer", ""]), None);
        assert_eq!(com(&[f.to_str().unwrap()]), Some(Ok(f.clone())));
        assert_eq!(com(&["aula 1.MCL"]), Some(Ok(f.clone())), "caminho relativo");
        for ruim in ["sumiu.mcl", "nota.txt"] {
            let e = com(&[ruim]).unwrap().unwrap_err();
            assert!(e.starts_with(ruim) && e.len() > ruim.len() + 5, "diz qual e por quê: {e}");
        }
        assert!(com(&[d.to_str().unwrap()]).unwrap().is_err(), "uma pasta não é folha");
        let _ = std::fs::remove_dir_all(&d);
    }

    #[test]
    fn so_caminhos_escolhidos_ou_recentes() {
        let d = std::env::temp_dir().join(format!("mclivre-liberados-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        std::fs::create_dir_all(&d).unwrap();
        let l = Liberados::default();
        let (a, b, c) = (d.join("a.mcl"), d.join("b.mcl"), d.join("c.pdf"));
        assert!(!l.liberado(&a, Some(&d)));
        l.liberar(&c);
        assert!(l.liberado(&c, Some(&d)) && l.liberado(&PathBuf::from(c.display().to_string().to_uppercase()), Some(&d)));
        lembrar(&d, &a).unwrap();
        lembrar(&d, &b).unwrap();
        lembrar(&d, &a).unwrap();
        assert_eq!(ler_recentes(&d), vec![a.clone(), b.clone()]);
        assert!(Liberados::default().liberado(&a, Some(&d)), "recente de outra sessão");
        assert!(!Liberados::default().liberado(&c, Some(&d)), "PDF de outra sessão não");
        assert!(!Liberados::default().liberado(&a, None));
        for i in 0..40 { lembrar(&d, &d.join(format!("{i}.mcl"))).unwrap(); }
        assert_eq!(ler_recentes(&d).len(), MAX_RECENTES);
        // gravar inteiro: troca o velho pelo novo e não deixa temporário
        gravar_inteiro(&a, b"velho").unwrap();
        gravar_inteiro(&a, b"novo").unwrap();
        assert_eq!(std::fs::read(&a).unwrap(), b"novo");
        assert!(std::fs::read_dir(&d).unwrap().flatten().all(|e| !e.file_name().to_string_lossy().ends_with(".tmp")));
        let _ = std::fs::remove_dir_all(&d);
    }

    #[cfg(windows)]
    #[test]
    fn arquivo_ocupado_preserva_o_original_e_orienta_salvar_como() {
        use std::os::windows::fs::OpenOptionsExt;
        let dir = std::env::temp_dir().join(format!("mc-ocupado-{}-{:?}",std::process::id(),std::thread::current().id()));
        std::fs::create_dir(&dir).unwrap();
        let arq = dir.join("prova.mcl");
        gravar_inteiro(&arq,b"original").unwrap();
        let leitor = std::fs::OpenOptions::new().read(true).share_mode(1).open(&arq).unwrap();
        let erro = gravar_inteiro(&arq,b"novo").unwrap_err();
        assert_eq!(std::fs::read(&arq).unwrap(),b"original");
        assert_eq!(std::fs::read_dir(&dir).unwrap().count(),1);
        drop(leitor);
        gravar_inteiro(&arq,b"novo").unwrap();
        assert_eq!(std::fs::read(&arq).unwrap(),b"novo");
        std::fs::remove_file(arq).unwrap();
        std::fs::remove_dir(dir).unwrap();
        let frase = crate::erro_sistema::sem_detalhe(&erro);
        assert!(frase.contains("Salvar como") && !frase.contains("a pasta não permite"),"{frase}");
    }

    #[test]
    fn pedido_de_gravacao() {
        let caminho = r"C:\Usuários\ação\conta.mcl";
        let mut corpo = (caminho.len() as u32).to_le_bytes().to_vec();
        corpo.extend_from_slice(caminho.as_bytes());
        corpo.extend_from_slice(b"dados");
        let (p, d) = partir_pedido(&corpo).unwrap();
        assert_eq!((p, d), (PathBuf::from(caminho), &b"dados"[..]));
        assert!(partir_pedido(&[1, 0]).is_err());
        assert!(partir_pedido(&[9, 0, 0, 0, b'a']).is_err());
        assert!(partir_pedido(&[0, 0, 0, 0]).is_err());
    }
}
