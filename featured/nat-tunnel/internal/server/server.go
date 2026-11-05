/*
服务器端 - 核心服务
*/
package server

import (
	"encoding/json"
	"fmt"
	"log"
	"net"
	"strings"
	"sync"
	"time"

	"hello-go/internal/common"
)

// ServerConfig 服务器配置
type ServerConfig struct {
	Port            int      // 服务端口
	ProxyPort       int      // 代理端口
	AuthKey         string   // 认证密钥
	AllowedClients  []string // 允许的客户端ID列表
	MaxClients      int      // 最大客户端数
	MaxTunnelsPerClient int  // 每个客户端最大隧道数
	ServerVersion   string   // 服务器版本
}

// Server represents the frp server
type Server struct {
	config     *ServerConfig
	listener   net.Listener
	clients    map[string]*ClientConn
	tunnels    map[string]*Tunnel
	mu         sync.RWMutex
	quit       chan struct{}
	wg         sync.WaitGroup
	proxyMgr   *ProxyManager
}

// NewServer creates a new server
func NewServer(config *ServerConfig) *Server {
	if config.MaxClients == 0 {
		config.MaxClients = 100
	}
	if config.MaxTunnelsPerClient == 0 {
		config.MaxTunnelsPerClient = 10
	}
	if config.ServerVersion == "" {
		config.ServerVersion = common.ProtocolVersion
	}

	return &Server{
		config:   config,
		clients:  make(map[string]*ClientConn),
		tunnels:  make(map[string]*Tunnel),
		quit:     make(chan struct{}),
		proxyMgr: NewProxyManager(config),
	}
}

// Start starts the server
func (s *Server) Start() error {
	addr := fmt.Sprintf(":%d", s.config.Port)
	listener, err := net.Listen("tcp", addr)
	if err != nil {
		return fmt.Errorf("failed to listen on %s: %w", addr, err)
	}
	s.listener = listener

	// Start proxy manager
	if err := s.proxyMgr.Start(); err != nil {
		return err
	}

	log.Printf("===========================================")
	log.Printf("  内网穿透服务器已启动")
	log.Printf("  监听端口: %d", s.config.Port)
	log.Printf("  代理端口: %d", s.config.ProxyPort)
	log.Printf("===========================================")

	go s.acceptLoop()
	go s.heartbeatChecker()

	return nil
}

// acceptLoop accepts new client connections
func (s *Server) acceptLoop() {
	for {
		select {
		case <-s.quit:
			return
		default:
		}

		s.listener.(*net.TCPListener).SetDeadline(time.Now().Add(1 * time.Second))
		conn, err := s.listener.Accept()
		if err != nil {
			if netErr, ok := err.(net.Error); ok && netErr.Timeout() {
				continue
			}
			select {
			case <-s.quit:
				return
			default:
				log.Printf("[Server] Accept error: %v", err)
				continue
			}
		}

		s.wg.Add(1)
		go s.handleClient(conn)
	}
}

// handleClient handles a client connection
func (s *Server) handleClient(conn net.Conn) {
	defer s.wg.Done()
	defer conn.Close()

	conn.(*net.TCPConn).SetReadDeadline(time.Now().Add(common.DefaultConnectTimeout))

	// Read handshake message
	msg, err := common.ReadMessage(conn)
	if err != nil {
		log.Printf("[Server] Failed to read handshake: %v", err)
		return
	}

	if msg.Type != common.TypeHandshake {
		log.Printf("[Server] Expected handshake, got %d", msg.Type)
		return
	}

	// Parse handshake payload
	var handshake struct {
		Type      string `json:"type"`
		ClientID  string `json:"client_id"`
		ClientName string `json:"client_name"`
		AuthKey   string `json:"auth_key"`
		Version   string `json:"version"`
	}
	if err := json.Unmarshal(msg.Payload, &handshake); err != nil {
		log.Printf("[Server] Failed to parse handshake: %v", err)
		return
	}

	// Verify auth key
	if s.config.AuthKey != "" && handshake.AuthKey != s.config.AuthKey {
		log.Printf("[Server] Auth key mismatch for client %s", handshake.ClientID)
		resp := common.NewMessage(common.TypeHandshakeAck, []byte(`{"code":401,"message":"认证失败"}`))
		common.WriteMessage(conn, resp)
		return
	}

	// Check client limit
	s.mu.Lock()
	if len(s.clients) >= s.config.MaxClients {
		s.mu.Unlock()
		log.Printf("[Server] Too many clients")
		resp := common.NewMessage(common.TypeHandshakeAck, []byte(`{"code":503,"message":"服务器已满"}`))
		common.WriteMessage(conn, resp)
		return
	}
	s.mu.Unlock()

	// Create client connection
	clientConn := &ClientConn{
		ID:        handshake.ClientID,
		Name:      handshake.ClientName,
		Conn:      conn,
		Tunnels:   make(map[string]*Tunnel),
		Connected: time.Now(),
	}

	// Register client
	s.mu.Lock()
	s.clients[clientConn.ID] = clientConn
	s.mu.Unlock()

	log.Printf("[Server] Client connected: %s (%s)", clientConn.Name, clientConn.ID)

	// Send handshake ack
	resp := common.NewMessage(common.TypeHandshakeAck, []byte(fmt.Sprintf(
		`{"code":200,"message":"连接成功","server_version":"%s"}`, s.config.ServerVersion)))
	common.WriteMessage(conn, resp)

	// Handle client messages
	s.handleClientMessages(clientConn)
}

