<script setup lang="ts">
import { Activity, LayoutGrid, List } from '@lucide/vue';
import { t } from '../i18n';
import type { Category } from '../api';
import { checking, prefs, startCheck } from '../board';
import type { MenuItem } from '../menu';
import { store } from '../store';
import MoreMenu from './MoreMenu.vue';

/** 지금 보는 곳의 제목과 단추. scope는 점검할 카테고리(0이면 전체, null이면 점검할 수 없음) */
defineProps<{ title: string; count: number; broken: number; scope: number | null; details: boolean; category?: Category; menu: (c: Category) => MenuItem[] }>();
</script>

<template>
  <div class="flex items-center gap-x-3 gap-y-2">
    <h2 class="min-w-0 truncate text-[22px]">{{ title }}</h2>
    <p class="flex-none text-sm text-muted">{{ t('{count}개', { count }) }}<template v-if="broken"> · <span class="font-semibold text-bad">{{ t('열리지 않음 {count}개', { count: broken }) }}</span></template></p>
    <div class="ml-auto flex flex-none items-center gap-2">
      <template v-if="!store.offline">
        <button v-if="scope !== null" type="button" class="btn min-h-10! bg-bg! px-3.5! text-sm" :disabled="checking?.id === scope" @click="startCheck(scope)"><Activity />{{ checking?.id === scope ? t('{count}개 점검 중', { count: checking.left }) : t('점검') }}</button>
        <RouterLink v-else-if="details" to="/status" class="btn min-h-10! bg-bg! px-3.5! text-sm">{{ t('자세히 보기') }}</RouterLink>
      </template>
      <div role="group" :aria-label="t('보기 방식')" class="flex rounded-[10px] border border-line bg-bg p-[3px]">
        <button v-for="[mode, label, icon] in [['icon', t('아이콘으로 보기'), LayoutGrid], ['list', t('목록으로 보기'), List]] as const" :key="mode" type="button" :aria-label="label" :title="label" :aria-pressed="prefs.mode === mode" class="grid h-8 w-10 place-items-center rounded-[7px] aria-pressed:bg-accent aria-pressed:text-on pointer-coarse:h-9" @click="prefs.mode = mode"><component :is="icon" class="size-[18px]" /></button>
      </div>
      <MoreMenu v-if="category && !store.offline" always :label="t('{name} 카테고리 메뉴', { name: category.name })" :items="() => menu(category!)" class="rounded-[10px] border border-line bg-bg" />
    </div>
  </div>
</template>
