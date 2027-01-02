import { computed, ref, watch } from 'vue';
import { api, ApiError } from './api';
import { shape } from './desk';
import { moved, spread, type Spot } from './places';
import { loadBoard, store } from './store';
import { area } from './windows';

/**
 * 바탕화면 아이콘의 배치. 계정에 하나만 있어 어느 PC에서나 같다. 서버의 것(board.spots)에 이 기기에서 아직 보내지 못한 것을
 * 덮어 보여 주고, 바꾼 것만 보낸다. 열쇠는 폴더가 c와 번호, 즐겨찾기한 사이트가 b와 번호다.
 */
type Spots = Record<string, Spot | null>;
interface Waiting { user: number; spots: Spots; favorites?: boolean }

const KEY = 'onelink.icons.waiting';
function readWaiting(): Waiting {
  try {
    localStorage.removeItem('onelink.icons'); // 기기마다 따로 기억하던 때의 것
    const saved = JSON.parse(localStorage.getItem(KEY) ?? 'null') as Waiting | null;
    if (saved?.spots) return saved;
  } catch {
    // 없는 것으로 본다.
  }
  return { user: 0, spots: {} };
}
const waiting = ref(readWaiting());
watch(waiting, (now) => {
  try {
    if (left()) localStorage.setItem(KEY, JSON.stringify(now));
    else localStorage.removeItem(KEY);
  } catch {
    // 기억하지 못해도 쓰는 데는 문제가 없다.
  }
});
const mine = computed(() => (waiting.value.user === store.me?.id ? waiting.value : { user: store.me?.id ?? 0, spots: {} } as Waiting));
const left = () => Object.keys(waiting.value.spots).length > 0 || waiting.value.favorites !== undefined;

export const placed = computed(() => Object.fromEntries(Object.entries<Spot | null>({ ...store.board?.spots, ...mine.value.spots }).filter(([, spot]) => spot)) as Record<string, Spot>);

let timer = 0;
let sending: Promise<void> | null = null;
function put(spots: Spots, favorites = mine.value.favorites) {
  waiting.value = { user: store.me!.id, spots: { ...mine.value.spots, ...spots }, favorites };
  clearTimeout(timer);
  timer = window.setTimeout(sendIcons, 400);
}
async function send() {
  const sent = mine.value;
  if (!store.me || !store.board || store.offline || sent !== waiting.value || !left()) return;
  let again = false;
  try {
    await api('PATCH', '/me/desk', { spots: sent.spots, favorites: sent.favorites }, 10_000);
    await loadBoard(); // 서버의 것을 받은 뒤에 치워야 아이콘이 옛 자리로 튀지 않는다
  } catch (error) {
    // 서버가 받지 않는 값이면 버리고, 연결이 끊긴 것이면 두었다가 다시 보낸다.
    if (!(error instanceof ApiError && [400, 413, 422].includes(error.status))) again = true;
  }
  if (again) {
    clearTimeout(timer);
    timer = window.setTimeout(sendIcons, 15_000);
    return;
  }
  const now = waiting.value; // 보내는 사이에 또 옮긴 것은 남긴다
  waiting.value = { user: now.user, spots: Object.fromEntries(Object.entries(now.spots).filter(([key, spot]) => sent.spots[key] !== spot)), favorites: now.favorites === sent.favorites ? undefined : now.favorites };
  if (left()) timer = window.setTimeout(sendIcons, 400);
}
/** 아직 보내지 못한 것을 보낸다. */
export const sendIcons = () => (sending ??= send().finally(() => (sending = null)));
watch(() => [store.me?.id, store.offline, !!store.board], () => void sendIcons());
document.addEventListener('visibilitychange', () => document.visibilityState === 'hidden' && void sendIcons());

/** 넓은 화면의 바탕화면에 폴더와 함께 즐겨찾기도 놓을지 */
export const deskFavorites = computed({ get: () => mine.value.favorites ?? store.board?.desk_favorites ?? true, set: (on) => put({}, on) });

/** 지금 바탕화면에 있는 아이콘과 그 자리 */
export const icons = ref<string[]>([]);
/** 아이콘이 놓이는 곳의 크기. 가장자리의 여백을 뺀다 */
export const EDGE = { x: 14, top: 12, bottom: 8 };
const room = computed(() => ({ w: area.w - EDGE.x * 2, h: area.h - EDGE.top - EDGE.bottom }));
export const spots = computed(() => spread(icons.value, placed.value, room.value));
export const isPlaced = computed(() => icons.value.some((key) => placed.value[key]));
export const putIcon = (key: string, spot: Spot) => put(moved(icons.value, placed.value, room.value, key, spot));
export const tidyIcons = () => put(Object.fromEntries(icons.value.filter((key) => placed.value[key]).map((key) => [key, null])));
/** 정렬하기 전의 배치로 되돌린다. */
export const restoreIcons = (before: Record<string, Spot>) => put(Object.fromEntries([...new Set([...Object.keys(before), ...icons.value])].map((key) => [key, before[key] ?? null])));

/** 배치를 정해 둔 뒤에 생긴 아이콘도 자리를 굳힌다. 그러지 않으면 화면 높이가 다른 PC마다 다른 칸에 놓인다. */
const settled = new Set<string>();
watch([icons, () => store.board], () => {
  if (shape.value !== 'desk' || store.offline || !store.board || !isPlaced.value) return;
  const fresh = icons.value.filter((key) => !placed.value[key] && !settled.has(key));
  if (!fresh.length) return;
  for (const key of fresh) settled.add(key);
  put(Object.fromEntries(fresh.map((key) => [key, spots.value.get(key)!])));
}, { flush: 'post' });
