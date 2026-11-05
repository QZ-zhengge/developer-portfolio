/*
内网穿透客户端主程序
支持无头模式(命令行)和GUI模式(嵌入式Web界面)
*/
package main

import (
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"os/exec"
	"os/signal"
	"runtime"
	"strings"
	"sync"
	"syscall"
	"time"
)

// 常量
const (
	Version          = "1000"
	DefaultServerPort = 7000
	DefaultGUIPort    = 7300
)

// 类型定义
type TunnelInfo struct {
	ID         string `json:"id"`
	Name       string `json:"name"`
	LocalAddr  string `json:"local_addr"`
	RemotePort int    `json:"remote_port"`
	Status     string `json:"status"`
}

type TunnelConfig struct {
	Name       string `json:"name"`
	LocalAddr  string `json:"local_addr"`
	RemotePort int    `json:"remote_port"`
}

type Config struct {
	ServerAddr    string         `json:"server_addr"`
	AuthKey       string         `json:"auth_key"`
	ClientID      string         `json:"client_id"`
	ClientName    string         `json:"client_name"`
	Tunnels       []TunnelConfig `json:"tunnels"`
	AutoReconnect bool           `json:"auto_reconnect"`
	ReconnectWait int            `json:"reconnect_wait"`
	GUIPort       int            `json:"gui_port"`
}

type App struct {
	config     *Config
	conn       net.Conn
	mu         sync.RWMutex
	tunnels    map[string]*TunnelInfo
	connected  bool
	quit       chan struct{}
	httpServer *http.Server
	status     string
	lastError  string
}

// 协议消息类型
const (
	TypeHandshake     = 0x01
	TypeHandshakeAck  = 0x02
	TypeCreateTunnel  = 0x03
	TypeTunnelCreated = 0x04
	TypeTunnelError   = 0x05
	TypeCloseTunnel   = 0x06
	TypeProxyData     = 0x07
	TypeHeartbeat     = 0x08
)

// 主函数
func main() {
	serverAddr := flag.String("server", "", "服务器地址 (例: 192.0.2.1:7000)")
	authKey := flag.String("auth", "", "认证密钥")
	clientID := flag.String("id", "", "客户端ID (留空则自动生成)")
	clientName := flag.String("name", "", "客户端名称")
	configFile := flag.String("config", "", "配置文件路径")
	guiPort := flag.Int("gui", DefaultGUIPort, "Web界面端口")
	headless := flag.Bool("headless", false, "无头模式 (不启动Web界面)")
	localAddr := flag.String("local", "127.0.0.1:8080", "本地服务地址")
	remotePort := flag.Int("remote", 0, "远程端口 (0表示自动分配)")
	tunnelName := flag.String("tunnel", "web", "隧道名称")
	flag.Parse()

	config := loadConfig(*configFile)

	if *serverAddr != "" {
		config.ServerAddr = *serverAddr
	}
	if *authKey != "" {
		config.AuthKey = *authKey
	}
	if *clientName != "" {
		config.ClientName = *clientName
	}
	if *guiPort > 0 {
		config.GUIPort = *guiPort
	}

	if *clientID != "" {
		config.ClientID = *clientID
	} else if config.ClientID == "" {
		config.ClientID = generateClientID()
	}

	app := NewApp(config)
	app.saveConfig()

	sigChan := make(chan os.Signal, 1)
	signal.Notify(sigChan, syscall.SIGINT, syscall.SIGTERM)

	go func() {
		<-sigChan
		fmt.Println("\n正在关闭...")
		app.Stop()
		os.Exit(0)
	}()

	if !*headless {
		go app.StartGUI()
		time.Sleep(300 * time.Millisecond)
	}

	if config.ServerAddr != "" {
		if err := app.Connect(); err != nil {
			log.Printf("连接失败: %v", err)
			app.lastError = err.Error()
		}
	}

	for _, tc := range config.Tunnels {
		app.CreateTunnel(&TunnelConfig{
			Name:       tc.Name,
			LocalAddr:  tc.LocalAddr,
			RemotePort: tc.RemotePort,
		})
	}

	if *localAddr != "" {
		app.CreateTunnel(&TunnelConfig{
			Name:       *tunnelName,
			LocalAddr:  *localAddr,
			RemotePort: *remotePort,
		})
	}

	fmt.Println("\n按 Ctrl+C 退出...")
	select {}
}

