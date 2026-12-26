<script setup lang="ts">
import { Download, Upload } from '@lucide/vue';
import { ref } from 'vue';
import { t } from '../i18n';
import { api, download, type ImportResult, type Space } from '../api';
import { notify, store } from '../store';
import { toast } from '../toast';
import SettingsSection from './SettingsSection.vue';

const input = ref<HTMLInputElement | null>(null);
const space = ref<Space>('personal');
const busy = ref(false);
/** 이미 있는 북마크도 파일의 폴더로 옮긴다. */
const move = ref(false);

async function importFile() {
  const file = input.value?.files?.[0];
  if (!file) return;
  busy.value = true;
  try {
    const target = store.me?.work_enabled ? space.value : 'personal';
    const r = await api<ImportResult>('POST', `/import?space=${target}&move=${move.value}`, file);
    const extra = [r.duplicates && t('이미 있는 주소 {count}개', { count: r.duplicates }), r.skipped && t('등록할 수 없는 주소 {count}개', { count: r.skipped })].filter(Boolean);
    toast([(r.added || !r.moved) && t('북마크 {count}개를 가져왔습니다.', { count: r.added }), r.moved && t('이미 있던 북마크 {count}개를 옮겼습니다.', { count: r.moved }), r.removed && t('빈 카테고리 {count}개를 지웠습니다.', { count: r.removed }), extra.length && t('건너뜀: {list}.', { list: extra.join(', ') })].filter(Boolean).join(' '));
  } catch (e) {
    notify(e);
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
    <label class="flex items-start gap-3.5 font-medium">
      <input v-model="move" type="checkbox" class="check mt-0.5" :disabled="busy" />
      <span>{{ t('이미 있는 북마크도 파일의 폴더대로 옮기기') }}
        <span class="block font-normal text-muted">{{ t('카테고리와 순서를 파일에 맞추고, 옮기고 나서 비는 카테고리는 지웁니다. 되돌릴 수 있게 먼저 내 북마크를 내보내 두세요.') }}</span>
      </span>
    </label>
    <div class="flex flex-wrap gap-2">
      <button type="button" class="btn" :disabled="busy" @click="input?.click()"><Upload />{{ busy ? t('가져오는 중') : t('파일 가져오기') }}</button>
      <button type="button" class="btn" @click="exportFile"><Download />{{ t('내 북마크 내보내기') }}</button>
      <input ref="input" type="file" accept=".html,.htm,text/html" class="hidden" :aria-label="t('북마크 HTML 파일')" @change="importFile" />
    </div>
    <p class="text-muted">{{ move ? t('폴더는 카테고리가 됩니다. 폴더에 들어 있지 않은 북마크는 이미 있으면 그대로 둡니다.') : t('폴더는 카테고리가 되고, 이미 있는 주소는 건너뜁니다.') }}</p>
    <p class="text-muted">{{ t('숨긴 카테고리는 내보내는 파일에 들어가지 않습니다.') }}</p>
  </SettingsSection>
</template>
