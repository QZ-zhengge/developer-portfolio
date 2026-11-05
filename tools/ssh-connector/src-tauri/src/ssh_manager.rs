use std::sync::{Arc, Mutex};
use std::sync::atomic::{AtomicBool, Ordering};
use std::io::{Read, Write};
use std::time::Duration;
use tauri::{AppHandle, Manager};
use tokio::task;

use crate::server_store::ServerStore;
use crate::safe_storage::SafeStorage;

const DEBUG_MODE_ENV: &str = "SSH_CONNECTOR_DEBUG";
static DEBUG_ENABLED: AtomicBool = AtomicBool::new(false);

pub fn init_debug_mode() {
    let enabled = std::env::var(DEBUG_MODE_ENV)
        .map(|v| matches!(v.as_str(), "1" | "true" | "yes" | "on"))
        .unwrap_or(false);
    DEBUG_ENABLED.store(enabled, Ordering::SeqCst);
}

fn is_debug() -> bool {
    DEBUG_ENABLED.load(Ordering::SeqCst)
}

fn debug_log(msg: &str) {
    if is_debug() {
        eprintln!("[DEBUG] {}", msg);
    }
}

struct ConnectionState {
    session: Option<ssh2::Session>,
    channel: Option<ssh2::Channel>,
    connected: AtomicBool,
}

pub struct SshManager {
    state: Arc<Mutex<ConnectionState>>,
    app_handle: Arc<Mutex<Option<AppHandle>>>,
}

impl SshManager {
    pub fn new() -> Self {
        SshManager {
            state: Arc::new(Mutex::new(ConnectionState {
                session: None,
                channel: None,
                connected: AtomicBool::new(false),
            })),
            app_handle: Arc::new(Mutex::new(None)),
        }
    }

    fn emit_log(&self, message: &str) {
        debug_log(message);
        if is_debug() {
            if let Some(app) = &*self.app_handle.lock().unwrap() {
                let _ = app.emit_all("ssh-debug", serde_json::json!({ 
                    "content": format!("[DEBUG] {}\n", message) 
                }));
            }
        }
    }