// 应用方法
func NewApp(config *Config) *App {
	if config.ReconnectWait == 0 {
		config.ReconnectWait = 5
	}
	if config.GUIPort == 0 {
		config.GUIPort = DefaultGUIPort
	}
	if config.ClientName == "" {
		config.ClientName = "Client-" + config.ClientID[:8]
	}

	return &App{
		config:  config,
		tunnels: make(map[string]*TunnelInfo),
		quit:    make(chan struct{}),
		status:  "disconnected",
	}
}

func (a *App) Connect() error {
	addr := a.config.ServerAddr
	if !strings.Contains(addr, ":") {
		addr = fmt.Sprintf("%s:%d", addr, DefaultServerPort)
	}

	log.Printf("正在连接服务器: %s", addr)

	conn, err := net.DialTimeout("tcp", addr, 10*time.Second)
	if err != nil {
		return fmt.Errorf("连接失败: %w", err)
	}

	handshake := struct {
		Type       string `json:"type"`
		ClientID   string `json:"client_id"`
		ClientName string `json:"client_name"`
		AuthKey    string `json:"auth_key"`
		Version    string `json:"version"`
	}{
		Type:       "handshake",
		ClientID:   a.config.ClientID,
		ClientName: a.config.ClientName,
		AuthKey:    a.config.AuthKey,
		Version:    Version,
	}

	data, _ := json.Marshal(handshake)
	if err := a.writeMessage(conn, TypeHandshake, data); err != nil {
		conn.Close()
		return fmt.Errorf("发送握手失败: %w", err)
	}

	resp, err := a.readMessage(conn)
	if err != nil {
		conn.Close()
		return fmt.Errorf("读取响应失败: %w", err)
	}

	if resp.Type != TypeHandshakeAck {
		conn.Close()
		return fmt.Errorf("握手失败: 收到消息类型 %d", resp.Type)
	}

	var ack struct {
		Code    int    `json:"code"`
		Message string `json:"message"`
	}
	json.Unmarshal(resp.Payload, &ack)
	if ack.Code != 200 {
		conn.Close()
		return fmt.Errorf("服务器拒绝: %s", ack.Message)
	}

	a.mu.Lock()
	a.conn = conn
	a.connected = true
	a.status = "connected"
	a.mu.Unlock()

	log.Printf("连接成功!")
	go a.messageLoop()
	go a.heartbeatLoop()

	return nil
}

func (a *App) Disconnect() {
	a.mu.Lock()
	defer a.mu.Unlock()

	close(a.quit)
	if a.conn != nil {
		a.conn.Close()
	}
	a.connected = false
	a.status = "disconnected"
}

func (a *App) messageLoop() {
	for {
		select {
		case <-a.quit:
			return
		default:
		}

		a.mu.RLock()
		conn := a.conn
		a.mu.RUnlock()

		if conn == nil {
			return
		}

		conn.SetReadDeadline(time.Now().Add(90 * time.Second))
		msg, err := a.readMessage(conn)
		if err != nil {
			log.Printf("读取消息失败: %v", err)
			a.mu.Lock()
			a.connected = false
			a.status = "reconnecting"
			a.mu.Unlock()
			go a.reconnect()
			return
		}

		a.handleMessage(msg)
	}
}

func (a *App) handleMessage(msg *Message) {
	switch msg.Type {
	case TypeHeartbeat:
		a.mu.RLock()
		if a.conn != nil {
			a.writeMessage(a.conn, TypeHeartbeat, []byte(`{}`))
		}
		a.mu.RUnlock()

	case TypeTunnelCreated:
		var resp struct {
			TunnelID   string `json:"tunnel_id"`
			RemoteAddr string `json:"remote_addr"`
			Message    string `json:"message"`
		}
		json.Unmarshal(msg.Payload, &resp)
		port := 0
		fmt.Sscanf(resp.RemoteAddr, ":%d", &port)
		log.Printf("隧道 %s 创建成功! 远程端口: %d", resp.TunnelID, port)
		a.mu.Lock()
		if t, ok := a.tunnels[resp.TunnelID]; ok {
			t.Status = "active"
			t.RemotePort = port
		}
		a.mu.Unlock()

	case TypeTunnelError:
		var resp struct {
			Message string `json:"message"`
		}
		json.Unmarshal(msg.Payload, &resp)
		log.Printf("隧道错误: %s", resp.Message)
	}
}

