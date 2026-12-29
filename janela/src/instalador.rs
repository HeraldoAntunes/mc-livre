// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O próprio programa se instala, como no Giz na Tela e no Tarja Livre (sem Inno, NSIS nem MSI; o exe puro foi o que
// passou limpo no VirusTotal na família). Aberto com o nome Instalar-MCLivre-<versão>.exe (o do zip de instalação)
// ou com --instalar, ele pergunta; com Sim, copia o exe, a pasta mc-motor e os textos que vieram ao lado dele para
// %LOCALAPPDATA%\Programs\MC Livre, cria os atalhos no menu Iniciar e na Área de Trabalho e registra a desinstalação
// na chave da conta (Aplicativos instalados). Nada pede administrador e nada vale para as outras contas. Com Não, só
// abre o programa dali mesmo (portátil). /S instala sem perguntar. Os memoriais e a pasta de dados nunca são tocados.
// MCLIVRE_PASTA_INSTALACAO troca a pasta de destino (prova com janela e testes).
use crate::idioma::diz;
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant};

const CHAVE: &str = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\MCLivre";
const EXE: &str = "MCLivre.exe";
const MOTOR: &str = "mc-motor";
const LICENCAS: &str = "licencas";
const TEXTOS: [&str; 5] = ["LEIA-ME.txt", "LICENSE", "THIRD-PARTY-NOTICES.md", "NOTICE-EngineeringPaper.md", "AUTORES.md"];
const ATALHO: &str = "MC Livre.lnk";
const ATALHO_DESINSTALAR: &str = "Desinstalar o MC Livre.lnk";
const NOME: &str = "MC Livre";
const HKCU: isize = 0x80000001u32 as i32 as isize;

#[link(name = "advapi32")]
extern "system" {
    fn RegGetValueW(chave: isize, sub: *const u16, valor: *const u16, flags: u32, tipo: *mut u32, dados: *mut u16,
        tam: *mut u32) -> i32;
    fn RegCreateKeyExW(chave: isize, sub: *const u16, r: u32, classe: *const u16, opcoes: u32, acesso: u32,
        seg: *const u8, saida: *mut isize, disp: *mut u32) -> i32;
    fn RegOpenKeyExW(chave: isize, sub: *const u16, opcoes: u32, acesso: u32, saida: *mut isize) -> i32;
    fn RegSetValueExW(chave: isize, nome: *const u16, r: u32, tipo: u32, dados: *const u8, tam: u32) -> i32;
    fn RegDeleteTreeW(chave: isize, sub: *const u16) -> i32;
    fn RegCloseKey(chave: isize) -> i32;
}
#[link(name = "shell32")]
extern "system" {
    fn SHGetKnownFolderPath(id: *const Guid, flags: u32, token: isize, saida: *mut *mut u16) -> i32;
}
#[link(name = "ole32")]
extern "system" {
    fn CoInitializeEx(r: *const u8, modo: u32) -> i32;
    fn CoCreateInstance(clsid: *const Guid, fora: *const u8, contexto: u32, iid: *const Guid, saida: *mut *mut *const usize) -> i32;
    fn CoTaskMemFree(p: *mut u16);
}
#[link(name = "kernel32")]
extern "system" {
    fn CreateToolhelp32Snapshot(flags: u32, pid: u32) -> isize;
    fn Process32FirstW(foto: isize, p: *mut Processo) -> i32;
    fn Process32NextW(foto: isize, p: *mut Processo) -> i32;
    fn OpenProcess(acesso: u32, herdar: i32, pid: u32) -> isize;
    fn QueryFullProcessImageNameW(h: isize, flags: u32, nome: *mut u16, tam: *mut u32) -> i32;
    fn CloseHandle(h: isize) -> i32;
    fn MoveFileExW(de: *const u16, para: *const u16, flags: u32) -> i32;
    fn GetCurrentProcess() -> isize;
    fn TerminateProcess(h: isize, codigo: u32) -> i32;
    fn GetLongPathNameW(curto: *const u16, longo: *mut u16, tam: u32) -> u32;
}
#[link(name = "user32")]
extern "system" {
    fn MessageBoxW(hwnd: isize, texto: *const u16, titulo: *const u16, tipo: u32) -> i32;
}

#[repr(C)]
struct Guid(u32, u16, u16, [u8; 8]);
#[repr(C)]
struct Processo { tam: u32, uso: u32, pid: u32, heap: usize, modulo: u32, threads: u32, pai: u32, prioridade: i32,
    flags: u32, exe: [u16; 260] }

fn largo(t: &str) -> Vec<u16> { t.encode_utf16().chain([0]).collect() }
fn largo_p(p: &Path) -> Vec<u16> { largo(&p.display().to_string()) }

fn perguntar(texto: &str, tipo: u32) -> i32 {
    unsafe { MessageBoxW(0, largo(texto).as_ptr(), largo(NOME).as_ptr(), tipo) }
}
fn avisar_erro(texto: &str) { perguntar(texto, 0x10); }

/// Onde o programa se instala: %LOCALAPPDATA%\Programs\MC Livre (MCLIVRE_PASTA_INSTALACAO a troca).
pub fn pasta() -> Option<PathBuf> {
    if let Some(p) = std::env::var_os("MCLIVRE_PASTA_INSTALACAO").filter(|v| !v.is_empty()) {
        return Some(PathBuf::from(p));
    }
    std::env::var_os("LOCALAPPDATA").map(|d| PathBuf::from(d).join("Programs").join(NOME))
}

fn pasta_conhecida(id: Guid) -> Option<PathBuf> {
    let mut p: *mut u16 = std::ptr::null_mut();
    unsafe {
        let r = SHGetKnownFolderPath(&id, 0, 0, &mut p);
        let caminho = (r == 0 && !p.is_null()).then(|| {
            let n = (0..).take_while(|&i| *p.add(i) != 0).count();
            PathBuf::from(String::from_utf16_lossy(std::slice::from_raw_parts(p, n)))
        });
        CoTaskMemFree(p);
        caminho
    }
}
fn menu_iniciar() -> Option<PathBuf> {
    pasta_conhecida(Guid(0xA77F5D77, 0x2E2B, 0x44C3, [0xA6, 0xA2, 0xAB, 0xA6, 0x01, 0x05, 0x4A, 0x51]))
}
fn area_de_trabalho() -> Option<PathBuf> {
    pasta_conhecida(Guid(0xB4BFCC3A, 0xDB2C, 0x424C, [0xB0, 0x29, 0x7F, 0xE9, 0x9A, 0x87, 0xC6, 0x41]))
}

// ---- registro da conta ----
pub fn ler_texto(sub: &str, valor: &str) -> Option<String> {
    let (sub, valor) = (largo(sub), largo(valor));
    let mut buf = vec![0u16; 2048];
    let mut tam = (buf.len() * 2) as u32;
    let r = unsafe { RegGetValueW(HKCU, sub.as_ptr(), valor.as_ptr(), 0x2, std::ptr::null_mut(), buf.as_mut_ptr(), &mut tam) };
    (r == 0).then(|| String::from_utf16_lossy(&buf[..(tam as usize / 2).saturating_sub(1)]))
}

enum Valor { Texto(String), Numero(u32) }

fn gravar_valores(chave: isize, valores: &[(&str, Valor)]) -> Result<(), String> {
    for (nome, v) in valores {
        let n = largo(nome);
        let r = match v {
            Valor::Texto(t) => {
                let d = largo(t);
                unsafe { RegSetValueExW(chave, n.as_ptr(), 0, 1, d.as_ptr() as *const u8, (d.len() * 2) as u32) }
            }
            Valor::Numero(x) => unsafe { RegSetValueExW(chave, n.as_ptr(), 0, 4, x as *const u32 as *const u8, 4) },
        };
        if r != 0 { return Err(diz!("instalador.nao_windows_gravou_registro_codigo", nome = nome, r = r)); }
    }
    Ok(())
}

fn registrar_em(sub: &str, exe: &Path, pasta: &Path, kb: u32) -> Result<(), String> {
    let mut chave = 0isize;
    let r = unsafe { RegCreateKeyExW(HKCU, largo(sub).as_ptr(), 0, std::ptr::null(), 0, 0x20006, std::ptr::null(),
        &mut chave, std::ptr::null_mut()) };
    if r != 0 { return Err(diz!("instalador.nao_windows_criou_chave_desinstalacao", r = r)); }
    let e = exe.display().to_string();
    let res = gravar_valores(chave, &[
        ("DisplayName", Valor::Texto(NOME.into())),
        ("DisplayVersion", Valor::Texto(env!("CARGO_PKG_VERSION").into())),
        ("Publisher", Valor::Texto("Heraldo Antunes (projeto livre)".into())),
        ("DisplayIcon", Valor::Texto(format!("{e},0"))),
        ("InstallLocation", Valor::Texto(pasta.display().to_string())),
        ("UninstallString", Valor::Texto(format!("\"{e}\" --desinstalar"))),
        ("QuietUninstallString", Valor::Texto(format!("\"{e}\" --desinstalar /S"))),
        ("NoModify", Valor::Numero(1)),
        ("NoRepair", Valor::Numero(1)),
        ("EstimatedSize", Valor::Numero(kb)),
    ]);
    unsafe { RegCloseKey(chave) };
    res
}

/// Antes de trocar qualquer arquivo: o Windows aceita o cadastro nesta sessão? Numa sessão sem o perfil do usuário
/// carregado (serviço, implantação remota), HKCU é o registro padrão, só de leitura (código 5), e a troca dos arquivos
/// terminava sem a entrada em Aplicativos instalados. Usa uma chave vizinha, que sai na hora.
fn conferir_cadastro(sub: &str) -> Result<(), String> {
    let prova = format!("{sub}.prova-{}", std::process::id());
    let mut chave = 0isize;
    let mut r = unsafe { RegCreateKeyExW(HKCU, largo(&prova).as_ptr(), 0, std::ptr::null(), 0, 0x20006, std::ptr::null(),
        &mut chave, std::ptr::null_mut()) };
    if r == 0 {
        unsafe { RegCloseKey(chave) };
        r = unsafe { RegDeleteTreeW(HKCU, largo(&prova).as_ptr()) };
    }
    if r == 0 { return Ok(()); }
    Err(diz!("instalador.nao_windows_aceita_cadastro_programa", r = r))
}

// A cópia que desinstala (MCLivre-desinstalar-<pid>.exe) não apaga a si mesma enquanto roda. Depois do OK final, ela
// pede ao Windows para apagá-la no próximo reinício (marcar_para_apagar) e termina na hora (prova da rc.1 na VM,
// achado 1). Nenhum processo é aberto para apagá-la (um prompt de comando escondido esperando a cópia sair é o que o
// antivírus estranha). O pedido ao Windows só vale com administrador; sem ele, a cópia fica no Temp e a limpeza na
// abertura seguinte do programa (qualquer cópia) a tira: uma a uma pelo nome, só a que tem mais de 10 minutos (uma
// desinstalação ainda em andamento fica). Nada de outro programa: só este nome. Como no Tarja Livre e no Giz Livre,
// que deixam a cópia antiga no Temp para a próxima abertura apagar.
const SOBRAS_IDADE: Duration = Duration::from_secs(600);
/// O nome da cópia que desinstala, para o número do processo: a criação (desinstalar_pela_copia) e a limpeza usam este.
fn nome_da_copia(pid: u32) -> String { format!("MCLivre-desinstalar-{pid}.exe") }
// Só o nome exato que desinstalar_pela_copia cria: um arquivo que só se parece (MCLivre-desinstalar-copia-de-teste.exe)
// não é nosso e fica (quarta auditoria, B06). O número tem de ser o que a criação escreveria para ele: decimal, maior que
// zero, sem zeros à esquerda nem sinal (000197, 0 e +197 ficam; quinta auditoria, C06).
fn sobra_nossa(nome: &str) -> bool {
    let n = nome.to_lowercase();
    n.strip_prefix("mclivre-desinstalar-").and_then(|r| r.strip_suffix(".exe"))
        .and_then(|pid| pid.bytes().all(|c| c.is_ascii_digit()).then(|| pid.parse::<u32>().ok()).flatten())
        .is_some_and(|pid| pid > 0 && nome_da_copia(pid).to_lowercase() == n)
}
fn limpar_sobras_em(temp: &Path, idade: Duration) -> usize {
    let Ok(lista) = std::fs::read_dir(temp) else { return 0 };
    let mut n = 0;
    for e in lista.flatten() {
        let Ok(tipo) = e.file_type() else { continue };
        if !tipo.is_file() || !sobra_nossa(&e.file_name().to_string_lossy()) { continue; }
        let velha = e.metadata().and_then(|m| m.modified()).ok()
            .and_then(|t| t.elapsed().ok()).is_some_and(|d| d >= idade);
        if velha && std::fs::remove_file(e.path()).is_ok() { n += 1; }
    }
    n
}

