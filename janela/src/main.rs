// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// janela mínima. Uma janela ("folha") com a interface de web/dist servida de dentro do exe, sem servidor HTTP e
// sem rede (receita em sem_rede.rs). O motor (mc-motor) é um processo à parte (motor.rs). tela de abertura
// nativa (abertura.rs) antes de tudo, e a janela nasce no lugar guardado (lugar.rs), na cor da folha.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod abertura;
mod agente;
mod area_transferencia;
mod dialogo;
mod erro_sistema;
mod exportar;
mod idioma;
mod instalador;
mod lugar;
mod motor;
mod pagina;
mod pdf;
mod recuperacao;
mod resumo;
mod sem_rede;
#[allow(dead_code)] // usado pelo build.rs; aqui só pelos testes
mod versao_rc;

use idioma::diz;
use std::sync::Arc;
use tauri::{Manager, State, WebviewUrl, WebviewWindowBuilder, WindowEvent};

/// a cor da área de trabalho da folha (`html, body` de web/src/global.css; o teste web/testes/abertura.test.mjs
/// confere que as duas batem). A janela e o WebView nascem nela: nada de branco nem de preto antes da página.
pub const FUNDO_DA_FOLHA: (u8, u8, u8) = (0xf4, 0xf4, 0xf2);

/// a página pintou a primeira vez (web/src/abertura.ts): a tela de abertura pode sair.
#[tauri::command]
fn abertura_pronta() {
    abertura::folha_pronta();
}

/// O motor da janela, guardado no Tauri: o `Arc` deixa o pedido sair do comando para outra linha de execução.
type MotorGuardado<'a> = State<'a, Arc<motor::MotorDaJanela>>;

/// Todo pedido dos comandos ao motor passa aqui. O `pedir` espera a resposta (a conta pode levar os 25 s do
/// orçamento) e segura a trava do motor; por isso roda no `spawn_blocking`, fora das linhas do tokio, onde rodam
/// também o Cancelar, os arquivos da página, ler e gravar arquivo e o PDF. A trava continua pondo os pedidos em fila.
async fn no_motor(motor: Arc<motor::MotorDaJanela>, pedido: serde_json::Value) -> Result<serde_json::Value, String> {
    tauri::async_runtime::spawn_blocking(move || motor.pedir(pedido))
        .await.map_err(|e| e.to_string())?
}

/// Calcula um memorial (texto .mcl) no mc-motor e devolve o JSON do motor.
#[tauri::command]
async fn calcular(memorial: String, motor: MotorGuardado<'_>) -> Result<serde_json::Value, String> {
    if memorial.len() > 20 * 1024 * 1024 {
        return Err(idioma::t("main.memorial_grande_demais").into());
    }
    no_motor(motor.inner().clone(), serde_json::json!({ "memorial": memorial })).await
}

/// Calcula as regiões do editor (LaTeX do MathLive com a posição em mm) e devolve o JSON do motor.
/// `folha` leva as escolhas da folha (casas, notacao, substituir; FORMATO 3.1), quando a página manda.
#[tauri::command]
async fn calcular_latex(regioes: serde_json::Value, folha: Option<serde_json::Value>, motor: MotorGuardado<'_>) -> Result<serde_json::Value, String> {
    no_motor(motor.inner().clone(), pedido_de_regioes(regioes, folha)?).await
}

/// Botão "Cancelar" do cálculo longo (achado 14): o motor encerra o trabalhador e a conta responde "cancelado".
/// Devolve false se não havia conta esperando.
#[tauri::command]
async fn cancelar_calculo(motor: MotorGuardado<'_>) -> Result<bool, String> {
    Ok(motor.cancelar())
}

/// O pedido `regioes` do motor; `folha` só vai quando é um objeto pequeno.
fn pedido_de_regioes(regioes: serde_json::Value, folha: Option<serde_json::Value>) -> Result<serde_json::Value, String> {
    if !regioes.is_array() || regioes.to_string().len() > 20 * 1024 * 1024 {
        return Err(idioma::t("main.regioes_invalidas").into());
    }
    match folha {
        Some(f) if f.is_object() && f.to_string().len() <= 4096 => Ok(serde_json::json!({ "regioes": regioes, "folha": f })),
        Some(serde_json::Value::Null) | None => Ok(serde_json::json!({ "regioes": regioes })),
        Some(_) => Err(idioma::t("main.escolhas_folha_invalidas").into()),
    }
}

/// grava a prova do editor 2D (LaTeX de cada construção e as notas do professor) num arquivo fixo do programa,
/// em %LOCALAPPDATA%\br.gizlivre.mclivre\prova-f1.json. Sem caminho vindo da página.
#[tauri::command]
fn guardar_prova(texto: String) -> Result<String, String> {
    if texto.len() > 1_000_000 {
        return Err(idioma::t("main.texto_grande_demais").into());
    }
    let pasta = sem_rede::pasta_de_dados().ok_or(idioma::t("main.sem_pasta_dados"))?;
    std::fs::create_dir_all(&pasta).map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Gravar))?;
    let destino = pasta.join("prova-f1.json");
    let temporario = pasta.join("prova-f1.json.tmp");
    std::fs::write(&temporario, texto).map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Gravar))?;
    std::fs::rename(&temporario, &destino).map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Gravar))?;
    Ok(destino.display().to_string())
}

/// Botão "simplificar": o motor simplifica a fórmula e devolve o LaTeX novo.
#[tauri::command]
async fn simplificar(latex: String, folha: Vec<String>, motor: MotorGuardado<'_>) -> Result<serde_json::Value, String> {
    if latex.len() > 100_000 {
        return Err(idioma::t("main.formula_grande_demais").into());
    }
    no_motor(motor.inner().clone(), serde_json::json!({ "simplificar": latex, "folha": folha })).await
}

