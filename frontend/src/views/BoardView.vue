<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import {
  Activity, ArrowDown, ArrowLeft, ArrowRight, ArrowUp, Briefcase, ChartNoAxesColumn, ChevronDown, Clock, Copy, ExternalLink, Eye, EyeOff, History, FolderInput, GripVertical, 
  Menu, PanelLeft, Pencil, Plus, Settings, Star, StarOff, Trash2, User, Wrench,
} from '@lucide/vue';
import { t } from '../i18n';
import type { Bookmark, Category, Space } from '../api';
import { bookmarks, byCategory, categories, favorites, frequent, isBroken, orderCategories, prefs, recent, startCheck, stopCheck, visit } from '../board';
import BookmarkDialog from '../components/BookmarkDialog.vue';
import BrandMark from '../components/BrandMark.vue';
import CategoryDialog from '../components/CategoryDialog.vue';
import ConfirmDialog from '../components/ConfirmDialog.vue';
import DeleteCategoryDialog from '../components/DeleteCategoryDialog.vue';
import DockBar from '../components/DockBar.vue';
import MenuBar from '../components/MenuBar.vue';
import MoreMenu from '../components/MoreMenu.vue';
import MoveDialog from '../components/MoveDialog.vue';
import PaneHead from '../components/PaneHead.vue';
import ProfileMark from '../components/ProfileMark.vue';
import ProfilePanel from '../components/ProfilePanel.vue';
import SearchBox from '../components/SearchBox.vue';
import SideBar from '../components/SideBar.vue';
import SiteList from '../components/SiteList.vue';
import SitesPanel from '../components/SitesPanel.vue';
import { copy } from '../copy';
import { backdrop, size } from '../desk';
import type { MenuItem } from '../menu';
import { shift } from '../ordering';
import { touch } from '../sortable';
import { change, checkSite, loadBoard, notify, store } from '../store';
import { toast } from '../toast';
import { tools } from '../tools';

type Dialog =
  | { kind: 'add' }
  | { kind: 'edit' | 'remove' | 'move'; bookmark: Bookmark }
  | { kind: 'category' | 'delete-category'; category: Category };
const dialog = ref<Dialog | null>(null);
const query = ref('');
const arranging = ref(false);
const drawer = ref(false);
const search = ref<InstanceType<typeof SearchBox> | null>(null);
const pane = ref<HTMLElement | null>(null);
const side = ref<InstanceType<typeof SideBar> | null>(null);
const route = useRoute();
const router = useRouter();

/** 지금 보는 곳. 첫 화면('/')에서는 마지막에 본 곳을 연다. */
const current = computed(() => {
  const at = route.path === '/' ? prefs.last[store.space] ?? '/all' : route.path;
  return /^\/(all|favorites|broken)$/.test(at) || categories.value.some((c) => at === `/c/${c.id}`) ? at : '/all';
});
const category = computed(() => categories.value.find((c) => current.value === `/c/${c.id}`));
// 다른 공간의 카테고리 주소로 들어오면 그 공간으로 바꾼다.
watch(() => [route.path, store.board], () => {
  const wanted = store.board?.categories.find((c) => route.path === `/c/${c.id}`);
  if (wanted) store.space = wanted.space;
}, { immediate: true, flush: 'sync' });
watch(() => route.path, () => {
  drawer.value = false;
  query.value = '';
  nextTick(() => (pane.value?.scrollTo(0, 0), scrollTo(0, 0))); // 휴대폰은 화면 전체가 움직인다
});
watch([current, () => !!store.board], () => {
  if (!store.board) return;
  prefs.last[store.space] = current.value;
  // 새 북마크는 보고 있는 카테고리에 먼저 담는다.
  if (category.value) sessionStorage.setItem(`onelink.category.${store.space}`, String(category.value.id));
}, { immediate: true });
/** 주소를 먼저 비워야 지금 카테고리가 새 공간의 '마지막에 본 곳'을 지우지 않는다. */
async function setSpace(space: Space) {
  await router.push('/');
  store.space = space;
}

