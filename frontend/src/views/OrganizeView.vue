<script setup lang="ts">
import { ChevronDown, CircleAlert, FolderInput, Globe, Play, Square, TriangleAlert } from '@lucide/vue';
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue';
import { t } from '../i18n';
import { api, ApiError, type Bookmark, type Organizer, type Placed, type Plan, type SiteGroup } from '../api';
import { suggestColor } from '../components/ColorPicker.vue';
import PlaceSelect from '../components/PlaceSelect.vue';
import PageFrame from '../components/PageFrame.vue';
import SiteIcon from '../components/SiteIcon.vue';
import SpaceChips from '../components/SpaceChips.vue';
import { batches, cards, emptied, placeOf, rowOf, type Card, type Place, type Row } from '../organize';
import { loadBoard, notify, store } from '../store';
import { toast } from '../toast';

const organizer = ref<Organizer | null>(null);
const scope = ref(0);
/** 같은 주소의 북마크가 이만큼 있으면 그 주소의 카테고리로 모은다. */
const together = ref(2);
const rows = ref<Row[]>([]);
const kept = ref<number[]>([]);
/** 새로 만들 수 있는 카테고리. 옮기기 전에 이름을 고칠 수 있다. */
const names = ref<string[]>([]);
const renamed = reactive<Record<string, string>>({});
const opened = ref(new Set<number>());
const clean = ref(true);
const total = ref(0);
const done = ref(0);
const failed = ref(0);
const running = ref(false);
const moving = ref(false);
let lastKey = 0;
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

const categories = computed(() => store.board?.categories.filter((c) => c.space === store.space && !c.hidden) ?? []);
const nameOf = computed(() => new Map(categories.value.map((c) => [c.id, c.name])));
const mine = computed(() => (store.board?.bookmarks ?? []).filter((b) => nameOf.value.has(b.category_id)));
const targets = computed(() => mine.value.filter((b) => !scope.value || b.category_id === scope.value));
const list = computed(() => cards(rows.value));
const chosen = computed(() => rows.value.filter((r) => r.on && r.to !== null));
const count = computed(() => chosen.value.reduce((sum, r) => sum + r.bookmarks.length, 0));
const empty = computed(() => emptied(rows.value, mine.value));
const listNames = (ids: number[]) => ids.map((id) => nameOf.value.get(id)).join(', ');
const label = (to: Place) => (typeof to === 'number' ? nameOf.value.get(to) : to && (renamed[to]?.trim() || to)) ?? '';

function reset() {
  stop();
  [rows.value, kept.value, names.value] = [[], [], []];
  for (const key of Object.keys(renamed)) delete renamed[key];
  opened.value.clear();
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
  running.value = true;
  const byId = new Map(mine.value.map((b) => [b.id, b]));
  const add = (group: SiteGroup, answer: Placed) => {
    const row = rowOf(++lastKey, group, placeOf(answer), byId);
    if (row) rows.value.push(row);
    if (row?.bySite) opened.value.add(row.key); // 어떤 주소를 모았는지 바로 보이게 한다
    done.value++;
  };
  let plan: Plan;
  try {
    plan = await api<Plan>('POST', '/organize/plan', { space: store.space, category_id: scope.value || null, together: together.value });
  } catch (e) {
    notify(e);
    return mark === turn && stop();
  }
  if (mark !== turn) return;
  [kept.value, names.value, total.value] = [plan.kept, [...plan.names, ...plan.groups.flatMap((g) => (g.by_site && g.new_name) || [])], plan.groups.length];
  for (const g of plan.groups) if (!g.ask) add(g, g);

  const queue = batches(plan, organizer.value!.batch);
  let streak = 0;
  async function work() {
    for (let batch = queue.shift(); batch && mark === turn; batch = queue.shift()) {
      try {
        const answers = await api<Placed[]>('POST', '/organize/ask', { space: store.space, groups: batch.map((g) => g.ids) });
        if (mark !== turn) return;
        streak = 0;
        batch.forEach((g, n) => add(g, answers[n]!));
      } catch (e) {
        if (mark !== turn) return;
        failed.value += batch.length;
        done.value += batch.length;
        notify(e);
        // 키가 틀렸거나 한도를 넘었으면 나머지도 실패하므로 멈춘다.
        if (++streak >= 3 || (e instanceof ApiError && [0, 401, 409, 429].includes(e.status))) return stop();
      }
    }
  }
  await Promise.all(Array.from({ length: organizer.value!.parallel }, work));
  if (mark === turn) running.value = false;
}

