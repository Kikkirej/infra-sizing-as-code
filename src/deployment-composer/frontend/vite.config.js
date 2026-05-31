import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  base: '/composer/',
  plugins: [vue()],
  server: {
    host: true,
    port: 5174,
    proxy: {
      '/composer/api': {
        target: 'http://composer-backend:8001',
        changeOrigin: true,
        rewrite: path => path.replace(/^\/composer/, ''),
      },
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    deps: {
      inline: ['@vue/test-utils'],
    },
  },
})
