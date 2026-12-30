<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { ExternalLink } from '@lucide/vue';
import { api, type About } from '../api';
import { appName, appOf, deviceName, openWeb, publicPart, unopened } from '../appLink';
import { t } from '../i18n';
import { issueLink } from '../project';
import BaseDialog from './BaseDialog.vue';

/** 앱이 열렸는데도 이 화면이 가려지지 않는 기기에서 되풀이해 묻지 않도록, 닫은 앱은 다시 묻지 않는다. */
const quiet = new Set<string>();
const at = ref<{ url: string; web: string } | null>(null);
const name = ref('');
const version = ref('');
watch(unopened, (now) => {
  if (now && quiet.has(now.url)) return;
  at.value = now;
  if (!now) return;
  const app = appOf(now.url);
  name.value = app ? appName(app) : '';
  if (!version.value) api<About>('GET', '/about').then((a) => (version.value = a.version)).catch(() => {});
});
const address = computed(() => (at.value ? publicPart(at.value.url) : ''));
function close() {
  quiet.add(at.value!.url);
  at.value = null;
}
function web() {
  openWeb(at.value!.web, t('웹으로 여는 중'));
  close();
}
/** 링크가 GitHub의 글쓰기 화면을 연다. 관리자도 볼 수 있게 서버에 남기며, 남기지 못해도 GitHub에는 알릴 수 있다. */
function report() {
  api('POST', '/app-reports', { address: at.value!.url, name: name.value, device: deviceName() }).catch(() => {});
  setTimeout(close); // 링크가 열린 뒤에 없앤다
}
</script>

<template>
  <BaseDialog v-if="at" :title="t('앱이 열리지 않았나요?')" @close="close">
    <p>{{ t('앱이 설치되어 있는데도 주소가 맞지 않는다고 나오면 알려 주세요. 앱 목록을 고치는 데 씁니다.') }}</p>
    <label class="field">{{ t('앱 이름') }}<input v-model="name" class="input" maxlength="60" autocomplete="off" /><span class="hint">{{ t('내용이 채워진 GitHub 글쓰기 화면이 열립니다. 로그인하고 올리면 됩니다. 앱 이름, {address}, 기기 종류, OneLink 버전만 들어가고 북마크의 주소는 들어가지 않습니다.', { address }) }}</span></label>
    <div class="flex flex-wrap justify-end gap-2 max-sm:*:flex-1">
      <button type="button" class="btn" @click="close">{{ t('닫기') }}</button>
      <button v-if="at.web" type="button" class="btn" @click="web">{{ t('웹으로 열기') }}</button>
      <a :href="issueLink(name.trim(), address, deviceName(), version)" target="_blank" rel="noopener noreferrer" class="btn btn-main max-sm:basis-full" @click="report"><ExternalLink />{{ t('GitHub에 알리기') }}</a>
    </div>
  </BaseDialog>
</template>
