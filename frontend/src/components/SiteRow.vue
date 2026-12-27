<script setup lang="ts">
import { t } from '../i18n';
import type { Bookmark } from '../api';
import { hostOf } from '../host';
import { holdMenu, type MenuItem } from '../menu';
import { STATES } from '../states';
import { store } from '../store';
import DragGrip from './DragGrip.vue';
import MoreMenu from './MoreMenu.vue';
import SiteIcon from './SiteIcon.vue';
import SiteTile from './SiteTile.vue';
import StateBadge from './StateBadge.vue';

/** 북마크 하나. mode는 아이콘, 목록, 좁은 카드 안의 목록. grip은 손잡이를 끌어 순서를 바꾸는 중 */
const props = defineProps<{ bookmark: Bookmark; mode: 'icon' | 'list' | 'card'; grip: boolean; still: boolean; name?: string; items: () => MenuItem[] }>();
const host = () => hostOf(props.bookmark.url).replace(/^www\./, '');
const hint = () => {
  const b = props.bookmark;
  return [b.title, host(), STATES[b.state] && `${t(STATES[b.state]!.label)}: ${b.reason}`].filter(Boolean).join('\n');
};
</script>

<template>
  <li
    :data-id="bookmark.id" class="row hold relative" :class="mode === 'icon' ? 'min-w-0' : 'flex items-center pr-1 pl-4 pointer-coarse:pr-4'"
    v-on="holdMenu(t('{name} 메뉴', { name: bookmark.title }), items, !still)"
  >
    <template v-if="mode === 'icon'">
      <a :href="bookmark.url" :data-visit="bookmark.id" target="_blank" rel="noopener noreferrer" draggable="false" :data-tip="hint()" class="flex flex-col items-center gap-2 rounded-xl px-1 pt-2 pb-1.5 text-center hover:bg-soft" :class="{ 'pointer-events-none': still }">
        <SiteTile :bookmark="bookmark" />
        <span class="line-clamp-2 w-full text-[15px] leading-snug">{{ bookmark.title }}</span>
        <span v-if="name" class="-mt-1.5 w-full truncate text-[13px] text-muted">{{ name }}</span>
      </a>
      <span v-if="grip" class="grip absolute top-2 left-1/2 size-[72px] -translate-x-1/2 touch-none rounded-[19px] outline-2 outline-dashed outline-muted" />
      <MoreMenu v-else-if="!store.offline" :label="t('{name} 메뉴', { name: bookmark.title })" :items="items" class="absolute top-0 right-0" />
    </template>
    <template v-else>
      <a :href="bookmark.url" :data-visit="bookmark.id" target="_blank" rel="noopener noreferrer" draggable="false" :data-tip="hint()" class="flex min-h-[52px] min-w-0 flex-1 items-center gap-3.5 md:min-h-[48px] pointer-coarse:min-h-[52px]" :class="{ 'pointer-events-none': still }">
        <SiteIcon :bookmark="bookmark" :size="27" />
        <span class="min-w-0 flex-1 truncate text-base">{{ bookmark.title }}</span>
        <template v-if="mode === 'list'">
          <span class="w-2/5 flex-none truncate text-sm text-muted max-md:hidden">{{ host() }}</span>
          <span v-if="name" class="w-32 flex-none truncate text-sm text-muted max-md:w-20">{{ name }}</span>
        </template>
        <span class="flex flex-none items-center justify-end gap-2 text-sm font-medium" :class="{ 'md:w-20': mode === 'list' }">
          <span v-if="mode === 'list' && STATES[bookmark.state]" aria-hidden="true" class="max-md:hidden">{{ t(STATES[bookmark.state]!.label) }}</span>
          <StateBadge :bookmark="bookmark" />
        </span>
      </a>
      <DragGrip v-if="grip" class="grip" />
      <MoreMenu v-else-if="!store.offline" :label="t('{name} 메뉴', { name: bookmark.title })" :items="items" />
    </template>
  </li>
</template>
