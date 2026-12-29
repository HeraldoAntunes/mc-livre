// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O mc-motor como processo auxiliar da janela: aberto uma vez, fala por linhas JSON na
// entrada e na saída padrão (`mc-motor servir`), sem porta nem rede. O prazo de cada região e o da folha ficam no
// próprio motor (motor/mc_motor/prazo.py); a janela ainda espera cada resposta só até PRAZO_RESPOSTA: passou disso,
// o motor é encerrado e a próxima conta o abre de novo (auditoria, achado 14). Se o motor cair, idem.
// Cancelar (achado 14): `MotorDaJanela::cancelar` escreve {"cancelar": id} na entrada do motor sem esperar a trava da
// conta em andamento; o motor encerra o trabalhador e responde {"id", "cancelado": true}, e continua aberto.
// Sair (prova da rc.1 na VM, achado 2: o python.exe ficava vivo 8 s depois do X): ao fechar a janela, a entrada do motor
// fecha (o pedido de saída) e, se ele não sair em PRAZO_SAIR, o grupo de processos dele (Job do Windows, com os
// trabalhadores) é encerrado à força. O grupo também morre sozinho se a janela cair, porque fecha junto com ela.

use serde_json::{json, Value};
use std::io::{BufRead, BufReader, Write};
use std::path::PathBuf;
use std::process::{Child, ChildStdin, Command, Stdio};
use std::os::windows::io::AsRawHandle;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::mpsc::{self, Receiver, RecvTimeoutError};
use std::sync::{Arc, Mutex};
use std::time::Duration;

/// Quanto a janela espera uma resposta do motor: o prazo da folha inteira no motor (90 s) com folga para abrir o
/// Python e o SymPy e para arquivos grandes.
pub const PRAZO_RESPOSTA: Duration = Duration::from_secs(120);

/// Quanto a janela espera o motor sair sozinho depois do pedido de saída; passou disso, ele é encerrado à força.
pub const PRAZO_SAIR: Duration = Duration::from_secs(1);

#[link(name = "kernel32")]
extern "system" {
    fn CreateJobObjectW(seg: *const u8, nome: *const u16) -> isize;
    fn SetInformationJobObject(job: isize, classe: u32, info: *const u8, tam: u32) -> i32;
    fn AssignProcessToJobObject(job: isize, processo: isize) -> i32;
    fn TerminateJobObject(job: isize, codigo: u32) -> i32;
    fn TerminateProcess(processo: isize, codigo: u32) -> i32;
    fn WaitForSingleObject(h: isize, ms: u32) -> u32;
    fn DuplicateHandle(de: isize, h: isize, para: isize, saida: *mut isize, acesso: u32, herdar: i32, op: u32) -> i32;
    fn GetCurrentProcess() -> isize;
    fn CloseHandle(h: isize) -> i32;
}

#[repr(C)]
#[derive(Default)]
struct LimitesDoJob {
    // JOBOBJECT_EXTENDED_LIMIT_INFORMATION: só LimitFlags é usado (KILL_ON_JOB_CLOSE)
    tempo_processo: i64, tempo_job: i64, flags: u32, ws_min: usize, ws_max: usize, processos: u32, afinidade: usize,
    prioridade: u32, escalonamento: u32, io: [u64; 6], mem_processo: usize, mem_job: usize, pico_processo: usize,
    pico_job: usize,
}

/// O grupo de processos do motor (ele e os trabalhadores que ele abrir). Fechar o grupo encerra todos.
struct Grupo(isize);
impl Grupo {
    fn novo(filho: &Child) -> Option<Grupo> {
        unsafe {
            let h = CreateJobObjectW(std::ptr::null(), std::ptr::null());
            if h == 0 { return None; }
            let g = Grupo(h);
            let limites = LimitesDoJob { flags: 0x2000, ..Default::default() }; // JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            let ok = SetInformationJobObject(h, 9, &limites as *const _ as *const u8, std::mem::size_of::<LimitesDoJob>() as u32) != 0
                && AssignProcessToJobObject(h, filho.as_raw_handle() as isize) != 0;
            ok.then_some(g)
        }
    }
    fn encerrar(&self) { unsafe { TerminateJobObject(self.0, 1) }; }
}
impl Drop for Grupo { fn drop(&mut self) { unsafe { CloseHandle(self.0) }; } }

