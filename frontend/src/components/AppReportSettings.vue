<script setup lang="ts">
import { ExternalLink, Trash2 } from '@lucide/vue';
import { onMounted, ref } from 'vue';
import { api, type About, type AppReport } from '../api';
import { formatDate, t } from '../i18n';
import { issueLink } from '../project';
import { notify } from '../store';
import SettingsSection from './SettingsSection.vue';

const reports = ref<AppReport[] | null>(null);
const version = ref('');
const call = (method: string, path = '') => api<AppReport[]>(method, `/admin/app-reports${path}`).then((rows) => (reports.value = rows)).catch(notify);
onMounted(() => {
  call('GET');
  api<About>('GET', '/about').then((a) => (version.value = a.version)).catch(() => {});
});
</script>

<template>
  <SettingsSection v-if="reports" :title="t('앱 연결 오류')" :text="t('휴대폰에서 앱이 열리지 않는다고 사용자가 알린 것입니다.')">
    <ul v-if="reports.length" :aria-label="t('앱 연결 오류')" class="rows overflow-hidden rounded-lg border border-line">
      <li v-for="r in reports" :key="r.id" class="flex flex-wrap items-center gap-x-3 gap-y-1 px-4 py-2.5">
        <p class="min-w-0 flex-1 basis-52"><span class="block font-medium wrap-anywhere">{{ r.name || r.address }}</span><span class="block text-sm text-muted wrap-anywhere">{{ [r.name && r.address, r.device, t('{count}번', { count: r.count }), formatDate(r.last_at, { dateStyle: 'medium' })].filter(Boolean).join(', ') }}</span></p>
        <a :href="issueLink(r.name, r.address, r.device, version)" target="_blank" rel="noopener noreferrer" class="btn"><ExternalLink />{{ t('GitHub에 알리기') }}</a>
        <button type="button" class="icon-btn" :aria-label="t('{name} 지우기', { name: r.name || r.address })" :data-tip="t('지우기')" @click="call('DELETE', `/${r.id}`)"><Trash2 class="size-5" /></button>
      </li>
    </ul>
    <p v-else class="text-muted">{{ t('알려 온 오류가 없습니다.') }}</p>
  </SettingsSection>
</template>
