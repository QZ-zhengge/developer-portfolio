/*
客户端 - 核心连接管理
*/
package client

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

// TunnelConfig 隧道配置
type TunnelConfig struct {
	ID         string `json:"id"`         // 隧道ID
	Name       string `json:"name"`       // 隧道名称
	LocalAddr  string `json:"local_addr"` // 本地地址
	RemotePort int    `json:"remote_port"` // 远程端口
	Protocol   string `json:"protocol"`   // 协议类型
	Status     string `json:"status"`     // 状态
}

// ClientConfig 客户端配置
type ClientConfig struct {
	ServerAddr string   `json:"server_addr"` // 服务器地址
	AuthKey    string   `json:"auth_key"`   // 认证密钥
	ClientID   string   `json:"client_id"`  // 客户端ID
	ClientName string   `json:"client_name"` // 客户端名称
	Tunnels    []TunnelConfig `json:"tunnels"` // 隧道配置
	AutoReconnect bool   `json:"auto_reconnect"` // 自动重连
	ReconnectInterval int `json:"reconnect_interval"` // 重连间隔(秒)
}

// Client 代表一个客户端连接
type Client struct {
	config     *ClientConfig
	conn       net.Conn
	mu         sync.RWMutex
	tunnels    map[string]*TunnelConfig
	connected  bool
	quit       chan struct{}
	wg         sync.WaitGroup
	statusCb   func(string, interface{}) // 状态回调
	messageCb  func(string, []byte)      // 消息回调
}

// Tunnel 代表一个活动隧道
type Tunnel struct {
	Config     *TunnelConfig
	Status     string
	RemoteAddr string
}

// NewClient 创建一个新客户端
func NewClient(config *ClientConfig) *Client {
	if config.ReconnectInterval == 0 {
		config.ReconnectInterval = 5
	}
	if config.ClientName == "" {
		config.ClientName = fmt.Sprintf("Client-%s", config.ClientID[:8])
	}

	return &Client{
		config:    config,
		tunnels:   make(map[string]*TunnelConfig),
		quit:      make(chan struct{}),
	}
}

// SetStatusCallback 设置状态回调
func (c *Client) SetStatusCallback(cb func(string, interface{})) {
	c.statusCb = cb
}

// SetMessageCallback 设置消息回调
func (c *Client) SetMessageCallback(cb func(string, []byte)) {
	c.messageCb = cb
}

// Connect 连接到服务器
func (c *Client) Connect() error {
	c.mu.Lock()
	if c.connected {
		c.mu.Unlock()
		return nil
	}
	c.mu.Unlock()

	// Parse server address
	addr := c.config.ServerAddr
	if !strings.Contains(addr, ":") {
		addr = fmt.Sprintf("%s:7000", addr)
	}

	log.Printf("[Client] 连接服务器: %s", addr)

	conn, err := net.DialTimeout("tcp", addr, common.DefaultConnectTimeout)
	if err != nil {
		return fmt.Errorf("连接服务器失败: %w", err)
	}

	c.mu.Lock()
	c.conn = conn
	c.connected = true
	c.mu.Unlock()

	// Send handshake
	handshake := struct {
		Type       string `json:"type"`
		ClientID   string `json:"client_id"`
		ClientName string `json:"client_name"`
		AuthKey    string `json:"auth_key"`
		Version    string `json:"version"`
	}{
		Type:       "handshake",
		ClientID:   c.config.ClientID,
		ClientName: c.config.ClientName,
		AuthKey:    c.config.AuthKey,
		Version:    common.ProtocolVersion,
	}

	handshakeData, _ := json.Marshal(handshake)
	msg := common.NewMessage(common.TypeHandshake, handshakeData)
	if err := common.WriteMessage(conn, msg); err != nil {
		conn.Close()
		c.mu.Lock()
		c.connected = false
		c.mu.Unlock()
		return fmt.Errorf("发送握手信息失败: %w", err)
	}

	// Read handshake response
	resp, err := common.ReadMessage(conn)
	if err != nil {
		conn.Close()
		c.mu.Lock()
		c.connected = false
		c.mu.Unlock()
		return fmt.Errorf("读取握手响应失败: %w", err)
	}

	if resp.Type != common.TypeHandshakeAck {
		conn.Close()
		c.mu.Lock()
		c.connected = false
		c.mu.Unlock()
		return fmt.Errorf("握手失败: 收到错误消息类型 %d", resp.Type)
	}

	var ack struct {
		Code    int    `json:"code"`
		Message string `json:"message"`
	}
	if err := json.Unmarshal(resp.Payload, &ack); err != nil {
		conn.Close()
		c.mu.Lock()
		c.connected = false
		c.mu.Unlock()
		return fmt.Errorf("解析握手响应失败: %w", err)
	}

	if ack.Code != 200 {
		conn.Close()
		c.mu.Lock()
		c.connected = false
		c.mu.Unlock()
		return fmt.Errorf("认证失败: %s", ack.Message)
	}

	log.Printf("[Client] 连接成功!")
	c.updateStatus("connected", nil)

	// Start message handler
	go c.messageLoop()

	// Start heartbeat
	go c.heartbeatLoop()

	return nil
}

