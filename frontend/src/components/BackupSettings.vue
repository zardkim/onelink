<script setup lang="ts">
import { Download } from '@lucide/vue';
import { onMounted, ref } from 'vue';
import { formatDate, t } from '../i18n';
import { api, download } from '../api';
import { notify } from '../store';
import SettingsSection from './SettingsSection.vue';

const status = ref<{ last: string | null; error: string } | null>(null);
const busy = ref(false);
onMounted(async () => {
  status.value = await api<{ last: string | null; error: string }>('GET', '/admin/backup').catch((e) => (notify(e), null));
});
async function backUp() {
  busy.value = true;
  await download('POST', '/admin/backup').catch(notify);
  busy.value = false;
}
const time = (at: string) => formatDate(at, { dateStyle: 'long', timeStyle: 'short' });
</script>

<template>
  <SettingsSection v-if="status" :title="t('백업')" :text="t('모든 사용자의 데이터를 매일 백업합니다.')">
    <p v-if="status.error" class="font-medium text-bad">{{ t('마지막 백업이 실패했습니다.') }} {{ status.error }}</p>
    <p class="font-medium">{{ status.last ? t('마지막 자동 백업: {time}', { time: time(status.last) }) : t('아직 자동 백업이 없습니다.') }}</p>
    <div><button type="button" class="btn" :disabled="busy" @click="backUp"><Download />{{ t('지금 백업해 내려받기') }}</button></div>
    <p class="text-muted">{{ t('자동 백업은 서버의 data/backups 폴더에 최근 7개까지 남습니다. 같은 디스크에 있으므로 가끔 내려받아 다른 곳에도 보관하세요. 파일에는 비밀번호 정보가 들어 있습니다. AI의 API 키는 암호화되어 있어 다른 서버에서 되돌리면 다시 입력해야 합니다. 되돌리는 방법은 사용 안내에 있습니다.') }}</p>
  </SettingsSection>
</template>
