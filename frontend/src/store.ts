import { reactive } from 'vue';
import { api, ApiError, keys, message, unreachable, type AuthConfig, type Board, type Bookmark, type Me, type Space } from './api';
import { followApps } from './apps';
import { forget, recall, remember } from './offline';
import { applyLanguage, t } from './i18n';
import { applyTheme } from './themes';
import { toast } from './toast';

export const store = reactive({
  me: null as Me | null,
  config: null as AuthConfig | null,
  board: null as Board | null,
  space: 'personal' as Space,
  /** 서버에 연결되지 않아 마지막으로 받은 목록을 읽기 전용으로 보여 주는 중 */
  offline: false,
  /** 지금 목록을 서버에서 받은 시각 */
  savedAt: '',
  /** 연결되지 않았고 보여 줄 목록도 없음 */
  unreachable: false,
});

export const notify = (error: unknown) => toast(message(error), 'bad');

export function signedIn(me: Me) {
  keys.clear();
  store.me = me;
  store.board = null;
  store.space = 'personal';
  applyTheme(me.theme, me.desktop);
  applyLanguage(me.language);
}

export function signedOut() {
  keys.clear();
  clearTimeout(pollTimer);
  latest++;
  store.me = store.board = store.config = null;
  store.offline = false;
  forget();
}

export async function loadSession() {
  const saved = await recall();
  try {
    signedIn(await api<Me>('GET', '/auth/me', undefined, saved ? 4000 : undefined));
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return void forget();
    if (!saved || !unreachable(error)) return void (store.unreachable = true);
    signedIn(saved.me);
    store.board = saved.board;
    store.savedAt = saved.at;
    store.offline = true;
  }
}

export async function logOut() {
  await (await import('./layout')).flushLayout(); // layout이 이 파일을 쓴다
  await (await import('./icons')).sendIcons();
  await api('POST', '/auth/logout');
  signedOut();
  const { router } = await import('./router'); // router가 이 파일을 쓴다
  await router.replace('/login');
}

export async function saveMe(changes: Partial<Pick<Me, 'theme' | 'language' | 'work_enabled' | 'auto_category' | 'auto_tags' | 'track_visits' | 'desktop' | 'wallpaper'>>) {
  const me = await api<Me>('PATCH', '/me/settings', changes);
  store.me = me;
  applyTheme(me.theme, me.desktop);
  applyLanguage(me.language);
  if ('work_enabled' in changes) {
    store.board = null;
    if (!me.work_enabled) store.space = 'personal';
  }
}

/** 히든 카테고리는 열어 두었어도 기기에 저장하지 않는다. */
function withoutHidden(board: Board): Board {
  if (!board.categories.some((c) => c.hidden)) return board;
  const secret = new Set(board.categories.filter((c) => c.hidden).map((c) => c.id));
  return { ...board, categories: board.categories.map((c) => (c.hidden ? { ...c, open: false } : c)), bookmarks: board.bookmarks.filter((b) => !secret.has(b.category_id)) };
}

let pollTimer = 0;
let latest = 0;
let loading = 0;

/** 새로 등록한 사이트의 제목과 아이콘은 서버가 뒤에서 가져오므로, 끝날 때까지 몇 번 더 확인한다. */
export async function loadBoard(tries = 6) {
  clearTimeout(pollTimer);
  const turn = ++latest;
  let board: Board;
  loading++;
  try {
    board = await api<Board>('GET', '/board', undefined, 10_000);
  } catch (error) {
    if (turn === latest && store.board && unreachable(error)) store.offline = true;
    throw error;
  } finally {
    loading--;
  }
  if (turn !== latest || !store.me) return; // 그 사이 더 새로운 요청이 있었다
  store.savedAt = new Date().toISOString();
  for (const c of board.categories) if (!c.open) keys.delete(c.id); // 서버에서 시간이 지났거나 번호가 바뀌었다
  remember(store.me, withoutHidden(board), store.savedAt);
  store.board = board;
  store.offline = false;
  void followApps(board.apps);
  if (tries > 0 && board.bookmarks.some((b) => b.pending)) {
    pollTimer = window.setTimeout(() => loadBoard(tries - 1).catch(() => {}), (7 - tries) * 1000);
  }
}

/** 폴더의 '새로고침' */
export async function refreshBoard() {
  try {
    await loadBoard();
    toast(t('새로 고쳤습니다.'));
  } catch (error) {
    notify(error);
  }
}

