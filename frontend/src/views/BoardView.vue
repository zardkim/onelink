<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { Activity, ArrowDown, ArrowDownWideNarrow, ArrowUp, ArrowUpNarrowWide, ArrowUpToLine, Briefcase, ChartNoAxesColumn, ChevronDown, Clock, GripVertical, KeyRound, Lock, LockOpen, Pencil, Plus, Settings, Star, Trash2, TriangleAlert, User, Wrench } from '@lucide/vue';
import { textOn } from '../color';
import { dropped, fitting, inColumns } from '../columns';
import { t } from '../i18n';
import type { Bookmark, Category, Space } from '../api';
import { bookmarks, brokenOpen, byCategory, categories, favorites, frequent, isBroken, isManual, orderCategories, prefs, recent, setSort, sortOf, SORTS, startCheck, stopCheck } from '../board';
import BoardDialogs from '../components/BoardDialogs.vue';
import BrandMark from '../components/BrandMark.vue';
import CardColumn from '../components/CardColumn.vue';
import DockBar from '../components/DockBar.vue';
import LockButton from '../components/LockButton.vue';
import MenuBar from '../components/MenuBar.vue';
import MoreMenu from '../components/MoreMenu.vue';
import PaneHead from '../components/PaneHead.vue';
import ProfileMark from '../components/ProfileMark.vue';
import ProfilePanel from '../components/ProfilePanel.vue';
import SearchBox from '../components/SearchBox.vue';
import SiteList from '../components/SiteList.vue';
import SitesPanel from '../components/SitesPanel.vue';
import { backdrop, dockAt, frame, shape } from '../desk';
import { askPin, isShut, shut } from '../locks';
import type { MenuItem } from '../menu';
import { shift } from '../ordering';
import { bookmarkMenu, dialog, opened as recorded, siteMenu } from '../siteMenu';
import { touch } from '../sortable';
import { change, loadBoard, notify, store } from '../store';
import { toast } from '../toast';
import { toolMenu } from '../tools';

const query = ref('');
const arranging = ref(false);
const search = ref<InstanceType<typeof SearchBox> | null>(null);
const pane = ref<HTMLElement | null>(null);
const finder = ref<HTMLElement | null>(null);
/** 화면 하나만큼 내려왔는지. 맨 위로 가는 단추는 그때부터 보인다. */
const far = ref(false);
const scrolled = () => (far.value = Math.max(scrollY, pane.value?.scrollTop ?? 0) > innerHeight * 0.8);
function toTop() {
  const behavior = matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
  pane.value?.scrollTo({ top: 0, behavior });
  scrollTo({ top: 0, behavior });
}
const route = useRoute();
const router = useRouter();

/** 지금 보는 곳. 카테고리 하나를 보는 주소(/c/번호)는 메뉴에 없지만 저장해 둔 주소로는 열린다. */
const current = computed(() => (/^\/(favorites|broken)$/.test(route.path) || categories.value.some((c) => route.path === `/c/${c.id}`) ? route.path : '/all'));
const category = computed(() => categories.value.find((c) => current.value === `/c/${c.id}`));
// 다른 공간의 카테고리 주소로 들어오면 그 공간으로 바꾼다.
watch(() => [route.path, store.board], () => {
  const wanted = store.board?.categories.find((c) => route.path === `/c/${c.id}`);
  if (wanted) store.space = wanted.space;
}, { immediate: true, flush: 'sync' });
watch(() => route.path, () => {
  query.value = '';
  nextTick(() => (pane.value?.scrollTo(0, 0), scrollTo(0, 0))); // 휴대폰은 화면 전체가 움직인다
});
// 아래쪽을 보다가 검색하면 결과의 처음부터 보여 준다. 붙어 있는 검색 줄은 움직이지 않는다.
watch(query, () => nextTick(() => {
  pane.value?.scrollTo(0, 0);
  const top = (finder.value?.previousElementSibling as HTMLElement | null)?.offsetHeight ?? 0;
  if (scrollY > top) scrollTo(0, top);
}));
// 새 북마크는 보고 있는 카테고리에 먼저 담는다.
watch(category, (c) => c && !c.hidden && sessionStorage.setItem(`onelink.category.${store.space}`, String(c.id)), { immediate: true });
/** 카테고리 주소에 있으면 그 카테고리의 공간으로 되돌아가므로 주소를 먼저 비운다. */
async function setSpace(space: Space) {
  await router.push('/');
  store.space = space;
}

