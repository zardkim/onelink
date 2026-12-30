import { watch } from 'vue';
import { api, unreachable } from './api';
import { prefs } from './board';
import { size } from './desk';
import { store } from './store';
import { placed, takeWindows, windowMemory } from './windows';

/**
 * 폴더와 창의 자리, 보기 방식은 기기마다 다르고 브라우저에 남는다. 백업에 들어가고 되돌아오도록 서버에도 맞춰 둔다.
 * 서버의 것이 우선이고, 서버에 보내지 못한 변경이 있을 때만 이 기기의 것을 보낸다.
 */
interface Layout { icons?: typeof placed.value; windows?: typeof windowMemory; view?: Partial<typeof prefs> }
/** user: 마지막으로 맞춘 계정, dirty: 아직 보내지 못한 변경이 있음 */
interface Mark { device: string; user: number; dirty: boolean }

const KEY = 'onelink.layout';
function readMark(): Mark {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? 'null') as Mark | null;
    if (saved && /^[a-z0-9]{8,32}$/.test(saved.device)) return saved;
  } catch {
    // 새로 만든다.
  }
  return { device: [...crypto.getRandomValues(new Uint8Array(8))].map((n) => n.toString(16).padStart(2, '0')).join(''), user: 0, dirty: false };
}
const mark = readMark();
function note(changes: Partial<Mark>) {
  Object.assign(mark, changes);
  try {
    localStorage.setItem(KEY, JSON.stringify(mark));
  } catch {
    // 저장소를 막아 둔 브라우저에서는 열 때마다 새 기기로 본다.
  }
}
const kind = () => (Math.min(size.width, screen.width, screen.height) < 768 ? 'phone' : 'desk');
const now = (): Layout => ({ icons: placed.value, windows: windowMemory, view: { ...prefs } });
const isEmpty = (l: Layout) => !Object.keys(l.icons ?? {}).length && !Object.keys(l.windows ?? {}).length;

/** 서버와 같은 것으로 알고 있는 내용. 비어 있으면 아직 맞추지 않은 것이라 보내지 않는다. */
let same = '';
let timer = 0;

function take(layout: Layout) {
  placed.value = layout.icons ?? {};
  takeWindows(layout.windows ?? {});
  Object.assign(prefs, { mode: 'icon', dock: true, favorites: true, columns: 2 }, layout.view);
}

async function push() {
  clearTimeout(timer);
  if (!store.me || !same || store.offline) return;
  const data = JSON.stringify(now());
  if (data === same) return void note({ dirty: false });
  await api('PUT', '/me/layout', { device: mark.device, kind: kind(), data: JSON.parse(data) }, 10_000);
  same = data;
  note({ dirty: JSON.stringify(now()) !== data });
}
/** 로그아웃하기 전에 남은 변경을 보낸다. */
export const flushLayout = () => push().catch(() => {});

async function pull(signedIn: boolean) {
  const user = store.me!.id;
  same = '';
  if (store.offline) return;
  const known = mark.user === user;
  const { data, own } = await api<{ data: Layout | null; own: boolean }>('GET', `/me/layout?device=${mark.device}&kind=${kind()}`, undefined, 10_000);
  if (store.me?.id !== user) return;
  // 이 기능이 생기기 전부터 쓰던 화면과, 연결이 끊겨 보내지 못한 변경은 지킨다. 새로 로그인하면 서버의 것을 따른다.
  const mine = !mark.user ? !isEmpty(now()) : known && mark.dirty && !signedIn;
  if (data && !mine) take(data);
  else if (!data && mark.user && !known) take({}); // 다른 계정이 쓰던 화면
  same = data && own && !mine ? JSON.stringify(now()) : ' ';
  note({ user });
  await push();
}

export function followLayout() {
  let first = true;
  watch(() => store.me?.id, (id) => {
    clearTimeout(timer);
    same = '';
    const signedIn = !first;
    first = false;
    if (id) pull(signedIn).catch((e) => unreachable(e) || console.warn(e));
  }, { immediate: true });
  watch([placed, windowMemory, prefs], () => {
    if (!store.me) return;
    clearTimeout(timer);
    if (same && JSON.stringify(now()) === same) return;
    if (mark.user) note({ dirty: true });
    timer = window.setTimeout(flushLayout, 1500);
  }, { deep: true });
  watch(() => store.offline, (off) => {
    if (!off && store.me) (same ? push() : pull(false)).catch(() => {});
  });
  // 자리를 바꾸고 바로 닫아도 남게 한다.
  document.addEventListener('visibilitychange', () => document.visibilityState === 'hidden' && mark.dirty && flushLayout());
}
