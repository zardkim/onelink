<script setup lang="ts">
import { ref } from 'vue';
import { t } from '../i18n';
import { api, download, message, type ImportResult, type Space } from '../api';
import { notify, store } from '../store';
import SettingsSection from './SettingsSection.vue';

const input = ref<HTMLInputElement | null>(null);
const space = ref<Space>('personal');
const busy = ref(false);
const result = ref('');
const error = ref('');

async function importFile() {
  const file = input.value?.files?.[0];
  if (!file) return;
  busy.value = true;
  result.value = error.value = '';
  try {
    const target = store.me?.work_enabled ? space.value : 'personal';
    const r = await api<ImportResult>('POST', `/import?space=${target}`, file);
    const extra = [r.duplicates && t('이미 있는 주소 {count}개', { count: r.duplicates }), r.skipped && t('등록할 수 없는 주소 {count}개', { count: r.skipped })].filter(Boolean);
    result.value = [t('북마크 {count}개를 가져왔습니다.', { count: r.added }), extra.length && t('건너뜀: {list}.', { list: extra.join(', ') })].filter(Boolean).join(' ');
  } catch (e) {
    error.value = message(e);
  } finally {
    busy.value = false;
    input.value!.value = '';
  }
}

async function exportFile() {
  await download('GET', '/export').catch(notify);
}
</script>

<template>
  <SettingsSection :title="t('가져오기와 내보내기')" :text="t('브라우저의 북마크 관리자에서 내보낸 HTML 파일을 쓸 수 있습니다.')">
    <div v-if="store.me?.work_enabled" role="group" :aria-label="t('가져올 공간')" class="flex flex-wrap items-center gap-2">
      <button type="button" class="chip" :aria-pressed="space === 'personal'" @click="space = 'personal'">{{ t('개인으로 가져오기') }}</button>
      <button type="button" class="chip" :aria-pressed="space === 'work'" @click="space = 'work'">{{ t('업무로 가져오기') }}</button>
    </div>
    <div class="flex flex-wrap gap-2">
      <button type="button" class="btn" :disabled="busy" @click="input?.click()">{{ busy ? t('가져오는 중') : t('파일 가져오기') }}</button>
      <button type="button" class="btn" @click="exportFile">{{ t('내 북마크 내보내기') }}</button>
      <input ref="input" type="file" accept=".html,.htm,text/html" class="hidden" :aria-label="t('북마크 HTML 파일')" @change="importFile" />
    </div>
    <p v-if="result" role="status" class="font-medium">{{ result }}</p>
    <p v-if="error" role="alert" class="font-medium text-bad">{{ error }}</p>
    <p class="text-muted">{{ t('폴더는 카테고리가 되고, 이미 있는 주소는 건너뜁니다.') }}</p>
  </SettingsSection>
</template>
