// 命令 analyze 用于对真实素材做分离质量诊断。
//
// 用法：
//
//	go run ./tools/analyze <原曲>                    // 直接跑内置引擎并诊断（推荐）
//	go run ./tools/analyze <原曲> <伴奏wav> <人声wav> // 诊断已有的分离产物
//
// 输出各倍频程内「中置成分 / 侧向成分」相对于原曲的能量比：
//
//	中置比 << 1  → 该频段的中置内容被削掉了（人声、军鼓、贝斯等居中乐器）
//	侧向比 ≈ 1   → 立体声乐器被完整保留（没伤到伴奏）
package main

import (
	"fmt"
	"math"
	"math/cmplx"
	"os"

	"cuemix/internal/audio"
	"cuemix/internal/separate"
)

const nfft = 4096
const hop = 2048

var bands = [][2]float64{
	{40, 120}, {120, 250}, {250, 500}, {500, 1000},
	{1000, 2000}, {2000, 4000}, {4000, 8000}, {8000, 16000},
}

func bandEnergies(data []float32, sr int) ([]float64, float64) {
	e := make([]float64, len(bands))
	var total float64
	win := make([]float64, nfft)
	for i := range win {
		win[i] = 0.5 - 0.5*math.Cos(2*math.Pi*float64(i)/float64(nfft-1))
	}
	for start := 0; start+nfft <= len(data); start += hop {
		buf := make([]complex128, nfft)
		for i := 0; i < nfft; i++ {
			buf[i] = complex(float64(data[start+i])*win[i], 0)
		}
		fft(buf)
		for k := 1; k <= nfft/2; k++ {
			f := float64(k) * float64(sr) / float64(nfft)
			p := math.Pow(cmplx.Abs(buf[k]), 2)
			total += p
			for bi, b := range bands {
				if f >= b[0] && f < b[1] {
					e[bi] += p
					break
				}
			}
		}
	}
	return e, total
}

func fft(a []complex128) {
	n := len(a)
	for i, j := 1, 0; i < n; i++ {
		bit := n >> 1
		for ; j&bit != 0; bit >>= 1 {
			j ^= bit
		}
		j ^= bit
		if i < j {
			a[i], a[j] = a[j], a[i]
		}
	}
	for l := 2; l <= n; l <<= 1 {
		ang := -2 * math.Pi / float64(l)
		wl := cmplx.Rect(1, ang)
		for i := 0; i < n; i += l {
			w := complex(1, 0)
			for j := 0; j < l/2; j++ {
				u := a[i+j]
				v := a[i+j+l/2] * w
				a[i+j] = u + v
				a[i+j+l/2] = u - v
				w *= wl
			}
		}
	}
}

type mono struct {
	mid, side []float32
	sr        int
}

func splitChannels(b *audio.Buffer) mono {
	frames := b.Frames()
	s := b.DownmixStereo()
	mid := make([]float32, frames)
	side := make([]float32, frames)
	for i := 0; i < frames; i++ {
		l := s.Data[i*2]
		r := s.Data[i*2+1]
		mid[i] = (l + r) * 0.5
		side[i] = (l - r) * 0.5
	}
	return mono{mid, side, b.SampleRate}
}

func rms(d []float32) float64 {
	var s float64
	for _, v := range d {
		s += float64(v) * float64(v)
	}
	if len(d) == 0 {
		return 0
	}
	return math.Sqrt(s / float64(len(d)))
}

func main() {
	if len(os.Args) < 2 {
		fmt.Println("用法: analyze <原曲> [伴奏wav 人声wav]")
		os.Exit(1)
	}
	src, err := audio.Decode(os.Args[1], 0, "")
	if err != nil {
		panic(err)
	}

	var inst, voc *audio.Buffer
	switch {
	case len(os.Args) >= 4:
		if inst, err = audio.ReadWAV(os.Args[2]); err != nil {
			panic(err)
		}
		if voc, err = audio.ReadWAV(os.Args[3]); err != nil {
			panic(err)
		}
	default:
		// 单参数：直接跑内置引擎，便于调参前后对比
		res, serr := separate.SeparateSTFT(src, separate.DefaultParams())
		if serr != nil {
			panic(serr)
		}
		inst, voc = res.Instrumental, res.Vocals
		fmt.Printf("内置引擎 %s 耗时 %v\n", res.Engine, res.Elapsed.Round(1e6))
		for _, n := range res.Notes {
			fmt.Printf("  · %s\n", n)
		}
		fmt.Println()
	}

	s := splitChannels(src)
	i := splitChannels(inst)
	v := splitChannels(voc)

	fmt.Printf("原曲   %dHz %dch %d帧 rms[mid]=%.4f rms[side]=%.4f\n",
		src.SampleRate, src.Channels, src.Frames(), rms(s.mid), rms(s.side))
	fmt.Printf("伴奏   %dHz %dch %d帧 rms[mid]=%.4f rms[side]=%.4f\n",
		inst.SampleRate, inst.Channels, inst.Frames(), rms(i.mid), rms(i.side))
	fmt.Printf("人声   %dHz %dch %d帧 rms=%.4f\n\n",
		voc.SampleRate, voc.Channels, voc.Frames(), rms(v.mid))

	// 统一按 44100 分析（分离输出与监听采样率一致）
	sr := src.SampleRate
	seM, seT := bandEnergies(s.mid, sr)
	seS, _ := bandEnergies(s.side, sr)
	ieM, ieT := bandEnergies(i.mid, sr)
	ieS, _ := bandEnergies(i.side, sr)
	veM, _ := bandEnergies(v.mid, sr)

	fmt.Printf("%-14s %12s %12s %12s\n", "频段(Hz)", "伴奏/原曲中置", "伴奏/原曲侧向", "人声/原曲中置")
	for bi, b := range bands {
		mr := safe(ieM[bi], seM[bi])
		srr := safe(ieS[bi], seS[bi])
		vr := safe(veM[bi], seM[bi])
		fmt.Printf("%-14s %12.3f %12.3f %12.3f\n",
			fmt.Sprintf("%.0f-%.0f", b[0], b[1]), mr, srr, vr)
	}
	fmt.Printf("\n总能量: 原曲=%.3e 伴奏=%.3e (%.3f)  中置比=%.3f 侧向比=%.3f\n",
		seT, ieT, ieT/seT, safe(ieM[0]+ieM[1]+ieM[2]+ieM[3]+ieM[4]+ieM[5]+ieM[6]+ieM[7],
			seM[0]+seM[1]+seM[2]+seM[3]+seM[4]+seM[5]+seM[6]+seM[7]),
		safe(ieS[0]+ieS[1]+ieS[2]+ieS[3]+ieS[4]+ieS[5]+ieS[6]+ieS[7],
			seS[0]+seS[1]+seS[2]+seS[3]+seS[4]+seS[5]+seS[6]+seS[7]))
}

func safe(a, b float64) float64 {
	if b <= 0 {
		return 0
	}
	return a / b
}