/// Copia o exe para a cópia que desinstala (`copia`, na pasta temporária). O std::fs::copy leva junto a data de
/// escrita do exe instalado, e a limpeza (limpar_sobras_em) mede a idade por ela: a cópia nova parecia velha e saía
/// antes dos 10 minutos de SOBRAS_IDADE (sexta auditoria, D06). A data da cópia passa a ser a de agora; se o Windows
/// recusar a troca da data, a cópia segue como antes.
fn copiar_para_desinstalar(origem: &Path, copia: &Path) -> std::io::Result<u64> {
    let n = std::fs::copy(origem, copia)?;
    if let Ok(f) = std::fs::File::options().write(true).open(copia) { let _ = f.set_modified(std::time::SystemTime::now()); }
    Ok(n)
}

/// Pede ao Windows para apagar a cópia temporária do desinstalador no próximo reinício (MOVEFILE_DELAY_UNTIL_REBOOT).
/// Só para a nossa cópia; devolve true se o Windows aceitou (sem administrador, recusa, e a limpeza na abertura
/// seguinte é a reserva).
fn marcar_para_apagar(copia: &Path) -> bool {
    if !copia.file_name().is_some_and(|n| sobra_nossa(&n.to_string_lossy())) { return false; }
    unsafe { MoveFileExW(largo_p(copia).as_ptr(), std::ptr::null(), 0x4) != 0 }
}

/// O fim da cópia que desinstalou: deixa o pedido de apagar e termina já, sem esperar nada do Windows nem abrir outro
/// processo (na VM, uma cópia seguiu viva mais de 5 minutos depois do OK).
fn terminar_copia(codigo: i32) -> ! {
    if let Ok(eu) = std::env::current_exe() {
        marcar_para_apagar(&eu);
    }
    unsafe { TerminateProcess(GetCurrentProcess(), codigo as u32) };
    std::process::exit(codigo)
}

/// A cada abertura: limpa as cópias velhas do desinstalador no Temp e, na cópia instalada, a lista de Aplicativos
/// mostra a versão que está de fato aqui.
pub fn conferir_instalacao() {
    limpar_sobras_em(&std::env::temp_dir(), SOBRAS_IDADE);
    let Ok(eu) = std::env::current_exe() else { return };
    let Some(p) = pasta() else { return };
    if !mesma_pasta(eu.parent(), &p) { return; }
    let mut chave = 0isize;
    if unsafe { RegOpenKeyExW(HKCU, largo(CHAVE).as_ptr(), 0, 0x0002, &mut chave) } != 0 { return; }
    let _ = gravar_valores(chave, &[("DisplayVersion", Valor::Texto(env!("CARGO_PKG_VERSION").into()))]);
    unsafe { RegCloseKey(chave) };
}

/// O caminho com os nomes compridos: a pasta pode chegar no nome curto do Windows (`MARIAD~1`), e o atalho
/// responde com o comprido. O pedaço que ainda não existe, ou que já saiu, fica como veio.
fn por_extenso(p: &Path) -> PathBuf {
    let mut buf = vec![0u16; 1024];
    for _ in 0..2 {
        let n = unsafe { GetLongPathNameW(largo_p(p).as_ptr(), buf.as_mut_ptr(), buf.len() as u32) } as usize;
        if n == 0 { break; }
        if n < buf.len() { return PathBuf::from(String::from_utf16_lossy(&buf[..n])); }
        buf.resize(n + 1, 0);
    }
    match (p.parent(), p.file_name()) {
        (Some(pai), Some(nome)) if !pai.as_os_str().is_empty() => por_extenso(pai).join(nome),
        _ => p.to_path_buf(),
    }
}

/// O texto que compara duas pastas: por extenso, sem a barra do fim e em minúsculas.
fn chave_da_pasta(p: &Path) -> String { por_extenso(p).display().to_string().trim_end_matches('\\').to_lowercase() }

fn mesma_pasta(a: Option<&Path>, b: &Path) -> bool { a.is_some_and(|p| chave_da_pasta(p) == chave_da_pasta(b)) }

// ---- atalho (IShellLinkW gravado pelo IPersistFile) ----
unsafe fn metodo(obj: *mut *const usize, i: usize) -> usize { *(*obj).add(i) }

fn atalho(lnk: &Path, alvo: &Path, args: &str, descricao: &str, icone: Option<&Path>) -> Result<(), String> {
    let clsid = Guid(0x00021401, 0, 0, [0xC0, 0, 0, 0, 0, 0, 0, 0x46]);
    let iid_link = Guid(0x000214F9, 0, 0, [0xC0, 0, 0, 0, 0, 0, 0, 0x46]);
    let iid_arquivo = Guid(0x0000010B, 0, 0, [0xC0, 0, 0, 0, 0, 0, 0, 0x46]);
    type Texto = unsafe extern "system" fn(*mut *const usize, *const u16) -> i32;
    type Icone = unsafe extern "system" fn(*mut *const usize, *const u16, i32) -> i32;
    type Pedir = unsafe extern "system" fn(*mut *const usize, *const Guid, *mut *mut *const usize) -> i32;
    type Simples = unsafe extern "system" fn(*mut *const usize) -> i32;
    type Salvar = unsafe extern "system" fn(*mut *const usize, *const u16, i32) -> i32;
    unsafe {
        let mut link: *mut *const usize = std::ptr::null_mut();
        if CoCreateInstance(&clsid, std::ptr::null(), 1, &iid_link, &mut link) != 0 || link.is_null() {
            return Err(crate::idioma::t("instalador.nao_windows_criou_atalho").into());
        }
        let soltar: Simples = std::mem::transmute(metodo(link, 2));
        let (alvo_l, pasta_l) = (largo_p(alvo), largo_p(alvo.parent().unwrap_or(alvo)));
        std::mem::transmute::<usize, Texto>(metodo(link, 20))(link, alvo_l.as_ptr());       // SetPath
        std::mem::transmute::<usize, Texto>(metodo(link, 9))(link, pasta_l.as_ptr());       // SetWorkingDirectory
        std::mem::transmute::<usize, Texto>(metodo(link, 7))(link, largo(descricao).as_ptr());   // SetDescription
        if !args.is_empty() { std::mem::transmute::<usize, Texto>(metodo(link, 11))(link, largo(args).as_ptr()); }
        if let Some(i) = icone { std::mem::transmute::<usize, Icone>(metodo(link, 17))(link, largo_p(i).as_ptr(), 0); }
        let pedir: Pedir = std::mem::transmute(metodo(link, 0));
        let mut arquivo: *mut *const usize = std::ptr::null_mut();
        let r = if pedir(link, &iid_arquivo, &mut arquivo) == 0 && !arquivo.is_null() {
            let r = std::mem::transmute::<usize, Salvar>(metodo(arquivo, 6))(arquivo, largo_p(lnk).as_ptr(), 1);
            std::mem::transmute::<usize, Simples>(metodo(arquivo, 2))(arquivo);
            r
        } else { -1 };
        soltar(link);
        if r != 0 { return Err(diz!("instalador.nao_windows_gravou_atalho", valor = lnk.display())); }
    }
    Ok(())
}

/// O programa para onde um atalho aponta (IPersistFile::Load e IShellLinkW::GetPath), ou None.
fn alvo_do_atalho(lnk: &Path) -> Option<PathBuf> {
    if !lnk.is_file() { return None; }
    let clsid = Guid(0x00021401, 0, 0, [0xC0, 0, 0, 0, 0, 0, 0, 0x46]);
    let iid_link = Guid(0x000214F9, 0, 0, [0xC0, 0, 0, 0, 0, 0, 0, 0x46]);
    let iid_arquivo = Guid(0x0000010B, 0, 0, [0xC0, 0, 0, 0, 0, 0, 0, 0x46]);
    type Pedir = unsafe extern "system" fn(*mut *const usize, *const Guid, *mut *mut *const usize) -> i32;
    type Simples = unsafe extern "system" fn(*mut *const usize) -> i32;
    type Carregar = unsafe extern "system" fn(*mut *const usize, *const u16, u32) -> i32;
    type Caminho = unsafe extern "system" fn(*mut *const usize, *mut u16, i32, *mut u8, u32) -> i32;
    unsafe {
        let mut link: *mut *const usize = std::ptr::null_mut();
        if CoCreateInstance(&clsid, std::ptr::null(), 1, &iid_link, &mut link) != 0 || link.is_null() { return None; }
        let pedir: Pedir = std::mem::transmute(metodo(link, 0));
        let mut arquivo: *mut *const usize = std::ptr::null_mut();
        let mut alvo = None;
        if pedir(link, &iid_arquivo, &mut arquivo) == 0 && !arquivo.is_null() {
            if std::mem::transmute::<usize, Carregar>(metodo(arquivo, 5))(arquivo, largo_p(lnk).as_ptr(), 0) == 0 {   // Load
                let mut buf = [0u16; 1024];
                let mut dados = [0u8; 600];   // WIN32_FIND_DATAW
                if std::mem::transmute::<usize, Caminho>(metodo(link, 3))(link, buf.as_mut_ptr(), buf.len() as i32, dados.as_mut_ptr(), 0x4) == 0 {   // GetPath, SLGP_RAWPATH
                    let n = buf.iter().position(|&c| c == 0).unwrap_or(buf.len());
                    if n > 0 { alvo = Some(PathBuf::from(String::from_utf16_lossy(&buf[..n]))); }
                }
            }
            std::mem::transmute::<usize, Simples>(metodo(arquivo, 2))(arquivo);
        }
        std::mem::transmute::<usize, Simples>(metodo(link, 2))(link);
        alvo
    }
}

/// O atalho é nosso (aponta para dentro da pasta instalada)? Atalho com o mesmo nome que aponta para outro lugar (uma
/// cópia portátil, por exemplo) nunca é trocado nem apagado (prova com janela no PC).
fn atalho_nosso(lnk: &Path, pasta: &Path) -> bool {
    alvo_do_atalho(lnk).is_some_and(|a| mesma_pasta(a.parent(), pasta))
}

// ---- programa aberto: as cópias do MC Livre que rodam de dentro da pasta instalada (pelo caminho, nunca pelo nome)
fn abertos_em(pasta: &Path) -> Vec<u32> {
    let mut pids = Vec::new();
    let eu = std::process::id();
    let alvo = chave_da_pasta(pasta);
    unsafe {
        let foto = CreateToolhelp32Snapshot(2, 0);
        if foto == -1 { return pids; }
        let mut p: Processo = std::mem::zeroed();
        p.tam = std::mem::size_of::<Processo>() as u32;
        let mut ok = Process32FirstW(foto, &mut p);
        while ok != 0 {
            if p.pid != eu {
                let h = OpenProcess(0x1000, 0, p.pid);
                if h != 0 {
                    let mut buf = [0u16; 1024];
                    let mut tam = buf.len() as u32;
                    if QueryFullProcessImageNameW(h, 0, buf.as_mut_ptr(), &mut tam) != 0 {
                        let caminho = String::from_utf16_lossy(&buf[..tam as usize]);
                        // vem como o programa foi chamado: com o nome curto, se foi assim que o abriram
                        let caminho = if caminho.contains('~') { chave_da_pasta(Path::new(&caminho)) } else { caminho.to_lowercase() };
                        if caminho.starts_with(&format!("{alvo}\\")) { pids.push(p.pid); }
                    }
                    CloseHandle(h);
                }
            }
            ok = Process32NextW(foto, &mut p);
        }
        CloseHandle(foto);
    }
    pids
}

// Nunca fecha à força (pode haver um memorial sem salvar): pede para a pessoa fechar e tentar de novo.
fn esperar_fechado(pasta: &Path, silencio: bool) -> Result<(), String> {
    esperar_fechado_ate(pasta, silencio, Duration::from_secs(if silencio { 60 } else { 4 }))
}
fn esperar_fechado_ate(pasta: &Path, silencio: bool, prazo: Duration) -> Result<(), String> {
    let limite = Instant::now() + prazo;
    loop {
        if abertos_em(pasta).is_empty() { return Ok(()); }
        if Instant::now() > limite {
            if silencio { return Err(crate::idioma::t("instalador.mc_livre_instalado_aberto_nada").into()); }
            let r = perguntar(crate::idioma::t("instalador.mc_livre_instalado_aberto_salve"), 0x5 | 0x30);
            if r != 4 { return Err(crate::idioma::t("instalador.cancelado_mc_livre_aberto_continua").into()); }
            return esperar_fechado(pasta, silencio);
        }
        std::thread::sleep(Duration::from_millis(300));
    }
}

