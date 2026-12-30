<script setup lang="ts">
import { computed } from 'vue';
import { ago, t } from '../i18n';
import type { Bookmark } from '../api';
import { hostOf } from '../host';
import { holdMenu, openMenu, type MenuItem } from '../menu';
import { touch } from '../sortable';
import { STATES } from '../states';
import { store } from '../store';
import { useSwipe } from '../swipe';
import DragGrip from './DragGrip.vue';
import MoreMenu from './MoreMenu.vue';
import SiteIcon from './SiteIcon.vue';
import SiteTile from './SiteTile.vue';
import StateBadge from './StateBadge.vue';

/** 북마크 하나. mode는 아이콘, 목록, 카드. grip은 손잡이를 끌어 순서를 바꾸는 중 */
const props = defineProps<{ bookmark: Bookmark; mode: 'icon' | 'list' | 'card'; grip: boolean; still: boolean; name?: string; items: () => MenuItem[] }>();
const host = () => hostOf(props.bookmark.url).replace(/^www\./, '');
const hint = () => {
  const b = props.bookmark;
  return [b.title, host(), b.tags?.map((tag) => `#${tag}`).join(' '), STATES[b.state] && `${t(STATES[b.state]!.label)}: ${b.reason}`].filter(Boolean).join('\n');
};

/** 카드 아래에 적는 상태와 마지막 방문 */
const note = computed(() => {
  const b = props.bookmark;
  const state = b.state === 'ok' ? t('정상') : STATES[b.state] ? t(STATES[b.state]!.label) : '';
  return [props.name, b.tags?.map((tag) => `#${tag}`).join(' '), state, store.me?.track_visits && b.last_visited_at && t('방문: {when}', { when: ago(b.last_visited_at) })].filter(Boolean).join(' · ') || t('아직 확인하지 않음');
});

/** 휴대폰에서는 오른쪽으로 밀면 즐겨찾기, 왼쪽으로 밀면 자주 쓰는 동작이 아이콘으로 나오고, 길게 누르면 나머지가 나온다. */
const quick = computed(() => (touch ? props.items().filter((x) => x.quick !== undefined).sort((a, b) => a.quick! - b.quick!) : []));
const star = computed(() => quick.value.find((x) => x.quick === 0));
const tools = computed(() => quick.value.filter((x) => x.quick));
const rest = () => (touch ? props.items().filter((x) => x.quick === undefined) : props.items());
const label = () => t('{name} 메뉴', { name: props.bookmark.title });
const { dx, moving, ready, shut, on } = useSwipe({
  enabled: () => touch && !props.still && !store.offline,
  tile: () => props.mode === 'icon',
  width: () => tools.value.length * 56,
  right: () => !!star.value,
  onRight: () => star.value?.run?.(),
  onLeft: (el) => openMenu(label(), tools.value, el, el.getBoundingClientRect(), true),
});
/** 줄에서는 이름이 보이도록 글은 두고 아이콘이 오른쪽 끝을 덮는다. */
const slid = computed(() => ({ transform: dx.value > 0 || (dx.value && props.mode === 'icon') ? `translateX(${dx.value}px)` : undefined, transition: moving.value ? 'none' : undefined }));
</script>

