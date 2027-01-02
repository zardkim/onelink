<script setup lang="ts">
import { Bookmark, ChartColumn, CircleHelp, Eraser, Info, KeyRound, LogOut, Palette, Plug, Puzzle, Server, ShieldCheck, Tags, Trash2, User as UserIcon, UserCheck, UserCog, UserPlus, Users, UserX } from '@lucide/vue';
import { computed, onMounted, ref, watchEffect } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { languages, t } from '../i18n';
import { api, type ServerSettings, type User } from '../api';
import AboutSettings from '../components/AboutSettings.vue';
import AddUserDialog from '../components/AddUserDialog.vue';
import AiSettings from '../components/AiSettings.vue';
import AppListSettings from '../components/AppListSettings.vue';
import AppReportSettings from '../components/AppReportSettings.vue';
import BackupSettings from '../components/BackupSettings.vue';
import ConfirmDialog from '../components/ConfirmDialog.vue';
import InstallSettings from '../components/InstallSettings.vue';
import LayoutSettings from '../components/LayoutSettings.vue';
import MoreMenu from '../components/MoreMenu.vue';
import { holdMenu, type MenuItem } from '../menu';
import PageFrame from '../components/PageFrame.vue';
import PasswordDialog from '../components/PasswordDialog.vue';
import TrashSettings from '../components/TrashSettings.vue';
import DesktopPreview from '../components/DesktopPreview.vue';
import ExtensionSettings from '../components/ExtensionSettings.vue';
import SearchSettings from '../components/SearchSettings.vue';
import SettingsSection from '../components/SettingsSection.vue';
import StatsSettings from '../components/StatsSettings.vue';
import SiteNameSettings from '../components/SiteNameSettings.vue';
import TransferSettings from '../components/TransferSettings.vue';
import { desktops, shape } from '../desk';
import { site } from '../site';
import { logOut, notify, saveMe, store } from '../store';
import { barOf, paint, resolve, themes } from '../themes';
import { toast } from '../toast';
import { tools, type Entry } from '../tools';

const route = useRoute();
const router = useRouter();
const users = ref<User[]>([]);
const server = ref<ServerSettings | null>(null);
const dialog = ref<{ kind: 'password' | 'add' | 'visits' } | { kind: 'reset' | 'remove'; user: User } | null>(null);
const isAdmin = computed(() => store.me?.role === 'admin');

const at = (id: string) => `/settings/${id}`;
const groups = computed((): { name: string; items: Entry[] }[] => [
  { name: '', items: [[at('account'), t('계정'), UserIcon], [at('display'), t('화면과 언어'), Palette], [at('bookmarks'), t('북마크'), Bookmark], [at('search'), t('검색과 태그'), Tags], [at('apps'), t('앱과 확장'), Puzzle], [at('stats'), t('통계'), ChartColumn], [at('about'), t('정보'), Info], ['/help', t('도움말'), CircleHelp]] },
  { name: t('도구'), items: tools() },
  ...(isAdmin.value ? [{ name: t('관리자 설정'), items: [[at('users'), t('사용자'), Users], [at('ai'), t('AI 연결'), Plug], [at('trash'), t('휴지통'), Trash2], [at('server'), t('서버 관리'), Server]] as Entry[] }] : []),
]);
/** 주소에 적힌 항목. 비어 있으면 좁은 화면에는 메뉴만, 넓은 화면에는 첫 항목이 보인다. */
const chosen = computed(() => String(route.params.section ?? ''));
const section = computed(() => chosen.value || 'account');
/** 메뉴에 마우스를 올리면 보이는 설명 */
const TIPS: Record<string, string> = {
  account: t('비밀번호 변경, 로그아웃'), display: t('테마, 색, 바탕화면, 배경, 언어'), bookmarks: t('업무 공간, 자동 분류, 방문 기록, 가져오기와 내보내기'), search: t('웹 검색 연결, 검색 색인과 태그 확인, 재색인'), apps: t('앱으로 설치, 브라우저 확장, 북마크 버튼'),
  stats: t('북마크 수, 카테고리, 추가한 달, 자주 찾는 곳'), about: t('버전, 사용 안내, 라이선스'), help: t('그림으로 보는 사용 방법'),
  users: t('회원가입 허용, 사용자 추가와 중지'), ai: t('자동 분류에 쓸 AI 고르기'), trash: t('삭제한 북마크와 카테고리 되돌리기'), server: t('사이트 이름, 백업과 되돌리기, 상태 자동 확인, 내부망 접속, 휴대폰 앱 목록, 앱 연결 오류'),
};
const title = computed(() => groups.value.flatMap((g) => g.items).find(([to]) => to === at(section.value))?.[1]);
watchEffect(() => {
  if (route.path.startsWith('/settings') && !title.value) router.replace('/settings');
});