fn copiar_pasta(de: &Path, para: &Path) -> std::io::Result<u64> {
    std::fs::create_dir_all(para)?;
    let mut total = 0;
    for e in std::fs::read_dir(de)? {
        let e = e?;
        let tipo = e.file_type()?;
        if tipo.is_symlink() { continue; }
        let destino = para.join(e.file_name());
        if tipo.is_dir() { total += copiar_pasta(&e.path(), &destino)?; } else { total += std::fs::copy(e.path(), destino)?; }
    }
    Ok(total)
}

// A troca do conjunto inteiro (auditoria, achado 19): primeiro tudo o que é novo entra ao lado, com o nome mais
// ".novo" (o motor, as licenças, os textos e o exe); se uma cópia falhar, os ".novo" saem e o programa velho fica
// intacto. Depois cada item velho vira ".velho" e o novo toma o nome, o exe primeiro; se um passo falhar, os já
// trocados voltam, na ordem contrária, e o conjunto velho fica inteiro. Os ".velho" só saem no fim, com tudo trocado.
fn ao_lado(para: &Path, fim: &str) -> PathBuf {
    let mut nome = para.file_name().unwrap_or_default().to_os_string();
    nome.push(format!(".{fim}"));
    para.with_file_name(nome)
}

fn apagar(p: &Path) {
    if p.is_dir() { let _ = std::fs::remove_dir_all(p); } else { let _ = std::fs::remove_file(p); }
}

#[cfg(test)]
thread_local! {
    /// teste: o passo da troca (0 = o motor) que deve falhar, como um disco cheio ou um arquivo preso
    static FALHAR_NA_TROCA: std::cell::Cell<Option<usize>> = const { std::cell::Cell::new(None) };
    /// teste: quantas renomeações da troca acontecem antes de o processo "morrer" (um pânico, sem a volta atrás)
    static INTERROMPER_APOS: std::cell::Cell<Option<usize>> = const { std::cell::Cell::new(None) };
}

// Acesso negado também pode ser uma trava breve. O código 5 sozinho não prova falta de permissão na pasta.
fn recusa_na_troca(e: &std::io::Error) -> bool {
    matches!(e.raw_os_error(), Some(5 | 32 | 33))
}

fn motivo_da_troca(e: &std::io::Error) -> &'static str {
    if recusa_na_troca(e) { crate::idioma::t("instalador.windows_recusou_troca") }
    else { crate::erro_sistema::frase(e, crate::erro_sistema::Acao::Gravar) }
}

fn repetir_renomeacao(mut tentar: impl FnMut() -> std::io::Result<()>) -> std::io::Result<()> {
    let mut resultado = tentar();
    // Até 500 ms de espera por renomeação. Outro erro encerra a tentativa na hora.
    for ms in [25, 50, 100, 150, 175] {
        if !resultado.as_ref().is_err_and(recusa_na_troca) { break; }
        std::thread::sleep(Duration::from_millis(ms));
        resultado = tentar();
    }
    resultado
}

fn renomear_com_espera(de: &Path, para: &Path) -> std::io::Result<()> {
    repetir_renomeacao(|| std::fs::rename(de, para))
}

fn renomear(de: &Path, para: &Path, _passo: usize) -> std::io::Result<()> {
    #[cfg(test)]
    if FALHAR_NA_TROCA.with(|f| f.get()) == Some(_passo) {
        return Err(std::io::Error::other("falha simulada"));
    }
    renomear_com_espera(de, para)?;
    #[cfg(test)]
    if let Some(n) = INTERROMPER_APOS.with(|f| f.get()) {
        INTERROMPER_APOS.with(|f| f.set((n > 1).then(|| n - 1)));
        if n <= 1 { panic!("interrompido de propósito"); }
    }
    Ok(())
}

/// Retomada (reauditoria, achado 12): uma troca interrompida pode ter deixado só o `.velho` de um item (o velho já
/// renomeado, o novo ainda não no lugar). Antes de qualquer outra coisa, o `.velho` volta ao nome; se não voltar,
/// nada mais é mexido e a mensagem diz onde ficou a cópia de antes.
fn retomar_troca_interrompida(itens: &[(PathBuf, PathBuf)]) -> Result<(), String> {
    for (_, para) in itens {
        let velho = ao_lado(para, "velho");
        if !para.exists() && velho.exists() {
            renomear_com_espera(&velho, para).map_err(|e| diz!("instalador.atualizacao_anterior_ficou_pela_metade", valor = para.display(),
                valor2 = motivo_da_troca(&e), valor3 = velho.display()))?;
        }
    }
    Ok(())
}

// O marcador da troca em curso (terceira auditoria, achado 6). Antes, um `.velho` ao lado de um item no lugar era
// sempre tido como sobra de uma troca terminada; numa troca interrompida no meio (motor novo no lugar, exe velho ainda
// ativo) ele era a única cópia do motor que combina com o exe, e saía. Agora, antes da primeira renomeação, a pasta
// ganha este arquivo com cada item e se ele já existia; ele só sai quando o conjunto novo está inteiro no lugar (ou
// quando a volta atrás terminou), e só depois os `.velho` saem. Se a tentativa seguinte o encontra, a troca anterior
// parou no meio: o conjunto de antes é recomposto primeiro, inteiro, e só então a troca começa de novo.
const TROCA_EM_CURSO: &str = ".troca-em-curso";

// Só o executável novo conhece o marcador. Ele entra antes do motor e sai por último
// na volta. Os índices da lista continuam identificando os mesmos arquivos nos testes.
fn ordem_da_troca(itens: &[(PathBuf, PathBuf)]) -> impl Iterator<Item = usize> {
    let exe = itens.iter().position(|(_, p)| p.file_name().is_some_and(|n| n == EXE));
    exe.into_iter().chain((0..itens.len()).filter(move |&i| Some(i) != exe))
}

fn em_troca(exe: &Path) -> bool {
    exe.parent().is_some_and(|p| p.join(TROCA_EM_CURSO).try_exists().unwrap_or(true))
        && !exe.file_name().is_some_and(|n| nome_de_instalador(&n.to_string_lossy()))
}

/// A janela e a exportação sem janela não devem usar o motor durante uma atualização.
pub fn abertura_bloqueada(sem_janela: bool) -> bool {
    if !std::env::current_exe().is_ok_and(|p| em_troca(&p)) { return false; }
    let aviso = crate::idioma::t("instalador.troca_em_curso");
    if sem_janela { eprintln!("{aviso}"); }
    else if std::env::args_os().any(|a| a.eq_ignore_ascii_case("/S")) {
        anotar_falha(&std::env::temp_dir(), aviso);
    } else { avisar_erro(aviso); }
    true
}

fn gravar_marcador(m: &Path, itens: &[(PathBuf, PathBuf)], tinha: &[bool]) -> std::io::Result<()> {
    use std::io::Write;
    let mut texto = String::new();
    for i in ordem_da_troca(itens) {
        let (_, para) = &itens[i];
        let t = &tinha[i];
        let nome = para.file_name().ok_or_else(|| std::io::Error::other(crate::idioma::t("instalador.item_sem_nome")))?.to_string_lossy();
        texto.push_str(&format!("{}\t{nome}\n", if *t { "tinha" } else { "novo" }));
    }
    let mut f = std::fs::File::create(m)?;
    f.write_all(texto.as_bytes())?;
    f.sync_all()
}

/// Recompõe o conjunto de antes de uma troca interrompida, pelo marcador: cada item que virou `.velho` volta ao nome
/// (o novo que estava no lugar sai), e o item que não existia antes e entrou sai. Se tudo voltar, o marcador sai; se
/// não, nada mais é mexido e o marcador fica para a próxima tentativa.
fn desfazer_troca_marcada(pasta: &Path) -> Result<(), String> {
    let m = pasta.join(TROCA_EM_CURSO);
    if !m.exists() { return Ok(()); }
    let texto = std::fs::read_to_string(&m).map_err(|e| diz!("instalador.atualizacao_anterior_ficou_pela_metade_2", valor = motivo_da_troca(&e)))?;
    // Os marcadores anteriores à rc.4 listavam o executável por último.
    // Nos dois formatos só o reativamos depois de recompor todos os demais itens.
    let mut linhas: Vec<_> = texto.lines().rev().collect();
    linhas.sort_by_key(|l| l.split_once('\t').is_some_and(|(_, nome)| nome == EXE));
    for linha in linhas {
        let Some((estado, nome)) = linha.split_once('\t') else { continue };
        // só nomes dentro da pasta do programa
        if nome.is_empty() || nome.contains(['\\', '/', ':']) || nome == "." || nome == ".." { continue; }
        let (para, velho) = (pasta.join(nome), ao_lado(&pasta.join(nome), "velho"));
        let r = if velho.exists() {
            apagar(&para);
            if para.exists() { Err(std::io::Error::other(crate::idioma::t("instalador.nao_item_novo_saiu"))) } else { renomear_com_espera(&velho, &para) }
        } else if estado == "novo" {
            apagar(&para);
            if para.exists() { Err(std::io::Error::other(crate::idioma::t("instalador.nao_item_novo_saiu"))) } else { Ok(()) }
        } else if para.exists() {
            Ok(())   // ainda não tinha sido trocado
        } else {
            Err(std::io::Error::other(crate::idioma::t("instalador.copia_antes_sumiu")))
        };
        r.map_err(|e| diz!("instalador.atualizacao_anterior_ficou_pela_metade_3", valor = para.display(), valor2 = motivo_da_troca(&e)))?;
    }
    std::fs::remove_file(&m).map_err(|e| diz!("instalador.atualizacao_anterior_ficou_pela_metade_4", valor = motivo_da_troca(&e)))
}

/// A troca falhou e nem tudo voltou: `onde` ficou a cópia de antes (vazio se não se sabe) e, com uma `copia` de uma
/// atualização antiga, como reparar.
fn nem_voltou(arquivo: &str, erro: &str, onde: &str, copia: &str) -> String {
    match (onde.is_empty(), copia.is_empty()) {
        (true, true) => diz!("instalador.nem_volta", arquivo = arquivo, erro = erro),
        (false, true) => diz!("instalador.nem_volta_onde", arquivo = arquivo, erro = erro, onde = onde),
        (true, false) => diz!("instalador.nem_volta_reparo", arquivo = arquivo, erro = erro, copia = copia),
        (false, false) => diz!("instalador.nem_volta_onde_reparo", arquivo = arquivo, erro = erro, onde = onde, copia = copia),
    }
}

// Reserva exclusiva por destino. O Windows solta a reserva também se o processo morrer.
// create_new impede tomar ou remover um arquivo que já estivesse no destino.
fn reservar_troca(pasta: &Path) -> Result<std::fs::File, String> {
    use std::os::windows::fs::OpenOptionsExt;
    const FILE_FLAG_DELETE_ON_CLOSE: u32 = 0x04000000;
    std::fs::OpenOptions::new().write(true).create_new(true).share_mode(0)
        .custom_flags(FILE_FLAG_DELETE_ON_CLOSE).open(pasta.join(".troca-ativa"))
        .map_err(|e| {
            if e.kind() == std::io::ErrorKind::AlreadyExists || e.raw_os_error() == Some(32) {
                aviso_instalacao_pendente()
            } else { motivo_da_troca(&e).to_owned() }
        })
}

fn aviso_instalacao_pendente() -> String {
    crate::idioma::t("instalador.troca_em_curso").trim_end_matches(['.', '。']).to_owned()
}