<template>
  <li
    :data-id="bookmark.id" class="row hold slide relative" :class="{ icon: 'min-w-0', list: ['flex items-center pr-1 pl-2.5 pointer-coarse:pr-2.5', { 'overflow-clip': dx }], card: ['min-w-0 rounded-xl border border-line bg-bg', { 'overflow-clip': dx }] }[mode]"
    v-on="holdMenu(label(), rest, !still)" @touchstart="on.touchstart" @touchmove="on.touchmove" @touchend="on.touchend" @touchcancel="on.touchcancel"
  >
    <span v-if="dx > 0 && star" aria-hidden="true" class="absolute left-0 grid place-items-center" :class="[mode === 'icon' ? 'top-2 h-[72px]' : 'inset-y-0', ready ? 'bg-accent text-on' : 'bg-soft text-muted', { 'rounded-lg': mode === 'icon' }]" :style="{ width: `${dx}px` }"><component :is="star.icon" class="size-5" /></span>
    <template v-if="mode === 'icon'">
      <a :style="slid" :href="bookmark.url" :data-visit="bookmark.id" target="_blank" rel="noopener noreferrer" draggable="false" :data-tip="hint()" class="flex flex-col items-center gap-2 rounded-xl px-1 pt-2 pb-1.5 text-center hover:bg-soft motion-safe:transition-transform" :class="{ 'pointer-events-none': still }">
        <SiteTile :bookmark="bookmark" />
        <span class="line-clamp-2 w-full text-[15px] leading-snug">{{ bookmark.title }}</span>
        <span v-if="name" class="-mt-1.5 w-full truncate text-[13px] text-muted">{{ name }}</span>
      </a>
      <span v-if="grip" class="grip absolute top-2 left-1/2 size-[72px] -translate-x-1/2 touch-none rounded-[19px] outline-2 outline-dashed outline-muted" />
      <MoreMenu v-else-if="!store.offline" :label="t('{name} 메뉴', { name: bookmark.title })" :items="items" class="absolute top-0 right-0" />
    </template>
    <template v-else-if="mode === 'card'">
      <a :style="slid" :href="bookmark.url" :data-visit="bookmark.id" target="_blank" rel="noopener noreferrer" draggable="false" :data-tip="hint()" class="flex h-full flex-col rounded-xl p-3.5 hover:bg-soft motion-safe:transition-transform" :class="{ 'pointer-events-none': still }">
        <span class="flex items-center gap-3">
          <SiteIcon :bookmark="bookmark" :size="38" />
          <span class="min-w-0 flex-1 pr-5 pointer-coarse:pr-0"><span class="block truncate text-base font-semibold">{{ bookmark.title }}</span><span class="block truncate text-sm text-muted">{{ host() }}</span></span>
        </span>
        <span class="mt-3 flex min-h-8 items-center gap-2 border-t border-line pt-2.5 text-sm text-muted">
          <StateBadge :bookmark="bookmark" /><span class="min-w-0 truncate">{{ note }}</span>
        </span>
      </a>
      <div v-if="dx < 0" data-quick class="absolute inset-y-0 right-0 flex overflow-hidden bg-soft" :style="{ width: `${-dx}px` }">
        <button v-for="x in tools" :key="x.label" type="button" :aria-label="x.label" class="grid min-w-14 flex-1 place-items-center text-white active:brightness-85" :style="{ background: x.color }" @click="shut(), x.run?.()"><component :is="x.icon" class="size-5" /></button>
      </div>
      <DragGrip v-if="grip" class="grip absolute top-2 right-1" />
      <MoreMenu v-else-if="!store.offline" :label="label()" :items="items" class="absolute top-1.5 right-0.5" />
    </template>
    <template v-else>
      <a :style="slid" :href="bookmark.url" :data-visit="bookmark.id" target="_blank" rel="noopener noreferrer" draggable="false" :data-tip="hint()" class="flex min-h-[52px] min-w-0 flex-1 items-center gap-3.5 md:min-h-[46px] pointer-coarse:min-h-[52px] motion-safe:transition-transform" :class="{ 'pointer-events-none': still }">
        <SiteIcon :bookmark="bookmark" :size="27" />
        <span class="min-w-0 flex-1 truncate text-base">{{ bookmark.title }}</span>
          <span class="hidden w-2/5 flex-none truncate text-sm text-muted @xl:block">{{ host() }}</span>
          <span v-if="name" class="w-32 flex-none truncate text-sm text-muted max-md:w-20">{{ name }}</span>
        <span class="flex flex-none items-center justify-end gap-2 text-sm font-medium whitespace-nowrap @xl:w-26">
          <span v-if="STATES[bookmark.state]" aria-hidden="true" class="hidden @xl:block">{{ t(STATES[bookmark.state]!.label) }}</span>
          <StateBadge :bookmark="bookmark" />
        </span>
      </a>
      <div v-if="dx < 0" data-quick class="absolute inset-y-0 right-0 flex overflow-hidden bg-soft" :style="{ width: `${-dx}px` }">
        <button v-for="x in tools" :key="x.label" type="button" :aria-label="x.label" class="grid min-w-14 flex-1 place-items-center text-white active:brightness-85" :style="{ background: x.color }" @click="shut(), x.run?.()"><component :is="x.icon" class="size-5" /></button>
      </div>
      <DragGrip v-if="grip" class="grip" />
      <MoreMenu v-else-if="!store.offline" :label="t('{name} 메뉴', { name: bookmark.title })" :items="items" />
    </template>
  </li>
</template>