let asking = false;
/**
 * 확장이나 다른 기기에서 바꾼 것이 있는지만 가볍게 묻고, 바뀌었을 때만 목록을 받는다. api()를 쓰지 않는 것은
 * 히든 카테고리의 열쇠를 함께 보내면 자리를 비워도 잠기지 않기 때문이다.
 */
async function peek() {
  if (asking || loading || !store.me || !store.board || store.offline || document.visibilityState !== 'visible') return;
  if (document.querySelector('.dragging, .sortable-fallback')) return; // 끌고 있는 것이 사라지지 않게
  asking = true;
  try {
    const response = await fetch('/api/v1/board/rev', { cache: 'no-store', signal: AbortSignal.timeout(8000) });
    if (response.status === 401) await loadBoard(); // 로그인 화면으로 보낸다
    if (!response.ok) return;
    const { rev } = await response.json() as { rev: string };
    if (!loading && store.board && rev !== store.board.rev) {
      active = Date.now();
      await loadBoard();
    }
  } catch {
    // 끊긴 것은 아래의 확인이 알아챈다.
  } finally {
    asking = false;
  }
}
let active = Date.now();
/** 보고 있는 화면은 3초마다 묻고, 10분 동안 아무 일도 없으면 10초마다 묻는다. */
function watchChanges() {
  let last = 0;
  const now = () => ((active = last = Date.now()), void peek());
  document.addEventListener('visibilitychange', now);
  addEventListener('focus', now);
  for (const name of ['pointerdown', 'keydown']) addEventListener(name, () => (active = Date.now()), { capture: true, passive: true });
  setInterval(() => {
    if (Date.now() - last < (Date.now() - active > 600_000 ? 9_900 : 2_900)) return;
    last = Date.now();
    void peek();
  }, 1000);
}

/** 계정과 목록을 다시 받는다. 로그인이 만료됐으면 목록 요청이 로그인 화면으로 보낸다. */
export async function reconnect() {
  try {
    const me = await api<Me>('GET', '/auth/me', undefined, 10_000);
    if (!store.me) return;
    store.me = me;
    applyTheme(me.theme, me.desktop);
    applyLanguage(me.language);
    if (!me.work_enabled) store.space = 'personal';
  } catch (error) {
    if (store.board && unreachable(error)) store.offline = true;
    if (!(error instanceof ApiError) || error.status !== 401) throw error;
  }
  await loadBoard();
}

/** 설치한 앱은 새로 열지 않고 이어서 쓰므로, 다시 볼 때와 연결이 돌아왔을 때 목록을 새로 받는다. */
export function watchConnection() {
  const refresh = () => {
    if (store.me && store.board && document.visibilityState === 'visible') reconnect().catch(() => {});
  };
  watchChanges();
  addEventListener('online', refresh);
  addEventListener('offline', refresh);
  document.addEventListener('visibilitychange', () => {
    if (store.offline || Date.now() - Date.parse(store.savedAt) > 60_000) refresh();
  });
  setInterval(() => store.offline && refresh(), 15_000);
  // 켜 둔 화면에서도 끊긴 것을 알아챈다. 한 번 답이 없으면 목록을 받아 보고, 그것도 안 되면 오프라인이 된다.
  setInterval(async () => {
    if (!store.me || store.offline || document.visibilityState !== 'visible') return;
    const alive = await fetch('/healthz', { cache: 'no-store', signal: AbortSignal.timeout(8000) }).then((r) => r.status < 502, () => false);
    if (!alive && !store.offline) refresh();
  }, 30_000);
}

/** 서버가 사이트에 직접 접속해 보고 답하므로 몇 초 걸릴 수 있다. */
export async function checkSite(b: Bookmark) {
  toast(t('{name}: 확인하고 있습니다.', { name: b.title }), 'info');
  try {
    const now = await api<Bookmark>('POST', `/bookmarks/${b.id}/check`);
    const icon = now.icon !== b.icon ? ` ${t('아이콘을 새로 가져왔습니다.')}` : '';
    toast(`${b.title}: ${now.state === 'ok' ? t('정상입니다.') : now.reason}${icon}`, now.state === 'ok' ? 'ok' : 'bad');
  } catch (error) {
    notify(error);
  }
  await loadBoard().catch(notify);
}

/** 서버에 저장한 뒤 목록을 다시 받는다. 실패하면 안내하고 서버의 실제 상태로 되돌린다. */
export async function change(method: string, path: string, body?: unknown) {
  try {
    await api(method, path, body);
  } catch (error) {
    notify(error);
  }
  await loadBoard().catch(notify);
}