fn trocar_conjunto(itens: &[(PathBuf, PathBuf)]) -> Result<(u64, bool), String> {
    let pasta = itens.first().and_then(|(_, p)| p.parent()).ok_or(crate::idioma::t("instalador.nada_trocar"))?.to_path_buf();
    let _reserva = reservar_troca(&pasta)?;
    let marcador = pasta.join(TROCA_EM_CURSO);
    desfazer_troca_marcada(&pasta)?;
    retomar_troca_interrompida(itens)?;
    let primeira = !pasta.join(EXE).exists();
    let mut total = 0;
    for (de, para) in itens {
        // o `.velho` de uma troca anterior não sai aqui: só depois de todas as cópias novas prontas
        let novo = ao_lado(para, "novo");
        apagar(&novo);
        let copia = if de.is_dir() { copiar_pasta(de, &novo) } else { std::fs::copy(de, &novo) };
        match copia {
            Ok(n) => total += n,
            Err(e) => {
                for (_, p) in itens { apagar(&ao_lado(p, "novo")); }
                return Err(diz!("instalador.nao_consegui_copiar_programa_instalado", valor = de.display(), valor2 = motivo_da_troca(&e)));
            }
        }
    }
    // Tudo copiado. Sem marcador, um `.velho` ao lado de um item no lugar não diz de onde veio (quarta auditoria, B05): a
    // rc.1 não gravava o marcador, e ele tanto pode ser sobra de uma troca que terminou quanto a única cópia que combina
    // com o resto (troca da rc.1 interrompida no meio: motor novo no lugar, exe velho). Antes ele saía aqui, e uma falha
    // logo depois deixava exe e motor de versões diferentes dizendo que tinha voltado. Agora ele não sai antes de o
    // conjunto novo estar inteiro: vira `.reserva` (a troca precisa do nome `.velho`) e só sai no fim, com tudo
    // trocado; numa falha fica, e a mensagem diz onde e como reparar. Se já há uma `.reserva` (guardada numa tentativa
    // anterior), o `.velho` sem marcador é de uma troca que terminou depois dela (da rc.2 em diante toda troca grava o
    // marcador) e sai.
    let desistir = |e: String| {
        for (_, p) in itens { apagar(&ao_lado(p, "novo")); }
        Err(e)
    };
    for (_, para) in itens {
        let (velho, reserva) = (ao_lado(para, "velho"), ao_lado(para, "reserva"));
        if !para.exists() || !velho.exists() { continue; }
        if reserva.exists() {
            apagar(&velho);
            if velho.exists() {
                return desistir(diz!("instalador.nao_consegui_tirar_sobra_atualizacao", valor = velho.display()));
            }
        } else if let Err(e) = renomear_com_espera(&velho, &reserva) {
            return desistir(diz!("instalador.nao_consegui_guardar_programa_instalado", valor = velho.display(),
                valor2 = motivo_da_troca(&e)));
        }
    }
    let reservas: Vec<String> = itens.iter().map(|(_, p)| ao_lado(p, "reserva")).filter(|r| r.exists())
        .map(|r| r.display().to_string()).collect();
    // onde está a cópia de antes de uma atualização antiga que ficou pela metade: com ela, a mensagem ensina a reparar
    let copia = reservas.join(", ");
    let tinham: Vec<bool> = itens.iter().map(|(_, p)| p.exists()).collect();
    if let Err(e) = gravar_marcador(&marcador, itens, &tinham) {
        let _ = std::fs::remove_file(&marcador);
        for (_, p) in itens { apagar(&ao_lado(p, "novo")); }
        return Err(diz!("instalador.nao_consegui_comecar_troca_programa",
            valor = motivo_da_troca(&e)));
    }
    let mut trocados: Vec<(&Path, bool)> = Vec::new(); // (destino, tinha um velho)
    let mut nao_voltou: Vec<String> = Vec::new();
    for passo in ordem_da_troca(itens) {
        let (_, para) = &itens[passo];
        let (novo, velho) = (ao_lado(para, "novo"), ao_lado(para, "velho"));
        let tinha = tinham[passo];
        let r = (|| {
            if tinha { renomear(para, &velho, passo).map_err(|e| (e, false))?; }
            if let Err(e) = renomear(&novo, para, passo) {
                if tinha && renomear_com_espera(&velho, para).is_err() { return Err((e, true)); }
                return Err((e, false));
            }
            Ok(())
        })();
        if let Err((e, preso)) = r {
            if preso { nao_voltou.push(velho.display().to_string()); }
            for (p, tinha) in trocados.iter().rev() {
                // Se a volta falhou, manter a guarda nova até a próxima retomada.
                if !nao_voltou.is_empty() && p.file_name().is_some_and(|n| n == EXE) { continue; }
                apagar(p);
                if *tinha && renomear_com_espera(&ao_lado(p, "velho"), p).is_err() {
                    nao_voltou.push(ao_lado(p, "velho").display().to_string());
                }
            }
            for (_, p) in itens { apagar(&ao_lado(p, "novo")); }
            // só se diz que voltou depois de conferir: cada item de antes no lugar, nenhum que não existia
            let voltou = nao_voltou.is_empty() && itens.iter().zip(&tinham).all(|((_, p), t)| p.exists() == *t);
            let motivo = motivo_da_troca(&e);
            if !voltou || std::fs::remove_file(&marcador).is_err() {
                return Err(nem_voltou(&para.display().to_string(), motivo, &nao_voltou.join(", "), &copia));
            }
            // com uma reserva de uma troca antiga, o que voltou é o que estava ativo, que pode misturar duas versões:
            // não se diz "voltou à versão de antes"
            if !reservas.is_empty() {
                return Err(diz!("instalador.ficou_como_estava_reparo", arquivo = para.display(), erro = motivo, copia = copia));
            }
            // A volta foi conferida. Sem executável no destino, não havia uma versão para restaurar.
            if primeira {
                return Err(diz!("instalador.nao_consegui_instalar_arquivo", valor = para.display(), valor2 = motivo));
            }
            return Err(diz!("instalador.nao_consegui_trocar_programa_instalado", valor = para.display(), valor2 = motivo));
        }
        trocados.push((para.as_path(), tinha));
    }
    // o conjunto novo está inteiro: primeiro o marcador sai (a troca está confirmada), depois os `.velho`; se o marcador
    // não sair, os `.velho` ficam, e a próxima tentativa recompõe o conjunto de antes e troca de novo
    std::fs::remove_file(&marcador).map_err(|_| aviso_instalacao_pendente())?;
    for (_, para) in itens { apagar(&ao_lado(para, "velho")); apagar(&ao_lado(para, "reserva")); }
    Ok((total, primeira))
}

pub struct Feito { pub exe: PathBuf }

// O mínimo que a origem tem de trazer para o motor rodar e os avisos irem junto (o que motor/empacotar/montar.ps1 e o
// zip de instalação produzem). Antes, bastava a pasta codigo\mc_motor existir, mesmo vazia (terceira auditoria, achado
// 5): a cópia trocava o exe e deixava o motor sem código. Sem um destes, nada no destino muda.
const MOTOR_CODIGO: [&str; 5] = [r"codigo\mc_motor\__init__.py", r"codigo\mc_motor\__main__.py",
    r"codigo\mc_motor\cli.py", r"codigo\sympy\__init__.py", r"codigo\mpmath\__init__.py"];
const MOTOR_AVISOS: [&str; 3] = [r"licencas\python-LICENSE.txt", r"licencas\SymPy-LICENSE.txt", r"licencas\mpmath-LICENSE.txt"];
const AVISOS: [&str; 2] = ["LICENSE", "THIRD-PARTY-NOTICES.md"];

/// O Python embutido lê o sys.path do python3NN._pth e a biblioteca do python3NN.zip (o número muda com a versão).
fn tem_do_python(pasta_python: &Path, fim: &str) -> bool {
    std::fs::read_dir(pasta_python).is_ok_and(|l| l.flatten().any(|e| {
        let n = e.file_name().to_string_lossy().to_lowercase();
        n.starts_with("python3") && n.ends_with(fim) && e.path().is_file()
    }))
}

// O inventário do pacote (quarta auditoria, B04). A lista fixa acima não pegava um módulo que o __main__.py importa
// (cli.py), um arquivo de uma dependência, a pasta licencas\ da raiz nem um arquivo truncado: a cópia trocava o exe e o
// motor não abria. Agora cada arquivo da origem se confere contra o inventário feito na montagem, pelo tamanho e pelo
// resumo SHA-256: o do motor vem dentro dele (mc-motor\INVENTARIO.txt, gravado por motor/empacotar/montar.ps1) e o dos
// avisos da raiz (licencas\ e os textos) vai dentro do exe (build.rs). Um arquivo que falta, que não se lê ou que não
// confere recusa a origem antes de qualquer mudança no destino.
const INVENTARIO: &str = "INVENTARIO.txt";
const INVENTARIO_RAIZ: &str = include_str!(concat!(env!("OUT_DIR"), "/inventario_raiz.txt"));

// Quinta auditoria, C04: uma lista do motor cortada numa quebra de linha válida, sem o prazo.py e com o prazo.py fora da
// origem passava (bastava uma linha válida) e o motor trocado não abria. A lista agora termina numa linha de fim com a
// contagem e o resumo do texto acima dela (resumo::ler_inventario_fechado), e cada módulo do mc_motor que o exe conhece
// (build.rs, do mesmo commit) tem de estar na lista e na origem com o mesmo tamanho e resumo. Tudo antes de tocar no
// destino.
const MODULOS_MOTOR: &str = include_str!(concat!(env!("OUT_DIR"), "/modulos_motor.txt"));

#[cfg(not(test))]
fn inventario_raiz(_origem: &Path) -> String { INVENTARIO_RAIZ.to_string() }
#[cfg(not(test))]
fn modulos_motor(_origem: &Path) -> String { MODULOS_MOTOR.to_string() }

#[cfg(test)]
thread_local! {
    /// teste: o inventário da raiz de cada origem sintética (as de verdade usam o do exe)
    static RAIZ_DE_TESTE: std::cell::RefCell<Vec<(PathBuf, String)>> = const { std::cell::RefCell::new(Vec::new()) };
    /// teste: os módulos do motor de cada origem sintética, como o build.rs tiraria do repositório
    static MODULOS_DE_TESTE: std::cell::RefCell<Vec<(PathBuf, String)>> = const { std::cell::RefCell::new(Vec::new()) };
}
#[cfg(test)]
fn modulos_motor(origem: &Path) -> String {
    MODULOS_DE_TESTE.with(|r| r.borrow().iter().rev().find(|(o, _)| o == origem).map(|(_, t)| t.clone()))
        .unwrap_or_else(|| MODULOS_MOTOR.to_string())
}
#[cfg(test)]
fn inventario_raiz(origem: &Path) -> String {
    RAIZ_DE_TESTE.with(|r| r.borrow().iter().rev().find(|(o, _)| o == origem).map(|(_, t)| t.clone()))
        .unwrap_or_else(|| INVENTARIO_RAIZ.to_string())
}
/// teste: grava o inventário do motor de uma origem sintética e guarda o da raiz dela, como a montagem faz
#[cfg(test)]
fn inventariar_origem_de_teste(origem: &Path) {
    fn andar(base: &Path, p: &Path, out: &mut Vec<String>) {
        for e in std::fs::read_dir(p).unwrap().flatten() {
            if e.path().is_dir() { andar(base, &e.path(), out); }
            else { out.push(e.path().strip_prefix(base).unwrap().display().to_string().replace('\\', "/")); }
        }
    }
    let motor = origem.join(MOTOR);
    let _ = std::fs::remove_file(motor.join(INVENTARIO));
    let mut rels = Vec::new();
    andar(&motor, &motor, &mut rels);
    rels.sort();
    let corpo = crate::resumo::inventariar(&motor, &rels).unwrap();
    std::fs::write(motor.join(INVENTARIO), crate::resumo::fechar_inventario(&corpo)).unwrap();
    let modulos: String = corpo.lines().filter(|l| l.ends_with(".py") && l.contains("  codigo/mc_motor/")
        && !l.contains("/__pycache__/")).map(|l| format!("{l}\n")).collect();
    MODULOS_DE_TESTE.with(|r| r.borrow_mut().push((origem.to_path_buf(), modulos)));
    let mut raiz = Vec::new();
    if origem.join(LICENCAS).is_dir() { andar(origem, &origem.join(LICENCAS), &mut raiz); }
    raiz.sort();
    raiz.extend(TEXTOS.iter().filter(|t| **t != "LEIA-ME.txt" && origem.join(t).is_file()).map(|t| t.to_string()));
    let texto = crate::resumo::inventariar(origem, &raiz).unwrap();
    RAIZ_DE_TESTE.with(|r| r.borrow_mut().push((origem.to_path_buf(), texto)));
}

/// O que está errado numa lista, no idioma em uso.
fn dizer_motivo(m: &crate::resumo::Motivo) -> String {
    let modelo = crate::idioma::t(m.chave);
    match m.linha { Some(n) => crate::idioma::montar(modelo, &[("valor", n.to_string())]), None => modelo.to_string() }
}

/// `prefixo`: a pasta do inventário dentro da origem ("mc-motor/" ou nada), só para a mensagem dizer o caminho inteiro.
fn conferir_inventario(base: &Path, lido: Result<Vec<crate::resumo::Entrada>, crate::resumo::Motivo>, nome_inventario: &str,
    prefixo: &str) -> Result<(), String> {
    let mut entradas = lido.map_err(|m| diz!("instalador.nao_le_extraia_zip_inteiro", nome_inventario = nome_inventario,
        motivo = dizer_motivo(&m)))?;
    // o .pyc da __pycache__ é cache que o Python refaz: aberto como portátil da pasta do zip, o motor reescreve os que
    // não batem com a data do .py extraído, e a instalação seguinte da mesma pasta não pode ser recusada por isso (o
    // .py de cada um continua conferido)
    entradas.retain(|e| !(e.caminho.ends_with(".pyc") && e.caminho.split('/').any(|p| p == "__pycache__")));
    crate::resumo::conferir(base, &entradas).map_err(|(c, porque)|
        diz!("instalador.lado_instalador_extraia_zip_inteiro", valor = format!("{prefixo}{c}").replace('/', "\\"),
            porque = crate::idioma::t(porque)))
}

