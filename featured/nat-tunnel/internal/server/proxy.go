/*
服务器端 - TCP代理
*/
package server

import (
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net"
	"sync"
	"time"

	"hello-go/internal/common"
)

// ProxyManager manages all proxy connections
type ProxyManager struct {
	mu         sync.RWMutex
	tunnels    map[string]*Tunnel    // tunnelID -> Tunnel
	clientMap  map[string]*ClientConn // clientID -> ClientConn
	listener   net.Listener
	config     *ServerConfig
	wg         sync.WaitGroup
	quit       chan struct{}
}

// Tunnel represents a tunnel connection
type Tunnel struct {
	ID         string
	Name       string
	LocalAddr  string
	RemoteAddr string
	Protocol   string
	Status     string
	ClientConn *ClientConn
	Conn       net.Conn
	CreatedAt  time.Time
}

// ClientConn represents a client connection
type ClientConn struct {
	ID        string
	Name      string
	Conn      net.Conn
	Tunnels   map[string]*Tunnel
	Connected time.Time
	mu        sync.Mutex
}

// NewProxyManager creates a new proxy manager
func NewProxyManager(config *ServerConfig) *ProxyManager {
	return &ProxyManager{
		tunnels:   make(map[string]*Tunnel),
		clientMap: make(map[string]*ClientConn),
		config:    config,
		quit:      make(chan struct{}),
	}
}

// Start starts the proxy manager
func (pm *ProxyManager) Start() error {
	addr := fmt.Sprintf(":%d", pm.config.ProxyPort)
	listener, err := net.Listen("tcp", addr)
	if err != nil {
		return fmt.Errorf("failed to listen on port %d: %w", pm.config.ProxyPort, err)
	}
	pm.listener = listener

	log.Printf("[Proxy] Server proxy listening on %s", addr)

	go pm.acceptLoop()
	return nil
}

// acceptLoop accepts new proxy connections
func (pm *ProxyManager) acceptLoop() {
	for {
		select {
		case <-pm.quit:
			return
		default:
		}

		pm.listener.(*net.TCPListener).SetDeadline(time.Now().Add(1 * time.Second))
		conn, err := pm.listener.Accept()
		if err != nil {
			if netErr, ok := err.(net.Error); ok && netErr.Timeout() {
				continue
			}
			select {
			case <-pm.quit:
				return
			default:
				log.Printf("[Proxy] Accept error: %v", err)
				continue
			}
		}

		go pm.handleProxyConn(conn)
	}
}

// handleProxyConn handles incoming proxy connection
func (pm *ProxyManager) handleProxyConn(conn net.Conn) {
	defer conn.Close()

	// Read tunnel ID (first 32 bytes)
	tunnelIDBytes := make([]byte, 32)
	_, err := conn.Read(tunnelIDBytes)
	if err != nil {
		log.Printf("[Proxy] Failed to read tunnel ID: %v", err)
		return
	}

	tunnelID := string(tunnelIDBytes)
	tunnelID = tunnelID[:len(tunnelID)-1] // Remove null terminator

	log.Printf("[Proxy] New proxy connection for tunnel %s", tunnelID)

	pm.mu.RLock()
	tunnel, ok := pm.tunnels[tunnelID]
	pm.mu.RUnlock()

	if !ok {
		log.Printf("[Proxy] Tunnel %s not found", tunnelID)
		return
	}

	// Notify client about new connection
	tunnel.ClientConn.mu.Lock()
	if tunnel.ClientConn.Conn != nil {
		// Send connection notification to client
		notify := struct {
			Type     string `json:"type"`
			TunnelID string `json:"tunnel_id"`
		}{
			Type:     "new_connection",
			TunnelID: tunnelID,
		}
		data, _ := json.Marshal(notify)
		msg := common.NewMessage(common.TypeProxyData, data)
		common.WriteMessage(tunnel.ClientConn.Conn, msg)
	}
	tunnel.ClientConn.mu.Unlock()

	// Connect to local service
	localConn, err := net.DialTimeout("tcp", tunnel.LocalAddr, common.DefaultConnectTimeout)
	if err != nil {
		log.Printf("[Proxy] Failed to connect to local service %s: %v", tunnel.LocalAddr, err)
		return
	}
	defer localConn.Close()

	// Start bidirectional copy
	go func() {
		io.Copy(localConn, conn)
	}()
	io.Copy(conn, localConn)
}

// Stop stops the proxy manager
func (pm *ProxyManager) Stop() {
	close(pm.quit)
	if pm.listener != nil {
		pm.listener.Close()
	}
	pm.wg.Wait()
}

// AddTunnel adds a new tunnel
func (pm *ProxyManager) AddTunnel(tunnel *Tunnel) {
	pm.mu.Lock()
	defer pm.mu.Unlock()
	pm.tunnels[tunnel.ID] = tunnel
}

// RemoveTunnel removes a tunnel
func (pm *ProxyManager) RemoveTunnel(tunnelID string) {
	pm.mu.Lock()
	defer pm.mu.Unlock()
	if tunnel, ok := pm.tunnels[tunnelID]; ok {
		if tunnel.Conn != nil {
			tunnel.Conn.Close()
		}
	}
	delete(pm.tunnels, tunnelID)
}

// GetTunnel gets a tunnel by ID
func (pm *ProxyManager) GetTunnel(tunnelID string) (*Tunnel, bool) {
	pm.mu.RLock()
	defer pm.mu.RUnlock()
	tunnel, ok := pm.tunnels[tunnelID]
	return tunnel, ok
}

// ListTunnels lists all tunnels
func (pm *ProxyManager) ListTunnels() []*Tunnel {
	pm.mu.RLock()
	defer pm.mu.RUnlock()
	tunnels := make([]*Tunnel, 0, len(pm.tunnels))
	for _, t := range pm.tunnels {
		tunnels = append(tunnels, t)
	}
	return tunnels
}

// AddClient adds a client
func (pm *ProxyManager) AddClient(client *ClientConn) {
	pm.mu.Lock()
	defer pm.mu.Unlock()
	pm.clientMap[client.ID] = client
}

// RemoveClient removes a client
func (pm *ProxyManager) RemoveClient(clientID string) {
	pm.mu.Lock()
	defer pm.mu.Unlock()
	delete(pm.clientMap, clientID)
}

// GetClient gets a client by ID
func (pm *ProxyManager) GetClient(clientID string) (*ClientConn, bool) {
	pm.mu.RLock()
	defer pm.mu.RUnlock()
	client, ok := pm.clientMap[clientID]
	return client, ok
}