/// folha da janela -> texto .mcl canônico (pelo motor).
#[tauri::command]
async fn folha_para_texto(folha: serde_json::Value, motor: MotorGuardado<'_>) -> Result<serde_json::Value, String> {
    if !folha.is_object() || folha.to_string().len() > recuperacao::MAX_BYTES {
        return Err(idioma::t("main.folha_invalida").into());
    }
    no_motor(motor.inner().clone(), serde_json::json!({ "salvar": folha })).await
}

/// texto .mcl -> folha da janela (pelo motor). O texto vem da caixa de abrir do WebView2.
#[tauri::command]
async fn texto_para_folha(texto: String, motor: MotorGuardado<'_>) -> Result<serde_json::Value, String> {
    if texto.len() > recuperacao::MAX_BYTES {
        return Err(idioma::t("main.arquivo_grande_demais").into());
    }
    no_motor(motor.inner().clone(), serde_json::json!({ "abrir": texto })).await
}

/// PDF da folha, do tamanho do papel (mm), pelo WebView2. Devolve os bytes; a página grava pela caixa dela.
#[tauri::command]
async fn gerar_pdf(janela: tauri::WebviewWindow, largura_mm: f64, altura_mm: f64) -> Result<tauri::ipc::Response, String> {
    pdf::papel_em_polegadas(largura_mm, altura_mm)?;
    let pasta = sem_rede::pasta_de_dados().ok_or(idioma::t("main.sem_pasta_dados"))?.join("temporario");
    std::fs::create_dir_all(&pasta).map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Gravar))?;
    let destino = pasta.join(format!("impressao-{}.pdf", std::process::id()));
    let alvo = destino.clone();
    tauri::async_runtime::spawn_blocking(move || pdf::imprimir_em_pdf(&janela, alvo, largura_mm, altura_mm))
        .await.map_err(|e| e.to_string())??;
    let bytes = std::fs::read(&destino).map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Ler))?;
    let _ = std::fs::remove_file(&destino);
    if !bytes.starts_with(b"%PDF") {
        return Err(idioma::t("main.nao_arquivo_gerado_pdf").into());
    }
    Ok(tauri::ipc::Response::new(bytes))
}

/// Cópia como imagem (prova no PC): o PNG da página (corpo cru do pedido, com os ppp no pHYs) vai para a
/// área de transferência pela janela, intacto, como "PNG" e como DIB. Devolve os ppp lidos de volta da área de
/// transferência (a página avisa se não batem).
#[tauri::command]
fn copiar_imagem(janela: tauri::WebviewWindow, pedido: tauri::ipc::Request<'_>) -> Result<serde_json::Value, String> {
    let tauri::ipc::InvokeBody::Raw(bytes) = pedido.body() else { return Err(idioma::t("main.pedido_invalido").into()) };
    let dados = area_transferencia::preparar(bytes.clone())?;
    let hwnd = janela.hwnd().map_err(|e| e.to_string())?.0 as isize;
    area_transferencia::gravar(hwnd, &dados)?;
    let lido = area_transferencia::ler_png(hwnd)?.ok_or(idioma::t("main.nao_imagem_ficou_area_transferencia"))?;
    let ppp = area_transferencia::ppp_do_png(&lido);
    Ok(serde_json::json!({ "ppp": ppp.map(|p| p.0), "bytes": lido.len() }))
}

/// Caixa de abrir ou salvar do Windows (prova no PC: a do WebView2 tinha o título dele e prendia numa
/// pasta dentro de AppData). `tipo`: mcl, pdf, png, svg, imagem ou tabela. Devolve o caminho e o nome escolhidos, ou nada.
#[tauri::command]
async fn escolher_arquivo(janela: tauri::WebviewWindow, salvar: bool, tipo: String, sugerido: String,
    liberados: State<'_, dialogo::Liberados>) -> Result<Option<serde_json::Value>, String> {
    let t = dialogo::tipo(&tipo).ok_or(idioma::t("main.tipo_arquivo_desconhecido"))?;
    let dono = janela.hwnd().map_err(|e| e.to_string())?.0 as isize;
    let nome = dialogo::nome_sugerido(&sugerido);
    let escolhido = tauri::async_runtime::spawn_blocking(move || dialogo::escolher(dono, salvar, t, nome))
        .await.map_err(|e| e.to_string())??;
    let Some(p) = escolhido else { return Ok(None) };
    let t = dialogo::tipo(&tipo).ok_or(idioma::t("main.tipo_arquivo_desconhecido"))?;
    if !dialogo::extensao_do_tipo(&p, &t) {
        return Err(diz!("main.escolha_arquivo_tipo", valor = t.filtro));
    }
    liberados.liberar(&p);
    if tipo == "mcl" {
        if let Some(d) = sem_rede::pasta_de_dados() { let _ = dialogo::lembrar(&d, &p); }
    }
    let nome = p.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default();
    Ok(Some(serde_json::json!({ "caminho": p.display().to_string(), "nome": nome })))
}

/// Menu IA → Pasta dos memoriais: a caixa de escolher pasta do Windows. Devolve a pasta escolhida, ou nada. Quem
/// confere e grava é o motor (janela_ia.gravar_config), como antes.
#[tauri::command]
async fn escolher_pasta(janela: tauri::WebviewWindow, inicial: String) -> Result<Option<String>, String> {
    let dono = janela.hwnd().map_err(|e| e.to_string())?.0 as isize;
    let inicial = Some(std::path::PathBuf::from(inicial)).filter(|p| p.is_absolute());
    let escolhida = tauri::async_runtime::spawn_blocking(move || dialogo::escolher_pasta(dono, inicial))
        .await.map_err(|e| e.to_string())??;
    Ok(escolhida.map(|p| p.display().to_string()))
}

/// A folha pedida na linha de comando, entregue à página uma vez só: recarregar a página não a abre de novo.
#[derive(Default)]
struct FolhaDoComando(std::sync::Mutex<Option<Result<std::path::PathBuf, String>>>);