fn conferir_origem(origem: &Path) -> Result<(), String> {
    let motor = origem.join(MOTOR);
    if !motor.join("python").join("python.exe").is_file() {
        return Err(diz!("instalador.falta_pasta_lado_instalador_extraia", MOTOR = MOTOR));
    }
    for rel in MOTOR_CODIGO {
        if !motor.join(rel).is_file() {
            return Err(diz!("instalador.falta_codigo_motor_lado_instalador", MOTOR = MOTOR, rel = rel));
        }
    }
    for fim in ["._pth", ".zip"] {
        if !tem_do_python(&motor.join("python"), fim) {
            return Err(diz!("instalador.falta_python3_python_lado_instalador", fim = fim, MOTOR = MOTOR));
        }
    }
    let avisos = MOTOR_AVISOS.iter().map(|r| (motor.join(r), format!("{MOTOR}\\{r}")))
        .chain(AVISOS.iter().map(|r| (origem.join(r), r.to_string())));
    for (p, nome) in avisos {
        if !p.is_file() { return Err(diz!("instalador.falta_lado_instalador_extraia_zip", nome = nome)); }
    }
    let inv = std::fs::read_to_string(motor.join(INVENTARIO))
        .map_err(|_| diz!("instalador.falta_lado_instalador_extraia_zip_2", MOTOR = MOTOR, INVENTARIO = INVENTARIO))?;
    let lista = crate::resumo::ler_inventario_fechado(&inv);
    if let Ok(entradas) = &lista {
        let modulos = crate::resumo::ler_inventario(&modulos_motor(origem))
            .map_err(|m| diz!("instalador.lista_modulos_motor_dentro_programa", motivo = dizer_motivo(&m)))?;
        for m in &modulos {
            if !entradas.iter().any(|e| e.caminho == m.caminho && e.tamanho == m.tamanho && e.resumo == m.resumo) {
                return Err(diz!("instalador.nao_traz_modulo_desta_versao", MOTOR = MOTOR, INVENTARIO = INVENTARIO,
                    valor = m.caminho.replace('/', "\\")));
            }
        }
        conferir_inventario(&motor, Ok(modulos), crate::idioma::t("instalador.lista_modulos_motor"), &format!("{MOTOR}/"))?;
    }
    conferir_inventario(&motor, lista, &format!("{MOTOR}\\{INVENTARIO}"), &format!("{MOTOR}/"))?;
    conferir_inventario(origem, crate::resumo::ler_inventario(&inventario_raiz(origem)), crate::idioma::t("instalador.inventario_avisos_dentro_programa"),
        "")
}

/// Copia o programa de `origem` (a pasta do zip extraído) para `pasta`. Sem atalhos nem registro (os testes usam).
fn copiar_programa(exe: &Path, origem: &Path, pasta: &Path) -> Result<(u64, bool), String> {
    conferir_origem(origem)?;
    let motor = origem.join(MOTOR);
    std::fs::create_dir_all(pasta).map_err(|e| diz!("instalador.nao_consegui_criar", valor = pasta.display(), valor2 = motivo_da_troca(&e)))?;
    let mut itens = vec![(motor, pasta.join(MOTOR))];
    if origem.join(LICENCAS).is_dir() { itens.push((origem.join(LICENCAS), pasta.join(LICENCAS))); }
    for nome in TEXTOS {
        if origem.join(nome).is_file() { itens.push((origem.join(nome), pasta.join(nome))); }
    }
    // A ordem da cópia é independente da ativação. Veja ordem_da_troca.
    itens.push((exe.to_path_buf(), pasta.join(EXE)));
    trocar_conjunto(&itens)
}

/// A instalação que não terminou. `parcial`: o programa novo já está no lugar e abre, mas falta um atalho ou o cadastro.
#[derive(Debug)]
pub struct Falha { texto: String, parcial: Option<PathBuf> }
impl From<String> for Falha { fn from(texto: String) -> Self { Falha { texto, parcial: None } } }
impl From<&str> for Falha { fn from(texto: &str) -> Self { texto.to_string().into() } }

/// Onde a instalação mexe. Os testes trocam por pastas e chave deles.
struct Lugares { pasta: PathBuf, menu: PathBuf, area: Option<PathBuf>, chave: String }

pub fn instalar(silencio: bool) -> Result<Feito, Falha> {
    let pasta = pasta().ok_or(crate::idioma::t("instalador.pasta_conta_localappdata_encontrada"))?;
    let eu = std::env::current_exe().map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Ler))?;
    if mesma_pasta(eu.parent(), &pasta) { return Err(crate::idioma::t("instalador.copia_instalada").into()); }
    let origem = eu.parent().ok_or(crate::idioma::t("instalador.pasta_instalador_encontrada"))?.to_path_buf();
    let menu = menu_iniciar().ok_or(crate::idioma::t("instalador.pasta_menu_iniciar_encontrada"))?;
    conferir_cadastro(CHAVE)?;
    esperar_fechado(&pasta, silencio)?;
    instalar_em(&eu, &origem, &Lugares { pasta, menu, area: area_de_trabalho(), chave: CHAVE.into() })
}

/// Confere o que pode impedir a instalação, troca os arquivos e só então cria os atalhos e o cadastro. Uma falha antes da
/// troca não muda nada; depois dela, as outras etapas seguem e a mensagem diz o que faltou e como completar.
fn instalar_em(eu: &Path, origem: &Path, l: &Lugares) -> Result<Feito, Falha> {
    conferir_cadastro(&l.chave)?;
    let destino = l.pasta.join(EXE);
    let (total, primeira) = copiar_programa(eu, origem, &l.pasta)?;
    unsafe { CoInitializeEx(std::ptr::null(), 0x2) };
    let mut faltou: Vec<String> = Vec::new();
    // um atalho com o mesmo nome que aponta para outra cópia fica como está
    let livre = |a: &Path| !a.exists() || atalho_nosso(a, &l.pasta);
    let mut criar = |nome: &str, args: &str, descricao: &str, icone: Option<&Path>| {
        let a = l.menu.join(nome);
        if livre(&a) { if let Err(motivo) = atalho(&a, &destino, args, descricao, icone) { faltou.push(diz!("instalador.atalho", nome = nome, motivo = motivo)); } }
    };
    criar(ATALHO, "", crate::idioma::t("instalador.memoria_calculo_livre"), None);
    criar(ATALHO_DESINSTALAR, "--desinstalar", crate::idioma::t("instalador.tira_programa_memoriais_ficam"), Some(&destino));
    // na Área de Trabalho: só na primeira instalação e só se não houver um atalho com esse nome (numa atualização, a
    // pessoa pode ter apagado o dela de propósito)
    if let Some(m) = l.area.as_ref().filter(|m| primeira && !m.join(ATALHO).exists()) {
        let _ = atalho(&m.join(ATALHO), &destino, "", crate::idioma::t("instalador.memoria_calculo_livre"), None);
    }
    if let Err(motivo) = registrar_em(&l.chave, &destino, &l.pasta, (total / 1024) as u32) {
        faltou.push(diz!("instalador.cadastro_aplicativos_instalados", motivo = motivo));
    }
    if faltou.is_empty() { return Ok(Feito { exe: destino }); }
    Err(Falha { texto: diz!("instalador.mc_livre_abre_normalmente_mas", valor = env!("CARGO_PKG_VERSION"),
        valor2 = l.pasta.display(), valor3 = faltou.join(crate::idioma::t("instalador.e_entre_itens"))),
        parcial: Some(destino) })
}

/// A cópia que desinstala trabalha na pasta temporária. O atalho abre o programa com a pasta instalada como pasta de trabalho; a cópia herdava essa pasta, e o Windows não apaga a pasta de trabalho de
/// um programa aberto: ela ficava lá, vazia.
fn comando_da_copia(copia: PathBuf, args: &[&str]) -> std::process::Command {
    let mut c = std::process::Command::new(&copia);
    c.args(args).current_dir(std::env::temp_dir());
    c
}

/// Tira a pasta instalada só se ficou vazia (remove_dir recusa a que tem algo dentro). O exe que pediu a desinstalação pode ainda estar terminando, com ela como pasta de trabalho: tenta por uns segundos.
fn tirar_pasta_vazia(pasta: &Path, prazo: Duration) {
    let limite = Instant::now() + prazo;
    while std::fs::remove_dir(pasta).is_err() && std::fs::read_dir(pasta).is_ok_and(|mut d| d.next().is_none()) && Instant::now() < limite {
        std::thread::sleep(Duration::from_millis(100));
    }
}

// O exe instalado não apaga a si mesmo aberto: a desinstalação roda de uma cópia na pasta temporária.
fn desinstalar_pela_copia(silencio: bool) -> i32 {
    if !silencio && perguntar(crate::idioma::t("instalador.tirar_mc_livre_deste_computador"),
        0x4 | 0x20) != 6 { return 0; }
    // em silêncio, a cópia já não tem como contar que o programa estava aberto: quem automatiza recebia 0 e nada saía. A espera
    // é feita aqui, e o código de saída diz a verdade
    if silencio {
        if let Some(p) = pasta() {
            if let Err(texto) = esperar_fechado(&p, true) { anotar_falha(&std::env::temp_dir(), &diz!("instalador.nao_consegui_desinstalar_registro", texto = texto)); return 1; }
        }
    }
    let r = (|| -> Result<(), String> {
        let copia = std::env::temp_dir().join(nome_da_copia(std::process::id()));
        copiar_para_desinstalar(&std::env::current_exe().map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Ler))?, &copia)
            .map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Gravar))?;
        let mut args = vec!["--desinstalar-agora"];
        if silencio { args.push("/S"); }
        // sem esperar: este exe roda de dentro da pasta instalada, e a cópia espera ele sair para apagar a pasta
        comando_da_copia(copia, &args).spawn().map(|_| ()).map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Outra))
    })();
    match r {
        Ok(()) => 0,
        Err(e) => { if !silencio { avisar_erro(&diz!("instalador.nao_consegui_desinstalar", valor = crate::erro_sistema::sem_detalhe(&e))); } 1 }
    }
}

/// Apaga só o que a instalação pôs (o exe, a pasta do motor e os textos); o que mais houver na pasta fica. O exe vai
/// primeiro: se ele não sai, nada mudou, e é um erro. Depois dele não há volta: o que estiver preso (um texto aberto em
/// outro programa) fica, o resto sai, e a lista do que ficou é devolvida.
fn apagar_programa(pasta: &Path) -> Result<Vec<PathBuf>, String> {
    let limite = Instant::now() + Duration::from_secs(10);
    let tirar = |p: PathBuf| -> bool {
        while p.exists() {
            let r = if p.is_dir() { std::fs::remove_dir_all(&p) } else { std::fs::remove_file(&p) };
            if r.is_ok() { break; }
            if Instant::now() > limite { return false; }
            std::thread::sleep(Duration::from_millis(300));
        }
        true
    };
    if !tirar(pasta.join(EXE)) {
        return Err(diz!("instalador.nao_consegui_apagar_mc_livre", valor = pasta.join(EXE).display()));
    }
    let familia = |n: &str| ["", ".novo", ".velho", ".reserva"].map(|fim| format!("{n}{fim}"));
    let nomes = [EXE].iter().chain(TEXTOS.iter()).chain([MOTOR, LICENCAS].iter()).flat_map(|n| familia(n))
        .chain(["MCLivre.new".to_string(), TROCA_EM_CURSO.to_string()]);
    let ficou = nomes.map(|n| pasta.join(n)).filter(|p| !tirar(p.clone())).collect();
    tirar_pasta_vazia(pasta, Duration::from_secs(3));
    Ok(ficou)
}

/// O que dizer no fim da desinstalação.
fn resumo_da_saida(ficou: &[PathBuf]) -> String {
    let base = crate::idioma::t("instalador.mc_livre_tirado_deste_computador");
    if ficou.is_empty() { return base.into(); }
    let lista: Vec<String> = ficou.iter().map(|p| p.display().to_string()).collect();
    diz!("instalador.nao_so_consegui_apagar_aberto", base = base, valor = lista.join("\n"))
}

fn desinstalar(silencio: bool) -> Result<Vec<PathBuf>, String> {
    let pasta = pasta().ok_or(crate::idioma::t("instalador.pasta_conta_localappdata_encontrada"))?;
    let menu = menu_iniciar().ok_or(crate::idioma::t("instalador.pasta_menu_iniciar_encontrada"))?;
    esperar_fechado(&pasta, silencio)?;
    desinstalar_em(&Lugares { pasta, menu, area: area_de_trabalho(), chave: CHAVE.into() })
}

