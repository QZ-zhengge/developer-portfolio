//go:build windows

package main

import (
	"golang.org/x/sys/windows"
	"unsafe"
)

// showErrorBox 用系统 MessageBox 弹出致命错误。
// 启动阶段数据目录不可写之类的问题，用户看不到任何窗口，
// 所以必须有一个不依赖 WebView2 的提示通道。
func showErrorBox(title, text string) {
	user32 := windows.NewLazySystemDLL("user32.dll")
	proc := user32.NewProc("MessageBoxW")

	t, err := windows.UTF16PtrFromString(title)
	if err != nil {
		return
	}
	s, err := windows.UTF16PtrFromString(text)
	if err != nil {
		return
	}
	// MB_OK | MB_ICONERROR | MB_TOPMOST
	const flags = 0x00000000 | 0x00000010 | 0x00040000
	_, _, _ = proc.Call(0,
		uintptr(unsafe.Pointer(s)),
		uintptr(unsafe.Pointer(t)),
		uintptr(flags))
}