/// Um processo do Windows, para esperar e encerrar sem a trava da conta.
struct Processo(isize);
impl Processo {
    fn de(filho: &Child) -> Option<Processo> {
        let mut h = 0isize;
        let ok = unsafe { DuplicateHandle(GetCurrentProcess(), filho.as_raw_handle() as isize, GetCurrentProcess(), &mut h, 0, 0, 2) };
        (ok != 0).then_some(Processo(h)) // DUPLICATE_SAME_ACCESS
    }
    /// true se o processo saiu dentro do prazo
    fn esperar(&self, prazo: Duration) -> bool { unsafe { WaitForSingleObject(self.0, prazo.as_millis() as u32) == 0 } }
}
impl Drop for Processo { fn drop(&mut self) { unsafe { CloseHandle(self.0) }; } }

/// O que a saída da janela precisa, fora da trava da conta: a entrada, o processo e o grupo do motor.
pub struct Encerrador { canal: Canal, processo: Option<Processo>, grupo: Option<Arc<Grupo>> }

impl Encerrador {
    /// Fecha a entrada (o motor termina quando ela fecha) e espera até `prazo`; passou disso, encerra à força o
    /// motor e os trabalhadores. Devolve true se ele saiu sozinho. Os trabalhadores que sobrarem saem de qualquer jeito.
    pub fn encerrar(&self, prazo: Duration) -> bool {
        if let Ok(mut e) = self.canal.entrada.lock() { e.take(); }
        let sozinho = self.processo.as_ref().map(|p| p.esperar(prazo)).unwrap_or(false);
        if !sozinho {
            if let Some(p) = &self.processo { unsafe { TerminateProcess(p.0, 1) }; }
        }
        if let Some(g) = &self.grupo { g.encerrar(); }
        if !sozinho { if let Some(p) = &self.processo { p.esperar(Duration::from_secs(2)); } }
        sozinho
    }
}

/// Como abrir o motor: programa, argumentos e pasta.
#[derive(Debug, Clone)]
pub struct ComandoMotor {
    pub programa: PathBuf,
    pub args: Vec<String>,
    pub pasta: PathBuf,
}

/// Onde está o motor. No pacote: `mc-motor\python\python.exe -m mc_motor servir` ao lado do MCLivre.exe (Python
/// embutido oficial, sem PyInstaller: motor/empacotar/montar_embutido.py).
/// Na montagem de desenvolvimento (e nos testes): o Python do `.venv` de `motor/`. O caminho da pasta do projeto só
/// entra no exe de desenvolvimento, nunca no de produção.
pub fn localizar() -> Option<ComandoMotor> {
    if let Ok(exe) = std::env::current_exe() {
        if let Some(pasta) = exe.parent().map(|p| p.join("mc-motor")) {
            let programa = pasta.join("python").join("python.exe");
            if programa.is_file() && pasta.join("codigo").join("mc_motor").is_dir() {
                return Some(ComandoMotor {
                    programa,
                    args: vec!["-m".into(), "mc_motor".into(), "servir".into()],
                    pasta: pasta.join("codigo"),
                });
            }
        }
    }
    #[cfg(debug_assertions)]
    {
        let pasta = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("..").join("motor");
        let programa = pasta.join(".venv").join("Scripts").join("python.exe");
        if programa.is_file() {
            return Some(ComandoMotor {
                programa,
                args: vec!["-m".into(), "mc_motor".into(), "servir".into()],
                pasta,
            });
        }
    }
    None
}

/// O que o cancelar precisa, fora da trava da conta: a entrada do motor e o id do pedido em andamento (0: nenhum).
#[derive(Clone)]
pub struct Canal {
    entrada: Arc<Mutex<Option<ChildStdin>>>,
    atual: Arc<AtomicU64>,
}

impl Canal {
    /// Pede ao motor que cancele o pedido em andamento. Devolve false se não havia pedido esperando resposta.
    pub fn cancelar(&self) -> bool {
        let id = self.atual.load(Ordering::SeqCst);
        if id == 0 {
            return false;
        }
        let Ok(mut e) = self.entrada.lock() else { return false };
        let Some(e) = e.as_mut() else { return false };
        e.write_all(format!("{{\"cancelar\": {id}}}\n").as_bytes()).and_then(|_| e.flush()).is_ok()
    }
}

