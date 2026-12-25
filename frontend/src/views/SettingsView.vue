<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import { api, type ServerSettings, type User } from '../api';
import AddUserDialog from '../components/AddUserDialog.vue';
import AiSettings from '../components/AiSettings.vue';
import BackupSettings from '../components/BackupSettings.vue';
import BrandMark from '../components/BrandMark.vue';
import ConfirmDialog from '../components/ConfirmDialog.vue';
import InstallSettings from '../components/InstallSettings.vue';
import MoreMenu, { type MenuItem } from '../components/MoreMenu.vue';
import PasswordDialog from '../components/PasswordDialog.vue';
import ExtensionSettings from '../components/ExtensionSettings.vue';
import SettingsSection from '../components/SettingsSection.vue';
import TransferSettings from '../components/TransferSettings.vue';
import { notify, saveMe, signedOut, store } from '../store';
import { resolve, themes } from '../themes';

const router = useRouter();
const users = ref<User[]>([]);
const server = ref<ServerSettings | null>(null);
const dialog = ref<{ kind: 'password' | 'add' } | { kind: 'reset' | 'remove'; user: User } | null>(null);
const isAdmin = computed(() => store.me?.role === 'admin');

const choices = computed(() => {
  const [light, dark] = [resolve('light').colors, resolve('dark').colors];
  const system = { id: 'system', name: '시스템 설정', bg: `linear-gradient(90deg, ${light.bg} 50%, ${dark.bg} 50%)`, ink: '#7d818b' };
  return [system, ...themes.map((t) => ({ id: t.id, name: t.name, bg: t.colors.bg, ink: t.colors.ink }))];
});

async function loadUsers() {
  users.value = await api<User[]>('GET', '/admin/users');
}
onMounted(async () => {
  if (!isAdmin.value) return;
  try {
    server.value = await api<ServerSettings>('GET', '/admin/settings');
    await loadUsers();
  } catch (e) {
    notify(e);
  }
});

async function setServer(changes: Partial<ServerSettings>) {
  const before = server.value!;
  server.value = { ...before, ...changes };
  try {
    server.value = await api<ServerSettings>('PUT', '/admin/settings', server.value);
  } catch (e) {
    server.value = before;
    notify(e);
  }
}

async function changeUser(method: string, user: User, body?: unknown) {
  try {
    await api(method, `/admin/users/${user.id}`, body);
    await loadUsers();
  } catch (e) {
    notify(e);
  }
}

function menu(user: User): MenuItem[] {
  return [
    { label: '비밀번호 재설정', run: () => (dialog.value = { kind: 'reset', user }) },
    { label: user.role === 'admin' ? '일반 사용자로 변경' : '관리자로 변경', run: () => changeUser('PATCH', user, { role: user.role === 'admin' ? 'user' : 'admin' }) },
    { label: user.is_active ? '사용 중지' : '다시 사용', run: () => changeUser('PATCH', user, { is_active: !user.is_active }) },
    { label: '삭제', bad: true, run: () => (dialog.value = { kind: 'remove', user }) },
  ];
}

async function logOut() {
  try {
    await api('POST', '/auth/logout');
    signedOut();
    await router.replace('/login');
  } catch (e) {
    notify(e);
  }
}
const HOURS = [[1, '1시간마다'], [6, '6시간마다'], [24, '하루에 한 번'], [0, '끄기']] as const;
const checked = (e: Event) => (e.target as HTMLInputElement).checked;
</script>

