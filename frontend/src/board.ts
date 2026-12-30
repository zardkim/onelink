import { computed, reactive, shallowRef, watch, type Component } from 'vue';
import { Columns3, LayoutGrid, List } from '@lucide/vue';
import { api, type Bookmark, type Category, type Sort } from './api';
import { locale, t } from './i18n';
import { reorder } from './ordering';
import { falls, fillIn, sorted } from './sorting';
import { change, loadBoard, notify, store } from './store';
import { toast } from './toast';

/** 지금 공간의 카테고리와 북마크 */
export const categories = computed(() => store.board?.categories.filter((c) => c.space === store.space) ?? []);
export const byCategory = computed(() => {
  const groups = new Map<number, Bookmark[]>(categories.value.map((c) => [c.id, []]));
  for (const b of store.board?.bookmarks ?? []) groups.get(b.category_id)?.push(b);
  for (const c of categories.value) groups.set(c.id, sorted(groups.get(c.id)!, c.sort, c.descending, locale.value));
  return groups;
});
/** 예전에 저장해 둔 목록에는 정렬 값이 없다. */
export const isManual = (c: Category) => (c.sort ?? 'manual') === 'manual';
/** 히든 카테고리의 것은 열어 두었어도 뺀다. 검색, 즐겨찾기, Dock, 상태에 흔적이 남지 않게 하기 위해서다. */
const plain = computed(() => new Set(categories.value.filter((c) => !c.hidden).map((c) => c.id)));
export const bookmarks = computed(() => (store.board?.bookmarks ?? []).filter((b) => plain.value.has(b.category_id)));
export const isHidden = (b: Bookmark) => !!store.board?.categories.find((c) => c.id === b.category_id)?.hidden;
/** 사이트가 접속을 막은 것(제한)은 실제로 열릴 수 있어 세지 않는다. */
export const isBroken = (b: Bookmark) => b.state === 'down' || b.state === 'gone';

export const favorites = computed(() => bookmarks.value.filter((b) => b.is_favorite));

const visited = computed(() => (store.me?.track_visits ? bookmarks.value.filter((b) => b.last_visited_at) : []));
export const latest = computed(() => [...visited.value].sort((a, b) => b.last_visited_at!.localeCompare(a.last_visited_at!)));
export const recent = computed(() => latest.value.slice(0, 10));
/** 두 번 이상 찾은 곳(점수 1 초과)을 많이 찾은 순서로 */
export const often = computed(() => visited.value.filter((b) => b.visits > 1).sort((a, b) => b.visits - a.visits));
/** 낮은 화면의 '자주 찾는' 창에는 모자라는 만큼 즐겨찾기를 채운다. */
export const frequent = computed(() => [...new Set([...often.value, ...favorites.value])].slice(0, 10));
/** 목록은 다시 받을 때 바뀐다. 곧바로 바꾸면 누르던 아이콘의 자리가 옮겨진다. 기록하지 못해도 사이트는 열린다. */
export function visit(id: number) {
  const row = store.board?.bookmarks.find((b) => b.id === id);
  if (store.me?.track_visits && !store.offline && !(row && isHidden(row))) api('POST', `/bookmarks/${id}/visit`).catch(() => {});
}

