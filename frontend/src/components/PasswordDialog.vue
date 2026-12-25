<script setup lang="ts">
import { ref } from 'vue';
import { t } from '../i18n';
import { api, message, type User } from '../api';
import BaseDialog from './BaseDialog.vue';

/** user가 있으면 관리자가 그 사용자의 비밀번호를 새로 정하고, 없으면 내 비밀번호를 바꾼다. */
const props = defineProps<{ user?: User }>();
const emit = defineEmits<{ close: [] }>();
const current = ref('');
const next = ref('');
const error = ref('');

async function save() {
  try {
    if (props.user) await api('PATCH', `/admin/users/${props.user.id}`, { password: next.value });
    else await api('PUT', '/me/password', { current: current.value, new: next.value });
    emit('close');
  } catch (e) {
    error.value = message(e);
  }
}
</script>

<template>
  <BaseDialog :title="user ? t('{name} 비밀번호 재설정', { name: user.username }) : t('비밀번호 변경')" @close="emit('close')">
    <form class="flex flex-col gap-4" @submit.prevent="save">
      <label v-if="!user" class="field">{{ t('현재 비밀번호') }}<input v-model="current" type="password" class="input" required autofocus autocomplete="current-password" /></label>
      <label class="field">{{ t('새 비밀번호') }}<input v-model="next" type="password" class="input" required minlength="10" maxlength="128" autocomplete="new-password" /><span class="hint">{{ t('10자 이상. 바꾸면 다른 기기는 로그아웃되고 확장 프로그램 연결도 끊어집니다.') }}</span></label>
      <p v-if="error" role="alert" class="font-medium text-bad">{{ error }}</p>
      <div class="flex justify-end gap-2 max-sm:*:flex-1">
        <button type="button" class="btn" @click="emit('close')">{{ t('취소') }}</button>
        <button class="btn btn-main">{{ t('변경') }}</button>
      </div>
    </form>
  </BaseDialog>
</template>
