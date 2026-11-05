//go:build windows

package winexec

import (
	"os/exec"
	"syscall"
)

// CREATE_NO_WINDOW：新进程不带控制台窗口。
// HideWindow：STARTF_USESHOWWINDOW + SW_HIDE，双保险。
const createNoWindow = 0x08000000

func configure(cmd *exec.Cmd) *exec.Cmd {
	cmd.SysProcAttr = &syscall.SysProcAttr{
		HideWindow:    true,
		CreationFlags: createNoWindow,
	}
	return cmd
}