/// O caminho e o nome da folha com que o programa foi chamado; `erro`, se ela não dá para abrir; nada, se não veio folha.
#[tauri::command]
fn folha_do_comando(pedida: State<'_, FolhaDoComando>, liberados: State<'_, dialogo::Liberados>) -> Option<serde_json::Value> {
    Some(match pedida.0.lock().unwrap_or_else(|e| e.into_inner()).take()? {
        Ok(p) => {
            liberados.liberar(&p);
            let nome = p.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default();
            serde_json::json!({ "caminho": p.display().to_string(), "nome": nome })
        }
        Err(e) => serde_json::json!({ "erro": e }),
    })
}

/// Lê um arquivo escolhido numa caixa (ou um memorial dos recentes). Devolve os bytes.
#[tauri::command]
async fn ler_arquivo(caminho: String, liberados: State<'_, dialogo::Liberados>) -> Result<tauri::ipc::Response, String> {
    let p = std::path::PathBuf::from(&caminho);
    let dados = sem_rede::pasta_de_dados();
    if !liberados.liberado(&p, dados.as_deref()) { return Err(idioma::t("main.nao_arquivo_escolhido_pelo_mc").into()); }
    let tam = std::fs::metadata(&p).map_err(|_| idioma::t("main.nao_arquivo_la").to_string())?.len();
    if tam > 64 * 1024 * 1024 { return Err(idioma::t("main.arquivo_grande_demais").into()); }
    let bytes = std::fs::read(&p).map_err(|e| diz!("main.nao_consegui_ler", valor = crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Ler)))?;
    liberados.liberar(&p);
    if p.extension().and_then(|e| e.to_str()).is_some_and(|e| e.eq_ignore_ascii_case("mcl")) {
        if let Some(d) = dados { let _ = dialogo::lembrar(&d, &p); }
    }
    Ok(tauri::ipc::Response::new(bytes))
}

/// Grava num arquivo escolhido numa caixa (corpo cru: dialogo::partir_pedido), inteiro ou nada.
#[tauri::command]
async fn gravar_arquivo(pedido: tauri::ipc::Request<'_>, liberados: State<'_, dialogo::Liberados>) -> Result<(), String> {
    let tauri::ipc::InvokeBody::Raw(corpo) = pedido.body() else { return Err(idioma::t("main.pedido_invalido").into()) };
    let (p, bytes) = dialogo::partir_pedido(corpo)?;
    let dados = sem_rede::pasta_de_dados();
    if !liberados.liberado(&p, dados.as_deref()) { return Err(idioma::t("main.nao_arquivo_escolhido_pelo_mc_2").into()); }
    dialogo::gravar_inteiro(&p, bytes)?;
    if p.extension().and_then(|e| e.to_str()).is_some_and(|e| e.eq_ignore_ascii_case("mcl")) {
        if let Some(d) = dados { let _ = dialogo::lembrar(&d, &p); }
    }
    Ok(())
}

/// Constantes embutidas (π, e, i e as físicas c_0, g_n, k_B...) para o menu Fórmula → Constantes.
#[tauri::command]
async fn listar_constantes(motor: MotorGuardado<'_>) -> Result<serde_json::Value, String> {
    no_motor(motor.inner().clone(), serde_json::json!({ "constantes": true })).await
}

/// catálogo do autocompletar (unidades, funções e constantes, com nome, descrição e definição).
#[tauri::command]
async fn listar_catalogo(motor: MotorGuardado<'_>) -> Result<serde_json::Value, String> {
    no_motor(motor.inner().clone(), serde_json::json!({ "catalogo": true })).await
}

/// Ajuda → Funções prontas e Unidades, com a mesma lista que o agente recebe (listar_funcoes e listar_unidades).
#[tauri::command]
async fn listar_ajuda(motor: MotorGuardado<'_>) -> Result<serde_json::Value, String> {
    no_motor(motor.inner().clone(), serde_json::json!({ "ajuda": true })).await
}

/// menu IA (config.json, mudanças do agente, Desfazer, registro). Quem decide é o motor
/// (`mc_motor/mcp/janela_ia.py`); aqui só passa o pedido, com a lista fechada de ações.
#[tauri::command]
async fn menu_ia(acao: String, dados: serde_json::Value, motor: MotorGuardado<'_>) -> Result<serde_json::Value, String> {
    if !ACOES_IA.contains(&acao.as_str()) || dados.to_string().len() > 10_000 {
        return Err(idioma::t("main.pedido_invalido").into());
    }
    no_motor(motor.inner().clone(), serde_json::json!({ "ia": acao, "dados": dados })).await
}

/// Arquivo → Sair. A cópia de recuperação já guarda o que não foi salvo. A janela sai do `abertos.json`
/// (no modo de exportar, a página chama isto depois de responder ao agente).
#[tauri::command]
fn sair(app: tauri::AppHandle) {
    // no modo de exportar, a resposta acabou de ser gravada: a pasta dela fica para o servidor ler (ele a apaga)
    if let Some(d) = sem_rede::pasta_de_dados() { agente::retirar_mantendo_respostas(&d, std::process::id(), exportar::ligado()); }
    app.state::<Arc<motor::MotorDaJanela>>().encerrar(motor::PRAZO_SAIR); // o motor sai junto (prova da rc.1, achado 2)
    app.exit(0);
}

/// PDF e imagem com o MC Livre fechado (exportar.rs): esta janela só atende um pedido de exportar do agente. A página
/// pergunta ao abrir e, se sim, não lê nem grava a cópia de recuperação e fecha depois de responder.
#[tauri::command]
fn modo_exportar() -> bool {
    exportar::ligado()
}

/// o nome do arquivo aberto vai para a barra de título da janela ("nome.mcl · MC Livre").
pub fn titulo_da_janela(arquivo: &str) -> String {
    let limpo: String = arquivo.chars().filter(|c| !c.is_control()).take(120).collect();
    let limpo = limpo.trim();
    if limpo.is_empty() { "MC Livre".into() } else { format!("{limpo} · MC Livre") }
}

