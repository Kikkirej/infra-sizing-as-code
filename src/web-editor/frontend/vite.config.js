import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  base: '/editor/',
  plugins: [vue()],
  optimizeDeps: {
    include: ['asciidoctor'],
  },
  server: {
    host: true,
    port: 5173,
    proxy: {
      '/editor/api': {
        target: 'http://backend:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/editor\/api/, '/api'),
      },
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
  },
})
