import { api, keys, type Category } from './api';
import { dialog } from './siteMenu';
import { loadBoard, notify, store } from './store';

/** 히든 카테고리 여닫기. 열쇠는 이 화면의 메모리에만 있어, 새로 고치면 다시 잠긴다. */
const IDLE = 600_000;
let touched = 0;
let timer = 0;

export const isShut = (c: Category) => !!c.hidden && !c.open;

/** 잠긴 카테고리를 눌렀을 때. 처음이면 번호를 정하고, 그다음부터는 번호를 넣는다. */
export function askPin(category: Category, start: 'set' | 'open' = category.has_pin ? 'open' : 'set') {
  dialog.value = { kind: 'pin', category, start };
}
export async function openCategory(id: number, pin: string) {
  const { key } = await api<{ key: string }>('POST', `/categories/${id}/open`, { pin });
  keys.set(id, key);
  touched = Date.now();
  clearInterval(timer);
  timer = window.setInterval(idle, 5000);
  await loadBoard();
}
/** 번호를 주지 않으면 모두 잠근다. 답을 기다리지 않고 화면에서 먼저 지운다. */
export function shut(id?: number) {
  if (id === undefined) keys.clear();
  else keys.delete(id);
  if (!keys.size) clearInterval(timer);
  if (!store.board) return;
  const closing = new Set(store.board.categories.filter((c) => c.hidden && !keys.has(c.id)).map((c) => c.id));
  for (const c of store.board.categories) if (closing.has(c.id)) c.open = false;
  store.board.bookmarks = store.board.bookmarks.filter((b) => !closing.has(b.category_id));
  const shown = dialog.value;
  if (shown && ('bookmark' in shown ? closing.has(shown.bookmark.category_id) : 'category' in shown && shown.kind !== 'pin' && shown.category && closing.has(shown.category.id))) dialog.value = null;
  loadBoard().catch(notify);
}
/** 자리를 비우면 잠근다. 휴대폰은 화면이 꺼진 동안 시계가 멈추므로 다시 볼 때도 확인한다. */
function idle() {
  if (keys.size && Date.now() - touched > IDLE) shut();
}
for (const name of ['pointerdown', 'keydown']) addEventListener(name, () => (idle(), (touched = Date.now())), true);
document.addEventListener('visibilitychange', idle);
