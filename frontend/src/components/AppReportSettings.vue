<script setup lang="ts">
import { ExternalLink, Trash2 } from '@lucide/vue';
import { onMounted, ref } from 'vue';
import { api, type AppReports } from '../api';
import { formatDate, t } from '../i18n';
import { issueLink } from '../project';
import { notify } from '../store';
import { toast } from '../toast';
import SettingsSection from './SettingsSection.vue';

const state = ref<AppReports | null>(null);
const token = ref('');
const busy = ref(false);
async function call(method: string, path = '', body?: unknown) {
  busy.value = true;
  try {
    state.value = await api<AppReports>(method, `/admin/app-reports${path}`, body);
    return true;
  } catch (e) {
    notify(e);
    return false;
  } finally {
    busy.value = false;
  }
}
onMounted(() => call('GET'));
async function save(value: string) {
  if (!(await call('PUT', '/token', { token: value }))) return;
  token.value = '';
  if (!state.value!.error) toast(value ? t('저장했습니다. 이제 자동으로 올립니다.') : t('토큰을 지웠습니다.'));
}
</script>

<template>
  <SettingsSection v-if="state" :title="t('앱 연결 오류')" :text="t('휴대폰에서 앱이 열리지 않는다고 사용자가 알린 것입니다.')">
    <ul v-if="state.items.length" :aria-label="t('앱 연결 오류')" class="rows overflow-hidden rounded-lg border border-line">
      <li v-for="r in state.items" :key="r.id" class="flex flex-wrap items-center gap-x-3 gap-y-1 px-4 py-2.5">
        <p class="min-w-0 flex-1 basis-52"><span class="block font-medium wrap-anywhere">{{ r.name || r.address }}</span><span class="block text-sm text-muted wrap-anywhere">{{ [r.name && r.address, r.device, t('{count}번', { count: r.count }), formatDate(r.last_at, { dateStyle: 'medium' })].filter(Boolean).join(', ') }}</span></p>
        <a :href="r.issue || issueLink(r.name, r.address, r.device)" target="_blank" rel="noopener noreferrer" class="btn"><ExternalLink />{{ r.issue ? t('GitHub에서 보기') : t('GitHub에 알리기') }}</a>
        <button type="button" class="icon-btn" :disabled="busy" :aria-label="t('{name} 지우기', { name: r.name || r.address })" :data-tip="t('지우기')" @click="call('DELETE', `/${r.id}`)"><Trash2 class="size-5" /></button>
      </li>
    </ul>
    <p v-else class="text-muted">{{ t('알려 온 오류가 없습니다.') }}</p>
    <details>
      <summary class="flex min-h-11 w-fit cursor-pointer items-center font-semibold text-accent">{{ state.auto ? t('GitHub에 자동으로 올리는 중') : t('GitHub에 자동으로 올리기') }}</summary>
      <form class="flex flex-col gap-3" @submit.prevent="save(token)">
        <p v-if="state.error" role="alert" class="font-medium text-bad">{{ state.error }}</p>
        <p class="text-muted">{{ t('토큰을 넣으면 새 오류가 zardkim/onelink의 Issues에 바로 올라가고, 누구나 볼 수 있습니다. 이 저장소에 글을 쓸 수 있는 토큰이 필요합니다. GitHub의 Fine-grained token에서 이 저장소만 고르고 Issues 권한을 Read and write로 하세요. 토큰은 암호화해 저장합니다.') }}</p>
        <label class="field">{{ t('GitHub 토큰') }}<input v-model="token" type="password" class="input" required maxlength="300" autocomplete="off" :placeholder="state.auto ? t('저장되어 있음. 바꿀 때만 입력') : 'github_pat_'" /></label>
        <div class="flex flex-wrap gap-2"><button class="btn btn-main" :disabled="busy">{{ t('저장') }}</button><button v-if="state.auto" type="button" class="btn" :disabled="busy" @click="save('')">{{ t('토큰 지우기') }}</button></div>
      </form>
    </details>
  </SettingsSection>
</template>