// handleClientMessages handles messages from a client
func (s *Server) handleClientMessages(client *ClientConn) {
	for {
		msg, err := common.ReadMessage(client.Conn)
		if err != nil {
			log.Printf("[Server] Client %s disconnected: %v", client.ID, err)
			break
		}

		switch msg.Type {
		case common.TypeHeartbeat:
			// Update client last seen time
			client.Connected = time.Now()
			// Send heartbeat ack
			ack := common.NewMessage(common.TypeHeartbeat, []byte(`{"status":"ok"}`))
			common.WriteMessage(client.Conn, ack)

		case common.TypeCreateTunnel:
			s.handleCreateTunnel(client, msg)

		case common.TypeCloseTunnel:
			s.handleCloseTunnel(client, msg)

		case common.TypeTunnelList:
			s.handleTunnelList(client)

		default:
			log.Printf("[Server] Unknown message type: %d", msg.Type)
		}
	}

	// Cleanup
	s.mu.Lock()
	delete(s.clients, client.ID)
	for tunnelID := range client.Tunnels {
		delete(s.tunnels, tunnelID)
	}
	s.mu.Unlock()

	// Close all tunnels for this client
	client.mu.Lock()
	for _, tunnel := range client.Tunnels {
		s.proxyMgr.RemoveTunnel(tunnel.ID)
	}
	client.mu.Unlock()

	log.Printf("[Server] Client %s cleaned up", client.ID)
}

// handleCreateTunnel handles tunnel creation request
func (s *Server) handleCreateTunnel(client *ClientConn, msg *common.Message) {
	var req struct {
		TunnelID   string `json:"tunnel_id"`
		Name       string `json:"name"`
		LocalAddr  string `json:"local_addr"`
		RemotePort int    `json:"remote_port"`
		Protocol   string `json:"protocol"`
	}
	if err := json.Unmarshal(msg.Payload, &req); err != nil {
		log.Printf("[Server] Failed to parse tunnel request: %v", err)
		return
	}

	// Check tunnel limit
	client.mu.Lock()
	if len(client.Tunnels) >= s.config.MaxTunnelsPerClient {
		client.mu.Unlock()
		resp := common.NewMessage(common.TypeTunnelError, []byte(`{"message":"隧道数量超限"}`))
		common.WriteMessage(client.Conn, resp)
		return
	}
	client.mu.Unlock()

	// Assign tunnel ID if not provided
	if req.TunnelID == "" {
		req.TunnelID = fmt.Sprintf("%s-%d", client.ID[:8], len(client.Tunnels)+1)
	}

	// Check if tunnel ID already exists
	s.mu.Lock()
	if _, exists := s.tunnels[req.TunnelID]; exists {
		s.mu.Unlock()
		resp := common.NewMessage(common.TypeTunnelError, []byte(`{"message":"隧道ID已存在"}`))
		common.WriteMessage(client.Conn, resp)
		return
	}
	s.mu.Unlock()

	// Remote address
	remoteAddr := fmt.Sprintf(":%d", req.RemotePort)

	// Create tunnel
	tunnel := &Tunnel{
		ID:         req.TunnelID,
		Name:       req.Name,
		LocalAddr:  req.LocalAddr,
		RemoteAddr: remoteAddr,
		Protocol:   req.Protocol,
		Status:     "active",
		ClientConn: client,
		CreatedAt:  time.Now(),
	}

	// Register tunnel
	s.mu.Lock()
	s.tunnels[tunnel.ID] = tunnel
	s.mu.Unlock()

	client.mu.Lock()
	client.Tunnels[tunnel.ID] = tunnel
	client.mu.Unlock()

	// Add to proxy manager
	s.proxyMgr.AddTunnel(tunnel)

	log.Printf("[Server] Tunnel created: %s -> %s (remote: %s)", tunnel.ID, tunnel.LocalAddr, tunnel.RemoteAddr)

	// Send success response
	resp := common.NewMessage(common.TypeTunnelCreated, []byte(fmt.Sprintf(
		`{"tunnel_id":"%s","remote_addr":"%s","message":"隧道创建成功"}`, tunnel.ID, tunnel.RemoteAddr)))
	common.WriteMessage(client.Conn, resp)
}

