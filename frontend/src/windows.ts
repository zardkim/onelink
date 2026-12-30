import { computed, reactive, ref, watch } from 'vue';
import { MODES, prefs, type Mode } from './board';
import { desktop } from './desk';
import { firstPlace, spread, type Box, type Spot } from './places';

/** 카테고리 번호, 즐겨찾기, 열리지 않는 사이트, 그리고 설정과 도구 화면을 담는 page */
export type Key = number | 'favorites' | 'broken' | 'page';
export interface Win { key: Key; box: Box; max: boolean; min: boolean; z: number }
/** 창마다 이 기기에 기억하는 것 */
interface Memory { box?: Box; max?: boolean; mode?: Mode }

const MEMORY = 'onelink.windows';
const OPEN = 'onelink.open';
function read<T>(storage: () => Storage, key: string, empty: T): T {
  try {
    return (JSON.parse(storage().getItem(key) ?? 'null') as T | null) ?? empty;
  } catch {
    return empty;
  }
}
function write(storage: () => Storage, key: string, value: unknown) {
  try {
    storage().setItem(key, JSON.stringify(value));
  } catch {
    // 기억하지 못해도 쓰는 데는 문제가 없다.
  }
}

const memory = reactive(read<Record<string, Memory>>(() => localStorage, MEMORY, {}));
watch(memory, () => write(() => localStorage, MEMORY, memory));
/** 서버에도 맞춰 둔다(layout.ts). */
export const windowMemory = memory;
export function takeWindows(saved: Record<string, Memory>) {
  for (const key of Object.keys(memory)) if (!(key in saved)) delete memory[key];
  Object.assign(memory, saved);
  for (const win of wins.value) {
    const known = saved[win.key];
    if (known?.box) win.box = { ...known.box };
    win.max = !!known?.max;
  }
}
const remember = (key: Key, what: Memory) => (memory[key] = { ...memory[key], ...what });

/** 열려 있는 창. 새로 고쳐도 남고, 탭을 새로 열면 빈 바탕화면에서 시작한다. */
export const wins = ref<Win[]>(read<Win[]>(() => sessionStorage, OPEN, []));
watch(wins, () => write(() => sessionStorage, OPEN, wins.value.filter((w) => w.key !== 'page')), { deep: true });

/** 창이 놓이는 자리의 크기. 화면이 그려지기 전에는 어림값을 쓴다. */
export const area = reactive({ w: innerWidth, h: Math.max(300, innerHeight - 130) });
/** 방금 열어서 초점을 옮겨야 하는 창 */
export const wanted = ref<Key | null>(null);

export const find = (key: Key) => wins.value.find((w) => w.key === key);
export const top = computed(() => wins.value.filter((w) => !w.min).sort((a, b) => b.z - a.z)[0]);
const highest = () => Math.max(0, ...wins.value.map((w) => w.z));

export function raise(win: Win) {
  if (win.z < highest() || win.min) win.z = highest() + 1;
  win.min = false;
}
export function openWindow(key: Key, focus = true) {
  let win = find(key);
  if (!win) {
    const known = memory[key];
    wins.value.push({ key, box: known?.box ?? { ...firstPlace(area, wins.value.filter((w) => w.key !== 'page').length, desktop.value === 'mac' ? 'right' : 'left', key === 'page'), on: { ...area } }, max: !!known?.max, min: false, z: highest() + 1 });
    win = find(key)!;
  }
  raise(win);
  if (focus) wanted.value = key;
}
export const closeWindow = (key: Key) => (wins.value = wins.value.filter((w) => w.key !== key));
/** 끌거나 늘리는 동안은 자리만 바꾸고, 손을 떼면 기억한다. */
export function settle(win: Win) {
  win.box.on = { ...area };
  remember(win.key, { box: { ...win.box } });
}
export function flipMax(win: Win) {
  win.max = !win.max;
  remember(win.key, { max: win.max });
}

/** 창마다 고른 보기 방식. 고른 적이 없으면 마지막에 고른 것으로 연다. */
export const modeOf = (key: Key): Mode => MODES.find(([id]) => id === memory[key]?.mode)?.[0] ?? prefs.mode;
export function setMode(key: Key, mode: Mode) {
  prefs.mode = mode;
  remember(key, { mode });
}

const ICONS = 'onelink.icons';
/** 끌어서 놓은 아이콘의 자리. 열쇠는 폴더가 c와 번호, 즐겨찾기한 사이트가 b와 번호다. 기기마다 기억한다. */
export const placed = ref<Record<string, Spot>>(read(() => localStorage, ICONS, {}));
watch(placed, () => write(() => localStorage, ICONS, placed.value));
/** 지금 바탕화면에 있는 아이콘과 그 자리 */
export const icons = ref<string[]>([]);
/** 아이콘이 놓이는 곳의 크기. 가장자리의 여백을 뺀다 */
export const EDGE = { x: 14, top: 12, bottom: 8 };
const room = computed(() => ({ w: area.w - EDGE.x * 2, h: area.h - EDGE.top - EDGE.bottom }));
export const spots = computed(() => spread(icons.value, placed.value, room.value));
export const isPlaced = computed(() => icons.value.some((key) => placed.value[key]));
/** 하나를 옮기면 나머지도 지금 자리에 굳혀, 빈자리를 메우며 움직이지 않게 한다. */
export function putIcon(key: string, spot: Spot) {
  const all = { ...placed.value, ...Object.fromEntries(spots.value), [key]: spot };
  placed.value = { ...all, [key]: spread(icons.value.filter((k) => k === key), all, room.value).get(key)! };
  placed.value = { ...placed.value, ...Object.fromEntries(spread(icons.value, placed.value, room.value, key)) };
}
export const tidyIcons = () => (placed.value = Object.fromEntries(Object.entries(placed.value).filter(([key]) => !icons.value.includes(key))));
