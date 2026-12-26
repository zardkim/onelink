<script setup lang="ts">
import { Lock, LockKeyhole, LockOpen } from '@lucide/vue';
import { computed } from 'vue';
import { t } from '../i18n';
import type { Category } from '../api';
import { isShut, shut } from '../locks';
import { dialog } from '../siteMenu';

/** 카테고리 이름 옆의 자물쇠. 평범한 카테고리는 숨기고, 숨긴 카테고리는 열거나 다시 잠근다. */
const props = defineProps<{ category: Category }>();
const label = computed(() => {
  const { name } = props.category;
  if (!props.category.hidden) return t('{name} 숨기기', { name });
  return isShut(props.category) ? t('{name} 열기', { name }) : t('{name} 다시 잠그기', { name });
});
function press() {
  if (props.category.hidden && props.category.open) return shut(props.category.id);
  dialog.value = { kind: 'pin', category: props.category, start: props.category.hidden ? 'open' : 'set' };
}
</script>

<template>
  <button type="button" class="grid size-9 flex-none place-items-center rounded-lg hover:bg-black/10 pointer-coarse:size-11" :class="{ 'opacity-55 hover:opacity-100 focus-visible:opacity-100': !category.hidden }" :aria-label="label" @click="press">
    <component :is="!category.hidden ? LockKeyhole : isShut(category) ? Lock : LockOpen" class="size-[17px]" :class="{ 'fill-current/25': isShut(category) }" />
  </button>
</template>
