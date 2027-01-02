<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, useId, watch } from 'vue';
import { Globe, History, LoaderCircle, Search, X } from '@lucide/vue';
import { api, type Engine, type WebResult } from '../api';
import { bookmarks, categories } from '../board';
import { hostOf } from '../host';
import { t } from '../i18n';
import { holdMenu } from '../menu';
import { base } from '../searchBase';
import { search, tagQuery, tagsOf } from '../searchIndex';
import { dropSearch, keepSearch, searches } from '../searches';
import { opened, siteMenu } from '../siteMenu';
import { store } from '../store';
import SiteIcon from './SiteIcon.vue';
import StateBadge from './StateBadge.vue';

/** 위쪽 막대의 검색. 찾은 것을 바로 아래에 펼쳐 보여 준다. */
const query = ref('');
const list = useId();
const input = ref<HTMLInputElement | null>(null);
const box = ref<HTMLElement | null>(null);
const panel = ref<HTMLElement | null>(null);
const wanted = ref(false);
/** 화살표로 고른 줄. 고르기 전에는 -1 */
const active = ref(-1);
const searching = computed(() => !!query.value.trim());
const tags = computed(() => tagsOf(bookmarks.value).slice(0, 20));
const found = computed(() => (searching.value ? search(base.value.entries, query.value) : []));
/** 한꺼번에 그리는 결과 수. 더 많으면 몇 개가 더 있는지 알려 준다. */
const MOST = 60;
/** 웹에서도 찾은 뒤에는 웹 결과가 바로 보이게 북마크를 조금만 그린다. */
const rows = computed(() => found.value.slice(0, web.value ? 5 : MOST));
/** SearXNG를 연결했으면 결과를 받아 여기에 나누어 보여 준다. */
const linked = computed(() => !!store.board?.web && !store.offline);
type Answer = { results: WebResult[]; error: string; busy: boolean };
const web = ref<Record<Engine, Answer> | null>(null);
/** 북마크에 없는 것은 웹에서 찾는다. 누르기 전에는 찾는 말을 밖으로 보내지 않는다. */
const engines = computed(() => {
  const text = encodeURIComponent(query.value.trim());
  return [
    { id: 'google' as Engine, name: t('구글'), mark: 'G', color: '#1a73e8', url: `https://www.google.com/search?q=${text}` },
    { id: 'naver' as Engine, name: t('네이버'), mark: 'N', color: '#03a94d', url: `https://search.naver.com/search.naver?query=${text}` },
  ];
});
/** 북마크 다음에 화살표로 고를 수 있는 줄의 수. 웹 결과마다 끝에 그 사이트로 가는 줄이 하나 더 있다. */
const starts = computed(() => {
  const google = rows.value.length;
  const naver = google + (web.value ? web.value.google.results.length + 1 : 1);
  return { google, naver, end: web.value ? naver + web.value.naver.results.length + 1 : linked.value ? google + 1 : naver + 1 };
});
function findWeb() {
  const q = query.value.trim();
  const empty = (): Answer => ({ results: [], error: '', busy: true });
  web.value = { google: empty(), naver: empty() };
  const mine = web.value; // 그 사이 다른 말을 찾으면 늦게 온 답은 보이지 않는다
  active.value = -1;
  keepSearch(q);
  for (const id of ['google', 'naver'] as const) {
    api<WebResult[]>('POST', '/web-search', { engine: id, q }, 20_000)
      .then((results) => (mine[id].results = results), (error: Error) => (mine[id].error = error.message))
      .finally(() => {
        mine[id].busy = false;
        active.value = -1; // 줄이 늘어 번호가 밀린다
      });
  }
}
const names = computed(() => new Map(categories.value.map((c) => [c.id, c.name])));
const open = computed(() => wanted.value && (searching.value || (!query.value && searches.value.length + tags.value.length > 0)));
watch(() => store.space, () => (query.value = ''));
watch(query, () => {
  web.value = null;
  active.value = searching.value ? 0 : -1; // Enter를 누르면 첫 결과가, 없으면 구글 검색이 열린다
  nextTick(() => panel.value?.scrollTo(0, 0));
});

