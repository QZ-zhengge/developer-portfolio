package audio

import "math"

// 迭代式 radix-2 复数 FFT。手写而非引第三方包，是为了让分离引擎
// 完全自包含、且能精确控制内存复用（一首 5 分钟的歌要做上万次 FFT）。
type FFT struct {
	n      int
	levels int
	cos    []float64
	sin    []float64
	rev    []int
}

// NewFFT 创建一个长度为 n 的 FFT 实例，n 必须是 2 的幂。
func NewFFT(n int) *FFT {
	if n <= 0 || n&(n-1) != 0 {
		panic("audio: FFT 长度必须是 2 的幂")
	}
	f := &FFT{n: n, levels: log2i(n)}
	f.cos = make([]float64, n/2)
	f.sin = make([]float64, n/2)
	for i := 0; i < n/2; i++ {
		ang := -2 * math.Pi * float64(i) / float64(n)
		f.cos[i] = math.Cos(ang)
		f.sin[i] = math.Sin(ang)
	}
	f.rev = make([]int, n)
	for i := 0; i < n; i++ {
		f.rev[i] = reverseBits(i, f.levels)
	}
	return f
}

// N 返回 FFT 长度。
func (f *FFT) N() int { return f.n }

// Forward 原地正向变换。re/im 长度必须等于 N，变换后 im 为虚部。
func (f *FFT) Forward(re, im []float64) { f.transform(re, im, false) }

// Inverse 原地逆向变换，结果已除以 N。
func (f *FFT) Inverse(re, im []float64) { f.transform(re, im, true) }

func (f *FFT) transform(re, im []float64, inverse bool) {
	n := f.n
	// 位反转置换
	for i := 0; i < n; i++ {
		j := f.rev[i]
		if j > i {
			re[i], re[j] = re[j], re[i]
			im[i], im[j] = im[j], im[i]
		}
	}

	for size := 2; size <= n; size <<= 1 {
		half := size >> 1
		step := n / size
		for i := 0; i < n; i += size {
			for j := i; j < i+half; j++ {
				k := (j - i) * step
				wr, wi := f.cos[k], f.sin[k]
				if inverse {
					wi = -wi
				}
				ur, ui := re[j], im[j]
				vr := re[j+half]*wr - im[j+half]*wi
				vi := re[j+half]*wi + im[j+half]*wr
				re[j], im[j] = ur+vr, ui+vi
				re[j+half], im[j+half] = ur-vr, ui-vi
			}
		}
	}

	if inverse {
		inv := 1 / float64(n)
		for i := 0; i < n; i++ {
			re[i] *= inv
			im[i] *= inv
		}
	}
}

func log2i(n int) int {
	l := 0
	for 1<<l < n {
		l++
	}
	return l
}

func reverseBits(v, bits int) int {
	r := 0
	for i := 0; i < bits; i++ {
		r = (r << 1) | (v & 1)
		v >>= 1
	}
	return r
}