fn desinstalar_em(l: &Lugares) -> Result<Vec<PathBuf>, String> {
    unsafe { CoInitializeEx(std::ptr::null(), 0x2) };
    // os atalhos se conferem antes de o programa sair (o alvo precisa existir para o Windows ler o atalho): só os que
    // apontam para a pasta instalada saem
    let nossos: Vec<PathBuf> = [Some(l.menu.join(ATALHO)), Some(l.menu.join(ATALHO_DESINSTALAR)),
        l.area.as_ref().map(|m| m.join(ATALHO))].into_iter().flatten().filter(|a| atalho_nosso(a, &l.pasta)).collect();
    let ficou = apagar_programa(&l.pasta)?;
    for lnk in nossos { let _ = std::fs::remove_file(lnk); }
    let r = unsafe { RegDeleteTreeW(HKCU, largo(&l.chave).as_ptr()) };
    if r != 0 && r != 2 && ler_texto(&l.chave, "DisplayName").is_some() { return Err(diz!("instalador.nao_windows_apagou_chave_desinstalacao", r = r)); }
    Ok(ficou)
}

/// O nome do exe pede a instalação? (o do zip: Instalar-MCLivre-<versão>.exe)
pub fn nome_de_instalador(nome: &str) -> bool { nome.to_lowercase().starts_with("instalar-mclivre") }

/// O código de saída e o texto: 1, nada mudou; 2, o programa está instalado, mas falta um atalho ou o cadastro.
fn resumo_da_falha(f: &Falha) -> (i32, String) {
    let texto = crate::erro_sistema::sem_detalhe(&f.texto);
    if f.parcial.is_some() { (2, diz!("instalador.instalacao_incompleta", texto = texto)) } else { (1, diz!("instalador.nao_consegui_instalar_mc_livre", texto = texto)) }
}

/// Em silêncio não há quem leia uma caixa de aviso: o motivo fica em MCLivre-instalacao.txt, na pasta temporária.
fn anotar_falha(pasta: &Path, texto: &str) { let _ = std::fs::write(pasta.join("MCLivre-instalacao.txt"), format!("{texto}\r\n")); }

/// Chamado no começo do main: devolve o código de saída quando a linha de comando é de instalação ou desinstalação.
pub fn pedido() -> Option<i32> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let tem = |a: &str| args.iter().any(|x| x.eq_ignore_ascii_case(a));
    let silencio = tem("/S");
    if tem("--desinstalar") { return Some(desinstalar_pela_copia(silencio)); }
    if tem("--desinstalar-agora") {
        let _ = std::env::set_current_dir(std::env::temp_dir()); // também se a cópia foi chamada de outro jeito
        let r = desinstalar(silencio);
        // depois do OK, a cópia temporária pede para ser apagada e termina na hora (o Windows não apaga um exe aberto)
        terminar_copia(match r {
            Ok(ficou) => {
                let texto = resumo_da_saida(&ficou);
                if !silencio { perguntar(&texto, if ficou.is_empty() { 0x40 } else { 0x30 }); }
                else if !ficou.is_empty() { anotar_falha(&std::env::temp_dir(), &texto); }
                0
            }
            Err(e) => { if !silencio { avisar_erro(&diz!("instalador.nao_consegui_desinstalar", valor = crate::erro_sistema::sem_detalhe(&e))); } 1 }
        });
    }
    let eu = std::env::current_exe().ok()?;
    let nome = eu.file_name()?.to_string_lossy().into_owned();
    if !tem("--instalar") && !nome_de_instalador(&nome) { return None; }
    if !silencio {
        let r = perguntar(&diz!("instalador.instalar_mc_livre_nesta_conta", valor = env!("CARGO_PKG_VERSION")), 0x3 | 0x20);
        if r == 7 { return None; }
        if r != 6 { return Some(0); }
    }
    match instalar(silencio) {
        Ok(f) => {
            if !silencio { let _ = std::process::Command::new(&f.exe).spawn(); }
            Some(0)
        }
        Err(e) => {
            let (codigo, texto) = resumo_da_falha(&e);
            if silencio { anotar_falha(&std::env::temp_dir(), &texto); } else { avisar_erro(&texto); }
            Some(codigo)
        }
    }
}

// segunda auditoria (achados 11 e 12): docs/RESPOSTA-REAUDITORIA-1.0.md
#[cfg(test)]
#[path = "instalador_reauditoria.rs"]
mod reauditoria;

#[cfg(test)]
mod testes {
    use super::*;

    struct Rascunho(PathBuf);
    impl Rascunho {
        fn novo(nome: &str) -> Self {
            let p = std::env::temp_dir().join(format!("mclivre-{nome}-{}", std::process::id()));
            let _ = std::fs::remove_dir_all(&p);
            std::fs::create_dir_all(&p).unwrap();
            Rascunho(p)
        }
    }
    impl Drop for Rascunho { fn drop(&mut self) { let _ = std::fs::remove_dir_all(&self.0); } }

    fn zip_extraido(r: &Path) -> PathBuf {
        let z = r.join("zip");
        std::fs::create_dir_all(z.join("mc-motor").join("python")).unwrap();
        std::fs::write(z.join("mc-motor").join("python").join("python.exe"), b"py").unwrap();
        std::fs::create_dir_all(z.join("mc-motor").join("codigo")).unwrap();
        std::fs::write(z.join("mc-motor").join("codigo").join("a.py"), b"novo").unwrap();
        std::fs::create_dir_all(z.join("mc-motor").join("codigo").join("mc_motor")).unwrap();
        std::fs::write(z.join("mc-motor").join("codigo").join("mc_motor").join("__init__.py"), b"novo").unwrap();
        // o mínimo que conferir_origem exige: pontos de entrada, dependências, ambiente do Python e avisos
        for rel in [r"codigo\mc_motor\__main__.py", r"codigo\mc_motor\cli.py", r"codigo\sympy\__init__.py", r"codigo\mpmath\__init__.py",
                    r"python\python313._pth", r"python\python313.zip"].iter().chain(MOTOR_AVISOS.iter()) {
            let p = z.join("mc-motor").join(rel);
            std::fs::create_dir_all(p.parent().unwrap()).unwrap();
            std::fs::write(p, b"novo").unwrap();
        }
        for a in AVISOS { std::fs::write(z.join(a), b"novo").unwrap(); }
        std::fs::write(z.join("Instalar-MCLivre-0.9.1.exe"), b"exe novo").unwrap();
        std::fs::write(z.join("LEIA-ME.txt"), b"leia").unwrap();
        std::fs::create_dir_all(z.join("licencas")).unwrap();
        std::fs::write(z.join("licencas").join("Python-LICENSE.txt"), b"psf").unwrap();
        inventariar_origem_de_teste(&z);
        z
    }

    // sobras no Temp: só as cópias do desinstalador saem, e só as antigas; o resto do Temp não é tocado
    /// Só para o teste de baixo: um processo parado por um instante, com a pasta de trabalho que lhe deram.
    #[test]
    #[ignore]
    fn fica_parado_um_instante() { std::thread::sleep(Duration::from_millis(1500)); }

    #[test]
    fn a_copia_nao_prende_a_pasta_instalada() {
        use std::os::windows::process::CommandExt;
        let r = Rascunho::novo("pasta-presa");
        let eu = std::env::current_exe().unwrap();
        let args = ["--ignored", "--exact", "instalador::testes::fica_parado_um_instante"];
        // a suspeita do relatório, provada: com a pasta de trabalho herdada, a pasta vazia não sai enquanto a cópia está aberta
        let presa = r.0.join("presa");
        std::fs::create_dir_all(&presa).unwrap();
        let mut velho = std::process::Command::new(&eu).args(args).current_dir(&presa).creation_flags(0x0800_0000).stdout(std::process::Stdio::null()).spawn().unwrap();
        std::thread::sleep(Duration::from_millis(300));
        assert!(std::fs::remove_dir(&presa).is_err());
        // pelo comando de agora, sai na hora
        let solta = r.0.join("solta");
        std::fs::create_dir_all(&solta).unwrap();
        let mut c = comando_da_copia(eu.clone(), &args);
        assert_eq!(c.get_current_dir(), Some(std::env::temp_dir().as_path()));
        let mut novo = c.creation_flags(0x0800_0000).stdout(std::process::Stdio::null()).spawn().unwrap();
        std::thread::sleep(Duration::from_millis(300));
        assert!(std::fs::remove_dir(&solta).is_ok());
        // quem ainda está terminando solta a pasta dentro do prazo
        tirar_pasta_vazia(&presa, Duration::from_secs(10));
        assert!(!presa.exists());
        let _ = (velho.wait(), novo.wait());
        // com algo dentro, fica, e não espera à toa
        let cheia = r.0.join("cheia");
        std::fs::create_dir_all(&cheia).unwrap();
        std::fs::write(cheia.join("minha folha.mcl"), "x").unwrap();
        let t = Instant::now();
        tirar_pasta_vazia(&cheia, Duration::from_secs(10));
        assert!(cheia.join("minha folha.mcl").exists() && t.elapsed() < Duration::from_secs(1));
    }

    #[test]
    fn copias_do_desinstalador_no_temp_saem_pelo_nome() {
        let r = Rascunho::novo("sobras");
        for f in ["MCLivre-desinstalar-123.exe", "mclivre-desinstalar-9.EXE", "MCLivre.exe", "MCLivre-desinstalar-1.txt",
                  "outro.exe"] {
            std::fs::write(r.0.join(f), b"x").unwrap();
        }
        std::fs::create_dir_all(r.0.join("MCLivre-desinstalar-pasta.exe")).unwrap();
        assert_eq!(limpar_sobras_em(&r.0, Duration::from_secs(3600)), 0, "recentes ficam (desinstalação em andamento)");
        assert_eq!(limpar_sobras_em(&r.0, Duration::ZERO), 2);
        let mut ficou: Vec<String> = std::fs::read_dir(&r.0).unwrap().flatten()
            .map(|e| e.file_name().to_string_lossy().into_owned()).collect();
        ficou.sort();
        assert_eq!(ficou, ["MCLivre-desinstalar-1.txt", "MCLivre-desinstalar-pasta.exe", "MCLivre.exe", "outro.exe"]);
    }

    #[test]
    fn a_copia_que_desinstalou_termina_depois_do_ok() {
        // o caminho do --desinstalar-agora acaba em terminar_copia (nada volta para o main nem espera o Windows)
        let fonte = include_str!("instalador.rs");
        let trecho = &fonte[fonte.find("if tem(\"--desinstalar-agora\")").unwrap()..];
        let trecho = &trecho[..trecho.find("let eu = std::env::current_exe()").unwrap()];
        assert!(trecho.contains("terminar_copia(match r"), "{trecho}");
        assert!(!trecho.contains("return Some(match r"), "{trecho}");
    }

    // a cópia do desinstalador não abre processo nenhum para se apagar: nada de cmd escondido com ping e del (o
    // antivírus desconfia), nada de spawn no fim; ela pede ao Windows para apagar no reinício e termina, e a limpeza
    // na abertura seguinte é a reserva (como no Tarja Livre)
    #[test]
    fn a_copia_do_desinstalador_nao_abre_processo_para_se_apagar() {
        let fonte = include_str!("instalador.rs");
        let codigo = &fonte[..fonte.find("#[cfg(test)]\n#[path").unwrap()];
        for proibido in ["cmd", "ComSpec", "ping", "del /f", "raw_arg", "DETACHED"] {
            assert!(!codigo.to_lowercase().contains(&proibido.to_lowercase()), "o código do programa tem {proibido:?}");
        }
        let fim = &codigo[codigo.find("fn terminar_copia").unwrap()..];
        let fim = &fim[..fim.find("\n}\n").unwrap()];
        assert!(!fim.contains("Command") && !fim.contains("spawn"), "{fim}");
        assert!(fim.contains("marcar_para_apagar(&eu)"), "{fim}");
        let marcar = &codigo[codigo.find("fn marcar_para_apagar").unwrap()..];
        let marcar = &marcar[..marcar.find("\n}\n").unwrap()];
        assert!(marcar.contains("MoveFileExW") && marcar.contains("0x4") && !marcar.contains("Command"), "{marcar}");
    }

    #[test]
    fn so_a_nossa_copia_e_marcada_para_apagar() {
        let r = Rascunho::novo("marcar");
        for nome in ["MCLivre.exe", "outro.exe", "MCLivre-desinstalar-1.txt"] {
            let p = r.0.join(nome);
            std::fs::write(&p, b"x").unwrap();
            assert!(!marcar_para_apagar(&p), "{nome}");
            assert!(p.is_file(), "{nome} fica");
        }
    }