/** 결과가 없던 말은 기록에 남기지 않는다. */
const keep = () => found.value.length > 0 && keepSearch(query.value);
function place() {
  if (!open.value || !box.value || !panel.value) return;
  const { left, bottom, width } = box.value.getBoundingClientRect();
  const wide = Math.min(innerWidth - 16, web.value && innerWidth >= 768 ? 1000 : Math.max(width, 320));
  const height = (visualViewport?.offsetTop ?? 0) + (visualViewport?.height ?? innerHeight) - bottom - 12;
  Object.assign(panel.value.style, { left: `${Math.max(8, Math.min(left + Math.min(0, width - wide) / 2, innerWidth - wide - 8))}px`, top: `${bottom + 5}px`, width: `${wide}px`, maxHeight: `${Math.max(120, height)}px` });
}
watch(open, async (now) => {
  active.value = searching.value ? 0 : -1;
  if (!now) return;
  await nextTick();
  panel.value?.showPopover();
  place();
});
watch(web, () => nextTick(() => {
  panel.value?.scrollTo(0, 0);
  place();
}));
function pick(text: string) {
  query.value = text;
  keepSearch(text);
  input.value?.focus();
}
function key(event: KeyboardEvent) {
  if (event.isComposing || event.keyCode === 229) return; // 사파리는 한글을 마치는 Enter를 229로 알린다
  const count = searching.value ? starts.value.end : searches.value.length;
  if (event.key === 'Escape') {
    if (open.value && !searching.value) wanted.value = false;
    else query.value = '';
  } else if ((event.key === 'ArrowDown' || event.key === 'ArrowUp') && count) {
    event.preventDefault();
    wanted.value = true;
    active.value = event.key === 'ArrowDown' ? (active.value + 1) % count : (Math.max(active.value, 0) - 1 + count) % count;
    nextTick(() => panel.value?.querySelector('[aria-selected=true]')?.scrollIntoView({ block: 'nearest' }));
  } else if (event.key === 'Enter') {
    if (!open.value || active.value < 0) return void keep();
    if (searching.value) panel.value?.querySelector<HTMLElement>('[aria-selected=true] :is(a, button)')?.click();
    else pick(searches.value[active.value]!);
  } else if (event.key === 'Delete' && !searching.value && open.value && active.value >= 0) {
    event.preventDefault();
    dropSearch(searches.value[active.value]);
    active.value = Math.min(active.value, count - 2);
  }
}
/** 휴대폰에서 자판을 내려도 찾은 것은 남긴다. */
function leave(event: FocusEvent) {
  if (!searching.value || event.relatedTarget) wanted.value = false;
  keep();
}
/** 메뉴와 대화상자를 쓰는 동안은 닫지 않는다. */
function outside(event: Event) {
  const target = event.target as Element;
  if (!box.value?.contains(target) && !panel.value?.contains(target) && !target.closest('[role=menu], dialog')) wanted.value = false;
}
function visited(event: MouseEvent) {
  opened(event);
  const link = (event.target as HTMLElement).closest('[data-visit], [data-web]');
  if (link?.hasAttribute('data-web')) keepSearch(query.value);
  else if (link) keep();
}
onMounted(() => {
  document.addEventListener('pointerdown', outside, true);
  visualViewport?.addEventListener('resize', place);
  addEventListener('resize', place);
  addEventListener('scroll', place, { passive: true });
});
onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', outside, true);
  visualViewport?.removeEventListener('resize', place);
  removeEventListener('resize', place);
  removeEventListener('scroll', place);
});
defineExpose({ focus: () => input.value?.focus() });
</script>

