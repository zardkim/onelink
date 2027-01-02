<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { Check, Unplug } from '@lucide/vue';
import { api, type WebSearchSettings } from '../api';
import { t } from '../i18n';
import { loadBoard, notify } from '../store';
import { toast } from '../toast';
import SettingsSection from './SettingsSection.vue';

/** 관리자가 쓰던 SearXNG를 연결한다. 모든 사용자의 검색창에 쓰인다. */
const now = ref<WebSearchSettings | null>(null);
const url = ref('');
const busy = ref(false);
const wrong = ref('');
const NAMES = { google: t('구글'), naver: t('네이버') };
onMounted(async () => {
  try {
    now.value = await api<WebSearchSettings>('GET', '/admin/web-search');
    url.value = now.value.url;
  } catch (error) {
    notify(error);
  }
});
async function save(to: string) {
  if (busy.value) return;
  busy.value = true;
  wrong.value = '';
  try {
    now.value = await api<WebSearchSettings>('PUT', '/admin/web-search', { url: to }, 25_000);
    url.value = now.value.url;
    toast(now.value.url ? t('SearXNG를 연결했습니다.') : t('SearXNG 연결을 해제했습니다.'));
    loadBoard(0).catch(() => {});
  } catch (error) {
    wrong.value = (error as Error).message;
  }
  busy.value = false;
}
</script>

<template>
  <SettingsSection v-if="now" :title="t('웹 검색 연결')" :text="t('쓰고 있는 SearXNG를 연결하면 구글과 네이버의 검색 결과가 검색창 아래에 나뉘어 나옵니다. 모든 사용자에게 적용됩니다.')">
    <form class="flex flex-col gap-3.5" @submit.prevent="save(url.trim())">
      <label class="field">{{ t('SearXNG 주소') }}<input v-model="url" type="text" inputmode="url" class="input" required maxlength="300" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="https://search.example.com" /></label>
      <p v-if="wrong" role="alert" class="font-medium text-warn">{{ wrong }}</p>
      <ul v-else-if="now.engines.length" role="status" class="flex flex-col gap-1">
        <li v-for="e in now.engines" :key="e.engine" :class="{ 'text-warn': e.error }"><b>{{ NAMES[e.engine] }}</b> · {{ e.error || t('정상 (결과 {count}개)', { count: e.count }) }}</li>
      </ul>
      <div class="flex flex-wrap gap-2">
        <button class="btn btn-main" :disabled="busy || !url.trim()"><Check />{{ busy ? t('확인 중') : t('확인하고 저장') }}</button>
        <button v-if="now.url" type="button" class="btn" :disabled="busy" @click="save('')"><Unplug />{{ t('연결 해제') }}</button>
      </div>
    </form>
    <p class="text-muted">{{ t('SearXNG의 settings.yml에서 search.formats에 json을 넣어야 합니다. OneLink와 같은 장비에서 실행 중이면 localhost 대신 host.docker.internal을 적으세요.') }}</p>
    <p class="text-muted">{{ t('찾는 말은 검색창에서 웹 찾기를 누를 때만 SearXNG로 보냅니다. 연결하지 않으면 구글과 네이버를 새 탭에서 엽니다.') }}</p>
  </SettingsSection>
</template>