// Disconnect 断开连接
func (c *Client) Disconnect() {
	close(c.quit)
	c.mu.Lock()
	defer c.mu.Unlock()

	if c.conn != nil {
		c.conn.Close()
		c.conn = nil
	}
	c.connected = false

	for _, t := range c.tunnels {
		t.Status = "disconnected"
	}

	log.Printf("[Client] 已断开连接")
	c.updateStatus("disconnected", nil)
}

// Reconnect 重新连接
func (c *Client) Reconnect() error {
	c.Disconnect()
	time.Sleep(time.Duration(c.config.ReconnectInterval) * time.Second)

	if c.config.AutoReconnect {
		go func() {
			for {
				select {
				case <-c.quit:
					return
				default:
				}

				log.Printf("[Client] 尝试重新连接...")
				if err := c.Connect(); err != nil {
					log.Printf("[Client] 重连失败: %v", err)
					time.Sleep(time.Duration(c.config.ReconnectInterval) * time.Second)
					continue
				}

				// Re-create tunnels
				c.mu.RLock()
				tunnels := make([]TunnelConfig, 0, len(c.tunnels))
				for _, t := range c.tunnels {
					tunnels = append(tunnels, *t)
				}
				c.mu.RUnlock()

				for _, t := range tunnels {
					if err := c.CreateTunnel(&TunnelConfig{
						Name:       t.Name,
						LocalAddr:  t.LocalAddr,
						RemotePort: t.RemotePort,
						Protocol:   t.Protocol,
					}); err != nil {
						log.Printf("[Client] 重建隧道 %s 失败: %v", t.Name, err)
					}
				}

				return
			}
		}()
	}

	return nil
}

// messageLoop 消息循环
func (c *Client) messageLoop() {
	c.wg.Add(1)
	defer c.wg.Done()

	for {
		select {
		case <-c.quit:
			return
		default:
		}

		c.mu.RLock()
		conn := c.conn
		c.mu.RUnlock()

		if conn == nil {
			return
		}

		conn.SetReadDeadline(time.Now().Add(common.HeartbeatTimeout))
		msg, err := common.ReadMessage(conn)
		if err != nil {
			if netErr, ok := err.(net.Error); ok && netErr.Timeout() {
				continue
			}
			log.Printf("[Client] 读取消息失败: %v", err)
			go c.Reconnect()
			return
		}

		c.handleMessage(msg)
	}
}

// handleMessage 处理消息
func (c *Client) handleMessage(msg *common.Message) {
	switch msg.Type {
	case common.TypeHeartbeat:
		// Heartbeat received
		c.mu.RLock()
		if c.conn != nil {
			ack := common.NewMessage(common.TypeHeartbeat, []byte(`{"status":"ok"}`))
			common.WriteMessage(c.conn, ack)
		}
		c.mu.RUnlock()

	case common.TypeTunnelCreated:
		var resp struct {
			TunnelID   string `json:"tunnel_id"`
			RemoteAddr string `json:"remote_addr"`
			Message    string `json:"message"`
		}
		json.Unmarshal(msg.Payload, &resp)
		log.Printf("[Client] 隧道 %s 创建成功, 远程地址: %s", resp.TunnelID, resp.RemoteAddr)
		c.updateStatus("tunnel_created", resp)

	case common.TypeTunnelError:
		var resp struct {
			Message string `json:"message"`
		}
		json.Unmarshal(msg.Payload, &resp)
		log.Printf("[Client] 隧道创建失败: %s", resp.Message)
		c.updateStatus("tunnel_error", resp)

	case common.TypeCloseTunnel:
		var req struct {
			TunnelID string `json:"tunnel_id"`
		}
		json.Unmarshal(msg.Payload, &req)
		c.mu.Lock()
		delete(c.tunnels, req.TunnelID)
		c.mu.Unlock()
		log.Printf("[Client] 隧道 %s 已关闭", req.TunnelID)
		c.updateStatus("tunnel_closed", req.TunnelID)

	case common.TypeTunnelListResp:
		var tunnels []common.TunnelInfo
		json.Unmarshal(msg.Payload, &tunnels)
		c.updateStatus("tunnel_list", tunnels)

	case common.TypeProxyData:
		if c.messageCb != nil {
			c.messageCb("proxy_data", msg.Payload)
		}

	default:
		log.Printf("[Client] 收到未知消息类型: %d", msg.Type)
	}
}

