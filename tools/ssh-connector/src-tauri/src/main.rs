#![cfg_attr(
  all(not(debug_assertions), target_os = "windows"),
  windows_subsystem = "windows"
)]

mod server_store;
mod ssh_manager;
mod safe_storage;
mod ai_service;

use server_store::ServerStore;
use ssh_manager::SshManager;
use safe_storage::SafeStorage;
use ai_service::AiService;
use once_cell::sync::Lazy;
use tauri::State;

static SERVER_STORE: Lazy<ServerStore> = Lazy::new(ServerStore::new);
static SSH_MANAGER: Lazy<SshManager> = Lazy::new(SshManager::new);
static SAFE_STORAGE: Lazy<SafeStorage> = Lazy::new(SafeStorage::new);
static AI_SERVICE: Lazy<AiService> = Lazy::new(AiService::new);

fn main() {
  ssh_manager::init_debug_mode();
  tauri::Builder::default()
    .manage(SERVER_STORE.clone())
    .manage(SSH_MANAGER.clone())
    .manage(SAFE_STORAGE.clone())
    .manage(AI_SERVICE.clone())
    .invoke_handler(tauri::generate_handler![
      get_servers,
      save_server,
      delete_server,
      ssh_connect,
      ssh_disconnect,
      ssh_send_input,
      ssh_resize,
      get_password,
      save_password,
      delete_password,
      ai_analyze
    ])
    .run(tauri::generate_context!())
    .expect("error while running tauri application");
}

#[tauri::command]
async fn get_servers(state: State<'_, ServerStore>) -> Result<Vec<serde_json::Value>, String> {
  state.get_servers().map_err(|e| e.to_string())
}

#[tauri::command]
async fn save_server(state: State<'_, ServerStore>, server: serde_json::Value) -> Result<(), String> {
  state.save_server(&server).map_err(|e| e.to_string())
}

#[tauri::command]
async fn delete_server(state: State<'_, ServerStore>, id: String) -> Result<(), String> {
  state.delete_server(&id).map_err(|e| e.to_string())
}

#[tauri::command]
async fn ssh_connect(
  state: State<'_, SshManager>,
  server_store: State<'_, ServerStore>,
  safe_storage: State<'_, SafeStorage>,
  app_handle: tauri::AppHandle,
  server_id: String
) -> Result<(), String> {
  state.connect(&server_id, &server_store, &safe_storage, &app_handle).await
}

#[tauri::command]
async fn ssh_disconnect(state: State<'_, SshManager>) -> Result<(), String> {
  state.disconnect().await
}

#[tauri::command]
async fn ssh_send_input(state: State<'_, SshManager>, text: String) -> Result<(), String> {
  state.send_input(&text).await
}

#[tauri::command]
async fn ssh_resize(state: State<'_, SshManager>, cols: u32, rows: u32) -> Result<(), String> {
  state.resize(cols, rows).await
}

#[tauri::command]
async fn get_password(state: State<'_, SafeStorage>, server_id: String) -> Result<String, String> {
  state.get_password(&server_id).map_err(|e| e.to_string())
}

#[tauri::command]
async fn save_password(state: State<'_, SafeStorage>, server_id: String, password: String) -> Result<(), String> {
  state.save_password(&server_id, &password).map_err(|e| e.to_string())
}

#[tauri::command]
async fn delete_password(state: State<'_, SafeStorage>, server_id: String) -> Result<(), String> {
  state.delete_password(&server_id).map_err(|e| e.to_string())
}

#[tauri::command]
async fn ai_analyze(state: State<'_, AiService>, input: String) -> Result<String, String> {
  state.analyze(&input).map_err(|e| e.to_string())
}
