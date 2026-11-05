//go:build !windows

package winexec

import "os/exec"

func configure(cmd *exec.Cmd) *exec.Cmd {
	return cmd
}