func (a *App) heartbeatLoop() {
	ticker := time.NewTicker(30 * time.Second)
	defer ticker.Stop()

	for {
		select {
		case <-a.quit:
			return
		case <-ticker.C:
			a.mu.RLock()
			conn := a.conn
			a.mu.RUnlock()

			if conn == nil {
				continue
			}

			if err := a.writeMessage(conn, TypeHeartbeat, []byte(`{}`)); err != nil {
				log.Printf("心跳失败: %v", err)
			}
		}
	}
}

func (a *App) reconnect() {
	if !a.config.AutoReconnect {
		return
	}

	for {
		log.Printf("尝试重新连接...")
		time.Sleep(time.Duration(a.config.ReconnectWait) * time.Second)

		a.mu.RLock()
		quit := a.quit
		a.mu.RUnlock()

		select {
		case <-quit:
			return
		default:
		}

		if err := a.Connect(); err != nil {
			log.Printf("重连失败: %v", err)
			continue
		}

		a.mu.RLock()
		tunnels := make([]*TunnelInfo, 0, len(a.tunnels))
		for _, t := range a.tunnels {
			tunnels = append(tunnels, t)
		}
		a.mu.RUnlock()

		for _, t := range tunnels {
			a.CreateTunnel(&TunnelConfig{
				Name:       t.Name,
				LocalAddr:  t.LocalAddr,
				RemotePort: 0,
			})
		}

		return
	}
}

func (a *App) CreateTunnel(config *TunnelConfig) {
	tunnelID := generateClientID()

	a.mu.Lock()
	a.tunnels[tunnelID] = &TunnelInfo{
		ID:         tunnelID,
		Name:       config.Name,
		LocalAddr:  config.LocalAddr,
		RemotePort: config.RemotePort,
		Status:     "creating",
	}
	a.mu.Unlock()

	a.mu.RLock()
	conn := a.conn
	a.mu.RUnlock()

	if conn == nil {
		log.Printf("未连接服务器, 隧道将在重连后创建")
		return
	}

	req := struct {
		TunnelID   string `json:"tunnel_id"`
		Name       string `json:"name"`
		LocalAddr  string `json:"local_addr"`
		RemotePort int    `json:"remote_port"`
		Protocol   string `json:"protocol"`
	}{
		TunnelID:   tunnelID,
		Name:       config.Name,
		LocalAddr:  config.LocalAddr,
		RemotePort: config.RemotePort,
		Protocol:   "tcp",
	}

	data, _ := json.Marshal(req)
	a.writeMessage(conn, TypeCreateTunnel, data)
}

func (a *App) CloseTunnel(tunnelID string) error {
	a.mu.RLock()
	conn := a.conn
	a.mu.RUnlock()

	if conn == nil {
		return fmt.Errorf("未连接")
	}

	req := struct {
		TunnelID string `json:"tunnel_id"`
	}{
		TunnelID: tunnelID,
	}

	data, _ := json.Marshal(req)
	a.writeMessage(conn, TypeCloseTunnel, data)

	a.mu.Lock()
	delete(a.tunnels, tunnelID)
	a.mu.Unlock()

	return nil
}

func (a *App) Stop() {
	a.Disconnect()
	if a.httpServer != nil {
		a.httpServer.Close()
	}
}

func (a *App) GetStatus() map[string]interface{} {
	a.mu.RLock()
	defer a.mu.RUnlock()

	tunnels := make([]TunnelInfo, 0, len(a.tunnels))
	for _, t := range a.tunnels {
		tunnels = append(tunnels, *t)
	}

	return map[string]interface{}{
		"status":      a.status,
		"server":      a.config.ServerAddr,
		"client_id":   a.config.ClientID,
		"client_name": a.config.ClientName,
		"tunnels":     tunnels,
		"last_error":  a.lastError,
		"version":     Version,
	}
}

