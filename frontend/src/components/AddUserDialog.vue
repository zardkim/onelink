<script setup lang="ts">
import { ref } from 'vue';
import { api, message } from '../api';
import BaseDialog from './BaseDialog.vue';

const emit = defineEmits<{ close: []; added: [] }>();
const username = ref('');
const password = ref('');
const error = ref('');

async function save() {
  try {
    await api('POST', '/admin/users', { username: username.value, password: password.value });
    emit('added');
    emit('close');
  } catch (e) {
    error.value = message(e);
  }
}
</script>

<template>
  <BaseDialog title="사용자 추가" @close="emit('close')">
    <form class="flex flex-col gap-4" @submit.prevent="save">
      <label class="field">아이디<input v-model="username" class="input" required minlength="2" maxlength="32" autofocus autocomplete="off" autocapitalize="off" /></label>
      <label class="field">처음 쓸 비밀번호<input v-model="password" type="password" class="input" required minlength="10" maxlength="128" autocomplete="new-password" /><span class="hint">10자 이상. 본인이 로그인한 뒤 설정에서 바꿀 수 있습니다.</span></label>
      <p v-if="error" role="alert" class="font-medium text-bad">{{ error }}</p>
      <div class="flex justify-end gap-2 max-sm:*:flex-1">
        <button type="button" class="btn" @click="emit('close')">취소</button>
        <button class="btn btn-main">추가</button>
      </div>
    </form>
  </BaseDialog>
</template>
