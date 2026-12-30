<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { ExternalLink, Send } from '@lucide/vue';
import { api } from '../api';
import { appName, appOf, deviceName, openWeb, publicPart, unopened } from '../appLink';
import { t } from '../i18n';
import { issueLink } from '../project';
import { notify } from '../store';
import { toast } from '../toast';
import BaseDialog from './BaseDialog.vue';

/** 앱이 열렸는데도 이 화면이 가려지지 않는 기기에서 되풀이해 묻지 않도록, 닫은 앱은 다시 묻지 않는다. */
const quiet = new Set<string>();
const at = ref<{ url: string; web: string } | null>(null);
const name = ref('');
const sent = ref(false);
const busy = ref(false);
watch(unopened, (now) => {
  if (now && quiet.has(now.url)) return;
  if (!now && sent.value) return; // 알린 뒤에는 다른 앱에 다녀와도 안내를 남긴다
  at.value = now;
  sent.value = false;
  const app = now && appOf(now.url);
  name.value = app ? appName(app) : '';
});
const address = computed(() => (at.value ? publicPart(at.value.url) : ''));
function close() {
  quiet.add(at.value!.url);
  at.value = null;
  sent.value = false;
}
function web() {
  openWeb(at.value!.web, t('웹으로 여는 중'));
  close();
}
async function report() {
  busy.value = true;
  try {
    const { auto } = await api<{ auto: boolean }>('POST', '/app-reports', { address: at.value!.url, name: name.value, device: deviceName() });
    if (auto) {
      toast(t('알렸습니다. 고맙습니다.'));
      close();
    } else sent.value = true;
  } catch (e) {
    notify(e);
  }
  busy.value = false;
}
</script>

<template>
  <BaseDialog v-if="at" :title="sent ? t('서버에 기록했습니다') : t('앱이 열리지 않았나요?')" @close="close">
    <template v-if="sent">
      <p>{{ t('관리자가 설정에서 볼 수 있습니다. OneLink를 만드는 곳에도 알리면 앱 목록을 고치는 데 도움이 됩니다. GitHub에 로그인해야 합니다.') }}</p>
      <div class="flex flex-wrap justify-end gap-2 max-sm:*:flex-1">
        <button type="button" class="btn" @click="close">{{ t('닫기') }}</button>
        <a :href="issueLink(name, address, deviceName())" target="_blank" rel="noopener noreferrer" class="btn btn-main" @click="close"><ExternalLink />{{ t('GitHub에 알리기') }}</a>
      </div>
    </template>
    <form v-else class="flex flex-col gap-4" @submit.prevent="report">
      <p>{{ t('앱이 설치되어 있는데도 주소가 맞지 않는다고 나오면 알려 주세요. 앱 목록을 고치는 데 씁니다.') }}</p>
      <label class="field">{{ t('앱 이름') }}<input v-model="name" class="input" maxlength="60" autocomplete="off" /><span class="hint">{{ t('보내는 것: 앱 이름, {address}, 기기 종류. 북마크의 주소는 보내지 않습니다.', { address }) }}</span></label>
      <div class="flex flex-wrap justify-end gap-2 max-sm:*:flex-1">
        <button type="button" class="btn" @click="close">{{ t('닫기') }}</button>
        <button v-if="at.web" type="button" class="btn" @click="web"><ExternalLink />{{ t('웹으로 열기') }}</button>
        <button class="btn btn-main max-sm:basis-full" :disabled="busy"><Send />{{ t('오류 알리기') }}</button>
      </div>
    </form>
  </BaseDialog>
</template>