// handleCloseTunnel handles tunnel close request
func (s *Server) handleCloseTunnel(client *ClientConn, msg *common.Message) {
	var req struct {
		TunnelID string `json:"tunnel_id"`
	}
	if err := json.Unmarshal(msg.Payload, &req); err != nil {
		return
	}

	s.mu.Lock()
	tunnel, ok := s.tunnels[req.TunnelID]
	if ok && tunnel.ClientConn.ID == client.ID {
		delete(s.tunnels, req.TunnelID)
	}
	s.mu.Unlock()

	if ok {
		client.mu.Lock()
		delete(client.Tunnels, req.TunnelID)
		client.mu.Unlock()

		s.proxyMgr.RemoveTunnel(req.TunnelID)
		log.Printf("[Server] Tunnel closed: %s", req.TunnelID)
	}
}

// handleTunnelList handles tunnel list request
func (s *Server) handleTunnelList(client *ClientConn) {
	client.mu.Lock()
	tunnels := make([]common.TunnelInfo, 0, len(client.Tunnels))
	for _, t := range client.Tunnels {
		tunnels = append(tunnels, common.TunnelInfo{
			ID:         t.ID,
			Name:       t.Name,
			LocalAddr:  t.LocalAddr,
			RemoteAddr: t.RemoteAddr,
			Protocol:   t.Protocol,
			Status:     t.Status,
			CreatedAt:  t.CreatedAt.Unix(),
		})
	}
	client.mu.Unlock()

	data, _ := json.Marshal(tunnels)
	resp := common.NewMessage(common.TypeTunnelListResp, data)
	common.WriteMessage(client.Conn, resp)
}

// heartbeatChecker checks client heartbeats
func (s *Server) heartbeatChecker() {
	ticker := time.NewTicker(common.HeartbeatInterval)
	defer ticker.Stop()

	for {
		select {
		case <-s.quit:
			return
		case <-ticker.C:
			now := time.Now()
			s.mu.Lock()
			for id, client := range s.clients {
				if now.Sub(client.Connected) > common.HeartbeatTimeout {
					log.Printf("[Server] Client %s heartbeat timeout", id)
					delete(s.clients, id)
					go client.Conn.Close()
				}
			}
			s.mu.Unlock()
		}
	}
}

// Stop stops the server
func (s *Server) Stop() {
	close(s.quit)
	if s.listener != nil {
		s.listener.Close()
	}
	s.proxyMgr.Stop()
	s.wg.Wait()
	log.Println("[Server] Server stopped")
}

// GetStatus returns server status
func (s *Server) GetStatus() map[string]interface{} {
	s.mu.RLock()
	defer s.mu.RUnlock()

	clientCount := len(s.clients)
	tunnelCount := 0
	for _, c := range s.clients {
		tunnelCount += len(c.Tunnels)
	}

	return map[string]interface{}{
		"port":           s.config.Port,
		"proxy_port":     s.config.ProxyPort,
		"client_count":   clientCount,
		"tunnel_count":   tunnelCount,
		"max_clients":    s.config.MaxClients,
		"version":        s.config.ServerVersion,
	}
}

// PrintStatus prints server status
func (s *Server) PrintStatus() {
	status := s.GetStatus()
	log.Printf("-------- 服务器状态 --------")
	log.Printf("  监听端口: %d", status["port"])
	log.Printf("  代理端口: %d", status["proxy_port"])
	log.Printf("  客户端数: %d/%d", status["client_count"], status["max_clients"])
	log.Printf("  隧道数量: %d", status["tunnel_count"])
	log.Printf("  版本: %s", status["version"])
	log.Printf("---------------------------")
}

// CommandHandler handles console commands
type CommandHandler struct {
	server *Server
}

// NewCommandHandler creates a new command handler
func NewCommandHandler(server *Server) *CommandHandler {
	return &CommandHandler{server: server}
}

