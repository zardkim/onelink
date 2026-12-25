<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { t } from '../i18n';
import { api, message, type AiSettings } from '../api';
import { notify } from '../store';
import SettingsSection from './SettingsSection.vue';

const ai = ref<AiSettings | null>(null);
const key = ref('');
const busy = ref(false);
const error = ref('');

onMounted(async () => {
  ai.value = await api<AiSettings>('GET', '/admin/ai').catch((e) => (notify(e), null));
});

async function save(changes: { enabled?: boolean; model?: string; api_key?: string }) {
  if (busy.value) return;
  busy.value = true;
  error.value = '';
  try {
    ai.value = await api<AiSettings>('PUT', '/admin/ai', { enabled: ai.value!.enabled, model: ai.value!.model, ...changes });
    key.value = '';
  } catch (e) {
    error.value = message(e);
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <SettingsSection v-if="ai" :title="t('AI 분류')" :text="t('관리자에게만 보입니다. 규칙으로 정하지 못한 사이트를 Claude가 분류합니다.')">
    <p class="font-medium">{{ ai.enabled && ai.has_key ? t('AI 분류를 쓰고 있습니다.') : t('AI 분류가 꺼져 있습니다.') }}</p>
    <form v-if="!ai.enabled || !ai.has_key" class="flex flex-col gap-3" @submit.prevent="save({ enabled: true, ...(key && { api_key: key }) })">
      <label class="field">{{ t('Claude API 키') }}<input v-model="key" type="password" class="input" autocomplete="off" :required="!ai.has_key" :placeholder="ai.has_key ? t('저장된 키를 씁니다') : 'sk-ant-'" /></label>
      <div><button class="btn btn-main" :disabled="busy">{{ busy ? t('확인 중') : t('키 확인하고 켜기') }}</button></div>
    </form>
    <div v-else class="flex flex-wrap gap-2">
      <button type="button" class="btn" :disabled="busy" @click="save({ enabled: false })">{{ t('끄기') }}</button>
      <button type="button" class="btn" :disabled="busy" @click="save({ enabled: false, api_key: '' })">{{ t('끄고 키 지우기') }}</button>
    </div>
    <p v-if="error" role="alert" class="font-medium text-bad">{{ error }}</p>
    <p v-else-if="ai.enabled && ai.last_error" class="font-medium text-warn">{{ t('마지막 요청이 실패했습니다.') }} {{ ai.last_error }}</p>
    <div role="group" :aria-label="t('모델')" class="flex flex-wrap gap-2">
      <button v-for="m in ai.models" :key="m.id" type="button" class="chip" :aria-pressed="ai.model === m.id" :disabled="busy" @click="save({ model: m.id })">{{ m.name }}</button>
    </div>
    <p class="text-muted">{{ t('API 키는 Claude Console에서 만들며, 쓴 만큼 그 계정에 요금이 청구됩니다. 가격은 Opus, Sonnet, Haiku 순으로 비쌉니다. 키는 이 서버의 DB와 백업 파일에 저장됩니다.') }}</p>
    <a href="https://platform.claude.com" target="_blank" rel="noopener noreferrer" class="flex min-h-11 w-fit items-center font-semibold text-accent">{{ t('Claude Console 열기') }}</a>
    <p class="text-muted">{{ t('켜면 모든 사용자가 추가하는 사이트의 주소, 제목, 설명과 카테고리 이름이 Anthropic으로 전송될 수 있습니다. 각 사용자는 자기 설정에서 자동 분류를 끌 수 있습니다.') }}</p>
  </SettingsSection>
</template>