const choices = computed(() => [
  { id: 'system', name: t('시스템 설정'), looks: [resolve('light'), resolve('dark')] },
  ...themes.map((theme) => ({ id: theme.id, name: t(theme.name), looks: [theme] })),
]);

async function forgetVisits() {
  try {
    await api('DELETE', '/visits');
    toast(t('방문 기록을 지웠습니다.'));
  } catch (e) {
    notify(e);
  }
}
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

/** 설정을 통째로 보내므로, 앞의 변경이 끝난 뒤에 보내야 서로 덮어쓰지 않는다. */
let sending = Promise.resolve();
const setServer = (changes: Partial<ServerSettings>) => (sending = sending.then(() => putServer(changes)));
async function putServer(changes: Partial<ServerSettings>) {
  const before = server.value!;
  server.value = { ...before, ...changes };
  try {
    server.value = await api<ServerSettings>('PUT', '/admin/settings', server.value);
    site.value = server.value.site_name;
    if (changes.site_name) toast(t('저장했습니다.'));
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
    { label: t('비밀번호 재설정'), icon: KeyRound, run: () => (dialog.value = { kind: 'reset', user }) },
    { label: user.role === 'admin' ? t('일반 사용자로 변경') : t('관리자로 변경'), icon: user.role === 'admin' ? UserCog : ShieldCheck, run: () => changeUser('PATCH', user, { role: user.role === 'admin' ? 'user' : 'admin' }) },
    { label: user.is_active ? t('사용 중지') : t('다시 사용'), icon: user.is_active ? UserX : UserCheck, run: () => changeUser('PATCH', user, { is_active: !user.is_active }) },
    { label: t('삭제'), icon: Trash2, bad: true, run: () => (dialog.value = { kind: 'remove', user }) },
  ];
}

const HOURS = [[1, t('1시간마다')], [6, t('6시간마다')], [24, t('하루에 한 번')], [0, t('끄기')]] as const;
const checked = (e: Event) => (e.target as HTMLInputElement).checked;
</script>