// HandleCommand handles a console command
func (h *CommandHandler) HandleCommand(cmd string) string {
	cmd = strings.TrimSpace(cmd)
	parts := strings.Fields(cmd)

	if len(parts) == 0 {
		return ""
	}

	switch parts[0] {
	case "help", "?":
		return `可用命令:
  help, ?          - 显示帮助
  status           - 显示服务器状态
  clients          - 显示客户端列表
  tunnels          - 显示隧道列表
  tunnels <cid>    - 显示指定客户端的隧道
  close <tid>      - 关闭指定隧道
  kick <cid>       - 踢出指定客户端
  quit, exit       - 退出服务器`

	case "status":
		h.server.PrintStatus()
		return ""

	case "clients":
		h.server.mu.RLock()
		defer h.server.mu.RUnlock()
		if len(h.server.clients) == 0 {
			return "没有已连接的客户端"
		}
		var lines []string
		lines = append(lines, fmt.Sprintf("%-12s %-20s %-10s %s", "ID", "名称", "隧道数", "连接时间"))
		lines = append(lines, strings.Repeat("-", 60))
		for id, c := range h.server.clients {
			lines = append(lines, fmt.Sprintf("%-12s %-20s %-10d %s", id[:8], c.Name, len(c.Tunnels), c.Connected.Format("15:04:05")))
		}
		return strings.Join(lines, "\n")

	case "tunnels":
		if len(parts) > 1 {
			// Show tunnels for specific client
			clientID := parts[1]
			h.server.mu.RLock()
			client, ok := h.server.clients[clientID]
			h.server.mu.RUnlock()
			if !ok {
				return fmt.Sprintf("客户端 %s 不存在", clientID)
			}
			client.mu.Lock()
			defer client.mu.Unlock()
			if len(client.Tunnels) == 0 {
				return fmt.Sprintf("客户端 %s 没有隧道", clientID[:8])
			}
			var lines []string
			lines = append(lines, fmt.Sprintf("%-20s %-15s %-10s %s", "ID", "本地地址", "远程端口", "状态"))
			lines = append(lines, strings.Repeat("-", 65))
			for _, t := range client.Tunnels {
				lines = append(lines, fmt.Sprintf("%-20s %-15s %-10s %s", t.ID, t.LocalAddr, t.RemoteAddr, t.Status))
			}
			return strings.Join(lines, "\n")
		}
		// Show all tunnels
		h.server.mu.RLock()
		defer h.server.mu.RUnlock()
		if len(h.server.tunnels) == 0 {
			return "没有活动的隧道"
		}
		var lines []string
		lines = append(lines, fmt.Sprintf("%-20s %-15s %-10s %-10s %s", "ID", "本地地址", "远程端口", "客户端", "状态"))
		lines = append(lines, strings.Repeat("-", 75))
		for _, t := range h.server.tunnels {
			lines = append(lines, fmt.Sprintf("%-20s %-15s %-10s %-10s %s", t.ID, t.LocalAddr, t.RemoteAddr, t.ClientConn.ID[:8], t.Status))
		}
		return strings.Join(lines, "\n")

	case "close":
		if len(parts) < 2 {
			return "用法: close <隧道ID>"
		}
		tunnelID := parts[1]
		h.server.mu.Lock()
		tunnel, ok := h.server.tunnels[tunnelID]
		if ok {
			delete(h.server.tunnels, tunnelID)
			delete(tunnel.ClientConn.Tunnels, tunnelID)
		}
		h.server.mu.Unlock()
		if ok {
			h.server.proxyMgr.RemoveTunnel(tunnelID)
			log.Printf("[Console] Tunnel %s closed by console", tunnelID)
			return fmt.Sprintf("隧道 %s 已关闭", tunnelID)
		}
		return fmt.Sprintf("隧道 %s 不存在", tunnelID)

	case "kick":
		if len(parts) < 2 {
			return "用法: kick <客户端ID>"
		}
		clientID := parts[1]
		h.server.mu.Lock()
		client, ok := h.server.clients[clientID]
		if ok {
			delete(h.server.clients, clientID)
		}
		h.server.mu.Unlock()
		if ok {
			go client.Conn.Close()
			log.Printf("[Console] Client %s kicked by console", clientID)
			return fmt.Sprintf("客户端 %s 已踢出", clientID[:8])
		}
		return fmt.Sprintf("客户端 %s 不存在", clientID)

	case "quit", "exit":
		h.server.Stop()
		return "SERVER_SHUTDOWN"

	default:
		return fmt.Sprintf("未知命令: %s (输入 help 查看帮助)", parts[0])
	}
}