<script setup lang="ts">
import { ref } from 'vue';
import { t } from '../i18n';
import { api, type Category } from '../api';
import { loadBoard, notify, store } from '../store';
import { toast } from '../toast';
import BaseDialog from './BaseDialog.vue';
import ColorPicker, { suggestColor } from './ColorPicker.vue';
import IconPicker from './IconPicker.vue';

const props = defineProps<{ /** 없으면 새로 만든다 */ category?: Category; /** 아이콘만 바꾼다 */ iconOnly?: boolean }>();
const emit = defineEmits<{ close: [] }>();
const name = ref(props.category?.name ?? '');
const color = ref(props.category?.color ?? suggestColor(store.board!.categories.filter((c) => c.space === store.space).map((c) => c.color)));
const icon = ref(props.category?.icon ?? '');
const space = ref(props.category?.space ?? store.space);
const busy = ref(false);

async function save() {
  if (busy.value) return;
  busy.value = true;
  const body = { name: name.value, color: color.value, icon: icon.value, space: space.value };
  try {
    if (props.category) await api('PATCH', `/categories/${props.category.id}`, body);
    else await api('POST', '/categories', body);
    toast(props.category ? t('저장했습니다.') : t('‘{name}’ 카테고리를 만들었습니다.', { name: name.value.trim() }));
    emit('close');
    loadBoard().catch(notify);
  } catch (e) {
    notify(e);
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <BaseDialog :title="iconOnly ? t('아이콘 바꾸기') : category ? t('카테고리 수정') : t('새 카테고리')" @close="emit('close')">
    <form class="flex flex-col gap-4" @submit.prevent="save">
      <label v-if="!iconOnly" class="field">{{ t('이름') }}<input v-model="name" class="input" required maxlength="60" autofocus /></label>
      <ColorPicker v-model="color" />
      <IconPicker v-model="icon" :name="name" :color="color" />
      <div v-if="!iconOnly && store.me?.work_enabled && !category?.hidden" role="group" :aria-label="t('공간')" class="flex gap-2">
        <button type="button" class="chip" :aria-pressed="space === 'personal'" @click="space = 'personal'">{{ t('개인') }}</button>
        <button type="button" class="chip" :aria-pressed="space === 'work'" @click="space = 'work'">{{ t('업무') }}</button>
      </div>
      <div class="flex justify-end gap-2 max-sm:*:flex-1">
        <button type="button" class="btn" @click="emit('close')">{{ t('취소') }}</button>
        <button class="btn btn-main" :disabled="busy">{{ category ? t('저장') : t('만들기') }}</button>
      </div>
    </form>
  </BaseDialog>
</template>