/** 데스크톱형은 넓은 화면에서 메뉴 막대·창·Dock, 휴대폰에서는 배경과 Dock만 쓴다. 옆으로 눕힌 휴대폰처럼 낮은 화면에는 자리가 없어 기본형으로 보인다. */
const shape = computed(() => (store.me?.layout !== 'desktop' ? 'basic' : size.width < 768 ? 'phone' : size.height < 520 ? 'basic' : 'desk'));

const words = computed(() => query.value.toLowerCase().split(/\s+/).filter(Boolean));
const searching = computed(() => words.value.length > 0);
const names = computed(() => new Map(categories.value.map((c) => [c.id, c.name])));
const broken = computed(() => bookmarks.value.filter(isBroken));
const view = computed((): { title: string; rows: Bookmark[]; empty: string } => {
  if (searching.value) return { title: t('검색 결과'), rows: bookmarks.value.filter((b) => words.value.every((w) => `${b.title} ${b.url}`.toLowerCase().includes(w))), empty: t('검색 결과가 없습니다. 다른 이름이나 주소로 찾아보세요.') };
  if (category.value) return { title: category.value.name, rows: byCategory.value.get(category.value.id)!, empty: t('아직 북마크가 없습니다. 추가하거나 다른 카테고리에서 옮겨 오세요.') };
  if (current.value === '/favorites') return { title: t('즐겨찾기'), rows: favorites.value, empty: t('즐겨찾기가 없습니다. 북마크 메뉴에서 추가할 수 있습니다.') };
  if (current.value === '/broken') return { title: t('열리지 않는 사이트'), rows: broken.value, empty: t('열리지 않는 사이트가 없습니다.') };
  return { title: t('모든 북마크'), rows: bookmarks.value, empty: '' };
});
const everything = computed(() => !searching.value && current.value === '/all');
const brokenHere = computed(() => (current.value === '/broken' && !searching.value ? 0 : view.value.rows.filter(isBroken).length));
const scope = computed(() => (searching.value ? null : category.value ? category.value.id : everything.value ? 0 : null));

const head = computed(() => ({
  title: view.value.title, count: view.value.rows.length, broken: brokenHere.value, scope: scope.value,
  details: current.value === '/broken' && !searching.value, category: searching.value ? undefined : category.value,
}));

const ordering = computed(() => !searching.value && !store.offline && (!touch || arranging.value));
const arrange = (withDrawer: boolean): MenuItem[] => (touch ? [{ label: t('순서 편집'), icon: GripVertical, run: () => ((arranging.value = true), (drawer.value = withDrawer)) }] : []);