#[tauri::command]
fn titulo(janela: tauri::WebviewWindow, arquivo: String) -> Result<(), String> {
    janela.set_title(&titulo_da_janela(&arquivo)).map_err(|e| e.to_string())
}

/// o código de acesso desta janela para a conversa com o agente (agente.rs).
pub struct Conversa { codigo: String }

impl Default for Conversa {
    fn default() -> Self { Conversa { codigo: agente::sortear_codigo() } }
}

/// a página diz qual memorial está aberto (ou nenhum). Só um .mcl que passou por uma caixa nesta sessão ou dos
/// recentes da janela; o caminho vai para o `abertos.json`, que o servidor MCP lê.
#[tauri::command]
fn agente_anunciar(caminho: Option<String>, conversa: State<'_, Conversa>, liberados: State<'_, dialogo::Liberados>) -> Result<(), String> {
    let dados = sem_rede::pasta_de_dados().ok_or(idioma::t("main.sem_pasta_dados"))?;
    let p = caminho.filter(|c| !c.trim().is_empty()).map(std::path::PathBuf::from);
    if let Some(p) = &p {
        let mcl = p.extension().and_then(|e| e.to_str()).is_some_and(|e| e.eq_ignore_ascii_case("mcl"));
        if !mcl || !p.is_absolute() || !liberados.liberado(p, Some(&dados)) { return Err(idioma::t("main.nao_memorial_liberado").into()); }
    }
    agente::anunciar(&dados, std::process::id(), &conversa.codigo, p.as_deref(), exportar::ligado())
}

/// o próximo pedido do agente para esta janela, já conferido (código e prazo), ou nada.
#[tauri::command]
fn agente_pedido(conversa: State<'_, Conversa>) -> Option<serde_json::Value> {
    let dados = sem_rede::pasta_de_dados()?;
    agente::proximo_pedido(&dados, std::process::id(), &conversa.codigo)
}

/// a resposta da página a um pedido do agente.
#[tauri::command]
fn agente_responder(id: String, resposta: serde_json::Value) -> Result<(), String> {
    let dados = sem_rede::pasta_de_dados().ok_or(idioma::t("main.sem_pasta_dados"))?;
    agente::responder(&dados, std::process::id(), &id, &resposta)
}

/// O idioma da tela, que a página pergunta antes de montar os textos (web/src/textos.ts).
#[tauri::command]
fn idioma_da_tela() -> String {
    idioma::id(idioma::atual()).to_string()
}

/// Exibir → Idioma: guarda a escolha e passa a usá-la nas caixas e nos avisos. A página se carrega de novo depois disto; a
/// tela de abertura usa a escolha na próxima vez.
#[tauri::command]
fn escolher_idioma(id: String) -> Result<(), String> {
    let escolhido = idioma::indice(&id).ok_or(idioma::t("main.idioma_desconhecido"))?;
    let pasta = sem_rede::pasta_de_dados().ok_or(idioma::t("main.sem_pasta_dados"))?;
    idioma::guardar(&pasta, escolhido).map_err(|e| crate::erro_sistema::explicar(&e, crate::erro_sistema::Acao::Gravar))?;
    idioma::usar(escolhido);
    Ok(())
}

pub const ACOES_IA: [&str; 5] = ["config", "gravar_config", "mudancas", "desfazer", "registro"];

/// cópia de recuperação ("salvar sempre"), na pasta de dados do programa: uma por documento da sessão (B05).
#[tauri::command]
fn gravar_recuperacao(doc: String, nome: String, texto: String) -> Result<(), String> {
    recuperacao::gravar(&sem_rede::pasta_de_dados().ok_or(idioma::t("main.sem_pasta_dados"))?, &doc, &nome, &texto)
}

#[tauri::command]
fn ler_recuperacao() -> Vec<serde_json::Value> {
    let Some(p) = sem_rede::pasta_de_dados() else { return Vec::new() };
    recuperacao::listar(&p).into_iter()
        .map(|c| serde_json::json!({ "doc": c.doc, "nome": c.nome, "texto": c.texto })).collect()
}

#[tauri::command]
fn descartar_recuperacao(doc: String) {
    if let Some(p) = sem_rede::pasta_de_dados() {
        recuperacao::descartar(&p, &doc);
    }
}

/// Fechar pelo X (auditoria B05 e reauditoria, achado 4): a janela não fecha na hora. A página recebe o aviso, responde
/// `fechar_pagina(cuidando: true)`, guarda a cópia de recuperação da última edição e chama `sair`. Se a cópia falha, a
/// página pergunta se sai mesmo assim; "Não sair" responde `fechar_pagina(cuidando: false)` e a janela volta ao normal.
/// O prazo `PRAZO_FECHAR` só fecha a janela quando a página não respondeu ao aviso (travada); um segundo X nesse tempo
/// fecha na hora. Com a página cuidando, outro X só repete o aviso.
pub const PRAZO_FECHAR: std::time::Duration = std::time::Duration::from_secs(5);

/// O fechamento: nada pedido; aviso mandado e a página ainda não respondeu; a página respondeu e cuida da saída.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Fechamento { Aberta, EsperandoPagina, PaginaCuida }

/// O que fazer com um X.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum AoFechar {
    /// segura a janela, manda o aviso à página e liga o prazo
    AvisarEContar,
    /// segura a janela e repete o aviso (a página já cuida; sem prazo)
    SoAvisar,
    /// deixa fechar
    Fechar,
}

const ABERTA: u8 = 0;
const ESPERANDO: u8 = 1;
const CUIDANDO: u8 = 2;
static FECHANDO: std::sync::atomic::AtomicU8 = std::sync::atomic::AtomicU8::new(ABERTA);
/// Cada aviso com prazo ganha um número: o prazo de um X antigo (antes de um "Não sair") não fecha a janela.
static RODADA_DE_FECHAR: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);

