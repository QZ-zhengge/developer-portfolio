package ncm

import (
	"bytes"
	"fmt"

	"cuemix/internal/winexec"
)

// execFFmpeg 只在「内层 FLAC 转 MP3」这一条链路上使用，
// 因此单独放出而不复用 audio 包的实现，避免包循环依赖。
func execFFmpeg(ffmpegPath, in, out string) error {
	cmd := winexec.Command(ffmpegPath,
		"-y", "-v", "error",
		"-i", in,
		"-map_metadata", "-1", // 丢弃容器元数据，标签由我们统一写入
		"-b:a", "320k",
		out,
	)
	var stderr bytes.Buffer
	cmd.Stderr = &stderr
	if err := cmd.Run(); err != nil {
		msg := stderr.String()
		if len(msg) > 400 {
			msg = msg[:400]
		}
		return fmt.Errorf("ffmpeg 转码失败: %v: %s", err, msg)
	}
	return nil
}