pub struct Motor {
    filho: Child,
    canal: Canal,
    /// as linhas da saída do motor, lidas numa linha de execução à parte (para esperar com prazo)
    saida: Receiver<std::io::Result<String>>,
    proximo: u64,
    prazo: Duration,
    grupo: Option<Arc<Grupo>>,
}

impl Motor {
    pub fn abrir(cmd: &ComandoMotor) -> Result<Motor, String> {
        let mut c = Command::new(&cmd.programa);
        c.args(&cmd.args).current_dir(&cmd.pasta).stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null());
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            c.creation_flags(0x0800_0000); // CREATE_NO_WINDOW: sem janela de console
        }
        let mut filho = c.spawn().map_err(|e| crate::idioma::diz!("motor.nao_consegui_abrir_motor", valor = crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Outra)))?;
        let grupo = Grupo::novo(&filho).map(Arc::new);
        let entrada = filho.stdin.take().ok_or(crate::idioma::t("motor.motor_sem_entrada"))?;
        let mut leitor = BufReader::new(filho.stdout.take().ok_or(crate::idioma::t("motor.motor_sem_saida"))?);
        let (envia, saida) = mpsc::channel();
        std::thread::spawn(move || loop {
            let mut linha = String::new();
            let lido = leitor.read_line(&mut linha);
            let fim = !matches!(lido, Ok(n) if n > 0);
            if envia.send(lido.map(|_| linha)).is_err() || fim {
                break; // a janela largou o motor, ou ele fechou a saída
            }
        });
        let canal = Canal { entrada: Arc::new(Mutex::new(Some(entrada))), atual: Arc::new(AtomicU64::new(0)) };
        Ok(Motor { filho, canal, saida, proximo: 1, prazo: PRAZO_RESPOSTA, grupo })
    }

    /// Manda o memorial (texto .mcl) e devolve a resposta do motor: {"id", "resultado"} ou {"id", "erro_arquivo"}.
    pub fn calcular(&mut self, memorial: &str) -> Result<Value, String> {
        self.pedir(json!({ "memorial": memorial }))
    }

    /// Manda um pedido ao motor (o id é posto aqui) e devolve a resposta.
    pub fn pedir(&mut self, mut pedido: Value) -> Result<Value, String> {
        let id = self.proximo;
        self.proximo += 1;
        pedido["id"] = json!(id);
        let mut linha = pedido.to_string();
        linha.push('\n');
        {
            let mut e = self.canal.entrada.lock().map_err(|_| crate::idioma::t("motor.motor_travado"))?;
            let e = e.as_mut().ok_or(crate::idioma::t("motor.motor_fechando"))?;
            e.write_all(linha.as_bytes()).and_then(|_| e.flush()).map_err(|e| crate::idioma::diz!("motor.motor_fechou", valor = crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Outra)))?;
        }
        self.canal.atual.store(id, Ordering::SeqCst);
        let recebido = self.saida.recv_timeout(self.prazo);
        self.canal.atual.store(0, Ordering::SeqCst);
        let resposta = match recebido {
            Ok(Ok(linha)) if !linha.is_empty() => linha,
            Ok(Ok(_)) | Err(RecvTimeoutError::Disconnected) => return Err(crate::idioma::t("motor.motor_fechou_2").into()),
            Ok(Err(e)) => return Err(crate::idioma::diz!("motor.motor_fechou", valor = crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Outra))),
            Err(RecvTimeoutError::Timeout) => {
                let _ = self.filho.kill(); // a resposta atrasada não pode chegar no pedido seguinte
                return Err(crate::idioma::diz!("motor.nao_motor_respondeu_ele_abre", valor = self.prazo.as_secs()));
            }
        };
        let valor: Value = serde_json::from_str(&resposta).map_err(|e| crate::idioma::diz!("motor.resposta_estranha_motor", e = e))?;
        if valor.get("id").and_then(Value::as_u64) != Some(id) {
            return Err(crate::idioma::t("motor.resposta_motor_fora_ordem").into());
        }
        Ok(valor)
    }

    pub fn canal(&self) -> Canal {
        self.canal.clone()
    }

    /// Para a saída da janela: a entrada, o processo e o grupo do motor.
    pub fn encerrador(&self) -> Encerrador {
        Encerrador { canal: self.canal.clone(), processo: Processo::de(&self.filho), grupo: self.grupo.clone() }
    }

    pub fn vivo(&mut self) -> bool {
        matches!(self.filho.try_wait(), Ok(None))
    }
}