    #[test]
    fn nome_do_zip_pede_a_instalacao() {
        assert!(nome_de_instalador("Instalar-MCLivre-0.9.1.exe"));
        assert!(nome_de_instalador("instalar-mclivre-1.0.0 (1).exe"));
        assert!(!nome_de_instalador("MCLivre.exe"));
    }

    // copia o exe (com o nome do programa), o motor inteiro e os textos; o motor velho e um arquivo antigo dele saem
    #[test]
    fn copia_exe_motor_e_textos_trocando_o_motor_velho() {
        let r = Rascunho::novo("inst");
        let z = zip_extraido(&r.0);
        let destino = r.0.join("instalado");
        std::fs::create_dir_all(destino.join("mc-motor").join("codigo")).unwrap();
        std::fs::write(destino.join("mc-motor").join("codigo").join("velho.py"), b"velho").unwrap();
        std::fs::write(destino.join("meu-memorial.mcl"), b"do usuario").unwrap();
        copiar_programa(&z.join("Instalar-MCLivre-0.9.1.exe"), &z, &destino).unwrap();
        assert_eq!(std::fs::read(destino.join("MCLivre.exe")).unwrap(), b"exe novo");
        assert_eq!(std::fs::read(destino.join("mc-motor").join("codigo").join("a.py")).unwrap(), b"novo");
        assert!(!destino.join("mc-motor").join("codigo").join("velho.py").exists(), "o motor velho sai inteiro");
        assert!(destino.join("LEIA-ME.txt").is_file() && destino.join("licencas").join("Python-LICENSE.txt").is_file());
        assert!(!destino.join("mc-motor.novo").exists() && !destino.join("mc-motor.velho").exists());
        // desinstalar apaga só o que pôs: o memorial do usuário fica (a pasta também, por causa dele)
        apagar_programa(&destino).unwrap();
        assert!(!destino.join("MCLivre.exe").exists() && !destino.join("mc-motor").exists() && !destino.join("licencas").exists());
        assert!(destino.join("meu-memorial.mcl").is_file());
    }

    #[test]
    fn troca_rc4_so_repete_recusas_de_acesso_e_trava() {
        for codigo in [5, 32, 33, 2, 3, 19, 112, 183, 225, 1224] {
            let mut vezes = 0;
            let r = repetir_renomeacao(|| {
                vezes += 1;
                if vezes == 1 { Err(std::io::Error::from_raw_os_error(codigo)) } else { Ok(()) }
            });
            if matches!(codigo, 5 | 32 | 33) {
                assert!(r.is_ok() && vezes == 2, "código {codigo}, {vezes} tentativa(s)");
            } else {
                assert_eq!(r.unwrap_err().raw_os_error(), Some(codigo));
                assert_eq!(vezes, 1, "código {codigo}");
            }
        }
    }

    #[test]
    fn troca_rc4_recusa_persistente_tem_limite_e_orientacao() {
        let mut vezes = 0;
        let e = repetir_renomeacao(|| {
            vezes += 1;
            assert!(vezes <= 6);
            Err(std::io::Error::from_raw_os_error(5))
        }).unwrap_err();
        assert_eq!(e.raw_os_error(), Some(5));
        assert_eq!(vezes, 6);
        let texto = motivo_da_troca(&e);
        assert!(texto.contains("Feche o MC Livre") && texto.contains("arquivos abertos")
            && texto.contains("tente de novo") && !texto.contains("permite gravar"), "{texto}");
    }

    #[test]
    fn troca_rc4_trava_breve_na_ida_e_na_retomada() {
        let r = Rascunho::novo("trava-breve");
        let ativo = r.0.join(EXE);
        let velho = ao_lado(&ativo, "velho");
        let itens = [(r.0.join("origem"), ativo.clone())];
        std::fs::write(&ativo, b"antes").unwrap();
        for ida in [true, false] {
            let trava = prender(if ida { &ativo } else { &velho });
            let soltar = std::thread::spawn(move || {
                std::thread::sleep(Duration::from_millis(80));
                drop(trava);
            });
            let resultado = if ida {
                renomear(&ativo, &velho, 0).map_err(|e| e.to_string())
            } else {
                retomar_troca_interrompida(&itens)
            };
            soltar.join().unwrap();
            resultado.unwrap();
        }
        assert_eq!(std::fs::read(&ativo).unwrap(), b"antes");
        assert!(!velho.exists());
    }

    #[test]
    fn troca_rc4_primeira_instalacao_nao_promete_versao_anterior() {
        let r = Rascunho::novo("primeira-troca");
        let z = zip_extraido(&r.0);
        let destino = r.0.join("instalado");
        FALHAR_NA_TROCA.with(|f| f.set(Some(1)));
        let resultado = copiar_programa(&z.join("Instalar-MCLivre-0.9.1.exe"), &z, &destino);
        FALHAR_NA_TROCA.with(|f| f.set(None));
        let e = resultado.unwrap_err();
        assert!(e.contains("não consegui instalar") && e.contains(&destino.display().to_string()) && !e.contains("versão de antes"), "{e}");
        assert_eq!(std::fs::read_dir(&destino).unwrap().count(), 0);
    }

    // auditoria 19: uma troca que falha no meio (o exe, o último passo; ou a pasta de licenças) devolve o conjunto
    // velho inteiro (passo 1: licencas; 3: LICENSE; 5: o exe), sem sobras ".novo" nem ".velho"
    #[test]
    fn troca_que_falha_no_meio_volta_o_conjunto_velho() {
        for passo in [1usize, 3, 5] {
            let r = Rascunho::novo(&format!("falha-{passo}"));
            let z = zip_extraido(&r.0);
            std::fs::write(z.join("LICENSE"), b"mit novo").unwrap();
            inventariar_origem_de_teste(&z);
            let destino = r.0.join("instalado");
            std::fs::create_dir_all(destino.join("mc-motor").join("codigo")).unwrap();
            std::fs::write(destino.join("mc-motor").join("codigo").join("velho.py"), b"velho").unwrap();
            std::fs::create_dir_all(destino.join("licencas")).unwrap();
            std::fs::write(destino.join("licencas").join("Python-LICENSE.txt"), b"psf velho").unwrap();
            std::fs::write(destino.join("LICENSE"), b"mit velho").unwrap();
            std::fs::write(destino.join("MCLivre.exe"), b"exe velho").unwrap();
            FALHAR_NA_TROCA.with(|f| f.set(Some(passo)));
            let e = copiar_programa(&z.join("Instalar-MCLivre-0.9.1.exe"), &z, &destino).unwrap_err();
            FALHAR_NA_TROCA.with(|f| f.set(None));
            assert!(e.contains("voltou à versão de antes"), "{e}");
            assert_eq!(std::fs::read(destino.join("MCLivre.exe")).unwrap(), b"exe velho", "passo {passo}");
            assert_eq!(std::fs::read(destino.join("LICENSE")).unwrap(), b"mit velho", "passo {passo}");
            assert_eq!(std::fs::read(destino.join("licencas").join("Python-LICENSE.txt")).unwrap(), b"psf velho");
            assert!(destino.join("mc-motor").join("codigo").join("velho.py").is_file(), "passo {passo}");
            assert!(!destino.join("mc-motor").join("codigo").join("a.py").exists(), "passo {passo}");
            assert!(!destino.join("LEIA-ME.txt").exists(), "o texto que não existia some de novo (passo {passo})");
            let sobras: Vec<String> = std::fs::read_dir(&destino).unwrap().flatten()
                .map(|e| e.file_name().to_string_lossy().into_owned())
                .filter(|n| n.ends_with(".novo") || n.ends_with(".velho")).collect();
            assert!(sobras.is_empty(), "passo {passo}: {sobras:?}");
            // e a seguinte, sem falha, troca tudo
            copiar_programa(&z.join("Instalar-MCLivre-0.9.1.exe"), &z, &destino).unwrap();
            assert_eq!(std::fs::read(destino.join("MCLivre.exe")).unwrap(), b"exe novo");
            assert_eq!(std::fs::read(destino.join("LICENSE")).unwrap(), b"mit novo");
        }
    }

    #[test]
    fn copia_que_falha_nao_toca_no_instalado() {
        let r = Rascunho::novo("copia-falha");
        let z = zip_extraido(&r.0);
        let destino = r.0.join("instalado");
        std::fs::create_dir_all(&destino).unwrap();
        std::fs::write(destino.join("MCLivre.exe"), b"exe velho").unwrap();
        // o exe "do zip" não existe: a cópia do último item falha antes de qualquer troca
        let e = copiar_programa(&z.join("nao-existe.exe"), &z, &destino).unwrap_err();
        assert!(e.contains("não mudou"), "{e}");
        assert_eq!(std::fs::read(destino.join("MCLivre.exe")).unwrap(), b"exe velho");
        assert!(!destino.join("mc-motor").exists() && !destino.join("mc-motor.novo").exists());
    }

    #[test]
    fn sem_o_motor_ao_lado_nada_e_copiado() {
        let r = Rascunho::novo("sem-motor");
        let z = zip_extraido(&r.0);
        std::fs::remove_dir_all(z.join("mc-motor")).unwrap();
        let destino = r.0.join("instalado");
        let e = copiar_programa(&z.join("Instalar-MCLivre-0.9.1.exe"), &z, &destino).unwrap_err();
        assert!(e.contains("extraia o zip"), "{e}");
        assert!(!destino.join("MCLivre.exe").exists());
    }

    // o atalho com o mesmo nome que aponta para outra cópia não é nosso: não se troca nem se apaga
    #[test]
    fn atalho_de_outra_copia_nao_e_nosso() {
        let r = Rascunho::novo("atalho");
        unsafe { CoInitializeEx(std::ptr::null(), 0x2) };
        let (nossa, outra) = (r.0.join("instalado"), r.0.join("portatil"));
        for p in [&nossa, &outra] { std::fs::create_dir_all(p).unwrap(); std::fs::write(p.join(EXE), b"x").unwrap(); }
        let lnk = r.0.join("MC Livre.lnk");
        atalho(&lnk, &outra.join(EXE), "", "teste", None).unwrap();
        assert_eq!(alvo_do_atalho(&lnk).map(|a| chave_da_pasta(&a)), Some(chave_da_pasta(&outra.join(EXE))));
        assert!(!atalho_nosso(&lnk, &nossa));
        atalho(&lnk, &nossa.join(EXE), "", "teste", None).unwrap();
        assert!(atalho_nosso(&lnk, &nossa));
        assert!(!atalho_nosso(&r.0.join("nao-existe.lnk"), &nossa));
    }

    /// O nome curto que o Windows deu à pasta; None no disco que não os cria.
    fn curto(p: &Path) -> Option<PathBuf> {
        #[link(name = "kernel32")]
        extern "system" { fn GetShortPathNameW(longo: *const u16, curto: *mut u16, tam: u32) -> u32; }
        let mut buf = [0u16; 1024];
        let n = unsafe { GetShortPathNameW(largo_p(p).as_ptr(), buf.as_mut_ptr(), 1024) } as usize;
        let c = PathBuf::from(String::from_utf16_lossy(&buf[..n]));
        (n > 0 && c.display().to_string().contains('~')).then_some(c)
    }

    // a pasta que chega no nome curto do Windows é a mesma do nome comprido: o atalho é nosso e o programa aberto aparece
    #[test]
    fn a_pasta_no_nome_curto_e_a_mesma() {
        let r = Rascunho::novo("nome bem comprido");
        unsafe { CoInitializeEx(std::ptr::null(), 0x2) };
        let nossa = r.0.join("pasta instalada comprida");
        std::fs::create_dir_all(&nossa).unwrap();
        std::fs::copy(PathBuf::from(std::env::var_os("SystemRoot").unwrap()).join("System32").join("PING.EXE"), nossa.join(EXE)).unwrap();
        let Some(breve) = curto(&nossa) else { eprintln!("disco sem nomes curtos: nada a provar"); return };
        assert!(mesma_pasta(Some(&breve), &nossa) && mesma_pasta(Some(&nossa), &breve));
        assert!(!mesma_pasta(Some(&r.0), &breve) && !mesma_pasta(None, &breve));
        let lnk = r.0.join("MC Livre.lnk");
        for (alvo, pasta) in [(&nossa, &breve), (&breve, &nossa)] {
            atalho(&lnk, &alvo.join(EXE), "", "teste", None).unwrap();
            assert!(atalho_nosso(&lnk, pasta), "{} em {}", alvo.display(), pasta.display());
        }
        // o que ainda não existe se compara pelo que já existe acima dele
        assert_eq!(chave_da_pasta(&breve.join("nova").join("a")), chave_da_pasta(&nossa.join("nova").join("a")));
        use std::os::windows::process::CommandExt;
        let mut aberto = std::process::Command::new(nossa.join(EXE)).args(["-n", "20", "127.0.0.1"]).creation_flags(0x0800_0000)
            .stdout(std::process::Stdio::null()).spawn().unwrap();
        let (pelo_curto, pelo_longo) = (abertos_em(&breve), abertos_em(&nossa));
        let _ = aberto.kill();
        let _ = aberto.wait();
        assert_eq!((pelo_curto, pelo_longo), (vec![aberto.id()], vec![aberto.id()]));
    }