fn fechamento_de(v: u8) -> Fechamento {
    match v { ESPERANDO => Fechamento::EsperandoPagina, CUIDANDO => Fechamento::PaginaCuida, _ => Fechamento::Aberta }
}

/// Um X na janela: o que fazer e o estado seguinte. Só a janela da folha, fora do modo de exportar, espera a página.
pub fn ao_pedir_fechar(rotulo: &str, so_exportar: bool, agora: Fechamento) -> (AoFechar, Fechamento) {
    if rotulo != "folha" || so_exportar { return (AoFechar::Fechar, agora); }
    match agora {
        Fechamento::Aberta => (AoFechar::AvisarEContar, Fechamento::EsperandoPagina),
        Fechamento::EsperandoPagina => (AoFechar::Fechar, agora), // a página não respondeu: o segundo X fecha
        Fechamento::PaginaCuida => (AoFechar::SoAvisar, agora),
    }
}

/// O prazo venceu: fecha só se a página não respondeu ao aviso (a resposta com falha não fecha a janela).
pub fn prazo_fecha(agora: Fechamento) -> bool {
    agora == Fechamento::EsperandoPagina
}

/// A página respondeu ao aviso de fechar: `cuidando` (vai guardar a cópia ou perguntar) ou não (a pessoa escolheu
/// não sair; o próximo X começa de novo).
#[tauri::command]
fn fechar_pagina(cuidando: bool) {
    FECHANDO.store(if cuidando { CUIDANDO } else { ABERTA }, std::sync::atomic::Ordering::SeqCst);
}

/// Liga o prazo do fechamento: passado `PRAZO_FECHAR`, fecha só se a página ainda não respondeu.
fn contar_prazo_de_fechar(app: tauri::AppHandle) {
    let minha = RODADA_DE_FECHAR.fetch_add(1, std::sync::atomic::Ordering::SeqCst) + 1;
    std::thread::spawn(move || {
        std::thread::sleep(PRAZO_FECHAR);
        if RODADA_DE_FECHAR.load(std::sync::atomic::Ordering::SeqCst) != minha { return; }
        if !prazo_fecha(fechamento_de(FECHANDO.load(std::sync::atomic::Ordering::SeqCst))) { return; }
        if let Some(d) = sem_rede::pasta_de_dados() { agente::retirar(&d, std::process::id()); }
        app.exit(0);
    });
}

fn arquivo_do_lugar() -> Option<std::path::PathBuf> {
    sem_rede::pasta_de_dados().map(|p| lugar::arquivo(&p))
}

fn telas_do_sistema(app: &tauri::AppHandle) -> (Vec<lugar::Tela>, usize) {
    let ms = app.available_monitors().unwrap_or_default();
    let p = app.primary_monitor().ok().flatten().map(|p| *p.position());
    let telas = ms.iter().map(|m| {
        let a = m.work_area();
        lugar::Tela { x: a.position.x, y: a.position.y, w: a.size.width, h: a.size.height, escala: m.scale_factor() }
    }).collect();
    (telas, p.and_then(|p| ms.iter().position(|m| *m.position() == p)).unwrap_or(0))
}

/// A janela da folha, no lugar certo e na cor da folha. Visível desde o começo: escondida, o WebView2 recusa a criação
/// (0x80070578, achado no Giz Livre, no Bancada e no Giz na Tela em); quem cobre a espera é a abertura.
fn criar_folha(app: &tauri::AppHandle, n: lugar::Nascer) -> tauri::Result<()> {
    let (r, g, b) = FUNDO_DA_FOLHA;
    WebviewWindowBuilder::new(app, "folha", WebviewUrl::App("index.html".into()))
        .title("MC Livre")
        .inner_size(n.w, n.h)
        .position(n.x, n.y)
        .maximized(n.maximizada)
        .min_inner_size(lugar::LARGURA_MINIMA, lugar::ALTURA_MINIMA)
        .background_color(tauri::window::Color(r, g, b, 0xff))
        .additional_browser_args(sem_rede::SEM_REDE)
        .build()?;
    Ok(())
}

/// A janela do modo de exportar (exportar.rs): fora de todas as telas, sem botão na barra de tarefas, sem tomar o
/// foco (nem ao nascer nem depois), sem borda, com um perfil do WebView2 só dela (os argumentos diferentes da receita
/// não podem dividir o perfil com uma janela do professor que abra no meio).
fn criar_exportadora(app: &tauri::AppHandle) -> tauri::Result<()> {
    let telas: Vec<exportar::Tela> = app.available_monitors().unwrap_or_default().iter().map(|m| exportar::Tela {
        x: m.position().x, y: m.position().y, w: m.size().width, h: m.size().height, escala: m.scale_factor() }).collect();
    let (x, y) = exportar::lugar_ao_nascer(&telas, exportar::LARGURA, exportar::ALTURA)
        .ok_or_else(|| tauri::Error::WindowNotFound)?; // nenhum canto fora das telas: desiste sem aparecer
    let (r, g, b) = FUNDO_DA_FOLHA;
    let mut janela = WebviewWindowBuilder::new(app, "folha", WebviewUrl::App("index.html".into()))
        .title(idioma::t("main.mc_livre_exportando_agente"))
        .inner_size(exportar::LARGURA, exportar::ALTURA)
        .position(x, y)
        .decorations(false)
        .shadow(false)
        .skip_taskbar(true)
        .focused(false)
        .focusable(false)
        .background_color(tauri::window::Color(r, g, b, 0xff))
        .additional_browser_args(&exportar::argumentos_do_webview(sem_rede::SEM_REDE));
    // com dono escondido: fora do Alt+Tab desde o nascimento
    if let Some(dono) = exportar::dono_escondido() {
        janela = janela.owner_raw(windows::Win32::Foundation::HWND(dono as *mut std::ffi::c_void));
    }
    if let Some(perfil) = sem_rede::pasta_de_dados().map(|d| d.join("exportar").join("webview2")) {
        let _ = std::fs::create_dir_all(&perfil);
        sem_rede::esquecer_perfil(&perfil.join("EBWebView"));
        janela = janela.data_directory(perfil);
    }
    let w = janela.build()?;
    // e para mais longe ainda (o SetWindowPos não confere as telas)
    let (lx, ly) = exportar::longe_das_telas(&telas, exportar::LARGURA, exportar::ALTURA);
    let _ = w.set_position(tauri::PhysicalPosition::new(lx, ly));
    Ok(())
}

