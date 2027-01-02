import { computed, ref } from 'vue';
import type { Router } from 'vue-router';
import { Activity, ArrowDownWideNarrow, ArrowLeft, ArrowRight, ArrowUpNarrowWide, Columns3, FolderOpen, FolderPlus, GripVertical, Image, KeyRound, LayoutGrid, ListOrdered, Lock, LockOpen, PanelBottomClose, PanelBottomOpen, Palette, Pencil, Plus, RefreshCw, RotateCcw, Star, StarOff, Trash2 } from '@lucide/vue';
import type { Category } from './api';
import { bookmarks, byCategory, categories, COLUMNS, isBroken, orderCategories, prefs, setSort, sortOf, SORTS, startCheck } from './board';
import { shape } from './desk';
import { locale, t } from './i18n';
import { askPin, isShut, shut } from './locks';
import type { MenuItem } from './menu';
import { shift } from './ordering';
import { sortFolders, type FolderSort } from './sorting';
import { dialog } from './siteMenu';
import { refreshBoard, store } from './store';
import { toast } from './toast';
import { deskFavorites, isPlaced, placed, restoreIcons, tidyIcons } from './icons';
import { openWindow, type Key } from './windows';

export const broken = computed(() => bookmarks.value.filter(isBroken));
/** 휴대폰에서 '순서 편집'을 켠 상태 */
export const arranging = ref(false);

const pathOf = (key: Key) => (typeof key === 'number' ? `/c/${key}` : `/${key}`);
/** 주소가 가리키는 폴더 */
export function keyOf(path: string): Key | null {
  if (path === '/favorites' || path === '/broken') return path.slice(1) as Key;
  const id = Number(/^\/c\/(\d+)$/.exec(path)?.[1]);
  return categories.value.some((c) => c.id === id) ? id : null;
}
/** 폴더를 연다. 좁은 화면에서는 뒤로 가기로 닫을 수 있게 주소를 바꾼다. */
export function openFolder(router: Router, key: Key) {
  const category = categories.value.find((c) => c.id === key);
  if (category && isShut(category)) {
    if (store.offline) return void toast(t('서버에 연결된 뒤에 열 수 있습니다.'), 'info');
    askPin(category);
  }
  if (shape.value === 'desk') openWindow(key);
  else router.push(pathOf(key));
}

/** 정렬 메뉴. 카테고리를 주지 않으면 지금 공간 전체에 적용한다. */
export const sorts = (c?: Category): MenuItem[] => {
  const now = c ? [c] : categories.value;
  return SORTS.map((s) => ({ label: t(s[2]), icon: s[0] === 'manual' ? GripVertical : s[1] ? ArrowDownWideNarrow : ArrowUpNarrowWide, checked: now.every((x) => sortOf(x) === s), tip: t(s[4]), run: () => setSort(s[0], s[1], c) }));
};
/** 폴더를 정렬하기 전의 순서와 자리. 한 번은 되돌릴 수 있다. */
const undo = ref<{ space: string; ids: number[]; placed: typeof placed.value } | null>(null);
const FOLDER_SORTS: [FolderSort, boolean, string][] = [
  ['name', false, '이름 오름차순'], ['name', true, '이름 내림차순'], ['added', false, '추가일 오름차순'], ['added', true, '추가일 내림차순'], ['count', true, '북마크가 많은 순서'],
];
/** 바탕화면의 폴더 자체를 줄 세운다. 끌어서 놓은 자리도 지워 새 순서가 바로 보인다. */
const folderSorts = (): MenuItem[] => [
  ...FOLDER_SORTS.map(([by, down, name]) => ({
    label: t(name), icon: down ? ArrowDownWideNarrow : ArrowUpNarrowWide,
    run: () => {
      undo.value = { space: store.space, ids: categories.value.map((c) => c.id), placed: placed.value };
      orderCategories(sortFolders(categories.value, by, down, (c) => (isShut(c) ? 0 : byCategory.value.get(c.id)?.length ?? 0), locale.value));
      tidyIcons();
      toast(t('폴더를 정렬했습니다.'));
    },
  })),
  ...(undo.value?.space === store.space ? [{
    label: t('정렬하기 전으로 되돌리기'), icon: RotateCcw,
    run: () => {
      const before = undo.value!;
      const now = categories.value.map((c) => c.id);
      undo.value = null;
      orderCategories([...before.ids.filter((id) => now.includes(id)), ...now.filter((id) => !before.ids.includes(id))]);
      restoreIcons(before.placed);
    },
  }] : []),
];
export const unlockName = (c: Category) => (c.has_pin ? t('비밀번호 넣고 열기') : t('비밀번호 정하기'));