    // em silêncio, com o programa aberto: espera o prazo e recusa; com ele fechado, segue na hora
    #[test]
    fn em_silencio_o_programa_aberto_e_recusa_e_nao_sucesso() {
        let r = Rascunho::novo("silencio");
        let exe = r.0.join(EXE);
        std::fs::copy(PathBuf::from(std::env::var_os("SystemRoot").unwrap()).join("System32").join("PING.EXE"), &exe).unwrap();
        assert!(esperar_fechado_ate(&r.0, true, Duration::from_millis(100)).is_ok());
        use std::os::windows::process::CommandExt;
        let mut aberto = std::process::Command::new(&exe).args(["-n", "20", "127.0.0.1"]).creation_flags(0x0800_0000)
            .stdout(std::process::Stdio::null()).spawn().unwrap();
        let recusa = esperar_fechado_ate(&r.0, true, Duration::from_millis(400));
        let _ = aberto.kill();
        let _ = aberto.wait();
        assert!(recusa.unwrap_err().contains("está aberto; nada foi mudado"));
        // a espera vem antes de a cópia nascer, e a caixa cita o nome do botão do Windows
        let fonte = include_str!("instalador.rs");
        let f = &fonte[fonte.find("fn desinstalar_pela_copia").unwrap()..];
        assert!(f.find("esperar_fechado(&p, true)").unwrap() < f.find("copiar_para_desinstalar(").unwrap());
        assert!(fonte[..fonte.find("mod testes {").unwrap()].contains("instalado_aberto_salve\"), 0x5"));
        assert!(crate::idioma::em_portugues("instalador.mc_livre_instalado_aberto_salve").ends_with("Repetir."));
    }

    // num ramo de teste do registro da conta (fora do Uninstall), apagado no fim
    #[test]
    fn registra_a_desinstalacao_com_a_versao() {
        let sub = format!(r"Software\MCLivre-teste-{}", std::process::id());
        let exe = PathBuf::from(r"C:\Programa de teste\MCLivre.exe");
        registrar_em(&sub, &exe, exe.parent().unwrap(), 123).unwrap();
        let (nome, versao, des) = (ler_texto(&sub, "DisplayName"), ler_texto(&sub, "DisplayVersion"), ler_texto(&sub, "UninstallString"));
        unsafe { RegDeleteTreeW(HKCU, largo(&sub).as_ptr()) };
        assert_eq!(nome.as_deref(), Some("MC Livre"));
        assert_eq!(versao.as_deref(), Some(env!("CARGO_PKG_VERSION")));
        assert_eq!(des.as_deref(), Some(r#""C:\Programa de teste\MCLivre.exe" --desinstalar"#));
    }

    fn lugares(r: &Path, chave: &str) -> Lugares {
        for d in ["menu", "area"] { std::fs::create_dir_all(r.join(d)).unwrap(); }
        Lugares { pasta: r.join("instalado"), menu: r.join("menu"), area: Some(r.join("area")), chave: chave.into() }
    }

    #[test]
    fn sem_cadastro_a_versao_de_antes_fica_inteira_e_o_codigo_do_windows_aparece() {
        let r = Rascunho::novo("sem-cadastro");
        let origem = zip_extraido(&r.0);
        // um nome de chave com mais de 255 letras é recusado pelo Windows, como o registro só de leitura da sessão 0
        let l = lugares(&r.0, &format!(r"Software\{}", "x".repeat(300)));
        std::fs::create_dir_all(l.pasta.join(MOTOR)).unwrap();
        std::fs::write(l.pasta.join(EXE), "versao de antes").unwrap();
        let f = instalar_em(&origem.join("Instalar-MCLivre-0.9.1.exe"), &origem, &l).err().expect("tem de recusar");
        assert!(f.parcial.is_none() && f.texto.contains("código ") && f.texto.contains("Nada foi instalado"), "{}", f.texto);
        assert_eq!(resumo_da_falha(&f).0, 1);
        assert_eq!(std::fs::read_to_string(l.pasta.join(EXE)).unwrap(), "versao de antes");
        assert_eq!(std::fs::read_dir(&l.menu).unwrap().count(), 0);
        assert!(!l.pasta.join("MCLivre.exe.novo").exists());
        anotar_falha(&r.0, &resumo_da_falha(&f).1);
        assert!(std::fs::read_to_string(r.0.join("MCLivre-instalacao.txt")).unwrap().contains("código "));
    }

    #[test]
    fn instalacao_inteira_cadastra_e_nao_deixa_chave_de_prova() {
        let r = Rascunho::novo("inteira");
        let origem = zip_extraido(&r.0);
        let sub = format!(r"Software\MCLivre-teste-inteira-{}", std::process::id());
        let l = lugares(&r.0, &sub);
        let f = instalar_em(&origem.join("Instalar-MCLivre-0.9.1.exe"), &origem, &l);
        let lido = ler_texto(&sub, "InstallLocation");
        unsafe { RegDeleteTreeW(HKCU, largo(&sub).as_ptr()) };
        assert!(f.is_ok(), "{:?}", f.err());
        assert_eq!(lido, Some(l.pasta.display().to_string()));
        assert!(l.menu.join(ATALHO).exists() && l.menu.join(ATALHO_DESINSTALAR).exists());
        let mut chave = 0isize;
        let prova = format!("{sub}.prova-{}", std::process::id());
        assert_eq!(unsafe { RegOpenKeyExW(HKCU, largo(&prova).as_ptr(), 0, 0x20019, &mut chave) }, 2, "a chave de prova ficou");
    }

    #[test]
    fn falha_depois_da_troca_diz_que_ficou_incompleta() {
        let r = Rascunho::novo("incompleta");
        let origem = zip_extraido(&r.0);
        let sub = format!(r"Software\MCLivre-teste-incompleta-{}", std::process::id());
        let mut l = lugares(&r.0, &sub);
        l.menu = r.0.join("menu-que-nao-existe"); // o atalho não tem onde ser gravado
        let f = instalar_em(&origem.join("Instalar-MCLivre-0.9.1.exe"), &origem, &l).err().expect("incompleta");
        let nome = ler_texto(&sub, "DisplayName");
        unsafe { RegDeleteTreeW(HKCU, largo(&sub).as_ptr()) };
        assert_eq!(resumo_da_falha(&f).0, 2, "{}", f.texto);
        assert!(f.parcial.as_ref().is_some_and(|p| p.exists()));
        assert!(f.texto.contains("rode este instalador de novo") && f.texto.contains(ATALHO), "{}", f.texto);
        assert_eq!(nome.as_deref(), Some("MC Livre"), "as outras etapas seguem");
    }

    /// Um arquivo aberto em outro programa sem compartilhar: a trava de verdade do Windows.
    fn prender(p: &Path) -> std::fs::File {
        use std::os::windows::fs::OpenOptionsExt;
        std::fs::OpenOptions::new().read(true).share_mode(0).open(p).unwrap()
    }
    const AUXILIARES: [&str; 3] = ["LEIA-ME.txt", r"licencas\THIRD-PARTY-NOTICES-JANELA.md", r"mc-motor\codigo\mc_motor\cli.py"];

    /// Instala de verdade numa pasta e numa chave de teste.
    fn instalado_para_teste(nome: &str) -> (Rascunho, PathBuf, Lugares) {
        let r = Rascunho::novo(nome);
        let origem = zip_extraido(&r.0);
        for rel in [r"licencas\THIRD-PARTY-NOTICES-JANELA.md", "LEIA-ME.txt"] {
            std::fs::create_dir_all(origem.join(rel).parent().unwrap()).unwrap();
            std::fs::write(origem.join(rel), "texto").unwrap();
        }
        inventariar_origem_de_teste(&origem);
        let l = lugares(&r.0, &format!(r"Software\MCLivre-teste-{nome}-{}", std::process::id()));
        instalar_em(&origem.join("Instalar-MCLivre-0.9.1.exe"), &origem, &l).unwrap();
        (r, origem, l)
    }

    #[test]
    fn atualizar_com_um_texto_preso_volta_inteiro_e_depois_completa() {
        for (i, rel) in AUXILIARES.iter().enumerate() {
            let (_r, origem, l) = instalado_para_teste(&format!("preso-troca-{i}"));
            let exe = origem.join("Instalar-MCLivre-0.9.1.exe");
            std::fs::write(&exe, "programa novo").unwrap();
            let antes = std::fs::read(l.pasta.join(EXE)).unwrap();
            let trava = prender(&l.pasta.join(rel));
            let f = instalar_em(&exe, &origem, &l).err().expect("um arquivo preso não pode dar a instalação por feita");
            let (cadastro, ativo) = (ler_texto(&l.chave, "DisplayName"), std::fs::read(l.pasta.join(EXE)).unwrap());
            drop(trava);
            let depois = instalar_em(&exe, &origem, &l);
            unsafe { RegDeleteTreeW(HKCU, largo(&l.chave).as_ptr()) };
            assert!(f.parcial.is_none() && f.texto.contains("voltou à versão de antes"), "{rel}: {}", f.texto);
            assert_eq!(ativo, antes, "{rel}: o programa trocou sem o resto");
            assert_eq!(cadastro.as_deref(), Some("MC Livre"));
            assert!(atalho_nosso(&l.menu.join(ATALHO), &l.pasta), "{rel}: o atalho ficou morto");
            assert!(depois.is_ok() && std::fs::read(l.pasta.join(EXE)).unwrap() == b"programa novo", "{rel}: a segunda vez não completou");
        }
    }

    #[test]
    fn desinstalar_com_um_texto_preso_nao_deixa_atalho_morto() {
        for (i, rel) in AUXILIARES.iter().enumerate() {
            let (_r, _origem, l) = instalado_para_teste(&format!("preso-saida-{i}"));
            let trava = prender(&l.pasta.join(rel));
            let r = desinstalar_em(&l);
            let preso = l.pasta.join(rel).exists();
            drop(trava);
            let cadastro = ler_texto(&l.chave, "DisplayName");
            unsafe { RegDeleteTreeW(HKCU, largo(&l.chave).as_ptr()) };
            assert!(!l.pasta.join(EXE).exists(), "{rel}: o programa ficou");
            let atalhos: Vec<bool> = [l.menu.join(ATALHO), l.menu.join(ATALHO_DESINSTALAR), l.area.as_ref().unwrap().join(ATALHO)]
                .iter().map(|a| a.exists()).collect();
            assert_eq!((atalhos, cadastro), (vec![false; 3], None), "{rel}: o programa saiu e deixou atalho ou cadastro; {r:?}");
            // a mensagem diz o que ficou, e só isso ficou
            let ficou = r.unwrap();
            let item = l.pasta.join(rel.split('\\').next().unwrap());
            assert!(preso && ficou == [item.clone()], "{rel}: {ficou:?}");
            assert!(resumo_da_saida(&ficou).contains(&item.display().to_string()));
            assert_eq!(std::fs::read_dir(&l.pasta).unwrap().count(), 1, "{rel}: sobrou mais do que o arquivo preso");
        }
    }

    #[test]
    fn desinstalar_com_o_programa_preso_nao_muda_nada() {
        let (_r, _origem, l) = instalado_para_teste("preso-exe");
        let trava = prender(&l.pasta.join(EXE));
        let r = desinstalar_em(&l);
        drop(trava);
        let cadastro = ler_texto(&l.chave, "DisplayName");
        unsafe { RegDeleteTreeW(HKCU, largo(&l.chave).as_ptr()) };
        assert!(r.is_err_and(|e| e.contains("continua instalado")));
        assert_eq!(cadastro.as_deref(), Some("MC Livre"));
        assert!(l.menu.join(ATALHO).exists() && l.pasta.join("LEIA-ME.txt").exists() && l.pasta.join(MOTOR).is_dir());
    }

    #[test]
    fn desinstalar_sem_nada_preso_tira_tudo() {
        let (_r, _origem, l) = instalado_para_teste("saida-limpa");
        let r = desinstalar_em(&l);
        let cadastro = ler_texto(&l.chave, "DisplayName");
        unsafe { RegDeleteTreeW(HKCU, largo(&l.chave).as_ptr()) };
        assert_eq!((r, cadastro, l.pasta.exists()), (Ok(Vec::new()), None, false));
        assert_eq!(std::fs::read_dir(&l.menu).unwrap().count() + std::fs::read_dir(l.area.as_ref().unwrap()).unwrap().count(), 0);
    }
}
