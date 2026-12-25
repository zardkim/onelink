<script setup lang="ts">
import { FolderInput, Play, Square } from '@lucide/vue';
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { t } from '../i18n';
import { api, ApiError, type Bookmark, type Organizer, type Suggestion } from '../api';
import { suggestColor } from '../components/ColorPicker.vue';
import SiteIcon from '../components/SiteIcon.vue';
import SpaceChips from '../components/SpaceChips.vue';
import TidyHeader from '../components/TidyHeader.vue';
import { loadBoard, notify, store } from '../store';
import { toast } from '../toast';

/** to는 카테고리 번호이거나 새로 만들 카테고리의 이름 */
interface Row { bookmark: Bookmark; to: number | string; on: boolean }

const organizer = ref<Organizer | null>(null);
const scope = ref(0);
const rows = ref<Row[]>([]);
const names = ref<string[]>([]);
const total = ref(0);
const done = ref(0);
const failed = ref(0);
const running = ref(false);
const moving = ref(false);
/** 시작할 때마다 바뀐다. 멈추거나 공간을 바꾼 뒤에 온 답은 버린다. */
let turn = 0;

onMounted(async () => {
  try {
    await loadBoard(0);
    organizer.value = await api<Organizer>('GET', '/organize');
  } catch (e) {
    notify(e);
  }
});
onBeforeUnmount(() => turn++);

const categories = computed(() => store.board?.categories.filter((c) => c.space === store.space) ?? []);
const nameOf = computed(() => new Map(categories.value.map((c) => [c.id, c.name])));
const mine = computed(() => (store.board?.bookmarks ?? []).filter((b) => nameOf.value.has(b.category_id)));
const targets = computed(() => mine.value.filter((b) => !scope.value || b.category_id === scope.value));
const chosen = computed(() => rows.value.filter((r) => r.on));
const all = computed({ get: () => chosen.value.length === rows.value.length, set: (on) => rows.value.forEach((r) => (r.on = on)) });

function reset() {
  turn++;
  running.value = false;
  [rows.value, names.value] = [[], []];
  total.value = done.value = failed.value = 0;
}
watch(() => store.space, () => {
  scope.value = 0;
  reset();
});

function stop() {
  turn++;
  running.value = false;
}

async function start() {
  reset();
  const mark = turn;
  const queue = [...targets.value];
  total.value = queue.length;
  running.value = true;
  let next = 0;
  let streak = 0;
  async function work() {
    while (mark === turn && next < queue.length) {
      const bookmark = queue[next++]!;
      try {
        const answer = await api<Suggestion>('POST', `/bookmarks/${bookmark.id}/suggest`, { names: names.value.slice(-50) });
        if (mark !== turn) return;
        streak = 0;
        add(bookmark, answer);
      } catch (e) {
        if (mark !== turn) return;
        failed.value++;
        notify(e);
        // 키가 틀렸거나 한도를 넘었으면 나머지도 실패하므로 멈춘다.
        if (++streak >= 3 || (e instanceof ApiError && [0, 401, 429].includes(e.status))) return stop();
      }
      done.value++;
    }
  }
  await Promise.all(Array.from({ length: organizer.value!.parallel }, work));
  if (mark === turn) running.value = false;
}

function add(bookmark: Bookmark, { category_id, new_name }: Suggestion) {
  if (new_name) {
    const same = names.value.find((n) => n.toLowerCase() === new_name.toLowerCase());
    if (!same) names.value.push(new_name);
    rows.value.push({ bookmark, to: same ?? new_name, on: true });
  } else if (category_id && category_id !== bookmark.category_id) {
    rows.value.push({ bookmark, to: category_id, on: true });
  }
}

async function move() {
  moving.value = true;
  const groups = new Map<number | string, number[]>();
  for (const r of chosen.value) groups.set(r.to, [...(groups.get(r.to) ?? []), r.bookmark.id]);
  const colors = categories.value.map((c) => c.color);
  const moves = [...groups].map(([to, ids]) => {
    if (typeof to === 'number') return { category_id: to, ids };
    const color = suggestColor(colors);
    colors.push(color);
    return { name: to, color, ids };
  });
  try {
    const { moved } = await api<{ moved: number }>('POST', '/organize/move', { space: store.space, moves });
    reset();
    toast(t('{count}개를 옮겼습니다.', { count: moved }));
  } catch (e) {
    notify(e);
  }
  await loadBoard(0).catch(notify);
  moving.value = false;
}
</script>

