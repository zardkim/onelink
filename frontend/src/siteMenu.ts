import { ref } from 'vue';
import { Activity, ArrowDown, ArrowLeft, ArrowRight, ArrowUp, CircleCheck, CircleHelp, Copy, ExternalLink, Eye, EyeOff, FolderInput, History, Pencil, Smartphone, Star, StarOff, Trash2 } from '@lucide/vue';
import { api, type Bookmark, type Category } from './api';
import { addressHere, openApp, openWeb } from './appLink';
import { isHidden, visit } from './board';
import { copy } from './copy';
import { t } from './i18n';
import { openMenu, type MenuItem } from './menu';
import { touch } from './sortable';
import { change, checkSite, loadBoard, notify, store } from './store';
import { toast } from './toast';

export type Dialog =
  | { kind: 'add'; category?: Category }
  | { kind: 'new-category' }
  | { kind: 'pin'; category: Category; start: 'set' | 'open' }
  | { kind: 'edit' | 'remove' | 'move'; bookmark: Bookmark }
  | { kind: 'category' | 'icon' | 'delete-category'; category: Category };
/** 메뉴에서 연 대화상자. BoardDialogs가 그린다. */
export const dialog = ref<Dialog | null>(null);

const flag = (b: Bookmark, changes: Partial<Bookmark> & { limited_ok?: boolean }) => () => change('PATCH', `/bookmarks/${b.id}`, changes);
async function star(b: Bookmark) {
  try {
    await api('PATCH', `/bookmarks/${b.id}`, { is_favorite: !b.is_favorite });
    toast(b.is_favorite ? t('즐겨찾기에서 뺐습니다.') : t('즐겨찾기에 추가했습니다.'));
  } catch (error) {
    notify(error);
  }
  await loadBoard().catch(notify);
}
const goApp = (b: Bookmark) => (visit(b.id), openApp(b.app_url, b.url, b.title));
/** 이 휴대폰에서 앱으로 열 수 있는지. 아이폰에만 있는 앱은 안드로이드에서 웹으로 연다. */
const hasApp = (b: Bookmark) => !!b.app_url && !!addressHere(b.app_url, b.url, b.title);
const goWeb = (b: Bookmark) => (visit(b.id), openWeb(b.url, t('웹으로 여는 중')));
/** 휴대폰에서 여는 방법을 정해 두었는지. 아니면 보통 링크처럼 연다. */
const chosen = (b: Bookmark) => hasApp(b) || b.open_in === 'web';
const ways = (b: Bookmark): MenuItem[] => [
  ...(hasApp(b) ? [{ label: t('앱으로 열기'), icon: Smartphone, run: () => goApp(b) }] : []),
  { label: t('웹으로 열기'), icon: ExternalLink, run: () => goWeb(b) },
];
/** extra는 이동 항목 뒤에 붙는다. icons는 가로로도 늘어놓은 보기라 앞뒤로 옮긴다고 적는다. */
export function bookmarkMenu(b: Bookmark, move?: (by: -1 | 1) => void, extra: MenuItem[] = [], icons = false): MenuItem[] {
  return [
    ...(touch && chosen(b) ? ways(b) : [{ label: t('새 탭에서 열기'), icon: ExternalLink, run: () => (visit(b.id), window.open(b.url, '_blank', 'noopener,noreferrer')) }]),
    { label: t('주소 복사'), icon: Copy, run: () => copy(b.url).then((ok) => (ok ? toast(t('주소를 복사했습니다.')) : toast(t('복사하지 못했습니다.'), 'bad'))) },
    { label: t('수정'), icon: Pencil, quick: 1, color: '#2447d8', run: () => (dialog.value = { kind: 'edit', bookmark: b }) },
    ...(isHidden(b) ? [] : [{ label: b.is_favorite ? t('즐겨찾기에서 빼기') : t('즐겨찾기에 추가'), icon: b.is_favorite ? StarOff : Star, quick: 0, run: () => star(b) }]),
    { label: t('카테고리 이동'), icon: FolderInput, quick: 3, color: '#b45309', run: () => (dialog.value = { kind: 'move', bookmark: b }) },
    ...(move ? [
      { label: icons ? t('앞으로 이동') : t('위로 이동'), icon: icons ? ArrowLeft : ArrowUp, run: () => move(-1) },
      { label: icons ? t('뒤로 이동') : t('아래로 이동'), icon: icons ? ArrowRight : ArrowDown, run: () => move(1) },
      ...extra,
    ] : []),
    ...(b.check_enabled ? [{ label: t('접속 확인'), icon: Activity, quick: 2, color: '#15803d', tip: t('사이트가 열리는지 확인하고 아이콘도 새로 가져옵니다.'), run: () => checkSite(b) }] : []),
    ...(b.state === 'limited' ? [{ label: t('정상으로 바꾸기'), icon: CircleCheck, tip: t('직접 열어 보니 정상이면 누르세요. 물음표가 사라지고, 나중에 장애가 나면 다시 알려 줍니다.'), run: flag(b, { limited_ok: true }) }] : []),
    ...(b.confirmed ? [{ label: t('정상으로 바꾼 것 취소'), icon: CircleHelp, run: flag(b, { limited_ok: false }) }] : []),
    { label: b.check_enabled ? t('접속 확인에서 제외') : t('접속 확인에 포함'), icon: b.check_enabled ? EyeOff : Eye, run: flag(b, { check_enabled: !b.check_enabled }) },
    { label: t('삭제'), icon: Trash2, bad: true, run: () => (dialog.value = { kind: 'remove', bookmark: b }) },
  ];
}
/** Dock과 자주 찾는·최근 방문 목록의 메뉴 */
export const siteMenu = (b: Bookmark): MenuItem[] => [
  ...bookmarkMenu(b).slice(0, -1),
  ...(store.me?.track_visits && b.last_visited_at ? [{ label: t('방문 기록에서 지우기'), icon: History, run: () => change('DELETE', `/bookmarks/${b.id}/visit`) }] : []),
  ...bookmarkMenu(b).slice(-1),
];
/** 링크를 누르거나 가운데 단추로 열면 기록한다. 휴대폰에서는 북마크마다 정한 대로 앱이나 웹으로 열거나 고르게 한다. */
export function opened(event: MouseEvent) {
  const link = (event.target as HTMLElement).closest<HTMLElement>('[data-visit]');
  if (!link || event.button > 1 || event.defaultPrevented) return;
  const id = Number(link.dataset.visit);
  const b = touch && event.type === 'click' ? store.board?.bookmarks.find((x) => x.id === id) : undefined;
  if (!b || !chosen(b)) return visit(id);
  event.preventDefault();
  if (b.open_in === 'web') return void goWeb(b);
  if (b.open_in === 'app') return void goApp(b);
  const box = link.getBoundingClientRect();
  // 키보드로 누르면 자리가 0이다.
  openMenu(b.title, ways(b), link.parentElement!, event.detail ? { x: event.clientX, y: event.clientY } : box);
}
