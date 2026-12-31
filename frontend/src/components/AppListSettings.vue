<script setup lang="ts">
import { RefreshCw } from '@lucide/vue';
import { onMounted, ref } from 'vue';
import { api, type AppListStatus } from '../api';
import { formatDate, t } from '../i18n';
import { loadBoard, notify } from '../store';
import { toast } from '../toast';
import SettingsSection from './SettingsSection.vue';

defineProps<{ auto: boolean }>();
const emit = defineEmits<{ auto: [on: boolean] }>();
const list = ref<AppListStatus | null>(null);
const busy = ref(false);
onMounted(() => api<AppListStatus>('GET', '/admin/apps').then((now) => (list.value = now)).catch(notify));

async function check() {
  busy.value = true;
  const before = list.value?.revision;
  try {
    list.value = await api<AppListStatus>('POST', '/admin/apps');
    if (list.value.revision === before) toast(t('지금 목록이 최신입니다.'));
    else {
      toast(t('새 앱 목록으로 바꿨습니다.'));
      await loadBoard(); // 이 화면의 목록도 바꾼다
    }
  } catch (e) {
    notify(e);
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <SettingsSection v-if="list" :title="t('휴대폰 앱 목록')" :text="t('북마크의 휴대폰에서 열기에서 고르는 앱입니다. OneLink를 업데이트하지 않아도 새 목록을 받습니다.')">
    <label class="flex min-h-11 items-center gap-3.5 font-medium"><input type="checkbox" class="check" :checked="auto" @change="emit('auto', ($event.target as HTMLInputElement).checked)" />{{ t('새 목록 자동으로 받기') }}</label>
    <p class="text-muted">{{ auto ? t('하루에 한 번 GitHub의 OneLink 저장소를 확인합니다. 북마크나 사용자 정보는 보내지 않습니다.') : t('지금 확인을 누를 때만 새 목록을 받습니다.') }}</p>
    <p v-if="list.error" class="text-bad">{{ list.error }}</p>
    <div class="flex flex-wrap items-center gap-x-4 gap-y-2">
      <button type="button" class="btn" :disabled="busy" @click="check"><RefreshCw :class="{ 'animate-spin': busy }" />{{ t('지금 확인') }}</button>
      <p class="text-muted">{{ t('앱 {count}개, {date} 목록', { count: list.count, date: formatDate(`${list.updated}T00:00:00`, { dateStyle: 'medium' }) }) }}<template v-if="list.checked_at"><br />{{ t('마지막 확인: {date}', { date: formatDate(list.checked_at, { dateStyle: 'medium', timeStyle: 'short' }) }) }}</template></p>
    </div>
  </SettingsSection>
</template>
