/*
服务器端主程序
支持 Windows 和 Linux
*/
package main

import (
	"bufio"
	"flag"
	"fmt"
	"log"
	"os"
	"os/signal"
	"syscall"

	"hello-go/internal/server"
)

var (
	port       = flag.Int("port", 7000, "服务器监听端口")
	proxyPort  = flag.Int("proxy-port", 7001, "代理服务端口")
	authKey    = flag.String("auth", "", "认证密钥")
	maxClients = flag.Int("max-clients", 100, "最大客户端数量")
	showHelp   = flag.Bool("h", false, "显示帮助")
)

func main() {
	flag.Usage = func() {
		fmt.Print(`
╔══════════════════════════════════════════════════════════════╗
║                    内网穿透服务器 v1.0.0                       ║
╠══════════════════════════════════════════════════════════════╣
║  用法: server [选项]                                           ║
╠══════════════════════════════════════════════════════════════╣
║  选项:                                                        ║
║    -port        服务器监听端口 (默认: 7000)                    ║
║    -proxy-port  代理服务端口 (默认: 7001)                      ║
║    -auth        认证密钥                                       ║
║    -max-clients 最大客户端数量 (默认: 100)                     ║
║    -h           显示帮助                                       ║
╠══════════════════════════════════════════════════════════════╣
║  示例:                                                        ║
║    Windows: server.exe -port 7000 -auth mysecret              ║
║    Linux:   ./server -port 7000 -auth mysecret                 ║
╚══════════════════════════════════════════════════════════════╝
`)
	}

	flag.Parse()

	if *showHelp {
		flag.Usage()
		return
	}

	// Create server config
	config := &server.ServerConfig{
		Port:                *port,
		ProxyPort:           *proxyPort,
		AuthKey:             *authKey,
		MaxClients:          *maxClients,
		MaxTunnelsPerClient: 10,
	}

	// Create and start server
	srv := server.NewServer(config)

	// Handle shutdown signals
	sigChan := make(chan os.Signal, 1)
	signal.Notify(sigChan, syscall.SIGINT, syscall.SIGTERM)

	// done channel: closed when server should exit
	done := make(chan struct{})

	go func() {
		<-sigChan
		fmt.Println("\n正在关闭服务器...")
		srv.Stop()
		close(done)
	}()

	if err := srv.Start(); err != nil {
		log.Fatalf("启动服务器失败: %v", err)
	}

	// Print startup info
	fmt.Println()
	fmt.Println("╔══════════════════════════════════════════════════════════════╗")
	fmt.Println("║                    服务器启动成功                            ║")
	fmt.Println("╠══════════════════════════════════════════════════════════════╣")
	fmt.Printf("║  服务器端口: %-6d  代理端口: %-6d                      ║\n", *port, *proxyPort)
	if *authKey != "" {
		fmt.Println("║  认证密钥: 已启用                                            ║")
	} else {
		fmt.Println("║  认证密钥: 未启用                                            ║")
	}
	fmt.Println("╠══════════════════════════════════════════════════════════════╣")
	fmt.Println("║  命令说明:                                                  ║")
	fmt.Println("║    help      - 显示帮助                                     ║")
	fmt.Println("║    status    - 显示服务器状态                               ║")
	fmt.Println("║    clients   - 显示客户端列表                               ║")
	fmt.Println("║    tunnels   - 显示隧道列表                                 ║")
	fmt.Println("║    close <id>- 关闭指定隧道                                 ║")
	fmt.Println("║    kick <id> - 踢出指定客户端                               ║")
	fmt.Println("║    quit      - 退出服务器                                   ║")
	fmt.Println("╚══════════════════════════════════════════════════════════════╝")
	fmt.Println()

	// Create command handler
	cmdHandler := server.NewCommandHandler(srv)

	// Console input loop — runs in goroutine so stdin EOF doesn't kill the server
	go func() {
		scanner := bufio.NewScanner(os.Stdin)
		for scanner.Scan() {
			cmd := scanner.Text()
			if cmd == "" {
				continue
			}
			result := cmdHandler.HandleCommand(cmd)
			if result == "SERVER_SHUTDOWN" {
				srv.Stop()
				close(done)
				return
			}
			if result != "" {
				fmt.Println(result)
			}
		}
		// stdin closed (e.g. piped/background) — keep server running, wait for signal
	}()

	// Block until done (signal or quit command)
	<-done

	fmt.Println(`
╔══════════════════════════════════════════════════════════════╗
║                      服务器已关闭                             ║
╚══════════════════════════════════════════════════════════════╝`)
}