/** 히든 카테고리는 처음부터 있으므로, 번호를 정하기 전에는 빈 화면으로 본다. */
const started = computed(() => categories.value.some((c) => !c.hidden || c.has_pin));
const words = computed(() => query.value.toLowerCase().split(/\s+/).filter(Boolean));
const searching = computed(() => words.value.length > 0);
const names = computed(() => new Map(categories.value.map((c) => [c.id, c.name])));
const broken = computed(() => bookmarks.value.filter(isBroken));
const view = computed((): { title: string; rows: Bookmark[]; empty: string } => {
  if (searching.value) return { title: t('검색 결과'), rows: bookmarks.value.filter((b) => words.value.every((w) => `${b.title} ${b.url}`.toLowerCase().includes(w))), empty: t('검색 결과가 없습니다. 다른 이름이나 주소로 찾아보세요.') };
  if (category.value) return { title: category.value.name, rows: byCategory.value.get(category.value.id)!, empty: isShut(category.value) ? (category.value.has_pin ? t('잠긴 카테고리입니다. 비밀번호를 넣으면 북마크가 보입니다.') : t('숫자 6자리 비밀번호를 정하면 북마크를 담을 수 있습니다.')) : t('아직 북마크가 없습니다. 추가하거나 다른 카테고리에서 옮겨 오세요.') };
  if (current.value === '/favorites') return { title: t('즐겨찾기'), rows: favorites.value, empty: touch ? t('즐겨찾기가 없습니다. 북마크를 오른쪽으로 밀면 추가됩니다.') : t('즐겨찾기가 없습니다. 북마크 메뉴에서 추가할 수 있습니다.') };
  if (current.value === '/broken') return { title: t('열리지 않는 사이트'), rows: broken.value, empty: t('열리지 않는 사이트가 없습니다.') };
  return { title: t('모든 북마크'), rows: bookmarks.value, empty: '' };
});
const everything = computed(() => !searching.value && current.value === '/all');
/** 카드로 보면 검색 결과와 즐겨찾기도 카테고리별 카드로 묶는다. 카테고리 하나를 볼 때는 목록으로 보인다. */
const cards = computed(() => prefs.mode === 'card' && (searching.value || !category.value));
const groups = computed(() => {
  if (everything.value) return categories.value.map((c) => ({ c, rows: byCategory.value.get(c.id)! }));
  return categories.value.map((c) => ({ c, rows: view.value.rows.filter((b) => b.category_id === c.id) })).filter((g) => g.rows.length);
});
/** 찾은 것이 접혀서 안 보이면 안 되므로, 검색 결과에서는 열리지 않는 사이트를 따로 모으지 않는다. */
const whole = computed(() => searching.value || current.value === '/broken');
/** 카드 한 장의 대략의 높이(줄 수). 카드 보기가 아니면 한 칸에 모두 넣는다. */
const rowsIn = ({ c, rows }: { c: Category; rows: Bookmark[] }) => {
  if (everything.value && (c.is_collapsed || isShut(c))) return 1.5;
  const bad = whole.value ? 0 : rows.filter(isBroken).length;
  return 1.5 + (bad ? rows.length - bad + 1 + (brokenOpen.has(c.id) ? bad : 0) : Math.max(1, rows.length));
};
const width = ref(0);
const columns = computed(() => (cards.value ? inColumns(groups.value, fitting(prefs.columns, width.value), rowsIn) : [groups.value]));
const movable = computed(() => cards.value && everything.value && ordering.value && !touch);
function dropCard(id: number, column: HTMLElement, index: number) {
  const moving = groups.value.find((g) => g.c.id === id)!;
  const at = [...column.parentElement!.children].indexOf(column);
  const order = dropped(groups.value, moving, at, index, columns.value.length, rowsIn);
  if (order.some((g, n) => g !== groups.value[n])) orderCategories(order.map((g) => g.c.id));
}
const watcher = new ResizeObserver(([entry]) => (width.value = entry!.contentRect.width));
watch(() => prefs.mode, (mode) => mode === 'card' && category.value && !searching.value && router.push('/all'));
const brokenHere = computed(() => (current.value === '/broken' && !searching.value ? 0 : view.value.rows.filter(isBroken).length));
const scope = computed(() => (searching.value ? null : category.value ? (category.value.hidden ? null : category.value.id) : everything.value ? 0 : null));

