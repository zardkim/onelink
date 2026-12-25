import tailwindcss from '@tailwindcss/vite';
import vue from '@vitejs/plugin-vue';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [vue(), tailwindcss()],
  // 글꼴 조각이 CSS 안에 들어가지 않고 필요할 때만 받아지게 한다.
  build: { assetsInlineLimit: 0 },
  server: { proxy: { '/api': 'http://localhost:8000' } },
});