const flag = (b: Bookmark, changes: Partial<Bookmark>) => () => change('PATCH', `/bookmarks/${b.id}`, changes);
function bookmarkMenu(b: Bookmark, move?: (by: -1 | 1) => void): MenuItem[] {
  const icons = prefs.mode === 'icon';
  return [
    { label: t('새 탭에서 열기'), icon: ExternalLink, run: () => (visit(b.id), window.open(b.url, '_blank', 'noopener,noreferrer')) },
    { label: t('주소 복사'), icon: Copy, run: () => copy(b.url).then((ok) => (ok ? toast(t('주소를 복사했습니다.')) : toast(t('복사하지 못했습니다.'), 'bad'))) },
    { label: t('수정'), icon: Pencil, run: () => (dialog.value = { kind: 'edit', bookmark: b }) },
    { label: b.is_favorite ? t('즐겨찾기에서 빼기') : t('즐겨찾기에 추가'), icon: b.is_favorite ? StarOff : Star, run: flag(b, { is_favorite: !b.is_favorite }) },
    { label: t('카테고리 이동'), icon: FolderInput, run: () => (dialog.value = { kind: 'move', bookmark: b }) },
    ...(move ? [
      { label: icons ? t('앞으로 이동') : t('위로 이동'), icon: icons ? ArrowLeft : ArrowUp, run: () => move(-1) },
      { label: icons ? t('뒤로 이동') : t('아래로 이동'), icon: icons ? ArrowRight : ArrowDown, run: () => move(1) },
      ...arrange(false),
    ] : []),
    ...(b.check_enabled ? [{ label: t('접속 확인'), icon: Activity, run: () => checkSite(b) }] : []),
    { label: b.check_enabled ? t('접속 확인에서 제외') : t('접속 확인에 포함'), icon: b.check_enabled ? EyeOff : Eye, run: flag(b, { check_enabled: !b.check_enabled }) },
    { label: t('삭제'), icon: Trash2, bad: true, run: () => (dialog.value = { kind: 'remove', bookmark: b }) },
  ];
}
const siteMenu = (b: Bookmark): MenuItem[] => [
  ...bookmarkMenu(b).slice(0, -1),
  ...(store.me?.track_visits && b.last_visited_at ? [{ label: t('방문 기록에서 지우기'), icon: History, run: () => change('DELETE', `/bookmarks/${b.id}/visit`) }] : []),
  ...bookmarkMenu(b).slice(-1),
];
/** 링크를 누르거나 가운데 단추로 열면 기록한다. */
function opened(event: MouseEvent) {
  const link = (event.target as HTMLElement).closest<HTMLElement>('[data-visit]');
  if (link && event.button < 2 && !event.defaultPrevented) visit(Number(link.dataset.visit));
}
function categoryMenu(c: Category): MenuItem[] {
  const move = (by: -1 | 1) => orderCategories(shift(categories.value.map((x) => x.id), c.id, by));
  return [
    { label: t('이 카테고리 점검'), icon: Activity, run: () => startCheck(c.id) },
    { label: t('수정'), icon: Pencil, run: () => (dialog.value = { kind: 'category', category: c }) },
    { label: t('위로 이동'), icon: ArrowUp, run: () => move(-1) },
    { label: t('아래로 이동'), icon: ArrowDown, run: () => move(1) },
    ...arrange(true),
    { label: t('삭제'), icon: Trash2, bad: true, run: () => (dialog.value = { kind: 'delete-category', category: c }) },
  ];
}

/** 접기는 서버에 닿지 않아도 되어야 저장된 목록을 볼 수 있다. */
function toggle(c: Category) {
  c.is_collapsed = !c.is_collapsed;
  if (!store.offline) change('PATCH', `/categories/${c.id}`, { is_collapsed: c.is_collapsed });
}

const toolMenu = () => tools().map(([to, label, icon]) => ({ label, icon, run: () => void router.push(to) }));

function openDrawer() {
  drawer.value = true;
  nextTick(() => (side.value?.$el as HTMLElement | undefined)?.querySelector<HTMLElement>('[aria-current]')?.focus());
}
function shortcut(event: KeyboardEvent) {
  const typing = (event.target as HTMLElement).closest('input, textarea, select, dialog');
  if (event.key === 'Escape') drawer.value = false;
  if (typing) return;
  if (event.key === '/' && !event.ctrlKey && !event.metaKey) {
    event.preventDefault();
    search.value?.focus();
  } else if (event.code === 'KeyB' && (event.ctrlKey || event.metaKey) && !event.shiftKey && !event.altKey) {
    event.preventDefault();
    prefs.folded = !prefs.folded;
  }
}
onMounted(() => {
  addEventListener('keydown', shortcut);
  loadBoard().catch((e) => store.offline || notify(e));
});
onBeforeUnmount(() => {
  removeEventListener('keydown', shortcut);
  stopCheck();
});
</script>

