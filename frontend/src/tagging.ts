import { computed, reactive, shallowRef } from 'vue';
import { api, type Bookmark } from './api';
import { bookmarks } from './board';
import { t } from './i18n';
import { loadBoard, notify, store } from './store';
import { toast } from './toast';

interface Item { id: number; tags: string[] }

/** 이미 있는 북마크에 태그를 붙이는 일. 설정 화면을 떠나도 이어진다. */
export const job = reactive({ on: false, done: 0, all: 0, stop: false });
/** 마지막으로 붙인 것과 그 전의 태그. 한 번 되돌릴 수 있다. */
const last = shallowRef<{ user: number; items: { id: number; before: string[]; after: string[] }[] } | null>(null);
const same = (a: string[], b: string[]) => a.join() === b.join();
/** 그 뒤에 직접 고친 북마크는 되돌리지 않는다. */
export const undoable = computed(() => {
  if (last.value?.user !== store.me?.id) return [];
  const now = new Map(store.board?.bookmarks.map((b) => [b.id, b.tags ?? []]));
  return last.value!.items.filter((x) => now.has(x.id) && same(now.get(x.id)!, x.after));
});
export const untagged = computed(() => bookmarks.value.filter((b) => !b.tags?.length));

export async function makeTags(rows: Bookmark[]) {
  if (job.on || !rows.length) return;
  const user = store.me!.id;
  const before = new Map(rows.map((b) => [b.id, [...(b.tags ?? [])]]));
  const items: { id: number; before: string[]; after: string[] }[] = [];
  Object.assign(job, { on: true, done: 0, all: rows.length, stop: false });
  let trouble = '';
  try {
    const { ai, batch, parallel } = await api<{ ai: string | null; batch: number; parallel: number }>('GET', '/organize');
    // AI가 없으면 사이트만 읽으므로 조금씩 나누어 진행 상황을 보여 준다.
    const size = ai ? Math.min(batch, 10) : 5;
    const ids = rows.map((b) => b.id);
    const work = async () => {
      while (ids.length && !job.stop && store.me?.id === user) {
        const part = ids.splice(0, size);
        // AI가 한 번 답하지 못하면 나머지는 묻지 않고 사이트에서 찾은 것만 붙인다.
        const answer = await api<{ items: Item[]; error: string }>('POST', '/tags/run', { ids: part, ask: !trouble }, 150_000);
        trouble ||= answer.error;
        items.push(...answer.items.map((x) => ({ id: x.id, before: before.get(x.id)!, after: x.tags })));
        job.done += part.length;
      }
    };
    const results = await Promise.allSettled(Array.from({ length: parallel }, work));
    const failed = results.find((r) => r.status === 'rejected');
    if (failed) throw failed.reason;
  } catch (error) {
    notify(error);
  }
  job.on = false;
  if (store.me?.id !== user) return;
  if (items.length) last.value = { user, items };
  await loadBoard().catch(notify);
  if (trouble) toast(t('AI가 답하지 못해 일부는 AI 없이 붙였습니다. {reason}', { reason: trouble }), 'bad');
  toast(items.length ? t('북마크 {count}개에 태그를 붙였습니다.', { count: items.length }) : t('새로 붙일 태그를 찾지 못했습니다.'), items.length ? 'ok' : 'info');
}

export async function undoTags() {
  const items = undoable.value.map((x) => ({ id: x.id, tags: x.before }));
  try {
    await api('PUT', '/tags', { items });
    last.value = null;
    await loadBoard();
    toast(t('북마크 {count}개의 태그를 되돌렸습니다.', { count: items.length }));
  } catch (error) {
    notify(error);
  }
}