// HTTP Server
func (a *App) StartGUI() {
	mux := http.NewServeMux()

	mux.HandleFunc("/api/status", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(a.GetStatus())
	})

	mux.HandleFunc("/api/connect", func(w http.ResponseWriter, r *http.Request) {
		if err := a.Connect(); err != nil {
			json.NewEncoder(w).Encode(map[string]interface{}{
				"success": false,
				"error":   err.Error(),
			})
			return
		}
		json.NewEncoder(w).Encode(map[string]interface{}{"success": true})
	})

	mux.HandleFunc("/api/disconnect", func(w http.ResponseWriter, r *http.Request) {
		a.Disconnect()
		json.NewEncoder(w).Encode(map[string]interface{}{"success": true})
	})

	mux.HandleFunc("/api/tunnel/create", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodPost {
			http.Error(w, "Method not allowed", 405)
			return
		}
		var config TunnelConfig
		json.NewDecoder(r.Body).Decode(&config)
		a.CreateTunnel(&config)
		json.NewEncoder(w).Encode(map[string]interface{}{"success": true})
	})

	mux.HandleFunc("/api/tunnel/delete", func(w http.ResponseWriter, r *http.Request) {
		id := r.URL.Query().Get("id")
		a.CloseTunnel(id)
		json.NewEncoder(w).Encode(map[string]interface{}{"success": true})
	})

	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		w.Write([]byte(getGUIHTML()))
	})

	addr := fmt.Sprintf("127.0.0.1:%d", a.config.GUIPort)
	log.Printf("Web界面已启动: http://%s", addr)

	go func() {
		time.Sleep(500 * time.Millisecond)
		openBrowser(addr)
	}()

	a.httpServer = &http.Server{Addr: addr, Handler: mux}
	a.httpServer.ListenAndServe()
}

// 协议读写
type Message struct {
	Type    byte
	Payload []byte
}

func (a *App) writeMessage(conn net.Conn, msgType byte, payload []byte) error {
	data := make([]byte, 9+len(payload))
	copy(data[0:4], []byte("1.0.0"))
	data[4] = msgType
	data[5] = byte(len(payload) >> 24)
	data[6] = byte(len(payload) >> 16)
	data[7] = byte(len(payload) >> 8)
	data[8] = byte(len(payload))
	copy(data[9:], payload)
	_, err := conn.Write(data)
	return err
}

func (a *App) readMessage(conn net.Conn) (*Message, error) {
	header := make([]byte, 9)
	_, err := io.ReadFull(conn, header)
	if err != nil {
		return nil, err
	}

	length := int(header[5])<<24 | int(header[6])<<16 | int(header[7])<<8 | int(header[8])
	
	payload := make([]byte, length)
	if length > 0 {
		_, err = io.ReadFull(conn, payload)
		if err != nil {
			return nil, err
		}
	}

	return &Message{
		Type:    header[4],
		Payload: payload,
	}, nil
}

// 工具函数
func generateClientID() string {
	b := make([]byte, 8)
	rand.Read(b)
	return hex.EncodeToString(b)
}

func loadConfig(path string) *Config {
	config := &Config{
		ReconnectWait: 5,
		GUIPort:       DefaultGUIPort,
		Tunnels:       []TunnelConfig{},
	}

	if path == "" {
		switch runtime.GOOS {
		case "windows":
			path = os.Getenv("APPDATA") + "/natclient/config.json"
		case "linux":
			path = os.Getenv("HOME") + "/.config/natclient/config.json"
		case "darwin":
			path = os.Getenv("HOME") + "/Library/Application Support/natclient/config.json"
		}
	}

	if path != "" {
		data, err := os.ReadFile(path)
		if err == nil {
			json.Unmarshal(data, config)
		}
	}

	return config
}

func (a *App) saveConfig() {
	path := ""
	switch runtime.GOOS {
	case "windows":
		path = os.Getenv("APPDATA") + "/natclient/config.json"
	case "linux":
		path = os.Getenv("HOME") + "/.config/natclient/config.json"
	case "darwin":
		path = os.Getenv("HOME") + "/Library/Application Support/natclient/config.json"
	}

	if path != "" {
		dir := path
		for i := len(dir) - 1; i >= 0; i-- {
			if dir[i] == '/' || dir[i] == '\\' {
				dir = dir[:i]
				break
			}
		}
		os.MkdirAll(dir, 0755)
		data, _ := json.MarshalIndent(a.config, "", "  ")
		os.WriteFile(path, data, 0644)
	}
}

