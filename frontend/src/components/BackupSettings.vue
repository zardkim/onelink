<script setup lang="ts">
import { DatabaseBackup, Download, RotateCcw, Trash2, Upload } from '@lucide/vue';
import { computed, onMounted, ref } from 'vue';
import { api, download, type BackupFile, type Backups, type ServerSettings } from '../api';
import { formatDate, number, t } from '../i18n';
import { router } from '../router';
import { notify, signedOut } from '../store';
import { toast } from '../toast';
import ConfirmDialog from './ConfirmDialog.vue';
import SettingsSection from './SettingsSection.vue';

const props = defineProps<{ server: ServerSettings; save: (changes: Partial<ServerSettings>) => Promise<void> }>();
const state = ref<Backups | null>(null);
/** 진행 중인 일. 끝날 때까지 다른 단추를 막는다. */
const busy = ref<'' | 'make' | 'get' | 'restore'>('');
const asking = ref<{ kind: 'restore' | 'delete'; file: BackupFile } | { kind: 'upload'; file: File } | null>(null);
const load = async () => (state.value = await api<Backups>('GET', '/admin/backup'));
onMounted(() => load().catch(notify));

const EVERY = [[1, t('매일')], [7, t('매주')], [30, t('매달')], [0, t('끄기')]] as const;
const KINDS: Record<string, string> = { auto: t('자동'), manual: t('직접'), 'before-update': t('업데이트 전'), 'before-restore': t('되돌리기 전') };
/** 2024년 1월 1일은 월요일 */
const DAYS = [...Array(7)].map((_, n) => formatDate(`2024-01-0${n + 1}T12:00:00`, { weekday: 'long' }));
const clock = computed(() => `${String(Math.floor(props.server.backup_minute / 60)).padStart(2, '0')}:${String(props.server.backup_minute % 60).padStart(2, '0')}`);
const time = (at: string) => formatDate(at, { dateStyle: 'long', timeStyle: 'short' });
const size = (bytes: number) => (bytes < 1024 ** 2 ? `${number(Math.max(1, bytes / 1024))}KB` : `${number(bytes / 1024 ** 2, 1)}MB`);

async function plan(changes: Partial<ServerSettings>) {
  await props.save(changes);
  await load().catch(notify);
}
function setTime(event: Event) {
  const [hour, minute] = (event.target as HTMLInputElement).value.split(':').map(Number);
  if (Number.isInteger(hour) && Number.isInteger(minute)) plan({ backup_minute: hour! * 60 + minute! });
}
const setDay = (event: Event) => plan({ backup_day: Number((event.target as HTMLSelectElement).value) });

async function run(what: typeof busy.value, work: () => Promise<unknown>) {
  busy.value = what;
  await work().catch(notify);
  busy.value = '';
}
const make = () => run('make', async () => {
  state.value = await api<Backups>('POST', '/admin/backup');
  toast(t('백업을 만들었습니다.'));
});
const get = (file: BackupFile) => run('get', () => download('GET', `/admin/backup/${file.name}`));
const remove = (file: BackupFile) => run('make', async () => (state.value = await api<Backups>('DELETE', `/admin/backup/${file.name}`)));
const restore = (from: BackupFile | File) => run('restore', async () => {
  if (from instanceof File) await api('POST', '/admin/restore', from);
  else await api('POST', `/admin/backup/${from.name}/restore`);
  // 모두 로그아웃된다. 다시 로그인하면 그때의 화면이 나온다.
  signedOut();
  await router.replace('/login');
  toast(t('백업한 때로 되돌렸습니다. 다시 로그인해 주세요.'));
});
function choose(event: Event) {
  const input = event.target as HTMLInputElement;
  if (input.files?.[0]) asking.value = { kind: 'upload', file: input.files[0] };
  input.value = '';
}
const WARNING = t('지금의 북마크, 사용자, 설정이 모두 백업한 때의 것으로 바뀌고, 모든 사용자가 다시 로그인해야 합니다. 지금 상태는 ‘되돌리기 전’ 백업으로 남깁니다.');
</script>

