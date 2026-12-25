<script setup lang="ts">
import { Activity, ArrowDown, ArrowLeft, ArrowRight, ArrowUp, Eye, EyeOff, GripVertical, Pencil, Star, StarOff, Trash2 } from '@lucide/vue';
import { computed, ref } from 'vue';
import { textOn } from '../color';
import { t } from '../i18n';
import type { Bookmark, Category } from '../api';
import { shift } from '../ordering';
import { touch, useSortable } from '../sortable';
import { STATES } from '../states';
import { change, checkSite, store } from '../store';
import DragGrip from './DragGrip.vue';
import MoreMenu, { type MenuItem } from './MoreMenu.vue';
import SiteIcon from './SiteIcon.vue';

const props = defineProps<{ category: Category; bookmarks: Bookmark[]; searching: boolean; ordering: boolean }>();
const emit = defineEmits<{
  editCategory: []; deleteCategory: []; moveCategory: [by: -1 | 1];
  arrange: []; edit: [b: Bookmark]; remove: [b: Bookmark]; order: [categoryId: number, ids: number[]];
}>();

const list = ref<HTMLElement | null>(null);
const open = computed(() => props.searching || !props.category.is_collapsed);
useSortable(list, () => props.ordering, { group: 'bookmarks', touchHandle: '.grip' }, (target, ids) => emit('order', Number(target.dataset.category), ids));

/** 접기는 서버에 닿지 않아도 되어야 저장된 목록을 볼 수 있다. */
function toggle() {
  const is_collapsed = !props.category.is_collapsed;
  props.category.is_collapsed = is_collapsed;
  if (!store.offline) change('PATCH', `/categories/${props.category.id}`, { is_collapsed });
}
const arrange = touch ? [{ label: t('순서 편집'), icon: GripVertical, run: () => emit('arrange') }] : [];

const categoryMenu: MenuItem[] = [
  { label: t('수정'), icon: Pencil, run: () => emit('editCategory') },
  { label: t('앞으로 이동'), icon: ArrowLeft, run: () => emit('moveCategory', -1) },
  { label: t('뒤로 이동'), icon: ArrowRight, run: () => emit('moveCategory', 1) },
  ...arrange,
  { label: t('삭제'), icon: Trash2, bad: true, run: () => emit('deleteCategory') },
];

function menu(b: Bookmark): MenuItem[] {
  const move = (by: -1 | 1) => emit('order', props.category.id, shift(props.bookmarks.map((x) => x.id), b.id, by));
  const order = [{ label: t('위로 이동'), icon: ArrowUp, run: () => move(-1) }, { label: t('아래로 이동'), icon: ArrowDown, run: () => move(1) }, ...arrange];
  return [
    { label: t('수정'), icon: Pencil, run: () => emit('edit', b) },
    { label: b.is_favorite ? t('즐겨찾기에서 빼기') : t('즐겨찾기에 추가'), icon: b.is_favorite ? StarOff : Star, run: () => change('PATCH', `/bookmarks/${b.id}`, { is_favorite: !b.is_favorite }) },
    ...(props.searching ? [] : order),
    ...(b.check_enabled ? [{ label: t('접속 확인'), icon: Activity, run: () => checkSite(b) }] : []),
    { label: b.check_enabled ? t('접속 확인에서 제외') : t('접속 확인에 포함'), icon: b.check_enabled ? EyeOff : Eye, run: () => change('PATCH', `/bookmarks/${b.id}`, { check_enabled: !b.check_enabled }) },
    { label: t('삭제'), icon: Trash2, bad: true, run: () => emit('remove', b) },
  ];
}
</script>

<template>
  <section :data-id="category.id" class="card cat mb-3 break-inside-avoid md:mb-4" :style="{ '--cat': category.color, '--cat-ink': textOn(category.color) }">
    <div class="row cat-head flex items-center pl-4 pr-1">
      <h2 class="handle flex min-w-0 flex-1 items-center gap-2.5 text-[17px] md:min-h-11 md:cursor-grab">
        <span class="hidden truncate md:block">{{ category.name }}</span>
        <span aria-hidden="true" class="ml-auto hidden flex-none text-sm font-medium md:block">{{ bookmarks.length }}</span>
        <button type="button" class="flex min-h-12 min-w-0 flex-1 items-center gap-2 text-left md:hidden" :aria-expanded="open" @click="toggle">
          <span class="truncate">{{ category.name }}</span>
          <span class="ml-auto flex-none text-sm font-medium text-muted">{{ open ? t('접기') : t('{count}개', { count: bookmarks.length }) }}</span>
        </button>
      </h2>
      <DragGrip v-if="touch && ordering" class="category-grip" />
      <MoreMenu v-else-if="!store.offline" :label="t('{name} 카테고리 메뉴', { name: category.name })" :items="categoryMenu" />
    </div>
    <ul ref="list" :data-category="category.id" class="rows min-h-11 md:block" :class="{ hidden: !open }">
      <li v-for="b in bookmarks" :key="b.id" :data-id="b.id" class="row flex items-center pr-1 pl-4">
        <a :href="b.url" target="_blank" rel="noopener noreferrer" draggable="false" :title="b.reason ? `${b.title}\n${b.reason}` : b.title" class="flex min-h-[46px] min-w-0 flex-1 items-center gap-2.5 md:min-h-[42px] pointer-coarse:min-h-[46px]" :class="{ 'pointer-events-none': touch && ordering }">
          <SiteIcon :bookmark="b" :size="20" />
          <span class="truncate">{{ b.title }}</span>
          <span v-if="STATES[b.state]" class="ml-auto flex-none text-[13px] font-medium" :class="STATES[b.state]!.color">{{ t(STATES[b.state]!.label) }}</span>
        </a>
        <DragGrip v-if="touch && ordering" class="grip" />
        <MoreMenu v-else-if="!store.offline" :label="t('{name} 메뉴', { name: b.title })" :items="menu(b)" />
      </li>
    </ul>
  </section>
</template>