    pub async fn connect(
        &self,
        server_id: &str,
        server_store: &ServerStore,
        safe_storage: &SafeStorage,
        app_handle: &AppHandle,
    ) -> Result<(), String> {
        let _ = self.disconnect().await;

        *self.app_handle.lock().unwrap() = Some(app_handle.clone());

        self.emit_log(&format!("开始连接服务器: {}", server_id));

        let server = server_store.get_server(server_id)
            .map_err(|e| {
                let msg = format!("读取服务器配置失败: {}", e);
                self.emit_log(&msg);
                msg
            })?
            .ok_or_else(|| {
                let msg = "服务器不存在".to_string();
                self.emit_log(&msg);
                msg
            })?;

        let host = server.get("host")
            .and_then(|v| v.as_str())
            .ok_or_else(|| {
                let msg = "缺少服务器地址".to_string();
                self.emit_log(&msg);
                msg
            })?;
        
        let port = server.get("port")
            .and_then(|v| v.as_u64())
            .unwrap_or(22) as u16;
        
        let username = server.get("username")
            .and_then(|v| v.as_str())
            .ok_or_else(|| {
                let msg = "缺少用户名".to_string();
                self.emit_log(&msg);
                msg
            })?;

        let auth_type = server.get("auth_type")
            .and_then(|v| v.as_str())
            .unwrap_or("password");

        self.emit_log(&format!("服务器信息: {}@{}:{} 认证方式: {}", username, host, port, auth_type));

        let password = if auth_type == "password" {
            safe_storage.get_password(server_id)
                .map_err(|e| {
                    let msg = format!("读取密码失败: {}", e);
                    self.emit_log(&msg);
                    msg
                })?
        } else {
            String::new()
        };

        self.emit_log(&format!("密码读取状态: {}", if password.is_empty() { "空(密钥认证)" } else { "已获取" }));

        let app_clone = app_handle.clone();
        let state_arc = self.state.clone();
        let host_clone = host.to_string();
        let username_clone = username.to_string();
        let auth_type_clone = auth_type.to_string();
        let password_clone = password;

        let result = task::spawn_blocking(move || {
            let app = app_clone.clone();
            
            let _ = app.emit_all("ssh-output", serde_json::json!({ 
                "content": "[DEBUG] 正在建立TCP连接...\n" 
            }));

            let tcp = match std::net::TcpStream::connect((host_clone.as_str(), port)) {
                Ok(tcp) => {
                    let _ = app.emit_all("ssh-output", serde_json::json!({ 
                        "content": "[DEBUG] TCP连接成功\n" 
                    }));
                    tcp
                },
                Err(e) => {
                    let msg = format!("TCP连接失败: {}", e);
                    let _ = app.emit_all("ssh-output", serde_json::json!({ 
                        "content": format!("[DEBUG] {}\n", msg) 
                    }));
                    return Err(msg);
                }
            };

            let _ = app.emit_all("ssh-output", serde_json::json!({ 
                "content": "[DEBUG] 正在创建SSH会话...\n" 
            }));

            let mut sess = match ssh2::Session::new() {
                Ok(sess) => sess,
                Err(e) => {
                    let msg = format!("创建会话失败: {}", e);
                    let _ = app.emit_all("ssh-output", serde_json::json!({ 
                        "content": format!("[DEBUG] {}\n", msg) 
                    }));
                    return Err(msg);
                }
            };

            let _ = app.emit_all("ssh-output", serde_json::json!({ 
                "content": "[DEBUG] 正在设置TCP流...\n" 
            }));

            sess.set_tcp_stream(tcp);

            let _ = app.emit_all("ssh-output", serde_json::json!({ 
                "content": "[DEBUG] 正在进行SSH握手...\n" 
            }));

            if let Err(e) = sess.handshake() {
                let msg = format!("握手失败: {}", e);
                let _ = app.emit_all("ssh-output", serde_json::json!({ 
                    "content": format!("[DEBUG] {}\n", msg) 
                }));
                return Err(msg);
            }

            let _ = app.emit_all("ssh-output", serde_json::json!({ 
                "content": "[DEBUG] SSH握手成功\n" 
            }));

            let _ = app.emit_all("ssh-output", serde_json::json!({ 
                "content": format!("[DEBUG] SSH版本: {}\n", sess.banner().unwrap_or("unknown")) 
            }));

            if auth_type_clone == "password" {
                let _ = app.emit_all("ssh-output", serde_json::json!({ 
                    "content": "[DEBUG] 正在进行密码认证...\n" 
                }));

                if let Err(e) = sess.userauth_password(&username_clone, &password_clone) {
                    let msg = format!("密码认证失败: {}", e);
                    let _ = app.emit_all("ssh-output", serde_json::json!({ 
                        "content": format!("[DEBUG] {}\n", msg) 
                    }));
                    return Err(msg);
                }
            } else {
                let _ = app.emit_all("ssh-output", serde_json::json!({ 
                    "content": "[DEBUG] 正在进行密钥认证...\n" 
                }));

                if let Err(e) = sess.userauth_agent(&username_clone) {
                    let msg = format!("密钥认证失败: {}", e);
                    let _ = app.emit_all("ssh-output", serde_json::json!({ 
                        "content": format!("[DEBUG] {}\n", msg) 
                    }));
                    return Err(msg);
                }
            }

            if !sess.authenticated() {
                let msg = "认证失败".to_string();
                let _ = app.emit_all("ssh-output", serde_json::json!({ 
                    "content": format!("[DEBUG] {}\n", msg) 
                }));
                return Err(msg);
            }

            let _ = app.emit_all("ssh-output", serde_json::json!({ 
                "content": "[DEBUG] 认证成功\n" 
            }));

            let _ = app.emit_all("ssh-output", serde_json::json!({ 
                "content": "[DEBUG] 正在创建shell通道...\n" 
            }));

            let mut channel = match sess.channel_session() {
                Ok(channel) => channel,
                Err(e) => {
                    let msg = format!("创建通道失败: {}", e);
                    let _ = app.emit_all("ssh-output", serde_json::json!({ 
                        "content": format!("[DEBUG] {}\n", msg) 
                    }));
                    return Err(msg);
                }
            };

            let _ = app.emit_all("ssh-output", serde_json::json!({ 
                "content": "[DEBUG] 正在请求PTY...\n" 
            }));

            if let Err(e) = channel.request_pty("xterm", None, None) {
                let _ = app.emit_all("ssh-output", serde_json::json!({ 
                    "content": format!("[DEBUG] PTY请求失败: {}，继续尝试...\n", e) 
                }));
            }

            let _ = app.emit_all("ssh-output", serde_json::json!({ 
                "content": "[DEBUG] 正在启动shell...\n" 
            }));

            if let Err(e) = channel.shell() {
                let msg = format!("启动shell失败: {}", e);
                let _ = app.emit_all("ssh-output", serde_json::json!({ 
                    "content": format!("[DEBUG] {}\n", msg) 
                }));
                return Err(msg);
            }

            let _ = app.emit_all("ssh-output", serde_json::json!({ 
                "content": "[DEBUG] Shell启动成功\n" 
            }));

            {
                let mut state = state_arc.lock().unwrap();
                state.session = Some(sess);
                state.channel = Some(channel);
                state.connected.store(true, Ordering::SeqCst);
            }

            let _ = app.emit_all("ssh-output", serde_json::json!({ 
                "content": format!("已连接到 {}@{}:{}\n", username_clone, host_clone, port) 
            }));

            Ok(())
        }).await;

        match result {
            Ok(Ok(())) => {
                self.emit_log("连接任务完成");
                self.start_reading().await;
                Ok(())
            },
            Ok(Err(e)) => {
                self.emit_log(&format!("连接失败: {}", e));
                Err(e)
            },
            Err(e) => {
                let msg = format!("连接任务异常: {}", e);
                self.emit_log(&msg);
                Err(msg)
            }
        }
    }

