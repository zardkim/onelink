<script setup lang="ts">
import { ref, watchEffect } from 'vue';
import { t } from '../i18n';

/** 새 비밀번호를 두 번 받는다. 서로 다르면 저장되지 않는다. */
defineProps<{ label: string; hint: string }>();
const password = defineModel<string>({ required: true });
const again = ref('');
const box = ref<HTMLInputElement | null>(null);
watchEffect(() => box.value?.setCustomValidity(again.value === password.value ? '' : t('비밀번호가 서로 다릅니다.')));
</script>

<template>
  <label class="field">{{ label }}<input v-model="password" type="password" class="input" required minlength="10" maxlength="128" autocomplete="new-password" /><span class="hint">{{ hint }}</span></label>
  <label class="field">{{ t('비밀번호 확인') }}<input ref="box" v-model="again" type="password" class="input" required maxlength="128" autocomplete="new-password" :aria-invalid="!!again && again !== password" /><span v-if="again && again !== password" class="text-sm font-medium text-bad">{{ t('비밀번호가 서로 다릅니다.') }}</span></label>
</template>