<template>
  <PageFrame settings>
  <main class="mx-auto max-w-[1120px] px-4 pt-6 pb-14 text-base md:px-10 md:pt-8">
    <h1 class="mb-4 text-3xl md:mb-7" :class="{ 'max-md:hidden': chosen, 'sr-only': shape === 'desk' }">{{ t('설정') }}</h1>
    <div class="md:flex md:items-start md:gap-6">
      <nav :aria-label="t('설정')" class="card md:w-[210px] md:flex-none" :class="{ 'max-md:hidden': chosen }">
        <div v-for="g in groups" :key="g.name" class="rows not-first:border-t not-first:border-line">
          <h2 v-if="g.name" class="bg-soft px-4 py-2 text-sm text-muted">{{ g.name }}</h2>
          <RouterLink v-for="[to, name, icon] in g.items" :key="to" :to="to" :data-tip="TIPS[to.split('/').pop()!]" class="flex min-h-12 items-center gap-3 border-l-4 border-l-transparent px-3 font-medium" :class="{ 'md:border-l-accent md:bg-soft md:font-semibold': to === at(section) }" :aria-current="to === at(section) ? 'page' : undefined">
            <component :is="icon" class="size-5 flex-none text-muted" /><span class="flex-1">{{ name }}</span>
            <svg aria-hidden="true" viewBox="0 0 24 24" class="size-5 fill-none stroke-muted stroke-2 md:hidden"><path d="m9 5 7 7-7 7" /></svg>
          </RouterLink>
        </div>
      </nav>
      <div class="min-w-0 flex-1" :class="{ 'max-md:hidden': !chosen }">
        <RouterLink to="/settings" class="flex min-h-11 w-fit items-center gap-1 font-semibold text-accent md:hidden">
          <svg aria-hidden="true" viewBox="0 0 24 24" class="-ml-1.5 size-5 fill-none stroke-current stroke-2"><path d="m15 5-7 7 7 7" /></svg>{{ t('설정') }}
        </RouterLink>
        <h1 class="mt-1 mb-6 text-3xl md:hidden">{{ title }}</h1>
        <div v-if="section === 'account'">
          <SettingsSection :title="t('계정')" :text="t('{name}(으)로 로그인되어 있습니다.', { name: store.me?.username ?? '' })">
            <div class="flex flex-wrap gap-2">
              <button type="button" class="btn" @click="dialog = { kind: 'password' }"><KeyRound />{{ t('비밀번호 변경') }}</button>
              <button type="button" class="btn" @click="logOut().catch(notify)"><LogOut />{{ t('로그아웃') }}</button>
            </div>
          </SettingsSection>
        </div>
        <div v-else-if="section === 'display'">
          <SettingsSection :title="t('테마')" :text="t('바탕화면과 창의 모양입니다. 이 계정으로 로그인한 모든 기기에 적용됩니다.')">
            <div role="group" :aria-label="t('테마')" class="grid grid-cols-[repeat(auto-fill,minmax(200px,1fr))] gap-3">
              <button v-for="d in desktops" :key="d.id" type="button" :aria-pressed="store.me?.desktop === d.id" class="overflow-hidden rounded-xl bg-soft pb-2.5 font-semibold ring-line ring-1 aria-pressed:ring-2 aria-pressed:ring-accent" @click="saveMe({ desktop: d.id }).catch(notify)">
                <DesktopPreview :kind="d.id" />{{ t(d.name) }}
              </button>
            </div>
          </SettingsSection>
          <SettingsSection :title="t('색')" :text="t('이 계정으로 로그인한 모든 기기에 적용됩니다.')">
            <div role="group" :aria-label="t('색')" class="grid grid-cols-[repeat(auto-fill,minmax(130px,1fr))] gap-3">
              <button v-for="c in choices" :key="c.id" type="button" :aria-pressed="store.me?.theme === c.id" class="overflow-hidden rounded-xl bg-soft pb-2.5 font-semibold ring-line ring-1 aria-pressed:ring-2 aria-pressed:ring-accent" @click="saveMe({ theme: c.id }).catch(notify)">
                <span aria-hidden="true" class="mb-2.5 flex h-[84px]">
                  <span v-for="look in c.looks" :key="look.id" class="flex-1" :style="{ background: paint(look.page), color: look.colors.ink }">
                    <span class="block h-4" :style="{ background: barOf(look, store.me!.desktop) }" />
                    <span class="m-2.5 block overflow-hidden rounded-md border border-[#2f6fde]" :style="{ background: look.colors.bg }">
                      <span class="block h-3 bg-[#2f6fde]" /><span class="m-1.5 block h-1.5 rounded-full bg-current opacity-60" /><span class="m-1.5 block h-1.5 w-2/3 rounded-full bg-current opacity-60" />
                    </span>
                  </span>
                </span>
                {{ c.name }}
              </button>
            </div>
          </SettingsSection>
          <LayoutSettings />
          <SettingsSection :title="t('언어')" :text="t('이 계정으로 로그인한 모든 기기에 적용됩니다.')">
            <div role="group" :aria-label="t('언어')" class="flex flex-wrap gap-2">
              <button v-for="l in [{ id: 'system', name: t('브라우저 설정') }, ...languages]" :key="l.id" type="button" class="chip" :aria-pressed="store.me?.language === l.id" @click="saveMe({ language: l.id }).catch(notify)">{{ l.name }}</button>
            </div>
          </SettingsSection>
        </div>
        <div v-else-if="section === 'bookmarks'">
          <SettingsSection :title="t('업무 공간')" :text="t('개인 북마크와 분리된 공간을 하나 더 씁니다.')">
            <label class="flex min-h-11 items-center gap-3.5 font-medium"><input type="checkbox" class="check" :checked="store.me?.work_enabled" @change="saveMe({ work_enabled: checked($event) }).catch(notify)" />{{ t('업무 공간 사용') }}</label>
            <p class="text-muted">{{ store.me?.work_enabled ? t('메인 화면 위쪽에 개인·업무 전환 버튼이 나타납니다.') : t('꺼도 업무 북마크는 지워지지 않고 숨겨집니다.') }}</p>
          </SettingsSection>
          <SettingsSection :title="t('자동 분류')" :text="t('북마크를 추가할 때 카테고리를 골라 줍니다.')">
            <label class="flex min-h-11 items-center gap-3.5 font-medium"><input type="checkbox" class="check" :checked="store.me?.auto_category" @change="saveMe({ auto_category: checked($event) }).catch(notify)" />{{ t('자동 분류 사용') }}</label>
            <p class="text-muted">{{ t('내 북마크와 사이트 종류를 보고 고릅니다. 그래도 정하지 못하면, 관리자가 AI를 켠 경우에만 사이트의 주소, 제목, 설명과 내 카테고리 이름을 관리자가 고른 AI(Claude, ChatGPT, Gemini 또는 로컬 LLM)에 보내 고릅니다. 주소에서 물음표 뒷부분은 빼고 보내며, 내부망 주소는 보내지 않습니다.') }}</p>
          </SettingsSection>
          <SettingsSection :title="t('방문 기록')" :text="t('자주 찾는 곳과 최근 방문한 곳을 화면 아래쪽 Dock에 보여 줍니다.')">
            <label class="flex min-h-11 items-center gap-3.5 font-medium"><input type="checkbox" class="check" :checked="store.me?.track_visits" @change="saveMe({ track_visits: checked($event) }).catch(notify)" />{{ t('방문 기록 사용') }}</label>
            <p class="text-muted">{{ store.me?.track_visits ? t('OneLink에서 연 북마크의 마지막 방문 시각과 자주 찾은 정도만 저장하며, 다른 사용자의 화면에는 나오지 않습니다.') : t('새로 기록하지 않고, Dock에는 즐겨찾기가 나옵니다. 지난 기록은 지울 때까지 남아 있습니다.') }}</p>
            <div><button type="button" class="btn" @click="dialog = { kind: 'visits' }"><Eraser />{{ t('기록 지우기') }}</button></div>
          </SettingsSection>
          <TransferSettings />
        </div>
        <div v-else-if="section === 'apps'">
          <InstallSettings />
          <ExtensionSettings />
        </div>
        <SearchSettings v-else-if="section === 'search'" />
        <StatsSettings v-else-if="section === 'stats'" />
        <AboutSettings v-else-if="section === 'about'" />
        <AiSettings v-else-if="section === 'ai' && isAdmin" />
        <TrashSettings v-else-if="section === 'trash' && isAdmin" />
        <div v-else-if="section === 'users' && server">
          <SettingsSection :title="t('사용자')">
            <div>
              <label class="flex min-h-11 items-center gap-3.5 font-medium"><input type="checkbox" class="check" :checked="server.signup_enabled" @change="setServer({ signup_enabled: checked($event) })" />{{ t('회원가입 허용') }}</label>
              <p class="text-muted">{{ server.signup_enabled ? t('로그인 화면에 회원가입이 나타나고, 가입하면 일반 사용자가 됩니다.') : t('새 가입을 받지 않습니다. 이미 가입한 사용자는 계속 쓸 수 있습니다.') }}</p>
            </div>
            <table class="w-full overflow-hidden rounded-lg border border-line text-left">
              <thead class="border-b border-line bg-soft text-sm text-muted">
                <tr><th scope="col" class="px-4 py-2.5 font-semibold">{{ t('아이디') }}</th><th scope="col" class="px-2 font-semibold">{{ t('권한') }}</th><td /></tr>
              </thead>
              <tbody class="rows">
                <tr v-for="u in users" :key="u.id" class="row pointer-coarse:h-12 pointer-coarse:select-none [-webkit-touch-callout:none]" v-on="holdMenu(t('{name} 메뉴', { name: u.username }), () => menu(u))">
                  <td class="w-full max-w-0 truncate px-4 font-medium" :class="{ 'text-muted': !u.is_active }">{{ u.username }}</td>
                  <td class="px-2 whitespace-nowrap text-muted">{{ u.is_active ? (u.role === 'admin' ? t('관리자') : t('일반 사용자')) : t('중지됨') }}</td>
                  <td class="px-1 py-0.5"><MoreMenu :label="t('{name} 메뉴', { name: u.username })" :items="() => menu(u)" /></td>
                </tr>
              </tbody>
            </table>
            <div><button type="button" class="btn" @click="dialog = { kind: 'add' }"><UserPlus />{{ t('사용자 추가') }}</button></div>
          </SettingsSection>
        </div>
        <div v-else-if="section === 'server' && server">
          <SiteNameSettings :key="server.site_name" :name="server.site_name" @save="setServer({ site_name: $event })" />
          <BackupSettings :server="server" :save="setServer" />
          <SettingsSection :title="t('상태 자동 확인')" :text="t('등록한 사이트에 접속되는지 확인합니다.')">
            <div role="group" :aria-label="t('확인 주기')" class="flex flex-wrap gap-2">
              <button v-for="[hours, name] in HOURS" :key="hours" type="button" class="chip" :aria-pressed="server.check_hours === hours" @click="setServer({ check_hours: hours })">{{ name }}</button>
            </div>
            <p class="text-muted">{{ server.check_hours ? t('모든 사용자의 사이트를 이 주기로 확인합니다.') : t('사용자가 직접 확인할 때만 접속합니다.') }}</p>
          </SettingsSection>
          <SettingsSection :title="t('내부망 접속')">
            <label class="flex min-h-11 items-center gap-3.5 font-medium"><input type="checkbox" class="check" :checked="server.allow_lan" @change="setServer({ allow_lan: checked($event) })" />{{ t('공유기·NAS 같은 내부망 사이트에도 접속') }}</label>
            <p class="text-muted">{{ t('켜면 모든 사용자가 등록한 내부망 주소에 이 서버가 접속해 제목과 아이콘을 가져오고 상태를 확인합니다. 믿을 수 있는 사람만 쓸 때 켜세요.') }}</p>
          </SettingsSection>
          <AppListSettings :auto="server.apps_update" @auto="setServer({ apps_update: $event })" />
          <AppReportSettings />
        </div>
      </div>
    </div>
  </main>
  </PageFrame>

  <PasswordDialog v-if="dialog?.kind === 'password'" @close="dialog = null" />
  <PasswordDialog v-else-if="dialog?.kind === 'reset'" :user="dialog.user" @close="dialog = null" />
  <AddUserDialog v-else-if="dialog?.kind === 'add'" @added="loadUsers().catch(notify)" @close="dialog = null" />
  <ConfirmDialog v-else-if="dialog?.kind === 'visits'" :title="t('방문 기록 지우기')" :text="t('내 북마크의 방문 기록을 모두 지울까요? 북마크는 그대로 남습니다.')" :action="t('지우기')" @confirm="forgetVisits" @close="dialog = null" />
  <ConfirmDialog v-else-if="dialog?.kind === 'remove'" :title="t('사용자 삭제')" :text="t('{name}의 계정과 북마크가 모두 지워지며 되돌릴 수 없습니다.', { name: dialog.user.username })" :action="t('삭제')" @confirm="changeUser('DELETE', dialog.user)" @close="dialog = null" />
</template>