const head = computed(() => ({
  title: view.value.title, back: !searching.value && current.value !== '/all', count: view.value.rows.length, broken: brokenHere.value, scope: scope.value,
  details: current.value === '/broken' && !searching.value, category: searching.value ? undefined : category.value,
}));

const ordering = computed(() => !searching.value && !store.offline && (!touch || arranging.value));
const arrange = (): MenuItem[] => (touch ? [{ label: t('순서 편집'), icon: GripVertical, run: () => (arranging.value = true) }] : []);

const sorts = (c?: Category): MenuItem[] => {
  const now = c ? [c] : categories.value;
  return SORTS.map((s) => ({ label: t(s[2]), icon: s[0] === 'manual' ? GripVertical : s[1] ? ArrowDownWideNarrow : ArrowUpNarrowWide, checked: now.every((x) => sortOf(x) === s), tip: t(s[4]), run: () => setSort(s[0], s[1], c) }));
};
const unlock = (c: Category) => (c.has_pin ? t('비밀번호 넣고 열기') : t('비밀번호 정하기'));
const sortName = (c: Category) => (isShut(c) ? t('잠김') : isManual(c) ? '' : t(sortOf(c)[3]));

const rowMenu = (b: Bookmark, move?: (by: -1 | 1) => void) => bookmarkMenu(b, move, arrange());
function categoryMenu(c: Category): MenuItem[] {
  const move = (by: -1 | 1) => orderCategories(shift(categories.value.map((x) => x.id), c.id, by));
  const moves = [
    { label: t('위로 이동'), icon: ArrowUp, run: () => move(-1) },
    { label: t('아래로 이동'), icon: ArrowDown, run: () => move(1) },
  ];
  if (isShut(c)) return [{ label: unlock(c), icon: LockOpen, run: () => askPin(c) }, ...moves];
  return [
    { label: t('여기에 북마크 추가'), icon: Plus, run: () => (dialog.value = { kind: 'add', category: c }) },
    ...(c.hidden ? [] : [{ label: t('이 카테고리 점검'), icon: Activity, run: () => startCheck(c.id) }]),
    { label: t('정렬'), icon: ArrowDownWideNarrow, more: () => sorts(c) },
    { label: t('수정'), icon: Pencil, run: () => (dialog.value = { kind: 'category', category: c }) },
    ...moves,
    ...(c.hidden ? [ // 계정마다 하나씩 주어지는 것이라 지울 수 없다
      { label: t('다시 잠그기'), icon: Lock, run: () => shut(c.id) },
      { label: t('비밀번호 바꾸기'), icon: KeyRound, run: () => askPin(c, 'set') },
    ] : [{ label: t('삭제'), icon: Trash2, bad: true, run: () => (dialog.value = { kind: 'delete-category', category: c }) }]),
  ];
}

/** 접기는 서버에 닿지 않아도 되어야 저장된 목록을 볼 수 있다. */
function toggle(c: Category) {
  if (isShut(c)) return void (store.offline ? toast(t('서버에 연결된 뒤에 열 수 있습니다.'), 'info') : askPin(c));
  c.is_collapsed = !c.is_collapsed;
  if (!store.offline) change('PATCH', `/categories/${c.id}`, { is_collapsed: c.is_collapsed });
}