<template>
  <header class="flex items-center gap-4 border-b border-line px-4 py-3 md:px-10 md:py-4">
    <RouterLink to="/" class="flex min-h-11 items-center"><BrandMark /></RouterLink>
    <RouterLink to="/" class="ml-auto flex min-h-11 items-center font-semibold text-accent">북마크로 돌아가기</RouterLink>
  </header>
  <main class="mx-auto max-w-[920px] px-4 pt-8 pb-14 text-base md:px-6">
    <h1 class="mb-7 text-3xl">설정</h1>

    <SettingsSection title="계정" :text="`${store.me?.username}(으)로 로그인되어 있습니다.`">
      <div class="flex flex-wrap gap-2">
        <button type="button" class="btn" @click="dialog = { kind: 'password' }">비밀번호 변경</button>
        <button type="button" class="btn" @click="logOut">로그아웃</button>
      </div>
    </SettingsSection>

    <SettingsSection title="테마" text="이 계정으로 로그인한 모든 기기에 적용됩니다.">
      <div role="group" aria-label="테마" class="grid grid-cols-[repeat(auto-fill,minmax(130px,1fr))] gap-3">
        <button v-for="t in choices" :key="t.id" type="button" :aria-pressed="store.me?.theme === t.id" class="overflow-hidden rounded-xl bg-soft pb-2.5 font-semibold ring-line ring-1 aria-pressed:ring-2 aria-pressed:ring-accent" @click="saveMe({ theme: t.id }).catch(notify)">
          <span aria-hidden="true" class="mb-2.5 flex h-[84px] gap-2.5 p-4" :style="{ background: t.bg, color: t.ink }">
            <span class="h-[18px] w-1 rounded-xs bg-[#2f6fde]" />
            <span class="flex flex-1 flex-col gap-2 pt-1.5 *:rounded-full *:bg-current"><span class="h-2 w-3/5" /><span class="h-1.5 w-5/6 opacity-40" /><span class="h-1.5 w-2/3 opacity-40" /></span>
          </span>
          {{ t.name }}
        </button>
      </div>
    </SettingsSection>

    <SettingsSection title="업무 공간" text="개인 북마크와 분리된 공간을 하나 더 씁니다.">
      <label class="flex min-h-11 items-center gap-3.5 font-medium"><input type="checkbox" class="check" :checked="store.me?.work_enabled" @change="saveMe({ work_enabled: checked($event) }).catch(notify)" />업무 공간 사용</label>
      <p class="text-muted">{{ store.me?.work_enabled ? '메인 화면 위쪽에 개인·업무 전환 버튼이 나타납니다.' : '꺼도 업무 북마크는 지워지지 않고 숨겨집니다.' }}</p>
    </SettingsSection>

    <SettingsSection title="자동 분류" text="북마크를 추가할 때 카테고리를 골라 줍니다.">
      <label class="flex min-h-11 items-center gap-3.5 font-medium"><input type="checkbox" class="check" :checked="store.me?.auto_category" @change="saveMe({ auto_category: checked($event) }).catch(notify)" />자동 분류 사용</label>
      <p class="text-muted">내 북마크와 사이트 종류를 보고 고릅니다. 그래도 정하지 못하면, 관리자가 AI를 켠 경우에만 사이트의 주소, 제목, 설명과 내 카테고리 이름을 Anthropic의 Claude에 보내 고릅니다. 주소에서 물음표 뒷부분은 빼고 보내며, 내부망 주소는 보내지 않습니다.</p>
    </SettingsSection>
    <SettingsSection title="북마크 정리" text="열리지 않는 사이트와 중복된 북마크를 찾습니다.">
      <div class="flex flex-wrap gap-2">
        <RouterLink to="/status" class="btn">사이트 상태</RouterLink>
        <RouterLink to="/duplicates" class="btn">중복 북마크</RouterLink>
      </div>
    </SettingsSection>
    <InstallSettings />
    <ExtensionSettings />
    <TransferSettings />

    <template v-if="isAdmin && server">
      <SettingsSection title="사용자" text="관리자에게만 보입니다.">
        <div>
          <label class="flex min-h-11 items-center gap-3.5 font-medium"><input type="checkbox" class="check" :checked="server.signup_enabled" @change="setServer({ signup_enabled: checked($event) })" />회원가입 허용</label>
          <p class="text-muted">{{ server.signup_enabled ? '로그인 화면에 회원가입이 나타나고, 가입하면 일반 사용자가 됩니다.' : '새 가입을 받지 않습니다. 이미 가입한 사용자는 계속 쓸 수 있습니다.' }}</p>
        </div>
        <ul>
          <li v-for="u in users" :key="u.id" class="row flex min-h-12 items-center gap-3">
            <span class="min-w-0 flex-1 truncate font-medium" :class="{ 'text-muted': !u.is_active }">{{ u.username }}</span>
            <span class="text-muted">{{ u.is_active ? (u.role === 'admin' ? '관리자' : '사용자') : '사용 중지' }}</span>
            <MoreMenu :label="`${u.username} 메뉴`" :items="menu(u)" />
          </li>
        </ul>
        <div><button type="button" class="btn" @click="dialog = { kind: 'add' }">사용자 추가</button></div>
      </SettingsSection>
      <AiSettings />
      <SettingsSection title="상태 자동 확인" text="관리자에게만 보입니다.">
        <div role="group" aria-label="확인 주기" class="flex flex-wrap gap-2">
          <button v-for="[hours, name] in HOURS" :key="hours" type="button" class="chip" :aria-pressed="server.check_hours === hours" @click="setServer({ check_hours: hours })">{{ name }}</button>
        </div>
        <p class="text-muted">{{ server.check_hours ? '모든 사용자의 사이트를 이 주기로 확인합니다.' : '사용자가 직접 확인할 때만 접속합니다.' }}</p>
      </SettingsSection>
      <BackupSettings />
      <SettingsSection title="내부망 접속" text="관리자에게만 보입니다.">
        <label class="flex min-h-11 items-center gap-3.5 font-medium"><input type="checkbox" class="check" :checked="server.allow_lan" @change="setServer({ allow_lan: checked($event) })" />공유기·NAS 같은 내부망 사이트에도 접속</label>
        <p class="text-muted">켜면 모든 사용자가 등록한 내부망 주소에 이 서버가 접속해 제목과 아이콘을 가져오고 상태를 확인합니다. 믿을 수 있는 사람만 쓸 때 켜세요.</p>
      </SettingsSection>
    </template>
  </main>

  <PasswordDialog v-if="dialog?.kind === 'password'" @close="dialog = null" />
  <PasswordDialog v-else-if="dialog?.kind === 'reset'" :user="dialog.user" @close="dialog = null" />
  <AddUserDialog v-else-if="dialog?.kind === 'add'" @added="loadUsers().catch(notify)" @close="dialog = null" />
  <ConfirmDialog v-else-if="dialog?.kind === 'remove'" title="사용자 삭제" :text="`${dialog.user.username}의 계정과 북마크가 모두 지워지며 되돌릴 수 없습니다.`" action="삭제" @confirm="changeUser('DELETE', dialog.user)" @close="dialog = null" />
</template>
