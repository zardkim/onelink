<script setup lang="ts">
import { Check, CopyCheck, Eye, Trash2 } from '@lucide/vue';
import { computed, onMounted, reactive, ref } from 'vue';
import { formatDate, t } from '../i18n';
import { api, type Bookmark, type Duplicates } from '../api';
import PageFrame from '../components/PageFrame.vue';
import SiteIcon from '../components/SiteIcon.vue';
import SpaceChips from '../components/SpaceChips.vue';
import { bookmarks } from '../board';
import { loadBoard, notify, store } from '../store';
import { toast } from '../toast';

const result = ref<Duplicates | null>(null);
/** 묶음마다 남길 북마크. 고르지 않으면 가장 먼저 등록한 것. */
const keeping = reactive<Record<string, number>>({});
const busy = ref(false);
/** 마지막으로 검사한 시각 */
const checkedAt = ref('');

async function load() {
  await loadBoard(0);
  result.value = await api<Duplicates>('GET', '/duplicates');
  checkedAt.value = new Date().toISOString();
}
onMounted(() => load().catch(notify));

const shown = computed(() => {
  const bookmarks = new Map(store.board?.bookmarks.map((b) => [b.id, b]) ?? []);
  const categories = new Map(store.board?.categories.map((c) => [c.id, c.name]) ?? []);
  return (result.value?.groups ?? []).filter((g) => g.space === store.space).map((g) => {
    const rows = g.items.flatMap((i) => {
      const bookmark = bookmarks.get(i.id);
      return bookmark ? [{ bookmark, category: categories.get(bookmark.category_id), date: formatDate(i.created_at, { dateStyle: 'medium' }) }] : [];
    });
    const id = `${g.space}|${g.key}`;
    const chosen = rows.find((r) => r.bookmark.id === keeping[id])?.bookmark ?? rows[0]?.bookmark;
    return { ...g, id, rows, chosen };
  }).filter((g) => g.rows.length > 1);
});
type Group = (typeof shown.value)[number];
const total = computed(() => bookmarks.value.length);
const extra = computed(() => shown.value.reduce((sum, g) => sum + g.rows.length - 1, 0));
const TITLES = { same: t('같은 주소'), similar: t('비슷한 주소'), title: t('같은 사이트, 같은 이름') };
const HINTS = {
  same: '', similar: t('http와 https 또는 www.만 다릅니다. 서로 다른 사이트일 수도 있으니 열어서 확인해 보세요.'),
  title: t('이름은 같지만 주소가 다릅니다. 같은 곳으로 가는지 열어서 확인해 보세요.'),
};

async function check() {
  if (busy.value) return;
  busy.value = true;
  try {
    await load();
    toast(extra.value ? t('중복 검사를 마쳤습니다. 정리할 수 있는 북마크 {count}개', { count: extra.value }) : t('중복 검사를 마쳤습니다. 중복된 북마크가 없습니다.'));
  } catch (e) {
    notify(e);
  }
  busy.value = false;
}

async function act(path: string, body: unknown, done: string) {
  if (busy.value) return;
  busy.value = true;
  try {
    await api('POST', path, body);
    toast(done);
  } catch (e) {
    notify(e);
  }
  await load().catch(notify);
  busy.value = false;
}
function merge(g: Group, keep: Bookmark) {
  const remove = g.rows.map((r) => r.bookmark.id).filter((id) => id !== keep.id);
  return act('/duplicates/merge', { keep: keep.id, remove }, t('‘{name}’만 남기고 {count}개를 삭제했습니다.', { name: keep.title, count: remove.length }));
}
const keepAll = (g: Group) =>
  act('/duplicates/keep-all', { key: g.key, space: g.space, ids: g.rows.map((r) => r.bookmark.id) }, t('모두 유지합니다. 같은 주소가 더 생기면 다시 알려 드립니다.'));
</script>

