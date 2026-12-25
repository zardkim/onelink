<script setup lang="ts">
import { computed, ref } from 'vue';
import type { Bookmark, Category } from '../api';
import { shift } from '../ordering';
import { useSortable } from '../sortable';
import { STATES } from '../states';
import { change, checkSite } from '../store';
import MoreMenu, { type MenuItem } from './MoreMenu.vue';
import SiteIcon from './SiteIcon.vue';

const props = defineProps<{ category: Category; bookmarks: Bookmark[]; searching: boolean }>();
const emit = defineEmits<{
  editCategory: []; deleteCategory: []; moveCategory: [by: -1 | 1];
  edit: [b: Bookmark]; remove: [b: Bookmark]; order: [categoryId: number, ids: number[]];
}>();

const list = ref<HTMLElement | null>(null);
const open = computed(() => props.searching || !props.category.is_collapsed);
useSortable(list, () => !props.searching, { group: 'bookmarks' }, (target, ids) => emit('order', Number(target.dataset.category), ids));

const categoryMenu: MenuItem[] = [
  { label: '수정', run: () => emit('editCategory') },
  { label: '앞으로 이동', run: () => emit('moveCategory', -1) },
  { label: '뒤로 이동', run: () => emit('moveCategory', 1) },
  { label: '삭제', bad: true, run: () => emit('deleteCategory') },
];

function menu(b: Bookmark): MenuItem[] {
  const move = (by: -1 | 1) => emit('order', props.category.id, shift(props.bookmarks.map((x) => x.id), b.id, by));
  const order = [{ label: '위로 이동', run: () => move(-1) }, { label: '아래로 이동', run: () => move(1) }];
  return [
    { label: '수정', run: () => emit('edit', b) },
    { label: b.is_favorite ? '즐겨찾기에서 빼기' : '즐겨찾기에 추가', run: () => change('PATCH', `/bookmarks/${b.id}`, { is_favorite: !b.is_favorite }) },
    ...(props.searching ? [] : order),
    ...(b.check_enabled ? [{ label: '접속 확인', run: () => checkSite(b) }] : []),
    { label: b.check_enabled ? '접속 확인에서 제외' : '접속 확인에 포함', run: () => change('PATCH', `/bookmarks/${b.id}`, { check_enabled: !b.check_enabled }) },
    { label: '삭제', bad: true, run: () => emit('remove', b) },
  ];
}
</script>

<template>
  <section :data-id="category.id" class="break-inside-avoid pb-2 md:pb-8">
    <div class="row flex items-center rounded-lg md:-ml-1.5 md:pl-1.5">
      <h2 class="handle flex min-w-0 flex-1 items-center gap-2.5 text-[17px] md:min-h-[38px] md:cursor-grab">
        <span aria-hidden="true" class="h-[18px] w-1 flex-none rounded-xs" :style="{ background: category.color }" />
        <span class="hidden truncate md:block">{{ category.name }}</span>
        <button type="button" class="flex min-h-12 min-w-0 flex-1 items-center gap-2 text-left md:hidden" :aria-expanded="open" @click="change('PATCH', `/categories/${category.id}`, { is_collapsed: !category.is_collapsed })">
          <span class="truncate">{{ category.name }}</span>
          <span class="ml-auto flex-none text-sm font-medium text-muted">{{ open ? '접기' : `${bookmarks.length}개` }}</span>
        </button>
      </h2>
      <MoreMenu :label="`${category.name} 카테고리 메뉴`" :items="categoryMenu" />
    </div>
    <ul ref="list" :data-category="category.id" class="min-h-3 md:block" :class="{ hidden: !open }">
      <li v-for="b in bookmarks" :key="b.id" :data-id="b.id" class="row flex items-center rounded-lg hover:bg-soft md:-ml-1.5 md:pl-1.5">
        <a :href="b.url" target="_blank" rel="noopener noreferrer" draggable="false" :title="b.reason ? `${b.title}\n${b.reason}` : b.title" class="flex min-h-[46px] min-w-0 flex-1 items-center gap-2.5 md:min-h-[38px]">
          <SiteIcon :bookmark="b" :size="20" />
          <span class="truncate">{{ b.title }}</span>
          <span v-if="STATES[b.state]" class="ml-auto flex-none text-[13px] font-medium" :class="STATES[b.state]!.color">{{ STATES[b.state]!.label }}</span>
        </a>
        <MoreMenu :label="`${b.title} 메뉴`" :items="menu(b)" />
      </li>
    </ul>
  </section>
</template>