// heartbeatLoop 心跳循环
func (c *Client) heartbeatLoop() {
	c.wg.Add(1)
	defer c.wg.Done()

	ticker := time.NewTicker(common.HeartbeatInterval)
	defer ticker.Stop()

	for {
		select {
		case <-c.quit:
			return
		case <-ticker.C:
			c.mu.RLock()
			conn := c.conn
			c.mu.RUnlock()

			if conn == nil {
				continue
			}

			msg := common.NewMessage(common.TypeHeartbeat, []byte(`{"timestamp":`+fmt.Sprintf("%d", time.Now().Unix())+`}`))
			if err := common.WriteMessage(conn, msg); err != nil {
				log.Printf("[Client] 发送心跳失败: %v", err)
				go c.Reconnect()
				return
			}
		}
	}
}

// CreateTunnel 创建隧道
func (c *Client) CreateTunnel(config *TunnelConfig) error {
	c.mu.RLock()
	conn := c.conn
	connected := c.connected
	c.mu.RUnlock()

	if !connected || conn == nil {
		return fmt.Errorf("未连接到服务器")
	}

	req := struct {
		TunnelID   string `json:"tunnel_id"`
		Name       string `json:"name"`
		LocalAddr  string `json:"local_addr"`
		RemotePort int    `json:"remote_port"`
		Protocol   string `json:"protocol"`
	}{
		TunnelID:   config.ID,
		Name:       config.Name,
		LocalAddr:  config.LocalAddr,
		RemotePort: config.RemotePort,
		Protocol:   config.Protocol,
	}

	data, _ := json.Marshal(req)
	msg := common.NewMessage(common.TypeCreateTunnel, data)
	if err := common.WriteMessage(conn, msg); err != nil {
		return fmt.Errorf("发送创建隧道请求失败: %w", err)
	}

	// Wait for response
	resp, err := common.ReadMessage(conn)
	if err != nil {
		return fmt.Errorf("读取响应失败: %w", err)
	}

	if resp.Type == common.TypeTunnelError {
		var errResp struct {
			Message string `json:"message"`
		}
		json.Unmarshal(resp.Payload, &errResp)
		return fmt.Errorf("%s", errResp.Message)
	}

	if resp.Type == common.TypeTunnelCreated {
		var respData struct {
			TunnelID   string `json:"tunnel_id"`
			RemoteAddr string `json:"remote_addr"`
		}
		json.Unmarshal(resp.Payload, &respData)

		config.ID = respData.TunnelID
		config.Status = "active"

		c.mu.Lock()
		c.tunnels[config.ID] = config
		c.mu.Unlock()

		log.Printf("[Client] 隧道 %s 已创建, 远程端口: %s", config.Name, respData.RemoteAddr)
		return nil
	}

	return fmt.Errorf("创建隧道失败: 收到意外响应")
}

// CloseTunnel 关闭隧道
func (c *Client) CloseTunnel(tunnelID string) error {
	c.mu.RLock()
	conn := c.conn
	connected := c.connected
	c.mu.RUnlock()

	if !connected || conn == nil {
		return fmt.Errorf("未连接到服务器")
	}

	req := struct {
		TunnelID string `json:"tunnel_id"`
	}{
		TunnelID: tunnelID,
	}

	data, _ := json.Marshal(req)
	msg := common.NewMessage(common.TypeCloseTunnel, data)
	if err := common.WriteMessage(conn, msg); err != nil {
		return fmt.Errorf("发送关闭隧道请求失败: %w", err)
	}

	c.mu.Lock()
	delete(c.tunnels, tunnelID)
	c.mu.Unlock()

	return nil
}

// ListTunnels 列出所有隧道
func (c *Client) ListTunnels() []*TunnelConfig {
	c.mu.RLock()
	defer c.mu.RUnlock()

	tunnels := make([]*TunnelConfig, 0, len(c.tunnels))
	for _, t := range c.tunnels {
		tunnels = append(tunnels, t)
	}
	return tunnels
}

// IsConnected 检查是否已连接
func (c *Client) IsConnected() bool {
	c.mu.RLock()
	defer c.mu.RUnlock()
	return c.connected
}

// updateStatus 更新状态
func (c *Client) updateStatus(status string, data interface{}) {
	if c.statusCb != nil {
		c.statusCb(status, data)
	}
}