<template>
  <div ref="box" class="flex min-w-0 items-center">
    <label class="flex h-full min-w-0 flex-1 items-center gap-2.5 px-3.5">
      <Search class="size-[18px] flex-none" />
      <input
        ref="input" v-model="query" type="search" role="combobox" autocomplete="off" :aria-label="t('북마크와 웹 검색')" :placeholder="t('북마크와 웹 검색')" :aria-expanded="open" :aria-controls="list" :aria-activedescendant="open && active >= 0 ? `${list}-${active}` : undefined"
        class="min-w-0 flex-1 bg-transparent text-base outline-none placeholder:text-current placeholder:opacity-80" @focus="wanted = true" @click="wanted = true" @input="wanted = true" @keydown="key" @blur="leave"
      />
    </label>
    <!-- 막대의 글자색을 물려받지 않도록 그 밖에 그린다. -->
    <Teleport to="body">
      <!-- 누르는 동안 입력칸이 초점을 잃으면 목록이 먼저 닫힌다. -->
      <div v-if="open" ref="panel" popover="manual" class="fixed inset-auto m-0 scroll-pb-16 overflow-y-auto overscroll-contain rounded-xl border border-line bg-bg p-1.5 text-ink shadow-lg" @mousedown.prevent @click="visited" @auxclick="visited">
        <template v-if="searching">
          <p class="px-2.5 pt-1 pb-1.5 text-sm font-semibold text-muted" role="status">{{ found.length ? `${t('검색 결과')} ${t('{count}개', { count: found.length })}` : web ? t('북마크에 없습니다.') : t('북마크에 없습니다. 웹에서 찾아보세요.') }}</p>
          <div :id="list" role="listbox" :aria-label="t('검색 결과')">
          <ul role="none">
            <li v-for="(b, i) in rows" :id="`${list}-${i}`" :key="b.id" role="option" :aria-selected="active === i" class="hold rounded-lg aria-selected:bg-soft" v-on="holdMenu(t('{name} 메뉴', { name: b.title }), () => siteMenu(b))" @mousemove="active = i">
              <a :href="b.url" :data-visit="b.id" tabindex="-1" target="_blank" rel="noopener noreferrer" draggable="false" class="flex min-h-11 items-center gap-3 px-2.5">
                <SiteIcon :bookmark="b" :size="24" /><span class="min-w-0 flex-1 truncate font-medium">{{ b.title }}</span><span v-if="b.tags?.length" class="max-w-[30%] flex-none truncate text-sm text-accent">{{ b.tags.map((tag) => `#${tag}`).join(' ') }}</span><StateBadge :bookmark="b" /><span class="max-w-[30%] flex-none truncate text-sm text-muted">{{ names.get(b.category_id) }}</span>
              </a>
            </li>
          </ul>
          <p v-if="found.length > rows.length" class="px-2.5 py-1.5 text-sm text-muted">{{ t('{count}개가 더 있습니다. 검색어를 더 넣어 좁혀 보세요.', { count: found.length - rows.length }) }}</p>
          <div v-if="web" role="none" class="mt-1.5 gap-x-3 border-t border-line pt-1.5 md:grid md:grid-cols-2">
            <div v-for="engine in engines" :key="engine.id" role="group" :aria-label="t('{name} 검색 결과', { name: engine.name })" class="min-w-0 max-md:not-first:mt-2 max-md:not-first:border-t max-md:not-first:border-line max-md:not-first:pt-2">
              <p class="flex items-center gap-2 px-2.5 py-1.5 font-semibold"><span class="grid size-6 flex-none place-items-center rounded-md text-sm font-bold text-white" :style="{ background: engine.color }" aria-hidden="true">{{ engine.mark }}</span>{{ engine.name }}</p>
              <p v-if="web[engine.id].busy" role="status" class="flex min-h-11 items-center gap-2 px-2.5 text-muted"><LoaderCircle class="size-[18px] animate-spin" />{{ t('찾는 중') }}</p>
              <p v-else-if="!web[engine.id].results.length" role="status" class="px-2.5 py-2 text-muted">{{ web[engine.id].error || t('결과가 없습니다.') }}</p>
              <div v-for="(r, i) in web[engine.id].results" :id="`${list}-${starts[engine.id] + i}`" :key="i" role="option" :aria-selected="active === starts[engine.id] + i" class="rounded-lg aria-selected:bg-soft" @mousemove="active = starts[engine.id] + i">
                <a :href="r.url" data-web tabindex="-1" target="_blank" rel="noopener noreferrer" draggable="false" class="block px-2.5 py-2"><span class="block truncate font-medium text-accent">{{ r.title }}</span><span class="block truncate text-sm text-muted">{{ hostOf(r.url) }}</span><span v-if="r.text" class="line-clamp-2 text-sm wrap-anywhere">{{ r.text }}</span></a>
              </div>
              <div :id="`${list}-${starts[engine.id] + web[engine.id].results.length}`" role="option" :aria-selected="active === starts[engine.id] + web[engine.id].results.length" class="rounded-lg aria-selected:bg-soft" @mousemove="active = starts[engine.id] + web![engine.id].results.length">
                <a :href="engine.url" data-web tabindex="-1" target="_blank" rel="noopener noreferrer" draggable="false" class="flex min-h-11 items-center px-2.5 text-sm font-semibold text-muted">{{ t('{name}에서 더 보기', { name: engine.name }) }}</a>
              </div>
            </div>
          </div>
          <div v-else-if="linked" role="none" class="sticky -bottom-1.5 -mx-1.5 -mb-1.5 border-t border-line bg-bg p-1.5" :class="rows.length ? 'mt-1.5' : ''">
            <div :id="`${list}-${rows.length}`" role="option" :aria-selected="active === rows.length" class="rounded-lg aria-selected:bg-soft" @mousemove="active = rows.length">
              <button type="button" tabindex="-1" class="flex min-h-11 w-full items-center gap-3 px-2.5 text-left font-medium" @click="findWeb"><Globe class="size-5 flex-none text-muted" />{{ t('구글과 네이버에서 찾기') }}</button>
            </div>
          </div>
          <div v-else role="none" class="sticky -bottom-1.5 -mx-1.5 -mb-1.5 flex flex-wrap gap-1.5 border-t border-line bg-bg p-1.5" :class="rows.length ? 'mt-1.5' : ''">
            <div v-for="(engine, i) in engines" :id="`${list}-${rows.length + i}`" :key="engine.mark" role="option" :aria-selected="active === rows.length + i" class="flex-[1_0_auto] rounded-lg aria-selected:bg-soft" @mousemove="active = rows.length + i">
              <a :href="engine.url" data-web tabindex="-1" target="_blank" rel="noopener noreferrer" draggable="false" class="flex min-h-11 items-center gap-2.5 px-2.5 font-medium"><span class="grid size-6 flex-none place-items-center rounded-md text-sm font-bold text-white" :style="{ background: engine.color }" aria-hidden="true">{{ engine.mark }}</span><span>{{ t('{name} 검색', { name: engine.name }) }}</span></a>
            </div>
          </div>
          </div>
        </template>
        <template v-else>
        <template v-if="searches.length">
        <div class="flex items-center justify-between pl-2.5">
          <p class="text-sm font-semibold text-muted">{{ t('최근 검색어') }}</p>
          <button type="button" tabindex="-1" class="min-h-9 px-2.5 text-sm font-semibold text-accent pointer-coarse:min-h-11" @click="dropSearch()">{{ t('모두 지우기') }}</button>
        </div>
        <ul :id="list" role="listbox" :aria-label="t('최근 검색어')">
          <li v-for="(s, i) in searches" :id="`${list}-${i}`" :key="s" role="option" :aria-selected="active === i" class="flex min-h-10 cursor-pointer items-center gap-3 rounded-lg pl-2.5 aria-selected:bg-soft pointer-coarse:min-h-11" @mousemove="active = i" @click="pick(s)">
            <History class="size-4 flex-none text-muted" /><span class="min-w-0 flex-1 truncate">{{ s }}</span>
            <button type="button" tabindex="-1" class="grid size-10 flex-none place-items-center text-muted pointer-coarse:size-11" :aria-label="t('{name} 지우기', { name: s })" @click.stop="dropSearch(s)"><X class="size-4" /></button>
          </li>
        </ul>
        </template>
        <template v-if="tags.length">
          <p class="px-2.5 pt-2 pb-1.5 text-sm font-semibold text-muted">{{ t('태그') }}</p>
          <div class="flex flex-wrap gap-1.5 px-2.5 pb-2"><button v-for="tag in tags" :key="tag" type="button" tabindex="-1" class="min-h-8 max-w-full truncate rounded-full bg-soft px-3 text-sm font-medium pointer-coarse:min-h-10" @click="pick(tagQuery(tag))">#{{ tag }}</button></div>
        </template>
        </template>
      </div>
    </Teleport>
  </div>
</template>