/// Guarda o lugar da folha ao fechar (minimizada, fica o da vez anterior).
fn guardar_lugar(w: &tauri::Window) {
    if w.is_minimized().unwrap_or(false) { return; }
    let (Ok(pos), Ok(tam), Some(arq)) = (w.outer_position(), w.inner_size(), arquivo_do_lugar()) else { return };
    let l = lugar::Lugar { x: pos.x, y: pos.y, w: tam.width, h: tam.height, maximizada: w.is_maximized().unwrap_or(false) };
    let _ = lugar::gravar_em(&arq, &l);
}

fn main() {
    // o instalador usa o idioma do Windows; o programa, o escolhido em Exibir → Idioma (sem escolha, o do Windows)
    idioma::usar_o_do_windows();
    // PDF e imagem pelo agente com o MC Livre fechado: sem instalador, sem abertura, sem caixa de aviso
    let so_exportar = exportar::pedido_nos_argumentos(std::env::args());
    if instalador::abertura_bloqueada(so_exportar) { std::process::exit(1); }
    if so_exportar {
        idioma::usar_o_guardado(sem_rede::pasta_de_dados().as_deref());
        exportar::ligar();
        exportar::vigiar_prazo();
        rodar();
        return;
    }
    // o zip de instalação (Instalar-MCLivre-<versão>.exe), --instalar e --desinstalar: antes da tela de abertura
    if let Some(codigo) = instalador::pedido() {
        std::process::exit(codigo);
    }
    idioma::usar_o_guardado(sem_rede::pasta_de_dados().as_deref());
    // A limpeza de temporários e o registro da instalação podem esperar pela primeira pintura.
    let salvo = arquivo_do_lugar().and_then(|a| lugar::ler_de(&a));
    abertura::mostrar(lugar::centro_guardado(salvo));
    instalador::conferir_instalacao();
    if let Some(perfil) = sem_rede::perfil_do_webview2() {
        sem_rede::esquecer_perfil(&perfil);
    }
    rodar();
}

fn rodar() {
    let so_exportar = exportar::ligado();
    let salvo = if so_exportar { None } else { arquivo_do_lugar().and_then(|a| lugar::ler_de(&a)) };
    let pedida = if so_exportar { None } else { dialogo::folha_dos_argumentos(std::env::args_os(), &std::env::current_dir().unwrap_or_default()) };
    let app = tauri::Builder::default()
        .manage(FolhaDoComando(std::sync::Mutex::new(pedida)))
        .manage(Arc::new(motor::MotorDaJanela::default()))
        .manage(dialogo::Liberados::default())
        .manage(Conversa::default())
        .invoke_handler(tauri::generate_handler![guardar_prova, calcular, calcular_latex, cancelar_calculo, simplificar, folha_para_texto, texto_para_folha,
            gravar_recuperacao, ler_recuperacao, descartar_recuperacao, listar_constantes, gerar_pdf, menu_ia, sair, listar_catalogo, listar_ajuda, titulo,
            abertura_pronta, copiar_imagem, escolher_arquivo, ler_arquivo, gravar_arquivo, folha_do_comando,
            agente_anunciar, agente_pedido, agente_responder, escolher_pasta, modo_exportar, fechar_pagina, idioma_da_tela, escolher_idioma,
            pagina::abrir_pagina])
        .setup(move |app| {
            // o motor abre em paralelo com o WebView2; se não abrir, a tela some e fica o aviso
            let h = app.handle().clone();
            std::thread::spawn(move || {
                let m = h.state::<Arc<motor::MotorDaJanela>>();
                if m.aquecer().is_err() && !so_exportar && !m.saindo() {
                    abertura::falhar(abertura::Falha::Motor);
                }
                abertura::motor_pronto();
            });
            if so_exportar {
                // sem caixa de aviso: o agente recebe a recusa pelo servidor (a janela não respondeu)
                return criar_exportadora(app.handle()).map_err(|e| e.into());
            }
            let (telas, principal) = telas_do_sistema(app.handle());
            let n = lugar::ao_nascer(&telas, principal, salvo).unwrap_or(lugar::Nascer {
                x: 80.0, y: 60.0, w: lugar::LARGURA_PADRAO, h: lugar::ALTURA_PADRAO, maximizada: false });
            // uma segunda tentativa: o WebView2 às vezes recusa a primeira logo depois de uma queda
            if criar_folha(app.handle(), n).is_err() {
                std::thread::sleep(std::time::Duration::from_millis(600));
                if let Some(meia) = app.get_webview_window("folha") { let _ = meia.destroy(); }
                if let Err(e) = criar_folha(app.handle(), n) {
                    abertura::falhar(abertura::Falha::Janela);
                    return Err(e.into());
                }
            }
            let h = app.handle().clone();
            abertura::vigiar_folha(move || {
                if let Some(folha) = h.get_webview_window("folha") { let _ = folha.reload(); }
            });
            Ok(())
        })
        .on_window_event(|w, ev| {
            if let WindowEvent::CloseRequested { api, .. } = ev {
                if w.label() == "folha" {
                    let agora = fechamento_de(FECHANDO.load(std::sync::atomic::Ordering::SeqCst));
                    let (acao, depois) = ao_pedir_fechar(w.label(), exportar::ligado(), agora);
                    if acao != AoFechar::Fechar {
                        FECHANDO.store(match depois { Fechamento::Aberta => ABERTA, Fechamento::EsperandoPagina => ESPERANDO,
                            Fechamento::PaginaCuida => CUIDANDO }, std::sync::atomic::Ordering::SeqCst);
                        api.prevent_close();
                        guardar_lugar(w);
                        // a página guarda a cópia e chama `sair` (ou pergunta, se a cópia falhar)
                        if let Some(pagina) = w.app_handle().get_webview_window("folha") {
                            let _ = pagina.eval("window.dispatchEvent(new Event('mclivre-fechar'))");
                        }
                        if acao == AoFechar::AvisarEContar { contar_prazo_de_fechar(w.app_handle().clone()); }
                        return;
                    }
                    if !exportar::ligado() && agora == Fechamento::Aberta { guardar_lugar(w); }
                    // a janela sai do abertos.json (o agente não espera mais por ela)
                    if let Some(d) = sem_rede::pasta_de_dados() { agente::retirar(&d, std::process::id()); }
                }
            }
        })
        .build(tauri::generate_context!());
    match app {
        // toda saída passa aqui (X, Sair, prazo do fechar): o motor recebe o pedido de saída e, passado
        // PRAZO_SAIR, é encerrado à força (prova da rc.1 na VM, achado 2)
        Ok(app) => app.run(|h, ev| {
            if let tauri::RunEvent::Exit = ev { h.state::<Arc<motor::MotorDaJanela>>().encerrar(motor::PRAZO_SAIR); }
        }),
        Err(_) if exportar::ligado() => std::process::exit(1),
        Err(_) => {
            // a caixa de aviso já apareceu (falhar); sem ela (erro antes da janela), aparece agora
            abertura::falhar(abertura::Falha::Janela);
            std::process::exit(1);
        }
    }
}