<template>
  <PageFrame>
  <main v-if="result" class="mx-auto flex max-w-[1100px] flex-col gap-4 px-4 pt-8 pb-24 text-base md:px-6">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h1 class="text-3xl">{{ t('중복 검사') }}</h1>
      <button type="button" class="btn" :disabled="busy" @click="check"><CopyCheck />{{ busy ? t('검사 중') : t('다시 검사') }}</button>
    </div>
    <SpaceChips />
    <div class="card flex flex-col gap-1 p-5">
      <p class="font-semibold">{{ t('북마크 {total}개를 검사했습니다.', { total }) }} {{ extra ? t('정리할 수 있는 북마크가 {count}개 있습니다.', { count: extra }) : t('중복된 북마크가 없습니다.') }}</p>
      <p class="text-muted">{{ t('주소가 같거나 거의 같은 것, 같은 사이트에서 이름까지 같은 것을 찾습니다. 히든 카테고리는 검사하지 않습니다.') }} {{ t('{time}에 검사함', { time: formatDate(checkedAt, { timeStyle: 'short' }) }) }}</p>
      <button v-if="result.kept[store.space]" type="button" class="btn mt-2 self-start" :disabled="busy" @click="act('/duplicates/show-kept', { space: store.space }, t('모두 유지하기로 한 묶음을 다시 보여 줍니다.'))"><Eye />{{ t('모두 유지한 묶음 {count}개 다시 보기', { count: result.kept[store.space] }) }}</button>
    </div>
    <p v-if="shown.length" class="text-muted">{{ t('남길 북마크를 고르세요. 나머지는 휴지통으로 가고, 즐겨찾기 표시는 남긴 북마크로 옮겨집니다.') }}</p>
    <section v-for="(g, n) in shown" :key="g.id" class="card">
      <div class="card-head">
        <h2 :id="`group-${n}`" class="text-lg">{{ t('{title} {count}개', { title: TITLES[g.kind], count: g.rows.length }) }}</h2>
        <p v-if="HINTS[g.kind]" class="text-muted">{{ HINTS[g.kind] }}</p>
      </div>
      <ul class="rows" role="radiogroup" :aria-labelledby="`group-${n}`">
        <li v-for="r in g.rows" :key="r.bookmark.id" class="flex items-center gap-2 pr-2 pl-4 md:pl-5">
          <label class="flex min-h-14 min-w-0 flex-1 cursor-pointer items-center gap-3 py-2">
            <input type="radio" class="check" :name="g.id" :checked="r.bookmark.id === g.chosen?.id" @change="keeping[g.id] = r.bookmark.id" />
            <SiteIcon :bookmark="r.bookmark" :size="24" />
            <span class="min-w-0">
              <span class="block truncate font-medium">{{ r.bookmark.title }}</span>
              <span class="block text-sm text-muted">{{ r.bookmark.url }}</span>
              <span class="block text-sm text-muted">{{ [r.category, t('{date} 등록', { date: r.date }), r.bookmark.is_favorite && t('즐겨찾기')].filter(Boolean).join(', ') }}</span>
            </span>
          </label>
          <a :href="r.bookmark.url" target="_blank" rel="noopener noreferrer" :aria-label="t('{name} 열기', { name: r.bookmark.title })" class="flex min-h-11 flex-none items-center px-2 font-semibold text-accent">{{ t('열기') }}</a>
        </li>
      </ul>
      <div class="flex flex-wrap gap-2 border-t border-line bg-soft px-4 py-3 md:px-5">
        <button type="button" class="btn btn-main" :data-tip="t('고른 북마크만 남기고 지웁니다.')" :disabled="busy" @click="merge(g, g.chosen!)"><Trash2 />{{ t('나머지 {count}개 삭제', { count: g.rows.length - 1 }) }}</button>
        <button type="button" class="btn" :data-tip="t('지우지 않고, 이 묶음을 다시 알리지 않습니다.')" :disabled="busy" @click="keepAll(g)"><Check />{{ t('모두 유지') }}</button>
      </div>
    </section>
  </main>
  </PageFrame>
</template>
