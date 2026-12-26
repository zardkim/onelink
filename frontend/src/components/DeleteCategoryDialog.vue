<script setup lang="ts">
import { computed, ref } from 'vue';
import { t } from '../i18n';
import type { Category } from '../api';
import { isShut } from '../locks';
import { change, store } from '../store';
import BaseDialog from './BaseDialog.vue';

const props = defineProps<{ category: Category }>();
const emit = defineEmits<{ close: [] }>();
const count = computed(() => store.board!.bookmarks.filter((b) => b.category_id === props.category.id).length);
const others = computed(() => store.board!.categories.filter((c) => c.space === props.category.space && c.id !== props.category.id && !isShut(c)));
const target = ref<number | null>(others.value[0]?.id ?? null);

function remove() {
  const move = count.value && target.value ? `?move_to=${target.value}` : '';
  emit('close');
  change('DELETE', `/categories/${props.category.id}${move}`);
}
</script>

<template>
  <BaseDialog :title="t('‘{name}’ 삭제', { name: category.name })" @close="emit('close')">
    <form class="flex flex-col gap-4" @submit.prevent="remove">
      <p v-if="!count">{{ t('비어 있는 카테고리입니다.') }}</p>
      <div v-else role="group" :aria-label="t('북마크 처리')" class="flex flex-col gap-2">
        <p>{{ t('안에 있는 북마크 {count}개를 어떻게 할까요?', { count }) }}</p>
        <div class="flex flex-wrap gap-2">
          <button v-for="c in others" :key="c.id" type="button" class="chip" :aria-pressed="target === c.id" @click="target = c.id">{{ t('{name}(으)로 이동', { name: c.name }) }}</button>
          <button type="button" class="chip" :aria-pressed="target === null" @click="target = null">{{ t('함께 삭제') }}</button>
        </div>
      </div>
      <p v-if="target === null || !count" class="text-muted">{{ t('30일 안에는 관리자가 휴지통에서 되돌릴 수 있습니다.') }}</p>
      <div class="flex justify-end gap-2 max-sm:*:flex-1">
        <button type="button" class="btn" @click="emit('close')">{{ t('취소') }}</button>
        <button class="btn btn-bad">{{ count && target === null ? t('북마크 {count}개도 삭제', { count }) : t('카테고리 삭제') }}</button>
      </div>
    </form>
  </BaseDialog>
</template>
