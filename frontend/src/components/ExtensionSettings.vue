<script setup lang="ts">
import { BookmarkPlus, Download, Link, Unplug } from '@lucide/vue';
import { onBeforeUnmount, onMounted, ref } from 'vue';
import { formatDate, t } from '../i18n';
import { api, download, type Device } from '../api';
import { notify } from '../store';
import SettingsSection from './SettingsSection.vue';

const devices = ref<Device[]>([]);
const code = ref<{ code: string; minutes: number } | null>(null);
const busy = ref(false);
const hint = ref(false);
const origin = location.origin;
const bookmarklet =
  'javascript:' +
  encodeURIComponent(
    `(()=>{const e=encodeURIComponent;window.open('${origin}/add?url='+e(location.href)+'&title='+e(document.title),'onelink','width=500,height=760')})()`,
  );

const refresh = async () => (devices.value = await api<Device[]>('GET', '/tokens'));
let timer = 0;
onMounted(() => refresh().catch(notify));
onBeforeUnmount(() => clearInterval(timer));

async function getFile() {
  busy.value = true;
  await download('POST', '/extension/download', { server: origin }).catch(notify);
  busy.value = false;
}

async function makeCode() {
  clearInterval(timer);
  try {
    code.value = await api('POST', '/extension/pairing-code');
  } catch (e) {
    return notify(e);
  }
  // 확장에서 연결을 마치면 코드를 감추고 목록에 보여 준다.
  const known = new Set(devices.value.map((d) => d.id));
  const until = Date.now() + code.value!.minutes * 60_000;
  timer = window.setInterval(async () => {
    await refresh().catch(() => {});
    if (Date.now() > until || devices.value.some((d) => !known.has(d.id))) {
      clearInterval(timer);
      code.value = null;
    }
  }, 3000);
}

async function disconnect(device: Device) {
  await api('DELETE', `/tokens/${device.id}`).catch(notify);
  await refresh().catch(notify);
}
const day = (iso: string) => formatDate(iso, { dateStyle: 'medium' });
</script>

<template>
  <SettingsSection :title="t('브라우저 확장')" :text="t('보고 있는 페이지를 클릭 한 번으로 등록합니다. Chrome, Edge 등 크롬 계열 브라우저용입니다.')">
    <div class="flex flex-wrap gap-2">
      <button type="button" class="btn btn-main" :disabled="busy" @click="getFile"><Download />{{ t('확장 프로그램 다운로드') }}</button>
      <button type="button" class="btn" @click="makeCode"><Link />{{ code ? t('새 코드 만들기') : t('연결 코드 만들기') }}</button>
    </div>
    <p v-if="code" role="status" class="flex flex-wrap items-baseline gap-x-3">
      <strong class="text-2xl tracking-[0.08em]">{{ code.code }}</strong>
      <span class="text-muted">{{ t('{minutes}분 동안 한 번만 쓸 수 있습니다', { minutes: code.minutes }) }}</span>
    </p>
    <ol class="flex list-decimal flex-col gap-1 pl-5.5">
      <li>{{ t('내려받은 파일의 압축을 풉니다. 이 폴더는 계속 보관해야 합니다.') }}</li>
      <li>{{ t('주소창에 chrome://extensions(Edge는 edge://extensions)를 입력하고 개발자 모드를 켭니다.') }}</li>
      <li>{{ t('‘압축해제된 확장 프로그램을 로드합니다’를 눌러 폴더를 고릅니다.') }}</li>
      <li>{{ t('확장 아이콘을 누르고 연결 코드를 입력합니다.') }}</li>
    </ol>
    <p class="text-muted">{{ t('새 버전이 나오면 확장 창에 알림이 뜹니다. 알림의 업데이트를 누르면 바뀝니다. 처음 한 번만 압축을 푼 폴더를 고릅니다.') }} {{ t('0.6.0이나 그 전 버전을 쓰고 있다면 이번 한 번만 예전 확장을 지우고 새로 설치해 다시 연결해 주세요.') }}</p>
    <ul v-if="devices.length" :aria-label="t('연결된 브라우저')">
      <li v-for="d in devices" :key="d.id" class="flex min-h-12 items-center gap-3">
        <span class="min-w-0 flex-1 truncate font-medium">{{ d.name }}</span>
        <span class="text-muted max-sm:hidden">{{ t('{date} 사용', { date: day(d.last_used_at ?? d.created_at) }) }}</span>
        <button type="button" class="btn" :aria-label="t('{name} 연결 끊기', { name: d.name })" @click="disconnect(d)"><Unplug />{{ t('연결 끊기') }}</button>
      </li>
    </ul>
  </SettingsSection>
  <SettingsSection :title="t('북마크 버튼')" :text="t('확장을 설치할 수 없는 브라우저에서 씁니다.')">
    <div><a :href="bookmarklet" class="btn cursor-grab" @click.prevent="hint = true"><BookmarkPlus />{{ t('OneLink에 추가') }}</a></div>
    <p :class="hint ? 'font-medium text-warn' : 'text-muted'">{{ t('이 버튼을 브라우저의 북마크바로 끌어다 놓으세요. 등록할 페이지에서 북마크바의 버튼을 누르면 추가 창이 열립니다.') }}</p>
  </SettingsSection>
</template>