/** 정렬을 정해 둔 카테고리로 끌어 넣으면 카테고리만 옮긴다. 직접 정한 순서는 그대로 남는다. */
export function orderBookmarks(categoryId: number, shown: number[]) {
  const to = categories.value.find((c) => c.id === categoryId)!;
  const before = byCategory.value.get(categoryId)!.map((b) => b.id);
  if (!isManual(to)) {
    const come = shown.find((id) => !before.includes(id));
    return void (come && moveBookmark(come, to));
  }
  const ids = fillIn(shown, before);
  store.board!.bookmarks = reorder(store.board!.bookmarks, ids, (b) => ({ ...b, category_id: categoryId }));
  change('PUT', '/bookmarks/order', { category_id: categoryId, ids });
}
export function orderCategories(ids: number[]) {
  store.board!.categories = reorder(store.board!.categories, ids, (c) => c);
  change('PUT', '/categories/order', { space: store.space, ids });
}
/** 정렬, 내림차순인지, 메뉴의 이름, 좁은 자리에 쓰는 이름, 설명 */
export const SORTS: [Sort, boolean, string, string, string][] = [
  ['manual', false, '직접 정한 순서', '', '끌어서 정한 순서입니다.'],
  ['name', false, '이름 오름차순', '이름 ↑', '숫자, 가나다, ABC 순서로 보여 줍니다.'],
  ['name', true, '이름 내림차순', '이름 ↓', '이름 오름차순의 반대로 보여 줍니다.'],
  ['newest', false, '추가일 오름차순', '추가일 ↑', '오래전에 추가한 것부터 보여 줍니다.'],
  ['newest', true, '추가일 내림차순', '추가일 ↓', '최근에 추가한 것부터 보여 줍니다.'],
  ['visits', false, '방문 오름차순', '방문 ↑', '적게 찾은 것부터 보여 줍니다.'],
  ['visits', true, '방문 내림차순', '방문 ↓', '자주 찾은 것부터 보여 줍니다.'],
];
export const sortOf = (c: Category) => SORTS.find(([id, down]) => id === (c.sort ?? 'manual') && (id === 'manual' || down === falls(c.sort, c.descending)))!;
/** 카테고리 하나 또는, 비워 두면 지금 공간 전체의 정렬을 바꾼다. */
export function setSort(sort: Sort, descending: boolean, category?: Category) {
  for (const c of category ? [category] : categories.value) Object.assign(c, { sort, descending });
  if (category) change('PATCH', `/categories/${category.id}`, { sort, descending });
  else change('PUT', '/categories/sort', { space: store.space, sort, descending });
}
export async function moveBookmark(id: number, to: Category) {
  const found = store.board!.bookmarks.find((b) => b.id === id);
  if (!found || found.category_id === to.id) return;
  try {
    await api('PATCH', `/bookmarks/${id}`, { category_id: to.id });
    toast(t('‘{name}’(으)로 옮겼습니다.', { name: to.name }));
  } catch (error) {
    notify(error);
  }
  await loadBoard().catch(notify);
}

/** 기기마다 따로 기억하는 화면 모양. 저장소를 막아 둔 브라우저에서는 창을 닫을 때까지만 남는다. */
export type Mode = 'icon' | 'list' | 'card';
export const MODES: [Mode, string, Component][] = [['icon', '아이콘으로 보기', LayoutGrid], ['list', '목록으로 보기', List], ['card', '카드로 보기', Columns3]];
/** '열리지 않는 사이트'를 펼쳐 둔 카테고리. 새로 열면 다시 접힌다. */
export const brokenOpen = reactive(new Set<number>());
export const COLUMNS = [2, 3, 4];
const KEY = 'onelink.board';
function saved(): { mode?: string; dock?: boolean; favorites?: boolean; columns?: number } {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? '{}');
  } catch {
    return {};
  }
}
const before = saved();
export const prefs = reactive({
  /** 마지막에 고른 보기 방식. 처음 여는 창에 쓴다 */
  mode: (before.mode === 'list' || before.mode === 'card' ? before.mode : 'icon') as Mode,
  /** Dock을 보일지 */
  dock: before.dock !== false,
  /** 바탕화면에 폴더와 함께 즐겨찾기한 사이트도 놓을지 */
  favorites: before.favorites !== false,
  /** 휴대폰에서 한 줄에 놓을 폴더 수 */
  columns: (COLUMNS.includes(before.columns!) ? before.columns : 2) as number,
});
watch(prefs, () => {
  try {
    localStorage.setItem(KEY, JSON.stringify(prefs));
  } catch {
    // 기억하지 못해도 쓰는 데는 문제가 없다.
  }
});

/** 진행 중인 점검. id가 0이면 전체 */
export const checking = shallowRef<{ id: number; left: number } | null>(null);
let timer = 0;

export async function startCheck(id: number) {
  stopCheck();
  try {
    const { waiting } = await api<{ waiting: number }>('POST', id ? `/categories/${id}/check` : '/status/check-all');
    checking.value = { id, left: waiting };
    timer = window.setTimeout(follow, 1500);
  } catch (error) {
    notify(error);
  }
}
function stopCheck() {
  clearTimeout(timer);
  checking.value = null;
}
async function follow() {
  const now = checking.value;
  if (!now || !store.me) return void (checking.value = null);
  try {
    const { waiting } = await api<{ waiting: number }>('GET', now.id ? `/status?category_id=${now.id}` : '/status');
    await loadBoard(0);
    if (checking.value !== now) return; // 그 사이 다른 점검을 시작했거나 화면을 떠났다
    if (waiting) {
      checking.value = { ...now, left: waiting };
      timer = window.setTimeout(follow, 2500);
      return;
    }
    checking.value = null;
    const count = (now.id ? byCategory.value.get(now.id) ?? [] : bookmarks.value).filter(isBroken).length;
    toast(count ? t('점검을 마쳤습니다. 열리지 않는 사이트 {count}개', { count }) : t('점검을 마쳤습니다. 모두 열립니다.'), count ? 'bad' : 'ok');
  } catch (error) {
    if (checking.value === now) checking.value = null;
    notify(error);
  }
}
