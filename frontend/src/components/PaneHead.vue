<script setup lang="ts">
import { Activity, ArrowDownWideNarrow, ArrowLeft } from '@lucide/vue';
import { computed } from 'vue';
import { t } from '../i18n';
import type { Category } from '../api';
import { categories, checking, MODES, prefs, SORTS, startCheck } from '../board';
import type { MenuItem } from '../menu';
import { store } from '../store';
import MoreMenu from './MoreMenu.vue';

/** 지금 보는 곳의 제목과 단추. scope는 점검할 카테고리(0이면 전체, null이면 점검할 수 없음) */
const props = defineProps<{ title: string; /** 모든 북마크를 보는 중이 아니면 돌아가는 단추를 둔다 */ back: boolean; count: number; broken: number; scope: number | null; details: boolean; category?: Category; menu: (c: Category) => MenuItem[]; sorts: (c?: Category) => MenuItem[] }>();
/** 전체를 볼 때는 모든 카테고리가 같은 정렬일 때만 그 이름을 보여 준다. */
const sort = computed(() => {
  const used = new Set((props.category ? [props.category] : categories.value).map((c) => c.sort ?? 'manual'));
  const name = used.size === 1 && SORTS.find(([id]) => used.has(id))?.[1];
  return name ? t('정렬: {name}', { name: t(name) }) : t('정렬');
});
</script>

<template>
  <div class="flex items-center gap-x-3 gap-y-2">
    <RouterLink v-if="back" to="/" class="icon-btn -mr-2 -ml-2 size-10! pointer-coarse:size-11!" :aria-label="t('모든 북마크')"><ArrowLeft class="size-5" /></RouterLink>
    <h2 class="min-w-0 truncate text-[22px]">{{ title }}</h2>
    <p class="flex-none text-sm text-muted">{{ t('{count}개', { count }) }}<template v-if="broken"> · <RouterLink to="/broken" class="font-semibold text-bad underline-offset-4 hover:underline pointer-coarse:inline-block pointer-coarse:py-3">{{ t('열리지 않음 {count}개', { count: broken }) }}</RouterLink></template></p>
    <div class="ml-auto flex flex-none items-center gap-2">
      <template v-if="!store.offline">
        <button v-if="scope !== null" type="button" class="btn min-h-10! bg-bg! px-3.5! text-sm" :data-tip="t('사이트가 열리는지 지금 모두 확인합니다.')" :disabled="checking?.id === scope" @click="startCheck(scope)"><Activity /><span class="word">{{ checking?.id === scope ? t('{count}개 점검 중', { count: checking.left }) : t('점검') }}</span></button>
        <RouterLink v-else-if="details" to="/status" class="btn min-h-10! bg-bg! px-3.5! text-sm">{{ t('자세히 보기') }}</RouterLink>
      </template>
      <MoreMenu v-if="scope !== null && !store.offline" always :button="ArrowDownWideNarrow" :label="sort" :items="() => sorts(category)" class="rounded-[10px] border border-line bg-bg" />
      <div role="group" :aria-label="t('보기 방식')" class="flex rounded-[10px] border border-line bg-bg p-[3px]">
        <button v-for="[mode, label, icon] in MODES" :key="mode" type="button" :aria-label="t(label)" :aria-pressed="prefs.mode === mode" class="grid h-8 w-10 max-lg:w-9 place-items-center rounded-[7px] aria-pressed:bg-accent aria-pressed:text-on pointer-coarse:h-9" @click="prefs.mode = mode"><component :is="icon" class="size-[18px]" /></button>
      </div>
      <MoreMenu v-if="category && !store.offline" always :label="t('{name} 카테고리 메뉴', { name: category.name })" :items="() => menu(category!)" class="rounded-[10px] border border-line bg-bg" />
    </div>
  </div>
</template>
