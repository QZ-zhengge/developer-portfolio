// Package winexec 统一创建不弹控制台窗口的子进程。
//
// 背景：CueMix 是 GUI 程序（-H windowsgui，无控制台）。
// 在无控制台的进程里 exec.Command 调用 powershell.exe / python.exe /
// ffmpeg.exe 这类控制台程序时，Windows 会为子进程新建一个控制台窗口，
// 用户看到的就是启动时黑框狂闪。必须在 SysProcAttr 上显式声明
// CREATE_NO_WINDOW（并把 ShowWindow 置为 SW_HIDE）才能压掉。
//
// 所有外部进程调用都必须经过这里，禁止直接 exec.Command。
package winexec

import "os/exec"

// Command 等价于 exec.Command，并保证子进程不弹窗口。
func Command(name string, args ...string) *exec.Cmd {
	return configure(exec.Command(name, args...))
}

// Configure 给一个已存在的 exec.Cmd 补上隐藏窗口参数
//（供需要额外设置 SysProcAttr 字段的调用方使用）。
func Configure(cmd *exec.Cmd) *exec.Cmd {
	return configure(cmd)
}
