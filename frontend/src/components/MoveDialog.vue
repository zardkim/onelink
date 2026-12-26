<script setup lang="ts">
import { Check } from '@lucide/vue';
import { computed, ref } from 'vue';
import { t } from '../i18n';
import type { Bookmark, Category } from '../api';
import { categories, moveBookmark } from '../board';
import { found } from '../hangul';
import { isShut } from '../locks';
import BaseDialog from './BaseDialog.vue';

const props = defineProps<{ bookmark: Bookmark }>();
const emit = defineEmits<{ close: [] }>();
const query = ref('');
const matching = computed(() => categories.value.filter((c) => !isShut(c) && found(c.name, query.value)));

function pick(c: Category) {
  emit('close');
  moveBookmark(props.bookmark.id, c);
}
function first() {
  const only = matching.value.find((c) => c.id !== props.bookmark.category_id);
  if (query.value.trim() && only) pick(only);
}
</script>

<template>
  <BaseDialog :title="t('카테고리 이동')" @close="emit('close')">
    <p class="truncate font-medium">{{ bookmark.title }}</p>
    <input v-if="categories.length > 8" :value="query" type="search" class="input" :aria-label="t('카테고리 찾기')" :placeholder="t('카테고리 찾기')" @input="query = ($event.target as HTMLInputElement).value" @keydown.enter.prevent="$event.isComposing || first()" />
    <ul class="rows max-h-[50dvh] min-h-24 overflow-y-auto rounded-xl border border-line">
      <li v-for="c in matching" :key="c.id">
        <button type="button" class="flex min-h-11 w-full items-center gap-3 px-3.5 text-left" :disabled="c.id === bookmark.category_id" @click="pick(c)">
          <span class="size-3.5 flex-none rounded" :style="{ background: c.color }" />
          <span class="min-w-0 flex-1 truncate">{{ c.name }}</span>
          <span v-if="c.id === bookmark.category_id" class="flex items-center gap-1.5 text-sm"><Check class="size-4" />{{ t('지금 카테고리') }}</span>
        </button>
      </li>
      <li v-if="!matching.length" class="p-4 text-muted">{{ t('맞는 카테고리가 없습니다.') }}</li>
    </ul>
  </BaseDialog>
</template>
