/*
内网穿透通用协议定义
*/
package common

import (
	"encoding/binary"
	"fmt"
	"net"
	"time"
)

// Protocol version (4 characters: Mmmp format, e.g., "1000" = v1.0.0)
const ProtocolVersion = "1000"

// Message types
const (
	TypeHandshake        = 0x01 // 握手
	TypeHandshakeAck     = 0x02 // 握手响应
	TypeCreateTunnel     = 0x03 // 创建隧道
	TypeTunnelCreated    = 0x04 // 隧道创建成功
	TypeTunnelError      = 0x05 // 隧道错误
	TypeCloseTunnel      = 0x06 // 关闭隧道
	TypeProxyData        = 0x07 // 代理数据
	TypeHeartbeat        = 0x08 // 心跳
	TypeTunnelList       = 0x09 // 隧道列表
	TypeTunnelListResp   = 0x0A // 隧道列表响应
)

// Default timeouts
const (
	DefaultConnectTimeout = 10 * time.Second
	DefaultReadTimeout    = 30 * time.Second
	DefaultWriteTimeout   = 30 * time.Second
	HeartbeatInterval     = 30 * time.Second
	HeartbeatTimeout      = 90 * time.Second
)

// Message header size
const HeaderSize = 12 // 4(version) + 1(type) + 4(length) + 3(reserved)

// Message represents a protocol message
type Message struct {
	Version  string
	Type    byte
	Length  uint32
	Payload []byte
}

// NewMessage creates a new message
func NewMessage(msgType byte, payload []byte) *Message {
	return &Message{
		Version:  ProtocolVersion,
		Type:    msgType,
		Length:  uint32(len(payload)),
		Payload: payload,
	}
}

// Serialize serializes the message to bytes
func (m *Message) Serialize() []byte {
	data := make([]byte, HeaderSize+len(m.Payload))
	copy(data[0:4], m.Version)
	data[4] = m.Type
	binary.BigEndian.PutUint32(data[5:9], m.Length)
	copy(data[HeaderSize:], m.Payload)
	return data
}

// ParseMessage parses a message from bytes
func ParseMessage(data []byte) (*Message, error) {
	if len(data) < HeaderSize {
		return nil, fmt.Errorf("data too short")
	}

	version := string(data[0:4])
	if version != ProtocolVersion {
		return nil, fmt.Errorf("version mismatch: expected %s, got %s", ProtocolVersion, version)
	}

	msgType := data[4]
	length := binary.BigEndian.Uint32(data[5:9])

	if len(data) < HeaderSize+int(length) {
		return nil, fmt.Errorf("payload length mismatch")
	}

	payload := make([]byte, length)
	copy(payload, data[HeaderSize:HeaderSize+length])

	return &Message{
		Version:  version,
		Type:    msgType,
		Length:  length,
		Payload: payload,
	}, nil
}

// TunnelInfo represents tunnel information
type TunnelInfo struct {
	ID          string `json:"id"`          // 隧道ID
	Name        string `json:"name"`        // 隧道名称
	LocalAddr   string `json:"local_addr"`  // 本地地址
	RemoteAddr  string `json:"remote_addr"` // 远程端口
	Protocol    string `json:"protocol"`    // 协议类型
	Status      string `json:"status"`      // 状态
	ClientID    string `json:"client_id"`   // 客户端ID
	CreatedAt   int64  `json:"created_at"`  // 创建时间
}

// ClientInfo represents client information
type ClientInfo struct {
	ID        string    `json:"id"`        // 客户端ID
	Name      string    `json:"name"`      // 客户端名称
	Version   string    `json:"version"`   // 版本
	IP        string    `json:"ip"`        // IP地址
	ConnTime  time.Time `json:"conn_time"` // 连接时间
	Tunnels   int       `json:"tunnels"`   // 隧道数量
}

// Config represents common configuration
type Config struct {
	ServerAddr string `json:"server_addr"` // 服务器地址
	AuthKey    string `json:"auth_key"`   // 认证密钥
	ClientID   string `json:"client_id"`  // 客户端ID
	ClientName string `json:"client_name"` // 客户端名称
}

// Packet represents a data packet for tunneling
type Packet struct {
	TunnelID string `json:"tunnel_id"` // 隧道ID
	Data     []byte `json:"data"`      // 数据
}

// ReadFull reads exactly n bytes from conn
func ReadFull(conn net.Conn, n int) ([]byte, error) {
	data := make([]byte, n)
	rn, err := conn.Read(data)
	if err != nil {
		return nil, err
	}
	if rn != n {
		return data[:rn], fmt.Errorf("read incomplete")
	}
	return data, nil
}

// WriteMessage writes a message to connection
func WriteMessage(conn net.Conn, msg *Message) error {
	conn.SetWriteDeadline(time.Now().Add(DefaultWriteTimeout))
	_, err := conn.Write(msg.Serialize())
	return err
}

// ReadMessage reads a message from connection
func ReadMessage(conn net.Conn) (*Message, error) {
	conn.SetReadDeadline(time.Now().Add(DefaultReadTimeout))
	header, err := ReadFull(conn, HeaderSize)
	if err != nil {
		return nil, err
	}

	msg, err := ParseMessage(header)
	if err != nil {
		return nil, err
	}

	if msg.Length > 0 {
		msg.Payload, err = ReadFull(conn, int(msg.Length))
		if err != nil {
			return nil, err
		}
	}

	return msg, nil
}