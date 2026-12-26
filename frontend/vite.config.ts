import { createHash } from 'node:crypto';
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import tailwindcss from '@tailwindcss/vite';
import vue from '@vitejs/plugin-vue';
import { defineConfig, type Plugin } from 'vite';

/** 오프라인에서 화면을 여는 데 필요한 파일 목록을 서비스 워커에 넣는다. 글꼴은 천 개가 넘어 쓸 때 저장한다. */
function serviceWorker(): Plugin {
  let out = '';
  return {
    name: 'onelink-service-worker',
    apply: 'build',
    configResolved(config) {
      out = resolve(config.root, config.build.outDir);
    },
    closeBundle() {
      const files = [
        ...readdirSync(`${out}/assets`).filter((name) => /\.(js|css|svg)$/.test(name)).sort().map((name) => `/assets/${name}`),
        '/theme-boot.js', '/favicon.svg', '/manifest.webmanifest', '/manifest.en.webmanifest',
      ];
      const source = readFileSync(resolve(import.meta.dirname, 'sw.js'), 'utf8');
      const hash = createHash('sha256').update(source);
      for (const path of ['/index.html', ...files]) hash.update(path).update(readFileSync(out + path));
      writeFileSync(`${out}/sw.js`, source
        .replace('__VERSION__', hash.digest('hex').slice(0, 12))
        .replace('__FILES__', () => JSON.stringify(files)));
    },
  };
}

export default defineConfig({
  plugins: [vue(), tailwindcss(), serviceWorker()],
  // 글꼴 조각이 CSS 안에 들어가지 않고 필요할 때만 받아지게 한다.
  build: { assetsInlineLimit: 0 },
  server: { proxy: { '/api': 'http://localhost:8000' } },
});
