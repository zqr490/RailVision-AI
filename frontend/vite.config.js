import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/api': 'http://localhost:8890',
      '/ws': { target: 'ws://localhost:8890', ws: true },
      '/snapshots': 'http://localhost:8890',
    }
  }
})