impl Drop for Motor {
    fn drop(&mut self) {
        if let Some(g) = &self.grupo { g.encerrar(); } // os trabalhadores também
        let _ = self.filho.kill();
        let _ = self.filho.wait();
    }
}

/// O motor da janela: abre na primeira conta e de novo se tiver caído. O segundo campo é o canal do motor aberto,
/// para o cancelar chegar enquanto a conta segura a primeira trava; o terceiro, o que a saída precisa para encerrar
/// o motor sem essa trava; o quarto diz que a janela está saindo (nenhum motor abre de novo).
#[derive(Default)]
pub struct MotorDaJanela(Mutex<Option<Motor>>, Mutex<Option<Canal>>, Mutex<Option<Encerrador>>, AtomicBool);

impl MotorDaJanela {
    #[cfg(test)]
    pub fn calcular(&self, memorial: &str) -> Result<Value, String> {
        self.pedir(json!({ "memorial": memorial }))
    }

    /// para os testes da janela: um motor de mentira no lugar do mc-motor.
    #[cfg(test)]
    pub fn instalar_para_teste(&self, cmd: &ComandoMotor) -> Result<(), String> {
        let novo = Motor::abrir(cmd)?;
        let mut guarda = self.0.lock().map_err(|_| crate::idioma::t("motor.motor_travado"))?;
        self.instalar(&mut guarda, novo);
        Ok(())
    }

    /// abre o motor já na abertura do programa, em paralelo com o WebView2, e espera a primeira resposta (o
    /// Python embutido carrega o SymPy uma vez só). Assim a primeira conta da folha não espera.
    pub fn aquecer(&self) -> Result<(), String> {
        self.pedir(json!({ "constantes": true })).map(|_| ())
    }

    pub fn pedir(&self, pedido: Value) -> Result<Value, String> {
        if self.saindo() { return Err(crate::idioma::t("motor.mc_livre_fechando").into()); }
        let mut guarda = self.0.lock().map_err(|_| crate::idioma::t("motor.motor_travado"))?;
        if !guarda.as_mut().map(Motor::vivo).unwrap_or(false) {
            if self.saindo() { return Err(crate::idioma::t("motor.mc_livre_fechando").into()); }
            let cmd = localizar().ok_or(crate::idioma::t("motor.motor_calculo_encontrado"))?;
            let novo = Motor::abrir(&cmd)?;
            self.instalar(&mut guarda, novo);
        }
        let resposta = guarda.as_mut().unwrap().pedir(pedido);
        if resposta.is_err() {
            *guarda = None; // a próxima conta reabre
        }
        resposta
    }

    fn instalar(&self, guarda: &mut Option<Motor>, novo: Motor) {
        if let Ok(mut c) = self.1.lock() { *c = Some(novo.canal()); }
        if let Ok(mut e) = self.2.lock() { *e = Some(novo.encerrador()); }
        *guarda = Some(novo);
    }

    /// A janela está saindo: nenhum motor abre de novo (e a falha do aquecer não vira aviso).
    pub fn saindo(&self) -> bool { self.3.load(Ordering::SeqCst) }

    /// Saída da janela (X, Arquivo → Sair, "Sair mesmo assim", prazo do fechar): pede ao motor que saia e, passado
    /// `prazo`, encerra à força. Não espera a trava da conta em andamento. Devolve true se não havia motor ou se ele
    /// saiu sozinho.
    pub fn encerrar(&self, prazo: Duration) -> bool {
        self.3.store(true, Ordering::SeqCst);
        let enc = self.2.lock().ok().and_then(|mut e| e.take());
        enc.map(|e| e.encerrar(prazo)).unwrap_or(true)
    }

