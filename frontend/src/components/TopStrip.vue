<script setup lang="ts">
import { computed } from 'vue';
import { ChartNoAxesColumn, Clock, Star } from '@lucide/vue';
import { t } from '../i18n';
import type { Bookmark } from '../api';
import { favorites, frequent, recent } from '../board';
import { holdMenu, type MenuItem } from '../menu';
import SiteIcon from './SiteIcon.vue';
import StateBadge from './StateBadge.vue';

defineProps<{ menu: (b: Bookmark) => MenuItem[] }>();

// 화면 너비에 들어가는 만큼만 보인다. 휴대폰에서는 옆으로 밀어 본다.
const FREQUENT = ['', '', '', 'md:max-lg:hidden', 'md:max-xl:hidden', 'max-xl:hidden', 'max-2xl:hidden', 'max-[1800px]:hidden'];
const RECENT = ['', '', 'md:max-lg:hidden', 'md:max-xl:hidden', 'md:max-2xl:hidden', 'md:max-[1800px]:hidden'];
/** 방문 기록이 없거나 껐으면 즐겨찾기를 모두 보여 준다. */
const groups = computed(() => (recent.value.length
  ? [
      { name: t('자주 찾는'), icon: ChartNoAxesColumn, rows: frequent.value, hide: FREQUENT },
      { name: t('최근 방문'), icon: Clock, rows: recent.value, hide: RECENT },
    ]
  : [{ name: t('즐겨찾기'), icon: Star, rows: favorites.value, hide: [] as string[] }]
).filter((g) => g.rows.length));
</script>

<template>
  <div v-if="groups.length" class="flex flex-none gap-x-1 overflow-x-auto border-b border-line bg-bg px-3 py-1.5 md:px-5">
    <nav v-for="(g, n) in groups" :key="g.name" :aria-label="g.name" class="flex gap-x-1" :class="[g.hide.length ? 'max-md:flex-none md:min-w-0' : 'flex-none', { 'border-line md:ml-2 md:border-l md:pl-3': n }]">
      <span aria-hidden="true" class="flex flex-none items-center text-muted max-md:w-[62px] max-md:flex-col max-md:justify-center max-md:gap-1.5 max-md:text-xs md:gap-1.5 md:px-2 md:text-sm"><component :is="g.icon" class="size-4 max-md:size-5" />{{ g.name }}</span>
      <a
        v-for="(b, i) in g.rows" :key="b.id" :href="b.url" :data-visit="b.id" target="_blank" rel="noopener noreferrer" draggable="false" :title="b.title"
        class="hold flex items-center rounded-[10px] font-medium hover:bg-soft max-md:w-[76px] max-md:flex-none max-md:flex-col max-md:gap-1.5 max-md:p-1 max-md:text-[13px] md:min-h-11 md:max-w-52 md:gap-2.5 md:pr-3 md:pl-2.5"
        :class="[g.hide[i], g.hide.length ? 'md:min-w-0' : 'flex-none']"
        v-on="holdMenu(t('{name} 메뉴', { name: b.title }), () => menu(b))"
      >
        <span class="relative flex-none"><SiteIcon :bookmark="b" :size="26" /><StateBadge :bookmark="b" class="absolute -top-2 -right-2.5 scale-75 ring-2 ring-bg" /></span>
        <span class="max-w-full truncate">{{ b.title }}</span>
      </a>
    </nav>
  </div>
</template>
