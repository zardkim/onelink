<script setup lang="ts">
import { Lock, LockOpen } from '@lucide/vue';
import { computed } from 'vue';
import { t } from '../i18n';
import type { Category } from '../api';
import { askPin, isShut, shut } from '../locks';

/** 히든 카테고리 이름 옆의 자물쇠. 열거나 다시 잠근다. */
const props = defineProps<{ category: Category }>();
const label = computed(() => {
  const { name } = props.category;
  return isShut(props.category) ? t('{name} 열기', { name }) : t('{name} 다시 잠그기', { name });
});
</script>

<template>
  <button type="button" class="grid size-9 flex-none place-items-center rounded-lg hover:bg-black/10 pointer-coarse:size-11" :aria-label="label" @click="isShut(category) ? askPin(category) : shut(category.id)">
    <component :is="isShut(category) ? Lock : LockOpen" class="size-[17px]" :class="{ 'fill-current/25': isShut(category) }" />
  </button>
</template>
