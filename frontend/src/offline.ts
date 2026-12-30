import type { Board, Me } from './api';
import { imageUrl } from './folderIcons';

/** 서버에 연결되지 않을 때 보여 줄 마지막 목록. 서비스 워커(sw.js)가 같은 이름의 캐시에서 아이콘을 읽는다. */
export interface Saved { me: Me; board: Board; at: string }

const CACHE = 'onelink-data';
const BOARD = '/offline/board';
// HTTP로 접속한 다른 기기처럼 안전하지 않은 주소에서는 브라우저가 저장소를 주지 않는다.
const available = 'caches' in globalThis;
let turn = 0;
// 로그아웃하며 지운 뒤에 늦은 저장이 끼어들지 않도록 한 줄로 세운다.
let queue: Promise<unknown> = Promise.resolve();
const inOrder = (job: () => Promise<unknown>) => (queue = queue.then(job).catch(() => {}));

export function remember(me: Me, board: Board, at: string) {
  if (!available) return;
  const mine = ++turn;
  // 화면이 board를 먼저 고칠 수 있으므로 받은 그대로를 지금 글자로 만들어 둔다.
  const text = JSON.stringify({ me, board, at } satisfies Saved);
  const icons = new Set([...board.bookmarks.map((b) => b.icon), ...board.categories.map((c) => imageUrl(c.icon))].filter((path) => !!path) as string[]);
  inOrder(async () => {
    if (mine !== turn) return;
    const cache = await caches.open(CACHE);
    await cache.put(BOARD, new Response(text));
    const have = new Set((await cache.keys()).map((r) => new URL(r.url).pathname));
    for (const path of have) if (path !== BOARD && !icons.has(path)) await cache.delete(path);
    const missing = [...icons].filter((path) => !have.has(path));
    while (missing.length && mine === turn) {
      await Promise.all(missing.splice(0, 6).map(async (path) => {
        const response = await fetch(path).catch(() => null);
        if (response?.ok && mine === turn) await cache.put(path, response);
      }));
    }
  });
}

export async function recall(): Promise<Saved | null> {
  if (!available) return null;
  try {
    return (await (await caches.match(BOARD, { cacheName: CACHE }))?.json()) ?? null;
  } catch {
    return null;
  }
}

export function forget() {
  turn++;
  return available ? inOrder(() => caches.delete(CACHE)) : Promise.resolve();
}
