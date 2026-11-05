import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// Wails 的 assetserver 把 dist 挂在站点根目录，用相对 base 让资源引用最稳。
export default defineConfig({
  base: './',
  plugins: [vue()],
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    // 单 exe 场景下没必要拆包，减少请求数
    chunkSizeWarningLimit: 2000,
    assetsInlineLimit: 4096,
  },
  server: {
    port: 34115,
    strictPort: false,
  },
})
