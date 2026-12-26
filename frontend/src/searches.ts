import { ref, watch } from 'vue';
import { store } from './store';

/** 검색 기록. 이 기기에만 계정별로 두고 로그아웃하면 지운다. */
const MOST = 10;
const name = (id: number) => `onelink.searches.${id}`;
export const searches = ref<string[]>([]);

function save() {
  if (!store.me) return;
  try {
    if (searches.value.length) localStorage.setItem(name(store.me.id), JSON.stringify(searches.value));
    else localStorage.removeItem(name(store.me.id));
  } catch {
    // 저장소를 막아 둔 브라우저에서는 창을 닫을 때까지만 남는다.
  }
}
watch(() => store.me?.id, (now, before) => {
  searches.value = [];
  try {
    if (now) {
      const saved: unknown = JSON.parse(localStorage.getItem(name(now)) ?? '[]');
      if (Array.isArray(saved)) searches.value = saved.filter((s) => typeof s === 'string').slice(0, MOST);
    } else if (before) localStorage.removeItem(name(before));
  } catch {
    // 읽지 못하면 빈 목록으로 시작한다.
  }
}, { immediate: true, flush: 'sync' });

export function keepSearch(text: string) {
  const query = text.trim().slice(0, 100);
  if (query.length < 2 && !/[\uac00-\ud7a3]/.test(query)) return;
  searches.value = [query, ...searches.value.filter((s) => s.toLowerCase() !== query.toLowerCase())].slice(0, MOST);
  save();
}
export function dropSearch(text?: string) {
  searches.value = text === undefined ? [] : searches.value.filter((s) => s !== text);
  save();
}