#[cfg(test)]
mod testes_fechar {
    use super::{ao_pedir_fechar, prazo_fecha, AoFechar, Fechamento};

    // prova da rc.1 na VM, achado 2: toda saída da janela encerra o motor com prazo curto
    #[test]
    fn toda_saida_encerra_o_motor() {
        let fonte = include_str!("main.rs");
        let fim = &fonte[fonte.find("Ok(app) => app.run(").unwrap()..];
        assert!(fim[..400].contains("RunEvent::Exit") && fim[..400].contains("encerrar(motor::PRAZO_SAIR)"), "{}", &fim[..400]);
        let sair = &fonte[fonte.find("fn sair(app").unwrap()..];
        let sair = &sair[..sair.find("app.exit(0)").unwrap()];
        assert!(sair.contains("encerrar(motor::PRAZO_SAIR)"), "Sair e \"Sair mesmo assim\" passam por aqui");
        assert_eq!(crate::motor::PRAZO_SAIR, std::time::Duration::from_secs(1));
    }

    #[test]
    fn so_a_folha_espera_e_o_segundo_x_sem_resposta_fecha() {
        assert_eq!(ao_pedir_fechar("folha", false, Fechamento::Aberta), (AoFechar::AvisarEContar, Fechamento::EsperandoPagina));
        assert_eq!(ao_pedir_fechar("folha", false, Fechamento::EsperandoPagina).0, AoFechar::Fechar, "segundo X fecha na hora");
        assert_eq!(ao_pedir_fechar("folha", true, Fechamento::Aberta).0, AoFechar::Fechar, "a janela de exportar não tem o que guardar");
        assert_eq!(ao_pedir_fechar("outra", false, Fechamento::Aberta).0, AoFechar::Fechar);
        assert!(super::PRAZO_FECHAR.as_millis() > 3000, "maior que o prazo da página (PRAZO_FECHAR_MS)");
    }

    /// reauditoria, achado 4: a página respondeu (a cópia falhou e ela pergunta): nem o prazo nem outro X fecham.
    #[test]
    fn r04_pagina_que_respondeu_segura_a_janela() {
        assert!(prazo_fecha(Fechamento::EsperandoPagina), "página travada: o prazo fecha");
        assert!(!prazo_fecha(Fechamento::PaginaCuida), "a página respondeu com falha: o prazo não fecha");
        assert!(!prazo_fecha(Fechamento::Aberta), "a pessoa escolheu Não sair: o prazo velho não fecha");
        assert_eq!(ao_pedir_fechar("folha", false, Fechamento::PaginaCuida), (AoFechar::SoAvisar, Fechamento::PaginaCuida));
        // depois do "Não sair", o próximo X recomeça com aviso e prazo
        assert_eq!(ao_pedir_fechar("folha", false, Fechamento::Aberta).0, AoFechar::AvisarEContar);
    }
}

#[cfg(test)]
mod testes_titulo {
    use super::titulo_da_janela;

    #[test]
    fn titulo_com_o_nome_do_arquivo() {
        assert_eq!(titulo_da_janela("conta.mcl"), "conta.mcl · MC Livre");
        assert_eq!(titulo_da_janela("  "), "MC Livre");
        assert_eq!(titulo_da_janela("a\nb.mcl"), "ab.mcl · MC Livre");
        assert_eq!(titulo_da_janela(&"x".repeat(500)).chars().count(), 120 + " · MC Livre".chars().count());
    }
}

#[cfg(test)]
mod testes_pedido {
    use super::pedido_de_regioes;
    use serde_json::json;

    #[test]
    fn folha_vai_junto_quando_vem() {
        let p = pedido_de_regioes(json!([]), Some(json!({ "casas": 2, "substituir": true }))).unwrap();
        assert_eq!(p, json!({ "regioes": [], "folha": { "casas": 2, "substituir": true } }));
        assert_eq!(pedido_de_regioes(json!([]), None).unwrap(), json!({ "regioes": [] }));
        assert!(pedido_de_regioes(json!([]), Some(json!("x"))).is_err());
        assert!(pedido_de_regioes(json!({}), None).is_err());
    }
}

