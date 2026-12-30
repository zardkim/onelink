<script setup lang="ts">
import { t } from '../i18n';
import BaseDialog from './BaseDialog.vue';

defineProps<{ title: string; text: string; action: string; /** 지우는 일이 아니다 */ safe?: boolean }>();
const emit = defineEmits<{ close: []; confirm: [] }>();
</script>

<template>
  <BaseDialog :title="title" @close="emit('close')">
    <p class="wrap-anywhere">{{ text }}</p>
    <div class="flex justify-end gap-2 max-sm:*:flex-1">
      <button type="button" class="btn" autofocus @click="emit('close')">{{ t('취소') }}</button>
      <button type="button" :class="['btn', safe ? 'btn-main' : 'btn-bad']" @click="emit('confirm'), emit('close')">{{ action }}</button>
    </div>
  </BaseDialog>
</template>