/** 고른 카테고리의 카드로 줄을 옮긴다. 화면은 보던 자리에 두고 초점만 따라간다. */
async function send(row: Row, value: string, only?: Bookmark) {
  const to: Place = value.startsWith('#') ? Number(value.slice(1)) : value;
  let moved = row;
  if (only && row.bookmarks.length > 1) {
    row.bookmarks = row.bookmarks.filter((b) => b.id !== only.id);
    moved = { key: ++lastKey, site: row.site, bookmarks: [only], to, on: true, bySite: false };
    rows.value.push(moved);
  }
  Object.assign(moved, { to, on: true, bySite: to !== null && rows.value.some((r) => r !== moved && r.bySite && r.to === to) });
  // 지금 있는 카테고리를 골랐으면 옮길 것이 없다.
  rows.value = rows.value.map((r) => (r.key === moved.key ? { ...r, bookmarks: r.bookmarks.filter((b) => b.category_id !== to) } : r)).filter((r) => r.bookmarks.length);
  await nextTick();
  document.getElementById(`to-${moved.key}`)?.focus({ preventScroll: true });
}
const valueOf = (to: Place) => (typeof to === 'number' ? `#${to}` : to ?? '');
const allOn = (card: Card) => card.rows.every((r) => r.on);
const toggle = (card: Card, on: boolean) => card.rows.forEach((r) => (r.on = on));
const hostOf = (url: string) => new URL(url).host.replace(/^www\./, '');
const flip = (key: number) => opened.value.delete(key) || opened.value.add(key);