/** 검색 결과를 열면 그 검색어를 기록한다. 휴대폰은 링크를 눌러도 입력칸이 초점을 잃지 않는다. */
function opened(event: MouseEvent) {
  recorded(event);
  if (searching.value && (event.target as HTMLElement).closest('[data-visit]')) search.value?.keep();
}
function shortcut(event: KeyboardEvent) {
  const typing = (event.target as HTMLElement).closest('input, textarea, select, dialog');
  if (typing || event.key !== '/' || event.ctrlKey || event.metaKey) return;
  event.preventDefault();
  search.value?.focus();
}
onMounted(() => {
  watcher.observe(pane.value!);
  addEventListener('keydown', shortcut);
  addEventListener('scroll', scrolled, { passive: true });
  loadBoard().catch((e) => store.offline || notify(e));
});
onBeforeUnmount(() => {
  watcher.disconnect();
  removeEventListener('keydown', shortcut);
  removeEventListener('scroll', scrolled);
  stopCheck();
});
</script>

<template>
  <div class="shell" :class="{ isolate: shape !== 'low' }" @click="opened" @auxclick="opened">
  <div v-if="shape !== 'low'" aria-hidden="true" class="backdrop" :style="{ backgroundImage: backdrop(store.me) }" />
  <MenuBar v-if="shape === 'desk'" board :broken="broken.length" :tools="toolMenu(router)" @space="setSpace" />
  <header v-else class="bar flex flex-wrap items-center gap-x-2 gap-y-2.5 px-4 py-3 md:gap-x-3 md:px-6 lg:gap-x-5 lg:px-8" :class="{ 'glass relative z-21 pb-0.5!': shape === 'phone' }">
    <!-- 좁은 화면에 공간 전환까지 있으면 이름은 감추고 표시만 남긴다. -->
    <h1 class="min-w-0" :class="{ 'max-lg:[&_span]:gap-0 max-lg:[&_span]:text-[0px]': store.me?.work_enabled }"><RouterLink to="/" class="flex min-h-11 items-center"><BrandMark /></RouterLink></h1>
    <div v-if="store.me?.work_enabled" role="group" :aria-label="t('공간')" class="flex gap-1 rounded-[10px] bg-soft p-[3px]">
      <button v-for="[id, name, icon] in [['personal', t('개인'), User], ['work', t('업무'), Briefcase]] as const" :key="id" type="button" :aria-pressed="store.space === id" class="flex min-h-[38px] items-center gap-1.5 rounded-lg px-2 sm:px-3 lg:px-4 pointer-coarse:min-h-11 text-sm font-semibold aria-pressed:bg-white aria-pressed:text-[#17181c]" @click="setSpace(id)"><component :is="icon" class="size-4 max-lg:hidden" />{{ name }}</button>
    </div>
    <div v-if="shape === 'low'" class="mx-auto flex min-w-[130px] max-w-[480px] flex-1 items-center gap-2">
      <RouterLink to="/favorites" class="icon-btn -ml-2 aria-[current=page]:bg-white/22" :aria-label="t('즐겨찾기')"><Star class="size-[22px]" /></RouterLink>
      <SearchBox ref="search" v-model="query" :found="view.rows.length > 0" class="h-[46px] flex-1 focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-white" />
    </div>
    <!-- 연결이 끊겨도 자리를 지킨다. 누르면 연결된 뒤에 쓸 수 있다고 안내한다. -->
    <div class="flex items-center gap-2 max-md:-mr-2.5 max-md:ml-auto max-md:gap-0 max-md:*:w-10">
      <button v-if="!store.offline" type="button" class="icon-btn bg-white! text-[#17181c] max-md:hidden" :aria-label="t('추가')" @click="dialog = { kind: 'add' }"><Plus class="size-[22px]" /></button>
      <template v-if="shape === 'low'">
        <button type="button" class="icon-btn" popovertarget="frequent" aria-haspopup="dialog" :aria-label="t('자주 찾는')"><ChartNoAxesColumn class="size-5" /></button>
        <button type="button" class="icon-btn" popovertarget="recent" aria-haspopup="dialog" :aria-label="t('최근 방문')"><Clock class="size-5" /></button>
      </template>
      <MoreMenu :label="t('도구')" :icon="Wrench" :items="toolMenu(router)" />
      <RouterLink to="/settings" class="icon-btn" :aria-label="t('설정')">
        <Settings class="size-5" />
      </RouterLink>
      <button type="button" class="icon-btn" popovertarget="profile" aria-haspopup="dialog" :aria-label="t('프로필')"><ProfileMark /></button>
    </div>
  </header>
  <!-- 휴대폰에서는 화면 전체가 움직이므로 검색 줄만 위에 붙여 둔다. -->
  <div v-if="shape === 'phone'" ref="finder" class="finder bar glass sticky top-[env(safe-area-inset-top)] z-20 flex items-center gap-2 px-4 pt-2 pb-2.5">
    <RouterLink to="/favorites" class="icon-btn -ml-2 aria-[current=page]:bg-white/22" :aria-label="t('즐겨찾기')"><Star class="size-[22px]" /></RouterLink>
    <SearchBox ref="search" v-model="query" :found="view.rows.length > 0" class="h-[46px] flex-1 focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-white" />
  </div>

  <ProfilePanel />
  <template v-if="shape === 'low'">
    <SitesPanel id="frequent" :title="t('자주 찾는')" :rows="frequent" :menu="siteMenu" :empty="t('두 번 이상 연 곳과 즐겨찾기가 여기에 나옵니다.')" />
    <SitesPanel id="recent" :title="t('최근 방문')" :rows="recent" :menu="siteMenu" :empty="store.me?.track_visits ? t('북마크를 열면 여기에 나옵니다.') : t('방문 기록이 꺼져 있습니다. 설정의 북마크에서 켤 수 있습니다.')" />
  </template>

  <div :class="shape === 'low' ? 'contents' : frame">
  <div v-if="shape === 'desk'" class="flex flex-none items-center gap-3 border-b border-line bg-bg py-2 pr-3 pl-5">
    <PaneHead v-if="started" v-bind="head" :menu="categoryMenu" :sorts="sorts" class="min-w-0 flex-1 [&>p]:max-lg:hidden [&_.word]:max-lg:sr-only" />
    <button v-if="!store.offline" type="button" class="btn ml-auto size-10! min-h-0! flex-none bg-bg! p-0!" :aria-label="t('추가')" @click="dialog = { kind: 'add' }"><Plus /></button>
    <SearchBox ref="search" v-model="query" :found="view.rows.length > 0" class="h-10 w-60 border border-line focus-within:outline-2 focus-within:outline-accent max-xl:w-40" />
  </div>
    <main ref="pane" @scroll.passive="scrolled" :class="shape === 'phone' ? 'px-2.5' : 'px-4'" class="min-w-0 pt-4 pb-28 md:min-h-0 md:flex-1 md:overflow-y-auto md:px-7 md:pt-5 md:pb-10">
      <template v-if="started">
        <PaneHead v-if="shape !== 'desk'" v-bind="head" :menu="categoryMenu" :sorts="sorts" class="mb-4 flex-wrap md:mb-5" />

        <div v-if="!everything && !view.rows.length" class="card mb-4 flex flex-col items-start gap-3 p-5"><p>{{ view.empty }}</p><button v-if="!searching && category && isShut(category) && !store.offline" type="button" class="btn btn-main" @click="toggle(category)"><LockOpen />{{ unlock(category) }}</button></div>
        <div v-if="everything || cards" :class="{ 'flex gap-4': cards }">
          <CardColumn v-for="(column, n) in columns" :key="n" :enabled="movable" class="min-w-0 flex-1" @drop="dropCard">
          <section v-for="{ c, rows } in column" :key="c.id" :data-id="c.id" :aria-label="c.name" :class="cards ? 'card cat mb-3 md:mb-4' : 'mb-6'" :style="cards ? { '--cat': c.color, '--cat-ink': textOn(c.color) } : undefined">
            <h3 class="row flex items-center gap-2.5" :class="cards ? 'cat-head pr-1 pl-4' : 'mb-2 border-b border-line pb-1'">
              <button type="button" class="flex min-w-0 flex-1 items-center gap-2.5 text-left text-[17px] font-bold" :class="cards ? 'min-h-11' : 'min-h-10'" :aria-expanded="isShut(c) ? undefined : !everything || !c.is_collapsed" :data-tip="[isShut(c) ? (c.has_pin ? t('비밀번호를 넣으면 북마크가 보입니다.') : t('숫자 6자리 비밀번호를 정하면 북마크를 담을 수 있습니다.')) : c.is_collapsed ? t('펼치기') : t('접기'), movable && t('끌어서 카드 순서를 바꿀 수 있습니다.')].filter(Boolean).join('\n')" @click="toggle(c)">
                <span v-if="!cards" class="size-3.5 flex-none rounded" :style="{ background: c.color }" /><span class="truncate">{{ c.name }}</span>
                <span v-if="!isShut(c)" class="flex-none text-sm font-medium text-muted">{{ rows.length }}</span>
                <span v-if="c.is_collapsed && everything && rows.some(isBroken)" class="flex flex-none items-center gap-1 text-sm font-semibold" :class="{ 'text-bad': !cards }"><TriangleAlert class="size-4" role="img" :aria-label="t('열리지 않는 사이트')" />{{ rows.filter(isBroken).length }}</span>
                <ChevronDown v-if="!isShut(c)" class="size-4 flex-none text-muted" :class="{ '-rotate-90': c.is_collapsed && everything }" />
                <span v-if="sortName(c)" class="ml-auto flex-none text-[13px] font-medium text-muted" :class="{ 'max-md:hidden': !isShut(c) }">{{ sortName(c) }}</span>
              </button>
              <LockButton v-if="c.hidden && !store.offline" :category="c" class="-mr-2" />
              <MoreMenu v-if="!store.offline" always :label="t('{name} 카테고리 메뉴', { name: c.name })" :items="() => categoryMenu(c)" />
            </h3>
            <SiteList v-if="!isShut(c) && (!everything || !c.is_collapsed)" :bookmarks="rows" :category="everything ? c : undefined" :ordering="ordering" :card="cards" :place="c.id" :whole="whole" :menu="rowMenu" />
          </section>
          </CardColumn>
        </div>
        <SiteList v-else-if="view.rows.length || (category && !isShut(category))" :key="current + searching" :bookmarks="view.rows" :category="searching ? undefined : category" :ordering="ordering" :names="searching || !category ? names : undefined" :place="category?.id ?? 0" :whole="whole" :menu="rowMenu" />
      </template>
      <div v-else-if="store.board" class="card mx-auto mt-10 flex max-w-md flex-col items-center gap-4 px-6 py-14 text-center">
        <h2 class="text-2xl">{{ t('첫 북마크를 추가해 보세요') }}</h2>
        <p class="text-muted">{{ t('자주 가는 사이트 주소를 넣고, 담아 둘 카테고리를 만들면 됩니다.') }}</p>
        <button v-if="!store.offline" type="button" class="btn btn-main" @click="dialog = { kind: 'add' }"><Plus />{{ t('북마크 추가') }}</button>
      </div>
    </main>
  </div>
  <DockBar v-if="shape !== 'low' && !(touch && ordering)" :menu="siteMenu" :class="dockAt" />

  <div v-if="touch && ordering" class="fixed inset-x-0 bottom-0 z-30 flex items-center gap-4 border-t border-line bg-bg px-4 pt-3 pb-[calc(12px+env(safe-area-inset-bottom))]">
    <p class="min-w-0 flex-1">{{ t('손잡이를 끌어 순서를 바꾸세요.') }}</p>
    <button type="button" class="btn btn-main" @click="arranging = false">{{ t('완료') }}</button>
  </div>
  <div v-else-if="shape !== 'desk' && store.board" class="pointer-events-none fixed right-[calc(16px+env(safe-area-inset-right))] z-10 flex flex-col items-center gap-3 *:pointer-events-auto" :class="shape === 'phone' && prefs.dock ? 'bottom-[calc(92px+env(safe-area-inset-bottom))]' : 'bottom-[calc(24px+env(safe-area-inset-bottom))]'">
    <button v-if="far" type="button" :aria-label="t('맨 위로')" class="grid size-12 place-items-center rounded-full border border-line bg-bg text-ink shadow-lg" @click="toTop"><ArrowUpToLine class="size-5" /></button>
    <button v-if="shape === 'phone' && !store.offline" type="button" :aria-label="t('북마크 추가')" class="grid size-14 place-items-center rounded-2xl bg-accent text-on shadow-lg" @click="dialog = { kind: 'add' }"><Plus class="size-6" /></button>
  </div>

  <BoardDialogs />
  </div>
</template>
