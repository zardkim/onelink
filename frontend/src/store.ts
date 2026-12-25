import { reactive } from 'vue';
import { api, ApiError, message, type AuthConfig, type Board, type Me, type Space } from './api';
import { applyTheme } from './themes';

export const store = reactive({
  me: null as Me | null,
  config: null as AuthConfig | null,
  board: null as Board | null,
  space: 'personal' as Space,
  /** 화면 아래에 잠깐 보이는 오류 안내 */
  notice: '',
});

let noticeTimer = 0;
export function notify(error: unknown) {
  store.notice = message(error);
  clearTimeout(noticeTimer);
  noticeTimer = window.setTimeout(() => (store.notice = ''), 6000);
}

export function signedIn(me: Me) {
  store.me = me;
  store.board = null;
  store.space = 'personal';
  applyTheme(me.theme);
}

export function signedOut() {
  clearTimeout(pollTimer);
  store.me = store.board = store.config = null;
}

export async function loadSession() {
  try {
    signedIn(await api<Me>('GET', '/auth/me'));
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401) throw error;
  }
}

export async function saveMe(changes: Partial<Pick<Me, 'theme' | 'work_enabled'>>) {
  const me = await api<Me>('PATCH', '/me/settings', changes);
  store.me = me;
  applyTheme(me.theme);
  if ('work_enabled' in changes) {
    store.board = null;
    if (!me.work_enabled) store.space = 'personal';
  }
}

let pollTimer = 0;
let latest = 0;

/** 새로 등록한 사이트의 제목과 아이콘은 서버가 뒤에서 가져오므로, 끝날 때까지 몇 번 더 확인한다. */
export async function loadBoard(tries = 6) {
  clearTimeout(pollTimer);
  const turn = ++latest;
  const board = await api<Board>('GET', '/board');
  if (turn !== latest || !store.me) return; // 그 사이 더 새로운 요청이 있었다
  store.board = board;
  if (tries > 0 && board.bookmarks.some((b) => b.pending)) {
    pollTimer = window.setTimeout(() => loadBoard(tries - 1).catch(() => {}), (7 - tries) * 1000);
  }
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