    async fn start_reading(&self) {
        let app_handle_arc = self.app_handle.clone();
        let state_arc = self.state.clone();

        self.emit_log("开始读取通道数据");

        task::spawn_blocking(move || {
            let app_opt = app_handle_arc.lock().unwrap().clone();
            if let Some(app) = app_opt {
                {
                    let state = state_arc.lock().unwrap();
                    if let Some(session) = &state.session {
                        session.set_blocking(false);
                        session.set_timeout(100);
                    }
                }

                loop {
                    if !state_arc.lock().unwrap().connected.load(Ordering::SeqCst) {
                        let _ = app.emit_all("ssh-output", serde_json::json!({ 
                            "content": "[DEBUG] 连接已断开，停止读取\n" 
                        }));
                        break;
                    }

                    let mut buffer = vec![0u8; 4096];
                    let read_result = {
                        let mut state = state_arc.lock().unwrap();
                        state.channel.as_mut().map(|channel| channel.read(&mut buffer))
                    };

                    match read_result {
                        Some(Ok(0)) => {
                            let _ = app.emit_all("ssh-output", serde_json::json!({ 
                                "content": "[DEBUG] 通道关闭\n连接已断开\n" 
                            }));
                            state_arc.lock().unwrap().connected.store(false, Ordering::SeqCst);
                            let _ = app.emit_all("ssh-disconnected", ());
                            break;
                        }
                        Some(Ok(n)) => {
                            let content = String::from_utf8_lossy(&buffer[..n]).to_string();
                            let _ = app.emit_all("ssh-output", serde_json::json!({ "content": content }));
                        }
                        Some(Err(e)) => {
                            if e.kind() == std::io::ErrorKind::WouldBlock {
                                std::thread::sleep(Duration::from_millis(10));
                                continue;
                            }
                            let _ = app.emit_all("ssh-output", serde_json::json!({ 
                                "content": format!("[DEBUG] 读取错误: {}\n", e) 
                            }));
                            state_arc.lock().unwrap().connected.store(false, Ordering::SeqCst);
                            let _ = app.emit_all("ssh-disconnected", ());
                            break;
                        }
                        None => {
                            let _ = app.emit_all("ssh-output", serde_json::json!({ 
                                "content": "[DEBUG] 通道不存在，停止读取\n" 
                            }));
                            break;
                        }
                    }
                }
            }
        });
    }

    pub async fn disconnect(&self) -> Result<(), String> {
        self.emit_log("正在断开连接");

        {
            let mut state = self.state.lock().unwrap();
            state.connected.store(false, Ordering::SeqCst);
            
            if let Some(channel) = &mut state.channel {
                let _ = channel.close();
                let _ = channel.wait_close();
                self.emit_log("通道已关闭");
            } else {
                self.emit_log("通道不存在");
            }
            
            state.channel = None;
            state.session = None;
        }
        
        self.emit_log("连接已断开");

        if let Some(app) = &*self.app_handle.lock().unwrap() {
            let _ = app.emit_all("ssh-disconnected", ());
        }

        Ok(())
    }

    pub async fn send_input(&self, text: &str) -> Result<(), String> {
        let mut state = self.state.lock().unwrap();
        
        if let Some(channel) = state.channel.as_mut() {
            let n = channel.write(text.as_bytes())
                .map_err(|e| format!("发送失败: {}", e))?;
            
            if n == text.len() {
                Ok(())
            } else {
                Err(format!("发送不完整: 发送了{}字节，期望{}字节", n, text.len()))
            }
        } else {
            Err("未连接".to_string())
        }
    }

    pub async fn resize(&self, cols: u32, rows: u32) -> Result<(), String> {
        let mut state = self.state.lock().unwrap();
        
        if let Some(channel) = state.channel.as_mut() {
            channel.request_pty_size(cols, rows, None, None)
                .map_err(|e| format!("窗口调整失败: {}", e))
        } else {
            Err("未连接".to_string())
        }
    }
}

impl Clone for SshManager {
    fn clone(&self) -> Self {
        SshManager {
            state: self.state.clone(),
            app_handle: self.app_handle.clone(),
        }
    }
}

impl Default for SshManager {
    fn default() -> Self {
        SshManager::new()
    }
}