    /// Botão "Cancelar" da tela: o motor encerra o trabalhador da conta em andamento e ela responde "cancelado".
    pub fn cancelar(&self) -> bool {
        let canal = self.1.lock().ok().and_then(|c| c.clone());
        canal.map(|c| c.cancelar()).unwrap_or(false)
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    const MEMORIAL: &str = "mc-livre 1\n::: formula {id=a x=10 y=10}\nx := 2\n:::\n::: formula {id=b x=10 y=20}\nx*3 =\n:::\n";

    #[test]
    fn calcula_pelo_motor_aberto() {
        let cmd = localizar().expect("rode `uv sync` em motor/ antes");
        let mut m = Motor::abrir(&cmd).unwrap();
        let r = m.calcular(MEMORIAL).unwrap();
        assert_eq!(r["resultado"]["blocos"][1]["valor"], "6");
        let r = m.calcular(&MEMORIAL.replace("x := 2", "x := 5")).unwrap();
        assert_eq!(r["id"], 2);
        assert_eq!(r["resultado"]["blocos"][1]["valor"], "15");
        let r = m.calcular("nada").unwrap();
        assert!(r["erro_arquivo"].as_str().unwrap().contains("mc-livre 1"));
    }

    #[test]
    fn calcula_regioes_em_latex() {
        let motor = MotorDaJanela::default();
        let r = motor.pedir(json!({ "regioes": [
            { "id": "a", "x": 10, "y": 10, "latex": "x:=2" },
            { "id": "b", "x": 10, "y": 20, "latex": "\\frac{x}{4}=" } ] })).unwrap();
        assert_eq!(r["resultado"]["blocos"][1]["valor_latex"], "0{,}5");
        assert_eq!(r["resultado"]["blocos"][1]["linear"], "x / 4 =");
    }

    #[test]
    fn numero_que_nao_cabe_num_float_nao_derruba_a_folha() {
        // a resposta de verdade, lida pelo leitor de JSON da janela: 200! tem 375 algarismos, e o float vai até 1,8e308
        let motor = MotorDaJanela::default();
        let r = motor.pedir(json!({ "regioes": [
            { "id": "a", "x": 10, "y": 10, "latex": "2+3=" }, { "id": "b", "x": 10, "y": 20, "latex": "200!=" },
            { "id": "c", "x": 10, "y": 30, "latex": "x:=10^{400}" }, { "id": "d", "x": 10, "y": 40, "latex": "x/10^{399}=" },
            { "id": "e", "x": 10, "y": 50, "latex": "10^{-400}=" }, { "id": "f", "x": 10, "y": 60, "latex": "10^{400}+i=" },
            { "id": "g", "x": 10, "y": 70, "grafico": "variavel: x\nde: 0\nate: 1\npontos: 5\ncurva: exp(1000*x)" } ] })).unwrap();
        let blocos = r["resultado"]["blocos"].as_array().unwrap();
        let valores: Vec<_> = blocos[..6].iter().map(|b| b["valor"].as_str().unwrap()).collect();
        assert_eq!(valores, ["5", "7,886578674e374", "1e400", "10", "1e-400", "1e400 + i"]);
        assert_eq!(blocos[0]["numero"], 5.0);
        assert!([1, 2, 4].iter().all(|&k| blocos[k]["numero"].is_null()), "nem infinito nem zero");
        assert!(blocos[6]["grafico"]["series"][0]["y"][4].is_null() && blocos[6]["aviso"].as_str().unwrap().contains("eixo y"));
    }

    #[test]
    fn abre_e_salva_pelo_motor() {
        let motor = MotorDaJanela::default();
        let texto = "mc-livre 1\n::: formula {id=a x=20 y=20}\nx := 2 [V]\n:::\n";
        let folha = motor.pedir(json!({ "abrir": texto })).unwrap()["folha"].clone();
        assert_eq!(folha["regioes"][0]["conteudo"], "x:=2\\left\\lbrack \\mathrm{V}\\right\\rbrack ");
        let volta = motor.pedir(json!({ "salvar": folha })).unwrap();
        assert!(volta["texto"].as_str().unwrap().contains("x := 2 [V]"));
    }

    #[test]
    fn menu_ia_pelo_motor() {
        // só lê (config e ação desconhecida); a gravação do config.json é testada no pytest, em pasta temporária
        let motor = MotorDaJanela::default();
        let r = motor.pedir(json!({ "ia": "config" })).unwrap();
        assert_eq!(r["niveis"].as_array().unwrap().len(), 4);
        let r = motor.pedir(json!({ "ia": "apagar_tudo" })).unwrap();
        assert!(r["recusado"].as_str().unwrap().contains("desconhecida"));
    }

    #[test]
    fn aquece_e_a_conta_seguinte_usa_o_mesmo_motor() {
        let motor = MotorDaJanela::default();
        motor.aquecer().unwrap();
        let pid = motor.0.lock().unwrap().as_ref().unwrap().filho.id();
        assert_eq!(motor.calcular(MEMORIAL).unwrap()["resultado"]["blocos"][1]["valor"], "6");
        assert_eq!(motor.0.lock().unwrap().as_ref().unwrap().filho.id(), pid);
    }

    #[test]
    fn catalogo_pelo_motor() {
        let motor = MotorDaJanela::default();
        let r = motor.pedir(json!({ "catalogo": true })).unwrap();
        assert!(r["catalogo"].as_array().unwrap().len() > 150);
    }

    #[test]
    fn ajuda_pelo_motor() {
        // Ajuda → Funções prontas e Unidades (a lista do agente)
        let motor = MotorDaJanela::default();
        let r = motor.pedir(json!({ "ajuda": true })).unwrap();
        assert!(r["funcoes"]["grupos"].as_object().unwrap().len() > 5);
        assert!(r["unidades"]["unidades"].as_array().unwrap().len() > 50);
    }

    #[test]
    fn motor_que_nao_responde_e_encerrado_no_prazo() {
        // um "motor" que lê o pedido e nunca responde: a janela não fica presa no read_line
        let cmd = localizar().expect("rode `uv sync` em motor/ antes");
        let mudo = ComandoMotor {
            programa: cmd.programa.clone(),
            args: vec!["-c".into(), "import sys, time; sys.stdin.readline(); time.sleep(60)".into()],
            pasta: cmd.pasta.clone(),
        };
        let mut m = Motor::abrir(&mudo).unwrap();
        m.prazo = Duration::from_millis(1500);
        let inicio = std::time::Instant::now();
        let erro = m.calcular(MEMORIAL).unwrap_err();
        assert!(erro.contains("não respondeu"), "{erro}");
        assert!(inicio.elapsed() < Duration::from_secs(10));
        std::thread::sleep(Duration::from_millis(300));
        assert!(!m.vivo(), "o motor mudo foi encerrado");
    }

    #[test]
    fn cancelar_encerra_a_conta_e_o_motor_segue() {
        // conta que demora (o prazo de 35 s por região) e o cancelar vindo de outra linha de execução
        let motor = Arc::new(MotorDaJanela::default());
        motor.aquecer().unwrap();
        assert!(!motor.cancelar(), "sem conta em andamento, nada a cancelar");
        let m2 = Arc::clone(&motor);
        let conta = std::thread::spawn(move || {
            let inicio = std::time::Instant::now();
            let r = m2.pedir(json!({ "regioes": [
                { "id": "a", "x": 10, "y": 10, "latex": "\\sum_{k=1}^{99999}k^{k}=" } ] }));
            (r, inicio.elapsed())
        });
        std::thread::sleep(Duration::from_millis(1500));
        assert!(motor.cancelar(), "a conta estava em andamento");
        let (r, gasto) = conta.join().unwrap();
        let r = r.unwrap();
        assert_eq!(r["cancelado"], true, "{r}");
        assert!(gasto < Duration::from_secs(8), "cancelou antes do prazo da região: {gasto:?}");
        // o mesmo motor faz a conta seguinte
        let pid = motor.0.lock().unwrap().as_ref().unwrap().filho.id();
        assert_eq!(motor.calcular(MEMORIAL).unwrap()["resultado"]["blocos"][1]["valor"], "6");
        assert_eq!(motor.0.lock().unwrap().as_ref().unwrap().filho.id(), pid);
    }

    // prova da rc.1 na VM, achado 2: o motor termina junto com a janela, com prazo curto
    fn processo_vivo(pid: u32) -> bool {
        #[link(name = "kernel32")]
        extern "system" { fn OpenProcess(a: u32, h: i32, pid: u32) -> isize; }
        unsafe {
            let h = OpenProcess(0x0010_0000, 0, pid); // SYNCHRONIZE
            if h == 0 { return false; }
            let vivo = WaitForSingleObject(h, 0) != 0;
            CloseHandle(h);
            vivo
        }
    }

    fn com_motor(cmd: ComandoMotor) -> (MotorDaJanela, u32) {
        let motor = MotorDaJanela::default();
        let m = Motor::abrir(&cmd).unwrap();
        let pid = m.filho.id();
        let mut g = motor.0.lock().unwrap();
        motor.instalar(&mut g, m);
        drop(g);
        (motor, pid)
    }

    #[test]
    fn ao_sair_o_motor_fecha_pelo_pedido_de_saida() {
        let motor = MotorDaJanela::default();
        motor.aquecer().unwrap();
        let pid = motor.0.lock().unwrap().as_ref().unwrap().filho.id();
        let inicio = std::time::Instant::now();
        assert!(motor.encerrar(PRAZO_SAIR), "o motor saiu sozinho quando a entrada fechou");
        assert!(inicio.elapsed() < Duration::from_millis(1500), "{:?}", inicio.elapsed());
        assert!(!processo_vivo(pid), "o python.exe do motor saiu");
        let erro = motor.calcular(MEMORIAL).unwrap_err();
        assert!(erro.contains("fechando"), "saindo, nenhum motor abre de novo: {erro}");
    }

    #[test]
    fn motor_que_nao_sai_e_encerrado_em_cerca_de_1_s() {
        let cmd = localizar().expect("rode `uv sync` em motor/ antes");
        // ignora a entrada fechada: só o encerramento à força o tira
        let (motor, pid) = com_motor(ComandoMotor { programa: cmd.programa.clone(),
            args: vec!["-c".into(), "import time; time.sleep(60)".into()], pasta: cmd.pasta.clone() });
        let inicio = std::time::Instant::now();
        assert!(!motor.encerrar(PRAZO_SAIR), "não saiu sozinho");
        let gasto = inicio.elapsed();
        assert!(gasto >= Duration::from_millis(900) && gasto < Duration::from_millis(2500), "{gasto:?}");
        assert!(!processo_vivo(pid));
    }

    #[test]
    fn os_trabalhadores_do_motor_saem_junto() {
        let cmd = localizar().expect("rode `uv sync` em motor/ antes");
        // um "motor" que abre um filho (como o trabalhador da conta), conta o número dele e espera
        let (motor, pid) = com_motor(ComandoMotor { programa: cmd.programa.clone(), args: vec!["-c".into(),
            "import subprocess, sys, time; p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); \
             print(p.pid, flush=True); time.sleep(60)".into()], pasta: cmd.pasta.clone() });
        let linha = motor.0.lock().unwrap().as_ref().unwrap().saida.recv_timeout(Duration::from_secs(20)).unwrap().unwrap();
        let neto: u32 = linha.trim().parse().unwrap();
        assert!(processo_vivo(neto));
        motor.encerrar(PRAZO_SAIR);
        assert!(!processo_vivo(pid));
        std::thread::sleep(Duration::from_millis(300));
        assert!(!processo_vivo(neto), "o trabalhador saiu com o motor");
    }

    #[test]
    fn sem_motor_aberto_sair_nao_espera() {
        let motor = MotorDaJanela::default();
        let inicio = std::time::Instant::now();
        assert!(motor.encerrar(PRAZO_SAIR));
        assert!(inicio.elapsed() < Duration::from_millis(100));
    }

    #[test]
    fn reabre_o_motor_que_caiu() {
        let motor = MotorDaJanela::default();
        assert_eq!(motor.calcular(MEMORIAL).unwrap()["resultado"]["blocos"][1]["valor"], "6");
        motor.0.lock().unwrap().as_mut().unwrap().filho.kill().unwrap();
        // a conta seguinte à queda pode falhar uma vez; a próxima já reabre
        let r = motor.calcular(MEMORIAL).or_else(|_| motor.calcular(MEMORIAL)).unwrap();
        assert_eq!(r["resultado"]["blocos"][1]["valor"], "6");
    }
}
