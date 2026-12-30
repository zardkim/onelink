import { createHash } from 'node:crypto';
import { existsSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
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

/** 모든 브라우저가 woff2를 읽으므로 예전 형식(woff)은 넣지 않는다. */
function modernFonts(): Plugin {
  return {
    name: 'onelink-fonts',
    enforce: 'pre',
    transform: (code, id) => (/@fontsource.*\.css$/.test(id) ? code.replace(/, url\([^)]*\.woff\) format\('woff'\)/g, '') : undefined),
  };
}

/** 화면에 실제로 들어간 패키지의 라이선스 전문을 모은다. 설정의 정보 화면이 서버를 거쳐 보여 준다. */
function licenses(): Plugin {
  return {
    name: 'onelink-licenses',
    apply: 'build',
    generateBundle() {
      const roots = new Set([resolve(import.meta.dirname, 'node_modules/tailwindcss')]); // CSS로 바뀌어 모듈로는 보이지 않는다
      for (const id of this.getModuleIds()) {
        const found = /^\0?(.*\/node_modules\/(?:@[^/]+\/)?[^/]+)\//.exec(id);
        if (found) roots.add(found[1]!);
      }
      const rows = [...roots].filter((root) => existsSync(`${root}/package.json`)).map((root) => {
        const { name, version, license } = JSON.parse(readFileSync(`${root}/package.json`, 'utf8'));
        const files = readdirSync(root).filter((file) => /licen[cs]e|notice/i.test(file));
        return { name, version, license, text: files.map((file) => readFileSync(`${root}/${file}`, 'utf8').trim()).join('\n\n') };
      });
      this.emitFile({ type: 'asset', fileName: 'licenses.json', source: JSON.stringify(rows) });
    },
  };
}

export default defineConfig({
  plugins: [modernFonts(), vue(), tailwindcss(), licenses(), serviceWorker()],
  // 글꼴 조각이 CSS 안에 들어가지 않고 필요할 때만 받아지게 한다.
  build: { assetsInlineLimit: 0 },
  server: { proxy: { '/api': 'http://localhost:8000' } },
});