async function move() {
  moving.value = true;
  const groups = new Map<number | string, number[]>();
  for (const r of chosen.value) groups.set(r.to!, [...(groups.get(r.to!) ?? []), ...r.bookmarks.map((b) => b.id)]);
  const colors = categories.value.map((c) => c.color);
  const moves = [...groups].map(([to, ids]) => {
    if (typeof to === 'number') return { category_id: to, ids };
    const color = suggestColor(colors);
    colors.push(color);
    return { name: label(to), color, ids };
  });
  try {
    const { moved } = await api<{ moved: number }>('POST', '/organize/move', { space: store.space, moves, remove: clean.value ? empty.value : [] });
    scope.value = 0;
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
  <PageFrame>
  <main v-if="store.board && organizer" class="mx-auto flex max-w-[1100px] flex-col gap-4 px-4 pt-8 pb-24 text-base md:px-6">
    <h1 class="text-3xl">{{ t('AI 분류') }}</h1>
    <SpaceChips />
    <section class="card">
      <p class="card-head">{{ t('이미 담아 둔 북마크에 어울리는 카테고리를 추천합니다. 옮기기를 누르기 전에는 아무것도 바뀌지 않습니다.') }}</p>
      <div class="flex flex-col gap-4 p-5">
        <p v-if="organizer.ai" class="text-muted">{{ t('{name}에게 처음 보는 사이트만 물어봅니다. 사이트 이름과 북마크 제목, 사이트 설명, 직접 만든 카테고리 이름을 보내며, 내부망 주소는 보내지 않습니다.', { name: organizer.ai }) }}</p>
        <div v-else>
          <p class="font-medium text-warn">{{ t('AI가 꺼져 있어 내장 규칙으로만 추천합니다. 널리 알려진 사이트만 분류할 수 있습니다.') }}</p>
          <RouterLink v-if="store.me?.role === 'admin'" to="/settings/ai" class="flex min-h-11 w-fit items-center font-semibold text-accent">{{ t('AI 연결하기') }}</RouterLink>
          <p v-else class="text-muted">{{ t('관리자가 AI를 연결하면 더 많은 사이트를 분류할 수 있습니다.') }}</p>
        </div>
        <p v-if="organizer.ai" class="flex gap-2.5 rounded-lg bg-soft px-3.5 py-3 font-medium"><TriangleAlert class="caution-mark mt-0.5 size-5 flex-none" />{{ t('AI의 분류는 정확하지 않을 수 있습니다. 엉뚱한 카테고리를 추천하기도 하니 옮기기 전에 확인해 주세요.') }}</p>
        <p class="text-muted">{{ t('먼저 같은 주소를 모읍니다. a.example.com과 b.example.com은 example.com 카테고리로 갑니다. 남은 사이트는 AI, 개발, 쇼핑 같은 넓은 분류로 나눕니다.') }}</p>
        <p v-if="!mine.length">{{ t('이 공간에 북마크가 없습니다.') }}</p>
        <form v-else class="flex flex-wrap items-end gap-3" @submit.prevent="start">
          <label class="field w-full max-w-sm">{{ t('분류할 북마크') }}
            <select v-model="scope" class="input" :disabled="running">
              <option :value="0">{{ t('전체 {count}개', { count: mine.length }) }}</option>
              <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }} ({{ mine.filter((b) => b.category_id === c.id).length }})</option>
            </select>
          </label>
          <label class="field w-full max-w-xs">{{ t('주소로 모으기') }}
            <select v-model="together" class="input" :disabled="running">
              <option v-for="n in [2, 3, 5]" :key="n" :value="n">{{ t('같은 주소가 {count}개 이상이면', { count: n }) }}</option>
              <option :value="0">{{ t('모으지 않음') }}</option>
            </select>
          </label>
          <button v-if="running" type="button" class="btn" @click="stop"><Square />{{ t('멈추기') }}</button>
          <button v-else class="btn btn-main" :data-tip="t('추천만 만들고, 아직 옮기지는 않습니다.')" :disabled="!targets.length || moving"><Play />{{ t('분류 시작') }}</button>
        </form>
        <div v-if="total">
          <div role="progressbar" :aria-valuenow="done" aria-valuemin="0" :aria-valuemax="total" :aria-label="t('AI 분류')" class="mb-2 h-2 overflow-hidden rounded-full bg-line"><div class="h-full bg-accent" :style="{ width: `${(done / total) * 100}%` }" /></div>
          <p role="status">{{ t('사이트 {total}곳 중 {done}곳 확인', { total, done }) }}</p>
          <p v-if="failed" class="font-medium text-bad">{{ t('사이트 {count}곳은 확인하지 못했습니다.', { count: failed }) }}</p>
          <p v-if="kept.length" class="mt-2 text-muted">{{ t('직접 만든 카테고리는 그대로 두었습니다: {names}. 이것도 정리하려면 위에서 그 카테고리를 고르세요.', { names: listNames(kept) }) }}</p>
        </div>
      </div>
    </section>

    <p v-if="total && !running && done === total && !failed && !rows.length" class="card p-5">{{ t('모두 알맞은 카테고리에 있습니다.') }}</p>
    <template v-if="rows.length">
      <div class="mt-2">
        <h2 class="text-xl">{{ t('옮길 북마크 {count}개', { count }) }}</h2>
        <p class="text-muted">{{ t('분류가 맞지 않으면 다른 카테고리로 바꾸세요. 옮기기 전에는 아무것도 바뀌지 않습니다.') }}</p>
      </div>
      <section v-for="card in list" :key="valueOf(card.to)" class="card" :aria-label="card.to === null ? t('직접 골라 주세요') : label(card.to)">
        <div class="card-head flex flex-wrap items-center gap-x-3 gap-y-1">
          <template v-if="card.to === null">
            <CircleAlert class="size-5 flex-none text-warn" />
            <h3 class="text-lg font-semibold">{{ t('직접 골라 주세요') }}</h3>
            <span class="text-muted">{{ t('알맞은 분류를 찾지 못했습니다.') }}</span>
          </template>
          <template v-else>
            <input type="checkbox" class="check" :checked="allOn(card)" :aria-label="t('모두 선택')" @change="toggle(card, ($event.target as HTMLInputElement).checked)" />
            <Globe v-if="card.bySite" class="size-5 flex-none text-accent" />
            <h3 v-if="typeof card.to === 'number'" class="min-w-0 truncate text-lg font-semibold">{{ label(card.to) }}</h3>
            <template v-else>
              <input :value="renamed[card.to] ?? card.to" class="input min-h-11 w-0 max-w-44 flex-1 font-semibold" maxlength="60" :aria-label="t('새 카테고리 이름: {name}', { name: card.to })" @input="renamed[card.to as string] = ($event.target as HTMLInputElement).value" />
              <span class="flex-none text-sm font-medium text-accent">{{ card.bySite ? t('새 주소 카테고리') : t('새 카테고리') }}</span>
            </template>
          </template>
          <span class="ml-auto text-muted">{{ t('{count}개', { count: card.count }) }}</span>
        </div>
        <ul class="rows">
          <li v-for="r in card.rows" :key="r.key" class="px-4 py-2 md:px-5">
            <div class="flex flex-wrap items-center gap-x-4 gap-y-1">
              <label class="flex min-h-12 min-w-0 flex-[1_1_240px] items-center gap-3" :class="{ 'cursor-pointer': r.to !== null }">
                <input v-if="r.to !== null" v-model="r.on" type="checkbox" class="check" />
                <SiteIcon :bookmark="r.bookmarks[0]!" :size="24" />
                <span class="min-w-0">
                  <span class="block truncate font-medium">{{ r.bookmarks.length > 1 ? r.site : r.bookmarks[0]!.title }}</span>
                  <span class="block truncate text-sm text-muted">{{ r.bookmarks.length > 1 ? r.bookmarks.map((b) => (r.bySite ? hostOf(b.url) : b.title)).join(', ') : `${r.site} · ${nameOf.get(r.bookmarks[0]!.category_id)}` }}</span>
                </span>
              </label>
              <button v-if="r.bookmarks.length > 1" type="button" class="flex min-h-11 items-center gap-1 px-1 font-semibold text-accent" :aria-expanded="opened.has(r.key)" :aria-label="t('{name}의 북마크 하나씩 보기', { name: r.site })" @click="flip(r.key)">{{ t('{count}개', { count: r.bookmarks.length }) }}<ChevronDown class="size-4 transition-transform" :class="{ 'rotate-180': opened.has(r.key) }" /></button>
              <PlaceSelect :id="`to-${r.key}`" class="w-full sm:w-56" :value="valueOf(r.to)" :categories="categories" :names="names" :label="label" :aria-label="t('{name}을(를) 옮길 카테고리', { name: r.site })" @pick="send(r, $event)" />
            </div>
            <ul v-if="r.bookmarks.length > 1 && opened.has(r.key)" class="mb-1 ml-2 border-l-2 border-line pl-4">
              <li v-for="b in r.bookmarks" :key="b.id" class="flex flex-wrap items-center gap-x-4 gap-y-1 py-1">
                <span class="min-w-0 flex-[1_1_240px]"><span class="block truncate">{{ b.title }}</span><span class="block truncate text-sm text-muted">{{ hostOf(b.url) }} · {{ nameOf.get(b.category_id) }}</span></span>
                <PlaceSelect class="w-full sm:w-56" :value="valueOf(r.to)" :categories="categories" :names="names" :label="label" :aria-label="t('{name}을(를) 옮길 카테고리', { name: b.title })" @pick="send(r, $event, b)" />
              </li>
            </ul>
          </li>
        </ul>
      </section>
      <div class="card sticky bottom-(--dock-room,12px) flex flex-wrap items-center gap-x-5 gap-y-2 px-4 py-3 shadow-lg md:px-5">
        <button type="button" class="btn btn-main" :data-tip="t('체크한 북마크를 추천한 카테고리로 옮깁니다.')" :disabled="!count || running || moving" @click="move"><FolderInput />{{ t('고른 {count}개 옮기기', { count }) }}</button>
        <label v-if="empty.length" class="flex min-h-11 min-w-0 flex-[1_1_240px] cursor-pointer items-center gap-3"><input v-model="clean" type="checkbox" class="check" /><span class="line-clamp-2">{{ t('비게 되는 카테고리 지우기: {names}', { names: listNames(empty) }) }}</span></label>
      </div>
    </template>
  </main>
  </PageFrame>
</template>