<template>
  <SettingsSection v-if="state" :title="t('백업과 되돌리기')" :text="t('모든 사용자의 북마크, 폴더의 자리와 아이콘, 창과 보기 방식, 배경 사진, 태그, 설정까지 한 파일에 담습니다.')">
    <p v-if="state.error" role="alert" class="font-medium text-bad">{{ t('마지막 백업이 실패했습니다.') }} {{ state.error }}</p>
    <div class="flex flex-col gap-2.5">
      <h3 class="font-semibold">{{ t('자동 백업') }}</h3>
      <div role="group" :aria-label="t('자동 백업')" class="flex flex-wrap gap-2">
        <button v-for="[every, name] in EVERY" :key="every" type="button" class="chip" :aria-pressed="server.backup_every === every" @click="plan({ backup_every: every, backup_day: every === 30 ? 1 : 0 })">{{ name }}</button>
      </div>
      <div v-if="server.backup_every" class="flex flex-wrap items-end gap-3">
        <label v-if="server.backup_every === 7" class="field">{{ t('요일') }}<select class="input" :value="server.backup_day" @change="setDay"><option v-for="(name, n) in DAYS" :key="n" :value="n">{{ name }}</option></select></label>
        <label v-if="server.backup_every === 30" class="field">{{ t('날짜') }}<select class="input" :value="server.backup_day" @change="setDay"><option v-for="n in 31" :key="n" :value="n">{{ t('{n}일', { n }) }}</option></select></label>
        <label class="field">{{ t('시각') }}<input type="time" class="input" required :value="clock" @change="setTime" /></label>
      </div>
      <p class="text-muted">{{ state.next ? `${t('다음 백업: {time}', { time: time(state.next) })}. ${t('시각은 서버의 시간대({zone})로 정합니다.', { zone: state.zone })}` : t('자동으로 백업하지 않습니다.') }}</p>
    </div>
    <div class="flex flex-col gap-2.5 border-t border-line pt-4">
      <h3 class="font-semibold">{{ t('저장된 백업') }}</h3>
      <ul v-if="state.items.length" :aria-label="t('저장된 백업')" class="rows overflow-hidden rounded-lg border border-line">
        <li v-for="f in state.items" :key="f.name" class="flex flex-wrap items-center gap-x-3 gap-y-1 px-4 py-2.5">
          <p class="min-w-0 flex-1 basis-52"><span class="block font-medium">{{ time(f.at) }}</span><span class="text-sm text-muted">{{ KINDS[f.kind] ?? f.kind }}, {{ size(f.size) }}</span></p>
          <div class="flex items-center gap-1 max-sm:w-full">
            <button type="button" class="btn max-sm:flex-1" :disabled="!!busy" :aria-label="t('{time} 백업으로 되돌리기', { time: time(f.at) })" @click="asking = { kind: 'restore', file: f }"><RotateCcw />{{ t('되돌리기') }}</button>
            <button type="button" class="icon-btn" :disabled="!!busy" :aria-label="t('{time} 백업 내려받기', { time: time(f.at) })" :data-tip="t('내려받기')" @click="get(f)"><Download class="size-5" /></button>
            <button type="button" class="icon-btn" :disabled="!!busy" :aria-label="t('{time} 백업 삭제', { time: time(f.at) })" :data-tip="t('삭제')" @click="asking = { kind: 'delete', file: f }"><Trash2 class="size-5" /></button>
          </div>
        </li>
      </ul>
      <p v-else class="text-muted">{{ t('아직 백업이 없습니다.') }}</p>
      <div class="flex flex-wrap gap-2">
        <button type="button" class="btn btn-main" :disabled="!!busy" @click="make"><DatabaseBackup />{{ busy === 'make' ? t('백업하는 중') : t('지금 백업') }}</button>
        <label class="btn cursor-pointer focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-accent" :class="{ 'pointer-events-none opacity-50': busy }"><Upload />{{ t('파일로 되돌리기') }}<input type="file" class="sr-only" accept=".zip,.db" :disabled="!!busy" @change="choose" /></label>
      </div>
      <p v-if="busy === 'restore'" role="status" class="font-medium">{{ t('되돌리는 중입니다. 화면을 닫지 마세요.') }}</p>
    </div>
    <p class="text-muted">{{ t('최근 3개까지 남고, 새로 만들면 가장 오래된 것부터 지워집니다. 서버와 같은 디스크에 있으므로 가끔 내려받아 다른 곳에도 보관하세요. 파일에는 비밀번호 정보가 들어 있습니다. AI의 API 키는 암호화되어 있어 다른 서버에서 되돌리면 다시 입력해야 합니다.') }}</p>
    <ConfirmDialog v-if="asking?.kind === 'restore'" :title="t('백업으로 되돌리기')" :text="`${time(asking.file.at)} (${KINDS[asking.file.kind] ?? asking.file.kind}). ${WARNING}`" :action="t('되돌리기')" @confirm="restore(asking.file)" @close="asking = null" />
    <ConfirmDialog v-else-if="asking?.kind === 'upload'" :title="t('백업으로 되돌리기')" :text="`${asking.file.name}. ${WARNING}`" :action="t('되돌리기')" @confirm="restore(asking.file)" @close="asking = null" />
    <ConfirmDialog v-else-if="asking?.kind === 'delete'" :title="t('백업 삭제')" :text="t('{time}에 만든 백업을 지울까요? 되돌릴 수 없습니다.', { time: time(asking.file.at) })" :action="t('삭제')" @confirm="remove(asking.file)" @close="asking = null" />
  </SettingsSection>
</template>
