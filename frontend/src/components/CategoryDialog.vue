<script setup lang="ts">
import { ref } from 'vue';
import { t } from '../i18n';
import { api, message, type Category } from '../api';
import { loadBoard, notify, store } from '../store';
import BaseDialog from './BaseDialog.vue';
import ColorPicker from './ColorPicker.vue';

const props = defineProps<{ category: Category }>();
const emit = defineEmits<{ close: [] }>();
const name = ref(props.category.name);
const color = ref(props.category.color);
const space = ref(props.category.space);
const error = ref('');

async function save() {
  try {
    await api('PATCH', `/categories/${props.category.id}`, { name: name.value, color: color.value, space: space.value });
    emit('close');
    loadBoard().catch(notify);
  } catch (e) {
    error.value = message(e);
  }
}
</script>

<template>
  <BaseDialog :title="t('카테고리 수정')" @close="emit('close')">
    <form class="flex flex-col gap-4" @submit.prevent="save">
      <label class="field">{{ t('이름') }}<input v-model="name" class="input" required maxlength="60" autofocus /></label>
      <ColorPicker v-model="color" />
      <div v-if="store.me?.work_enabled" role="group" :aria-label="t('공간')" class="flex gap-2">
        <button type="button" class="chip" :aria-pressed="space === 'personal'" @click="space = 'personal'">{{ t('개인') }}</button>
        <button type="button" class="chip" :aria-pressed="space === 'work'" @click="space = 'work'">{{ t('업무') }}</button>
      </div>
      <p v-if="error" role="alert" class="font-medium text-bad">{{ error }}</p>
      <div class="flex justify-end gap-2 max-sm:*:flex-1">
        <button type="button" class="btn" @click="emit('close')">{{ t('취소') }}</button>
        <button class="btn btn-main">{{ t('저장') }}</button>
      </div>
    </form>
  </BaseDialog>
</template>