<template>
  <div class="shell" :class="{ isolate: shape !== 'basic' }" @click="opened" @auxclick="opened">
  <div v-if="shape !== 'basic'" aria-hidden="true" class="backdrop" :style="{ backgroundImage: backdrop(store.me) }" />
  <MenuBar v-if="shape === 'desk'" :broken="broken.length" :tools="toolMenu" @space="setSpace" />
  <header v-else :inert="drawer" class="bar flex flex-wrap items-center gap-x-2 gap-y-2.5 px-4 py-3 md:gap-x-3 md:px-6 lg:gap-x-5 lg:px-8" :class="{ glass: shape === 'phone' }">
    <button v-if="categories.length" type="button" class="icon-btn -mx-2 max-md:hidden" :aria-label="prefs.folded ? t('사이드바 펼치기') : t('사이드바 접기')" :aria-expanded="!prefs.folded" :title="`${prefs.folded ? t('사이드바 펼치기') : t('사이드바 접기')} (Ctrl+B)`" @click="prefs.folded = !prefs.folded"><PanelLeft class="size-5" /></button>
    <!-- 좁은 화면에 공간 전환까지 있으면 이름은 감추고 표시만 남긴다. -->
    <h1 :class="{ 'max-lg:[&>span]:gap-0 max-lg:[&>span]:text-[0px]': store.me?.work_enabled }"><BrandMark /></h1>
    <div v-if="store.me?.work_enabled" role="group" :aria-label="t('공간')" class="flex gap-1 rounded-[10px] bg-soft p-[3px]">
      <button v-for="[id, name, icon] in [['personal', t('개인'), User], ['work', t('업무'), Briefcase]] as const" :key="id" type="button" :aria-pressed="store.space === id" class="flex min-h-[38px] items-center gap-1.5 rounded-lg px-2 sm:px-3 lg:px-4 pointer-coarse:min-h-11 text-sm font-semibold aria-pressed:bg-white aria-pressed:text-[#17181c]" @click="setSpace(id)"><component :is="icon" class="size-4 max-lg:hidden" />{{ name }}</button>
    </div>
    <div class="flex items-center gap-2 max-md:order-1 max-md:w-full md:mx-auto md:min-w-[130px] md:max-w-[480px] md:flex-1">
      <button v-if="categories.length" type="button" class="icon-btn relative -ml-2 md:hidden" :aria-label="t('카테고리 열기')" @click="openDrawer"><Menu class="size-6" /><span v-if="broken.length" class="absolute top-1.5 right-1 size-2.5 rounded-full bg-[#ff6b5e] ring-2 ring-white" /></button>
      <SearchBox ref="search" v-model="query" class="h-[46px] flex-1 focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-white" />
    </div>
    <!-- 연결이 끊겨도 자리를 지킨다. 누르면 연결된 뒤에 쓸 수 있다고 안내한다. -->
    <div class="flex items-center gap-2 max-md:-mr-2.5 max-md:ml-auto max-md:gap-0 max-md:*:w-10">
      <button v-if="!store.offline" type="button" class="icon-btn bg-white! text-[#17181c] max-md:hidden" :aria-label="t('추가')" :title="t('추가')" @click="dialog = { kind: 'add' }"><Plus class="size-[22px]" /></button>
      <template v-if="shape === 'basic'">
        <button type="button" class="icon-btn" popovertarget="frequent" aria-haspopup="dialog" :aria-label="t('자주 찾는')" :title="t('자주 찾는')"><ChartNoAxesColumn class="size-5" /></button>
        <button type="button" class="icon-btn" popovertarget="recent" aria-haspopup="dialog" :aria-label="t('최근 방문')" :title="t('최근 방문')"><Clock class="size-5" /></button>
      </template>
      <MoreMenu :label="t('도구')" :icon="Wrench" :items="toolMenu" />
      <RouterLink to="/settings" class="icon-btn" :aria-label="t('설정')" :title="t('설정')">
        <Settings class="size-5" />
      </RouterLink>
      <button type="button" class="icon-btn" popovertarget="profile" aria-haspopup="dialog" :aria-label="t('프로필')" :title="t('프로필')"><ProfileMark /></button>
    </div>
  </header>

  <ProfilePanel />
  <template v-if="shape === 'basic'">
    <SitesPanel id="frequent" :title="t('자주 찾는')" :rows="frequent" :menu="siteMenu" :empty="t('두 번 이상 연 곳과 즐겨찾기가 여기에 나옵니다.')" />
    <SitesPanel id="recent" :title="t('최근 방문')" :rows="recent" :menu="siteMenu" :empty="store.me?.track_visits ? t('북마크를 열면 여기에 나옵니다.') : t('방문 기록이 꺼져 있습니다. 설정의 북마크에서 켤 수 있습니다.')" />
  </template>

  <div :class="{ basic: 'contents', phone: 'window mx-2 mt-2 mb-[calc(84px+env(safe-area-inset-bottom))] min-h-[70dvh]', desk: 'window mx-auto mt-5 mb-4 flex w-[calc(100%-64px)] max-w-[1480px] min-h-0 flex-1 flex-col' }[shape]">
  <div v-if="shape === 'desk'" class="flex flex-none items-center gap-3 border-b border-line bg-bg py-2 pr-3 pl-2">
    <button v-if="categories.length" type="button" class="icon-btn size-10!" :aria-label="prefs.folded ? t('사이드바 펼치기') : t('사이드바 접기')" :aria-expanded="!prefs.folded" :title="`${prefs.folded ? t('사이드바 펼치기') : t('사이드바 접기')} (Ctrl+B)`" @click="prefs.folded = !prefs.folded"><PanelLeft class="size-5" /></button>
    <PaneHead v-if="store.board && categories.length" v-bind="head" :menu="categoryMenu" class="min-w-0 flex-1 [&>p]:max-lg:hidden" />
    <button v-if="!store.offline" type="button" class="btn ml-auto size-10! min-h-0! flex-none bg-bg! p-0!" :aria-label="t('추가')" :title="t('추가')" @click="dialog = { kind: 'add' }"><Plus /></button>
    <SearchBox ref="search" v-model="query" class="h-10 w-60 border border-line focus-within:outline-2 focus-within:outline-accent max-lg:w-40" />
  </div>
  <div class="md:flex md:min-h-0 md:flex-1">
    <div v-if="drawer" class="fixed inset-0 z-20 bg-shade md:hidden" @click="drawer = false" />
    <SideBar
      v-if="categories.length" ref="side" :current="searching ? '' : current" :folded="prefs.folded && !drawer" :ordering="ordering" :menu="categoryMenu"
      class="flex-none max-md:fixed max-md:inset-y-0 max-md:left-0 max-md:z-20 max-md:w-[min(300px,84vw)] max-md:pt-[calc(12px+env(safe-area-inset-top))] max-md:pb-24"
      :class="[prefs.folded ? 'md:w-[60px]' : 'md:w-[236px]', { 'max-md:hidden': !drawer }]"
      @click="($event.target as HTMLElement).closest('a') && (drawer = false)"
    />
    <main ref="pane" :inert="drawer" :class="shape === 'phone' ? 'px-2.5' : 'px-4'" class="min-w-0 flex-1 pt-4 pb-28 md:overflow-y-auto md:px-7 md:pt-5 md:pb-10">
      <template v-if="store.board && categories.length">
        <PaneHead v-if="shape !== 'desk'" v-bind="head" :menu="categoryMenu" class="mb-4 flex-wrap md:mb-5" />

        <template v-if="everything">
          <section v-for="c in categories" :key="c.id" :aria-label="c.name" class="mb-6">
            <h3 class="mb-2 flex items-center gap-2.5 border-b border-line pb-1">
              <button type="button" class="flex min-h-10 min-w-0 flex-1 items-center gap-2.5 text-left text-[17px] font-bold" :aria-expanded="!c.is_collapsed" @click="toggle(c)">
                <span class="size-3.5 flex-none rounded" :style="{ background: c.color }" /><span class="truncate">{{ c.name }}</span>
                <span class="text-sm font-medium text-muted">{{ byCategory.get(c.id)!.length }}</span><ChevronDown class="size-4 flex-none text-muted" :class="{ '-rotate-90': c.is_collapsed }" />
              </button>
              <MoreMenu v-if="!store.offline" always :label="t('{name} 카테고리 메뉴', { name: c.name })" :items="() => categoryMenu(c)" />
            </h3>
            <SiteList v-if="!c.is_collapsed" :bookmarks="byCategory.get(c.id)!" :category="c" :ordering="ordering" :menu="bookmarkMenu" />
          </section>
        </template>
        <template v-else>
          <p v-if="!view.rows.length" class="card mb-4 p-5">{{ view.empty }}</p>
          <SiteList v-if="view.rows.length || category" :key="current + searching" :bookmarks="view.rows" :category="searching ? undefined : category" :ordering="ordering" :names="searching || !category ? names : undefined" :menu="bookmarkMenu" />
        </template>
      </template>
      <div v-else-if="store.board" class="card mx-auto mt-10 flex max-w-md flex-col items-center gap-4 px-6 py-14 text-center">
        <h2 class="text-2xl">{{ t('첫 북마크를 추가해 보세요') }}</h2>
        <p class="text-muted">{{ t('자주 가는 사이트 주소를 넣고, 담아 둘 카테고리를 만들면 됩니다.') }}</p>
        <button v-if="!store.offline" type="button" class="btn btn-main" @click="dialog = { kind: 'add' }"><Plus />{{ t('북마크 추가') }}</button>
      </div>
    </main>
  </div>
  </div>
  <DockBar v-if="shape !== 'basic' && !(touch && ordering)" :inert="drawer" :menu="siteMenu" :class="shape === 'desk' ? 'mb-3 flex-none self-center' : 'fixed bottom-[calc(8px+env(safe-area-inset-bottom))] left-1/2 z-10 -translate-x-1/2'" />

  <div v-if="touch && ordering" class="fixed inset-x-0 bottom-0 z-30 flex items-center gap-4 border-t border-line bg-bg px-4 pt-3 pb-[calc(12px+env(safe-area-inset-bottom))]">
    <p class="min-w-0 flex-1">{{ t('손잡이를 끌어 순서를 바꾸세요.') }}</p>
    <button type="button" class="btn btn-main" @click="(arranging = false), (drawer = false)">{{ t('완료') }}</button>
  </div>
  <button v-else-if="store.board && !store.offline && !drawer" type="button" :aria-label="t('북마크 추가')" class="fixed right-[calc(16px+env(safe-area-inset-right))] grid size-14 place-items-center rounded-2xl bg-accent text-on shadow-lg md:hidden" :class="shape === 'phone' ? 'bottom-[calc(92px+env(safe-area-inset-bottom))]' : 'bottom-[calc(24px+env(safe-area-inset-bottom))]'" @click="dialog = { kind: 'add' }">
    <Plus class="size-6" />
  </button>

  <template v-if="dialog && store.board">
    <BookmarkDialog v-if="dialog.kind === 'add'" @close="dialog = null" />
    <BookmarkDialog v-else-if="dialog.kind === 'edit'" :bookmark="dialog.bookmark" @close="dialog = null" />
    <ConfirmDialog v-else-if="dialog.kind === 'remove'" :title="t('북마크 삭제')" :text="t('‘{name}’을(를) 삭제할까요?', { name: dialog.bookmark.title })" :action="t('삭제')" @confirm="change('DELETE', `/bookmarks/${dialog.bookmark.id}`)" @close="dialog = null" />
    <MoveDialog v-else-if="dialog.kind === 'move'" :bookmark="dialog.bookmark" @close="dialog = null" />
    <CategoryDialog v-else-if="dialog.kind === 'category'" :category="dialog.category" @close="dialog = null" />
    <DeleteCategoryDialog v-else-if="dialog.kind === 'delete-category'" :category="dialog.category" @close="dialog = null" />
  </template>
  </div>
</template>