<template>
  <TidyHeader />
  <main v-if="store.board && organizer" class="mx-auto flex max-w-[1100px] flex-col gap-4 px-4 pt-8 pb-24 text-base md:px-6">
    <h1 class="text-3xl">{{ t('AI 분류') }}</h1>
    <SpaceChips />
    <section class="card">
      <p class="card-head">{{ t('이미 담아 둔 북마크에 어울리는 카테고리를 추천합니다. 옮기기를 누르기 전에는 아무것도 바뀌지 않습니다.') }}</p>
      <div class="flex flex-col gap-4 p-5">
        <p v-if="organizer.ai" class="text-muted">{{ t('{name}에게 북마크마다 한 번씩 물어봅니다. 사이트의 주소(물음표 뒷부분 제외)와 제목, 설명, 내 카테고리 이름을 보내며, 내부망 주소는 보내지 않습니다.', { name: organizer.ai }) }}</p>
        <div v-else>
          <p class="font-medium text-warn">{{ t('AI가 꺼져 있어 내장 규칙으로만 추천합니다. 널리 알려진 사이트만 분류할 수 있습니다.') }}</p>
          <RouterLink v-if="store.me?.role === 'admin'" to="/settings/ai" class="flex min-h-11 w-fit items-center font-semibold text-accent">{{ t('AI 연결하기') }}</RouterLink>
          <p v-else class="text-muted">{{ t('관리자가 AI를 연결하면 더 많은 사이트를 분류할 수 있습니다.') }}</p>
        </div>
        <p v-if="!mine.length">{{ t('이 공간에 북마크가 없습니다.') }}</p>
        <form v-else class="flex flex-wrap items-end gap-3" @submit.prevent="start">
          <label class="field w-full max-w-sm">{{ t('분류할 북마크') }}
            <select v-model="scope" class="input" :disabled="running">
              <option :value="0">{{ t('전체 {count}개', { count: mine.length }) }}</option>
              <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }} ({{ mine.filter((b) => b.category_id === c.id).length }})</option>
            </select>
          </label>
          <button v-if="running" type="button" class="btn" @click="stop"><Square />{{ t('멈추기') }}</button>
          <button v-else class="btn btn-main" :disabled="!targets.length || moving"><Play />{{ t('분류 시작') }}</button>
        </form>
        <div v-if="total">
          <div role="progressbar" :aria-valuenow="done" aria-valuemin="0" :aria-valuemax="total" :aria-label="t('AI 분류')" class="mb-2 h-2 overflow-hidden rounded-full bg-line"><div class="h-full bg-accent" :style="{ width: `${(done / total) * 100}%` }" /></div>
          <p role="status">{{ t('{total}개 중 {done}개 확인', { total, done }) }}</p>
          <p v-if="failed" class="font-medium text-bad">{{ t('{count}개는 확인하지 못했습니다.', { count: failed }) }}</p>
        </div>
      </div>
    </section>

    <p v-if="total && !running && done === total && !failed && !rows.length" class="card p-5">{{ t('모두 알맞은 카테고리에 있습니다.') }}</p>
    <section v-if="rows.length" class="card">
      <div class="card-head">
        <h2 class="text-lg">{{ t('추천 {count}개', { count: rows.length }) }}</h2>
        <p class="text-muted">{{ t('옮길 북마크를 고르세요. 추천이 맞지 않으면 다른 카테고리로 바꿀 수 있습니다.') }}</p>
        <label class="mt-1 flex min-h-11 w-fit items-center gap-3 font-medium"><input v-model="all" type="checkbox" class="check" />{{ t('모두 선택') }}</label>
      </div>
      <ul class="rows">
        <li v-for="r in rows" :key="r.bookmark.id" class="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-2 md:px-5">
          <label class="flex min-h-12 min-w-0 flex-[1_1_260px] cursor-pointer items-center gap-3">
            <input v-model="r.on" type="checkbox" class="check" />
            <SiteIcon :bookmark="r.bookmark" :size="24" />
            <span class="min-w-0">
              <span class="block truncate font-medium">{{ r.bookmark.title }}</span>
              <span class="block truncate text-sm text-muted">{{ t('지금: {name}', { name: nameOf.get(r.bookmark.category_id) ?? '' }) }}</span>
            </span>
          </label>
          <span class="flex min-w-0 flex-[1_1_260px] items-center gap-3">
            <svg aria-hidden="true" viewBox="0 0 24 24" class="size-5 flex-none fill-none stroke-muted stroke-2"><path d="M4 12h15m-6-6 6 6-6 6" /></svg>
            <select v-model="r.to" class="input" :aria-label="t('{name}을(를) 옮길 카테고리', { name: r.bookmark.title })">
              <option v-for="n in names" :key="n" :value="n">{{ t('{name} (새 카테고리)', { name: n }) }}</option>
              <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
            </select>
          </span>
        </li>
      </ul>
      <div class="border-t border-line bg-soft px-4 py-3 md:px-5">
        <button type="button" class="btn btn-main" :disabled="!chosen.length || running || moving" @click="move"><FolderInput />{{ t('고른 {count}개 옮기기', { count: chosen.length }) }}</button>
      </div>
    </section>
  </main>
</template>
