<script setup lang="ts">
import { House, Star, TriangleAlert } from '@lucide/vue';
import { computed, nextTick, ref, watch } from 'vue';
import { textOn } from '../color';
import { t } from '../i18n';
import type { Category } from '../api';
import { bookmarks, byCategory, categories, isBroken, moveBookmark, orderCategories } from '../board';
import { holdMenu, type MenuItem } from '../menu';
import { dragged, takeDragged, touch, useSortable } from '../sortable';
import { store } from '../store';
import DragGrip from './DragGrip.vue';
import MoreMenu from './MoreMenu.vue';

/** current는 지금 보는 곳의 주소 */
const props = defineProps<{ current: string; folded: boolean; ordering: boolean; menu: (c: Category) => MenuItem[] }>();

const tops = computed(() => [
  { to: '/all', name: t('모든 북마크'), icon: House, count: bookmarks.value.length, bad: false },
  { to: '/favorites', name: t('즐겨찾기'), icon: Star, count: bookmarks.value.filter((b) => b.is_favorite).length, bad: false },
  { to: '/broken', name: t('열리지 않는 사이트'), icon: TriangleAlert, count: bookmarks.value.filter(isBroken).length, bad: true },
]);
const rows = computed(() => categories.value.map((c) => {
  const inside = byCategory.value.get(c.id)!;
  return { c, to: `/c/${c.id}`, count: inside.length, broken: inside.filter(isBroken).length };
}));

const hint = (name: string, count: number, broken: number) => [name, t('북마크 {count}개', { count }), broken ? t('열리지 않음 {count}개', { count: broken }) : ''].filter(Boolean).join('\n');

const root = ref<HTMLElement | null>(null);
const list = ref<HTMLElement | null>(null);
useSortable(list, () => props.ordering, { group: 'categories', touchHandle: '.category-grip' }, (_, ids) => orderCategories(ids));

/** 카테고리가 많아도 지금 보는 것이 보이게 한다. */
watch(() => [props.current, categories.value.length], () => nextTick(() => root.value?.querySelector('[aria-current]')?.scrollIntoView({ block: 'nearest' })), { immediate: true });

const over = ref(0);
function drop(c: Category) {
  over.value = 0;
  const id = takeDragged();
  if (id !== null) moveBookmark(id, c);
}
</script>

<template>
  <nav ref="root" :aria-label="t('카테고리')" class="side overflow-y-auto overscroll-contain border-r border-line bg-bg py-3" :class="folded ? 'px-2' : 'px-2.5'">
    <ul>
      <li v-for="s in tops" :key="s.to">
        <RouterLink :to="s.to" class="item" :aria-current="current === s.to ? 'page' : undefined" :data-tip="folded ? `${s.name} ${s.count}` : undefined" :class="{ 'justify-center px-0!': folded }">
          <component :is="s.icon" class="size-5 flex-none" />
          <span :class="folded ? 'sr-only' : 'min-w-0 flex-1 truncate'">{{ s.name }}</span>
          <span v-if="folded && s.bad && s.count" class="dot absolute top-1 right-1" />
          <span class="count" :class="{ 'sr-only': folded, 'font-bold text-bad': s.bad && s.count }">{{ s.count }}</span>
        </RouterLink>
      </li>
    </ul>
    <h2 class="mx-2.5 mt-3 mb-1 border-t border-line pt-3 text-sm font-medium text-muted" :class="{ 'h-0 overflow-hidden pt-0!': folded }">{{ t('카테고리') }}</h2>
    <ul ref="list">
      <li
        v-for="{ c, to, count, broken } in rows" :key="c.id" :data-id="c.id" class="row hold relative flex items-center"
        v-on="holdMenu(t('{name} 카테고리 메뉴', { name: c.name }), () => menu(c), !(touch && ordering))"
        @dragover="dragged !== null && ($event.preventDefault(), (over = c.id))" @dragleave="over = 0" @drop.prevent="drop(c)"
      >
        <RouterLink :to="to" draggable="false" class="item min-w-0 flex-1" :aria-current="current === to ? 'page' : undefined" :data-tip="folded || broken ? hint(c.name, count, broken) : undefined" :class="{ 'justify-center px-0!': folded, over: over === c.id }">
          <span aria-hidden="true" class="grid flex-none place-items-center font-bold uppercase" :class="folded ? 'size-7 rounded-lg text-sm' : 'size-5 rounded-md text-[11px]'" :style="{ background: c.color, color: textOn(c.color) }">{{ [...c.name][0] }}</span>
          <span :class="folded ? 'sr-only' : 'min-w-0 flex-1 truncate'">{{ c.name }}</span>
          <span v-if="broken" role="img" :aria-label="t('열리지 않는 사이트 있음')" class="dot" :class="{ 'absolute top-0.5 right-1': folded }" />
          <span class="count" :class="{ 'sr-only': folded }">{{ count }}</span>
        </RouterLink>
        <DragGrip v-if="touch && ordering" class="category-grip" />
        <MoreMenu v-else-if="!folded && !store.offline" :label="t('{name} 카테고리 메뉴', { name: c.name })" :items="() => menu(c)" class="side-more absolute right-0.5 pointer-coarse:hidden" />
      </li>
    </ul>
  </nav>
</template>

<style scoped>
.item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 11px;
  min-height: 38px;
  padding: 0 10px;
  border-radius: 8px;
}
@media (pointer: coarse) {
  .item {
    min-height: 44px;
  }
}
.item:hover {
  background: var(--soft);
}
.item[aria-current] {
  background: var(--accent);
  color: var(--on);
}
.item[aria-current] .count,
.item[aria-current] + .side-more {
  color: var(--on);
}
.item.over {
  outline: 2px solid var(--accent);
  outline-offset: -2px;
}
.item:focus-visible {
  outline-offset: -2px;
}
.item[aria-current]:focus-visible {
  outline-color: var(--on);
  outline-offset: -4px;
}
.count {
  flex: none;
  color: var(--muted);
  font-size: 13px;
}
.dot {
  flex: none;
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: var(--bad);
  box-shadow: 0 0 0 1.5px var(--bg);
}
/* 메뉴 단추가 나올 때 개수를 가린다. */
@media (hover: hover) and (pointer: fine) {
  .row:hover:has(.side-more) .count,
  .row:has(:focus-visible):has(.side-more) .count {
    visibility: hidden;
  }
}
</style>