func openBrowser(addr string) {
	url := "http://" + addr

	switch runtime.GOOS {
	case "windows":
		exec.Command("cmd", "/c", "start", "", url).Start()
	case "darwin":
		exec.Command("open", url).Start()
	case "linux":
		exec.Command("xdg-open", url).Start()
	}
}

// GUI HTML
func getGUIHTML() string {
	return `<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>内网穿透客户端</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; padding: 20px; }
        .container { max-width: 900px; margin: 0 auto; }
        .card { background: white; border-radius: 16px; padding: 24px; margin-bottom: 20px; box-shadow: 0 10px 40px rgba(0,0,0,0.1); }
        h1 { color: #333; margin-bottom: 8px; font-size: 24px; }
        .subtitle { color: #666; margin-bottom: 24px; }
        .status-bar { display: flex; align-items: center; gap: 20px; margin-bottom: 20px; }
        .status-indicator { display: flex; align-items: center; gap: 8px; }
        .status-dot { width: 12px; height: 12px; border-radius: 50%; }
        .status-dot.connected { background: #52c41a; box-shadow: 0 0 8px #52c41a; }
        .status-dot.disconnected { background: #ff4d4f; }
        .status-dot.reconnecting { background: #faad14; animation: pulse 1s infinite; }
        @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
        .form-group { margin-bottom: 16px; }
        label { display: block; margin-bottom: 6px; color: #333; font-weight: 500; }
        input { width: 100%; padding: 12px; border: 2px solid #e8e8e8; border-radius: 8px; font-size: 14px; transition: border-color 0.3s; }
        input:focus { outline: none; border-color: #667eea; }
        .btn { padding: 12px 24px; border: none; border-radius: 8px; font-size: 14px; font-weight: 500; cursor: pointer; transition: all 0.3s; }
        .btn-primary { background: #667eea; color: white; }
        .btn-primary:hover { background: #5568d3; }
        .btn-danger { background: #ff4d4f; color: white; }
        .btn-danger:hover { background: #ff3333; }
        .btn-group { display: flex; gap: 12px; margin-top: 20px; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #f0f0f0; }
        th { background: #fafafa; font-weight: 600; color: #333; }
        .tunnel-status { padding: 4px 8px; border-radius: 4px; font-size: 12px; }
        .tunnel-status.active { background: #f6ffed; color: #52c41a; }
        .tunnel-status.creating { background: #fffbe6; color: #faad14; }
        .tunnel-status.disconnected { background: #fff2f0; color: #ff4d4f; }
        .btn-small { padding: 6px 12px; font-size: 12px; }
        .btn-delete { background: #ff4d4f; color: white; }
        .info-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
        .info-item { background: #fafafa; padding: 16px; border-radius: 8px; }
        .info-label { color: #666; font-size: 12px; margin-bottom: 4px; }
        .info-value { color: #333; font-size: 16px; font-weight: 500; }
        .empty { text-align: center; padding: 40px; color: #999; }
        .col-md-6 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="card">
            <h1>??? 内网穿透客户端</h1>
            <p class="subtitle">v1.0.0 - 轻松访问内网服务</p>
            
            <div class="status-bar">
                <div class="status-indicator">
                    <div class="status-dot" id="statusDot"></div>
                    <span id="statusText">未连接</span>
                </div>
            </div>

            <div class="info-grid">
                <div class="info-item">
                    <div class="info-label">客户端ID</div>
                    <div class="info-value" id="clientId">-</div>
                </div>
                <div class="info-item">
                    <div class="info-label">客户端名称</div>
                    <div class="info-value" id="clientName">-</div>
                </div>
                <div class="info-item">
                    <div class="info-label">服务器地址</div>
                    <div class="info-value" id="serverAddr">-</div>
                </div>
                <div class="info-item">
                    <div class="info-label">错误信息</div>
                    <div class="info-value" id="lastError">-</div>
                </div>
            </div>

            <div class="btn-group">
                <button class="btn btn-primary" onclick="connect()">连接服务器</button>
                <button class="btn btn-danger" onclick="disconnect()">断开连接</button>
                <button class="btn btn-primary" onclick="refreshStatus()">刷新状态</button>
            </div>
        </div>

        <div class="card">
            <h2 style="margin-bottom: 16px;">? 创建隧道</h2>
            <div class="col-md-6">
                <div class="form-group">
                    <label>隧道名称</label>
                    <input type="text" id="tunnelName" placeholder="例如: web, ssh">
                </div>
                <div class="form-group">
                    <label>本地地址</label>
                    <input type="text" id="localAddr" placeholder="例如: 127.0.0.1:8080">
                </div>
            </div>
            <div class="form-group">
                <label>远程端口 (0表示自动分配)</label>
                <input type="number" id="remotePort" value="0" style="max-width: 200px;">
            </div>
            <button class="btn btn-primary" onclick="createTunnel()">创建隧道</button>
        </div>

        <div class="card">
            <h2 style="margin-bottom: 16px;">?? 隧道列表</h2>
            <div id="tunnelList">
                <div class="empty">暂无隧道</div>
            </div>
        </div>
    </div>

    <script>
        let status = { status: 'disconnected', tunnels: [] };

        async function refreshStatus() {
            try {
                const res = await fetch('/api/status');
                status = await res.json();
                updateUI();
            } catch (e) {
                console.error('Failed:', e);
            }
        }

        function updateUI() {
            const dot = document.getElementById('statusDot');
            const text = document.getElementById('statusText');
            
            dot.className = 'status-dot ' + status.status;
            text.textContent = {
                'connected': '已连接',
                'disconnected': '未连接',
                'reconnecting': '重新连接中...'
            }[status.status] || status.status;

            document.getElementById('clientId').textContent = status.client_id || '-';
            document.getElementById('clientName').textContent = status.client_name || '-';
            document.getElementById('serverAddr').textContent = status.server || '-';
            document.getElementById('lastError').textContent = status.last_error || '-';

            const list = document.getElementById('tunnelList');
            if (status.tunnels && status.tunnels.length > 0) {
                let html = '<table><thead><tr><th>名称</th><th>本地地址</th><th>远程端口</th><th>状态</th><th>操作</th></tr></thead><tbody>';
                for (const t of status.tunnels) {
                    html += '<tr>';
                    html += '<td>' + t.name + '</td>';
                    html += '<td>' + t.local_addr + '</td>';
                    html += '<td>' + (t.remote_port || '自动') + '</td>';
                    html += '<td><span class="tunnel-status ' + t.status + '">' + t.status + '</span></td>';
                    html += '<td><button class="btn btn-small btn-delete" onclick="deleteTunnel(\'' + t.id + '\')">删除</button></td>';
                    html += '</tr>';
                }
                html += '</tbody></table>';
                list.innerHTML = html;
            } else {
                list.innerHTML = '<div class="empty">暂无隧道</div>';
            }
        }

        async function connect() {
            try {
                const res = await fetch('/api/connect', { method: 'POST' });
                const data = await res.json();
                if (!data.success) {
                    alert('连接失败: ' + data.error);
                }
                refreshStatus();
            } catch (e) {
                alert('连接失败: ' + e.message);
            }
        }

        async function disconnect() {
            await fetch('/api/disconnect', { method: 'POST' });
            refreshStatus();
        }

        async function createTunnel() {
            const config = {
                name: document.getElementById('tunnelName').value,
                local_addr: document.getElementById('localAddr').value,
                remote_port: parseInt(document.getElementById('remotePort').value) || 0
            };
            
            if (!config.name || !config.local_addr) {
                alert('请填写隧道名称和本地地址');
                return;
            }

            try {
                const res = await fetch('/api/tunnel/create', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(config)
                });
                const data = await res.json();
                if (data.success) {
                    refreshStatus();
                } else {
                    alert('创建失败: ' + data.error);
                }
            } catch (e) {
                alert('创建失败: ' + e.message);
            }
        }

        async function deleteTunnel(id) {
            if (!confirm('确定要删除这个隧道吗?')) return;
            await fetch('/api/tunnel/delete?id=' + id, { method: 'POST' });
            refreshStatus();
        }

        refreshStatus();
        setInterval(refreshStatus, 3000);
    </script>
</body>
</html>`
}