#[cfg(test)]
mod testes_manifesto {
    const MANIFESTO: &str = include_str!("../mclivre.manifest");

    #[test]
    fn manifesto_completo_e_so_ascii() {
        // um acento no manifesto quebra a abertura do exe (erro 14001, lado a lado)
        assert!(MANIFESTO.is_ascii());
        for item in ["Microsoft.Windows.Common-Controls", r#"level="asInvoker""#, r#"uiAccess="false""#,
                     "{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}", "PerMonitorV2", "true/pm"] {
            assert!(MANIFESTO.contains(item), "falta {item}");
        }
    }
}

/// Os pedidos ao motor não prendem as linhas do tokio: o Cancelar, os arquivos da página e os outros comandos
/// assíncronos rodam no mesmo tokio e chegam na hora, mesmo com contas lentas na fila da trava do motor.
#[cfg(test)]
mod testes_no_motor {
    use super::no_motor;
    use crate::motor::{localizar, ComandoMotor, MotorDaJanela};
    use std::sync::Arc;
    use std::time::{Duration, Instant};

    /// um motor de mentira: cada pedido leva 3 s (como a conta lenta) e o cancelar é ignorado.
    const LENTO: &str = "import sys, json, time\n\
        while True:\n    l = sys.stdin.readline()\n    if not l: break\n    o = json.loads(l)\n\
        \x20   if set(o) == {'cancelar'}: continue\n    time.sleep(3)\n\
        \x20   print(json.dumps({'id': o['id'], 'resultado': {'blocos': []}}), flush=True)\n";

    #[test]
    fn cancelar_e_comando_curto_nao_esperam_a_conta_lenta() {
        let cmd = localizar().expect("rode `uv sync` em motor/ antes");
        let motor = Arc::new(MotorDaJanela::default());
        motor.instalar_para_teste(&ComandoMotor { programa: cmd.programa.clone(),
            args: vec!["-c".into(), LENTO.into()], pasta: cmd.pasta.clone() }).unwrap();
        // tokio com 2 linhas (o Tauri abre uma por processador): o tokio lê TOKIO_WORKER_THREADS ao montar
        std::env::set_var("TOKIO_WORKER_THREADS", "2");
        let rt = tauri::async_runtime::TokioRuntime::new().unwrap();
        std::env::remove_var("TOKIO_WORKER_THREADS");
        assert_eq!(rt.metrics().num_workers(), 2);
        let inicio = Instant::now();
        // dois pedidos pelo caminho dos comandos (calcular_latex, folha_para_texto...)
        let contas: Vec<_> = (0..2).map(|i| {
            let m = Arc::clone(&motor);
            rt.spawn(async move { no_motor(m, serde_json::json!({ "regioes": [], "n": i })).await })
        }).collect();
        std::thread::sleep(Duration::from_millis(300));
        // o cancelar_calculo e um comando curto chegam de fora do tokio, como pelo laço principal da janela
        let pedido_em = Instant::now();
        let m = Arc::clone(&motor);
        let cancelar = rt.spawn(async move { let espera = pedido_em.elapsed(); m.cancelar(); espera });
        let curto = rt.spawn(async move { pedido_em.elapsed() });
        let espera_cancelar = rt.block_on(cancelar).unwrap();
        let espera_curto = rt.block_on(curto).unwrap();
        let ids: Vec<u64> = contas.into_iter()
            .map(|c| rt.block_on(c).unwrap().unwrap()["id"].as_u64().unwrap()).collect();
        eprintln!("cancelar esperou {} ms; comando curto esperou {} ms; contas em {} ms",
            espera_cancelar.as_millis(), espera_curto.as_millis(), inicio.elapsed().as_millis());
        let mut ordem = ids.clone();
        ordem.sort();
        assert_eq!(ordem, vec![1, 2], "as duas contas responderam, uma de cada vez");
        assert!(espera_cancelar < Duration::from_millis(200), "o cancelar esperou {espera_cancelar:?}");
        assert!(espera_curto < Duration::from_millis(200), "o comando curto esperou {espera_curto:?}");
    }

    /// trava de fonte: comando `async` novo que fale com o motor passa pelo `no_motor`, e o `no_motor` usa o
    /// `spawn_blocking`. O motor guardado no Tauri é o `Arc` (outro tipo no `state` faria o comando falhar).
    #[test]
    fn todo_pedido_async_ao_motor_passa_pelo_spawn_blocking() {
        let fonte = include_str!("main.rs");
        let codigo = &fonte[..fonte.find("#[cfg(test)]").unwrap()];
        let ajudante = &codigo[codigo.find("async fn no_motor(").unwrap()..];
        let ajudante = &ajudante[..ajudante.find("\n}\n").unwrap()];
        let bloqueio = ajudante.find("spawn_blocking(").expect("o no_motor usa o spawn_blocking");
        assert!(ajudante[bloqueio..].contains(".pedir("), "o pedir fica dentro do spawn_blocking:\n{ajudante}");
        assert!(!ajudante[..bloqueio].contains(".pedir("), "nenhum pedir antes do spawn_blocking:\n{ajudante}");
        for pedaco in codigo.split("async fn ").skip(1) {
            let corpo = &pedaco[..pedaco.find("\n}\n").unwrap_or(pedaco.len())];
            if corpo.starts_with("no_motor(") { continue; }
            for proibido in [".pedir(", ".calcular(", ".aquecer("] {
                assert!(!corpo.contains(proibido), "async fn {} chama {proibido} fora do no_motor",
                    &corpo[..corpo.find('(').unwrap()]);
            }
        }
        assert!(codigo.matches("no_motor(motor.inner().clone(),").count() >= 9, "os 9 comandos do motor");
        assert!(!codigo.contains("State<'_, motor::MotorDaJanela>") && !codigo.contains("state::<motor::MotorDaJanela>"));
    }
}
