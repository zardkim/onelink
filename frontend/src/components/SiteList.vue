<script setup lang="ts">
import { computed, ref } from 'vue';
import { ChevronDown, TriangleAlert } from '@lucide/vue';
import { t } from '../i18n';
import type { Bookmark, Category } from '../api';
import { brokenOpen, isBroken, isManual, orderBookmarks, type Mode } from '../board';
import type { MenuItem } from '../menu';
import { shift } from '../ordering';
import { touch, useSortable } from '../sortable';
import SiteRow from './SiteRow.vue';

/**
 * category가 없으면 여러 카테고리에서 모은 목록이라 순서를 바꿀 수 없고, 대신 카테고리 이름을 보여 준다.
 * whole은 열리지 않는 사이트를 아래에 따로 모으지 않는다.
 */
const props = defineProps<{
  mode: Mode; bookmarks: Bookmark[]; category?: Category; ordering: boolean; names?: Map<number, string>; whole?: boolean;
  /** 열리지 않는 사이트를 펼쳤는지 기억할 자리. 카테고리 id, 여럿을 모은 목록은 0 */
  place: number;
  menu: (b: Bookmark, move?: (by: -1 | 1) => void) => MenuItem[];
}>();

const good = computed(() => (props.whole ? props.bookmarks : props.bookmarks.filter((b) => !isBroken(b))));
const bad = computed(() => (props.whole ? [] : props.bookmarks.filter(isBroken)));
const manual = computed(() => !!props.category && isManual(props.category));

const open = computed(() => brokenOpen.has(props.place));
const flip = () => (open.value ? brokenOpen.delete(props.place) : brokenOpen.add(props.place));

const list = ref<HTMLElement | null>(null);
const badList = ref<HTMLElement | null>(null);
const enabled = () => props.ordering && !!props.category;
const drop = (target: HTMLElement, ids: number[]) => orderBookmarks(Number(target.dataset.category), ids);
useSortable(list, enabled, { group: 'bookmarks', touchHandle: '.grip', sorting: () => manual.value }, drop);
useSortable(badList, enabled, { group: 'bookmarks', touchHandle: '.grip', sorting: () => false, closed: true }, drop);

const still = computed(() => touch && props.ordering);
const items = (b: Bookmark, movable: boolean) => () =>
  props.menu(b, movable && manual.value ? (by) => orderBookmarks(props.category!.id, shift(good.value.map((x) => x.id), b.id, by)) : undefined);
const shape = computed(() => ({
  icon: 'grid grid-cols-[repeat(auto-fill,minmax(84px,1fr))] content-start gap-x-1 gap-y-5 md:grid-cols-[repeat(auto-fill,minmax(112px,1fr))]',
  list: 'rows', card: 'grid grid-cols-[repeat(auto-fill,minmax(210px,1fr))] content-start gap-3',
})[props.mode]);
const row = (b: Bookmark) => ({ bookmark: b, mode: props.mode, still: still.value, grip: still.value && !!props.category, name: props.names?.get(b.category_id) });
</script>

<template>
  <div>
    <ul v-show="good.length || category" ref="list" :data-category="category?.id" :class="[shape, bad.length ? 'min-h-2' : mode === 'icon' ? 'min-h-24' : 'min-h-11']">
      <SiteRow v-for="b in good" :key="b.id" v-bind="row(b)" :items="items(b, true)" />
    </ul>
    <section v-if="bad.length" :aria-label="t('열리지 않는 사이트')" class="broken" :class="['mt-4 rounded-xl', mode === 'list' ? 'overflow-clip' : ['px-2 py-1', { 'pb-2': open }]]">
      <h4>
        <button type="button" class="flex w-full items-center gap-2 text-left text-sm font-semibold text-warn" :class="mode === 'list' ? 'min-h-10 px-3' : 'min-h-9 px-2'" :aria-expanded="open" :data-tip="t('마지막 확인에서 장애이거나 페이지가 없던 사이트입니다. 다시 열리면 원래 자리로 돌아갑니다.')" @click="flip">
          <TriangleAlert class="caution-mark size-[18px] flex-none" />{{ t('열리지 않는 사이트') }} {{ bad.length }}<ChevronDown class="size-4 flex-none" :class="{ '-rotate-90': !open }" />
        </button>
      </h4>
      <ul v-if="open" ref="badList" :data-category="category?.id" :class="shape">
        <SiteRow v-for="b in bad" :key="b.id" v-bind="row(b)" :items="items(b, false)" />
      </ul>
    </section>
  </div>
</template>

<style scoped>
.broken {
  background: color-mix(in srgb, var(--warn) 8%, var(--bg));
}
</style>