/** 폴더의 메뉴. router를 주면 바탕화면에서 연 것이라 '열기'가 맨 앞에 나온다. */
export function categoryMenu(c: Category, router?: Router): MenuItem[] {
  const move = async (by: -1 | 1) => {
    await orderCategories(shift(categories.value.map((x) => x.id), c.id, by));
    // 끌어서 놓은 폴더는 순서를 바꿔도 제자리에 있다.
    if (shape.value === 'desk' && isPlaced.value) toast(t('휴대폰과 카테고리 목록의 순서를 바꿨습니다. 바탕화면에서는 끌어서 옮기세요.'), 'info');
  };
  const moves = [
    { label: t('앞으로 이동'), icon: ArrowLeft, run: () => move(-1) },
    { label: t('뒤로 이동'), icon: ArrowRight, run: () => move(1) },
  ];
  if (isShut(c)) return [{ label: unlockName(c), icon: LockOpen, run: () => (router ? openFolder(router, c.id) : askPin(c)) }, ...moves];
  return [
    ...(router ? [{ label: t('열기'), icon: FolderOpen, run: () => openFolder(router, c.id) }] : []),
    { label: t('여기에 북마크 추가'), icon: Plus, run: () => (dialog.value = { kind: 'add', category: c }) },
    { label: t('새로고침'), icon: RefreshCw, tip: t('확장이나 다른 기기에서 바꾼 것을 바로 가져옵니다.'), run: refreshBoard },
    ...(c.hidden ? [] : [{ label: t('이 카테고리 점검'), icon: Activity, run: () => startCheck(c.id) }]),
    { label: t('정렬'), icon: ArrowDownWideNarrow, more: () => sorts(c) },
    { label: t('수정'), icon: Pencil, run: () => (dialog.value = { kind: 'category', category: c }) },
    { label: t('아이콘 바꾸기'), icon: Palette, run: () => (dialog.value = { kind: 'icon', category: c }) },
    ...moves,
    ...(c.hidden ? [ // 계정마다 하나씩 주어지는 것이라 지울 수 없다
      { label: t('다시 잠그기'), icon: Lock, run: () => shut(c.id) },
      { label: t('비밀번호 바꾸기'), icon: KeyRound, run: () => askPin(c, 'set') },
    ] : [{ label: t('삭제'), icon: Trash2, bad: true, run: () => (dialog.value = { kind: 'delete-category', category: c }) }]),
  ];
}

/** 바탕화면의 즐겨찾기. PC끼리는 같고, 휴대폰과 태블릿은 기기마다 정한다. */
export const showsFavorites = computed({
  get: () => (shape.value === 'desk' ? deskFavorites.value : prefs.favorites),
  set: (on) => (shape.value === 'desk' ? (deskFavorites.value = on) : (prefs.favorites = on)),
});

/** 보기 메뉴. 바탕화면의 빈 곳을 오른쪽 단추로 누르거나 길게 눌러도 나온다. */
export const lookMenu = (router: Router) => (): MenuItem[] => [
  ...(store.offline ? [] : [
    { label: t('새 카테고리'), icon: FolderPlus, run: () => (dialog.value = { kind: 'new-category' }) },
    { label: t('폴더 정렬'), icon: ArrowDownWideNarrow, more: folderSorts },
    { label: t('모든 폴더 안의 북마크 정렬'), icon: ListOrdered, more: () => sorts() },
  ]),
  ...(shape.value === 'desk' && isPlaced.value ? [{ label: t('아이콘 가지런히 놓기'), icon: LayoutGrid, tip: t('끌어서 놓은 자리를 지우고 처음처럼 줄을 맞춥니다.'), run: tidyIcons }] : []),
  ...(shape.value === 'phone' ? [{ label: t('한 줄에 놓을 폴더 수'), icon: Columns3, more: (): MenuItem[] => COLUMNS.map((n) => ({ label: t('{count}개', { count: n }), icon: Columns3, checked: prefs.columns === n, run: () => (prefs.columns = n) })) }] : []),
  { label: showsFavorites.value ? t('바탕화면에서 즐겨찾기 빼기') : t('바탕화면에 즐겨찾기 놓기'), icon: showsFavorites.value ? StarOff : Star, run: () => (showsFavorites.value = !showsFavorites.value) },
  ...(shape.value === 'low' ? [] : [{ label: prefs.dock ? t('Dock 숨기기') : t('Dock 보이기'), icon: prefs.dock ? PanelBottomClose : PanelBottomOpen, run: () => (prefs.dock = !prefs.dock) }]),
  { label: t('테마와 배경 바꾸기'), icon: Image, run: () => void router.push('/settings/display') },
];
