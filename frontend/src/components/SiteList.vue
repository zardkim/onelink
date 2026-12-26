<script setup lang="ts">
import { ref } from 'vue';
import { t } from '../i18n';
import type { Bookmark, Category } from '../api';
import { orderBookmarks, prefs } from '../board';
import { hostOf } from '../host';
import { holdMenu, type MenuItem } from '../menu';
import { shift } from '../ordering';
import { touch, useSortable } from '../sortable';
import { STATES } from '../states';
import { store } from '../store';
import DragGrip from './DragGrip.vue';
import MoreMenu from './MoreMenu.vue';
import SiteIcon from './SiteIcon.vue';
import SiteTile from './SiteTile.vue';
import StateBadge from './StateBadge.vue';

/** category가 없으면 여러 카테고리에서 모은 목록이라 순서를 바꿀 수 없고, 대신 카테고리 이름을 보여 준다. */
const props = defineProps<{
  bookmarks: Bookmark[]; category?: Category; ordering: boolean; names?: Map<number, string>;
  menu: (b: Bookmark, move?: (by: -1 | 1) => void) => MenuItem[];
}>();

const list = ref<HTMLElement | null>(null);
useSortable(list, () => props.ordering && !!props.category, { group: 'bookmarks', touchHandle: '.grip' }, (target, ids) => orderBookmarks(Number(target.dataset.category), ids));

const arranging = () => touch && props.ordering;
const host = (b: Bookmark) => hostOf(b.url).replace(/^www\./, '');
const hint = (b: Bookmark) => [b.title, host(b), STATES[b.state] && b.reason].filter(Boolean).join('\n');
const items = (b: Bookmark) => () =>
  props.menu(b, props.category && ((by) => orderBookmarks(props.category!.id, shift(props.bookmarks.map((x) => x.id), b.id, by))));
</script>

<template>
  <ul ref="list" :data-category="category?.id" :class="prefs.mode === 'icon' ? 'grid min-h-24 grid-cols-[repeat(auto-fill,minmax(84px,1fr))] content-start gap-x-1 gap-y-5 md:grid-cols-[repeat(auto-fill,minmax(112px,1fr))] md:gap-y-6' : 'card rows min-h-11'">
    <li
      v-for="b in bookmarks" :key="b.id" :data-id="b.id" class="row hold relative" :class="prefs.mode === 'icon' ? 'min-w-0' : 'flex items-center pr-1 pl-4'"
      v-on="holdMenu(t('{name} 메뉴', { name: b.title }), items(b), !arranging())"
    >
      <template v-if="prefs.mode === 'icon'">
        <a :href="b.url" :data-visit="b.id" target="_blank" rel="noopener noreferrer" draggable="false" :title="hint(b)" class="flex flex-col items-center gap-2 rounded-xl px-1 pt-2 pb-1.5 text-center hover:bg-soft" :class="{ 'pointer-events-none': arranging() }">
          <SiteTile :bookmark="b" />
          <span class="line-clamp-2 w-full text-sm leading-snug">{{ b.title }}</span>
          <span v-if="names" class="-mt-1.5 w-full truncate text-[13px] text-muted">{{ names.get(b.category_id) }}</span>
        </a>
        <span v-if="arranging() && category" class="grip absolute top-2 left-1/2 size-16 -translate-x-1/2 touch-none rounded-[17px] outline-2 outline-dashed outline-muted" />
        <MoreMenu v-else-if="!store.offline" :label="t('{name} 메뉴', { name: b.title })" :items="items(b)" class="absolute top-0 right-0 pointer-coarse:hidden" />
      </template>
      <template v-else>
        <a :href="b.url" :data-visit="b.id" target="_blank" rel="noopener noreferrer" draggable="false" :title="hint(b)" class="flex min-h-[46px] min-w-0 flex-1 items-center gap-3 md:min-h-[42px] pointer-coarse:min-h-[46px]" :class="{ 'pointer-events-none': arranging() }">
          <SiteIcon :bookmark="b" :size="22" />
          <span class="min-w-0 flex-1 truncate">{{ b.title }}</span>
          <span class="w-2/5 flex-none truncate text-sm text-muted max-md:hidden">{{ host(b) }}</span>
          <span v-if="names" class="w-32 flex-none truncate text-sm text-muted max-md:w-20">{{ names.get(b.category_id) }}</span>
          <span class="flex flex-none items-center justify-end gap-2 text-sm font-medium md:w-20">
            <span v-if="STATES[b.state]" aria-hidden="true" class="max-md:hidden">{{ t(STATES[b.state]!.label) }}</span>
            <StateBadge :bookmark="b" />
          </span>
        </a>
        <DragGrip v-if="arranging() && category" class="grip" />
        <MoreMenu v-else-if="!store.offline" :label="t('{name} 메뉴', { name: b.title })" :items="items(b)" />
      </template>
    </li>
  </ul>
</template>
