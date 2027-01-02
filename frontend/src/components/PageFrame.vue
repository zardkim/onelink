<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, useSlots, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ArrowUpToLine, ChevronLeft, CircleHelp, Plus, Settings } from '@lucide/vue';
import type { Space } from '../api';
import { categories, frequent, recent } from '../board';
import { backdrop, dockAt, dockRoom, shape } from '../desk';
import { arranging, keyOf } from '../folders';
import { t } from '../i18n';
import { dialog, opened, siteMenu } from '../siteMenu';
import { touch } from '../sortable';
import { loadBoard, notify, store } from '../store';
import { tools } from '../tools';
import { area, closeWindow, openWindow, wins } from '../windows';
import BoardDialogs from './BoardDialogs.vue';
import BrandMark from './BrandMark.vue';
import ConnectionMark from './ConnectionMark.vue';
import DeskIcons from './DeskIcons.vue';
import DeskWindow from './DeskWindow.vue';
import DockBar from './DockBar.vue';
import FolderWindow from './FolderWindow.vue';
import HomeLink from './HomeLink.vue';
import MenuBar from './MenuBar.vue';
import PhoneBar from './PhoneBar.vue';
import ProfilePanel from './ProfilePanel.vue';
import SitesPanel from './SitesPanel.vue';
import ToolLinks from './ToolLinks.vue';

/**
 * 바탕화면. 위쪽 막대, 폴더, 창, Dock을 그린다. slot을 주면 설정과 도구 화면으로, 그 내용도 창 하나에 넣는다.
 * 낮은 화면의 설정과 도구는 창 없이 위쪽 막대 아래에 바로 나온다.
 */
const props = defineProps<{ settings?: boolean }>();
const paged = !!useSlots().default;
const route = useRoute();
const router = useRouter();
const wide = computed(() => shape.value === 'desk');
const bar = ref<InstanceType<typeof MenuBar> | InstanceType<typeof PhoneBar> | null>(null);
const desk = ref<HTMLElement | null>(null);
const pane = ref<HTMLElement | null>(null);

const help = computed(() => route.path === '/help');
const page = computed(() => {
  if (!paged) return undefined;
  if (help.value) return { title: t('도움말'), icon: CircleHelp };
  const tool = tools().find(([to]) => to === route.path);
  return props.settings || !tool ? { title: t('설정'), icon: Settings } : { title: tool[1], icon: tool[2] };
});
/** 다른 공간의 창과 지워진 카테고리의 창은 그리지 않는다. */
const shown = computed(() => wins.value.filter((w) => (typeof w.key === 'number' ? categories.value.some((c) => c.id === w.key) : w.key !== 'page' || paged)));
/** 좁은 화면에서 열어 둔 폴더. 주소가 정한다. */
const current = computed(() => (wide.value || paged ? null : keyOf(route.path)));
/** 히든 카테고리는 처음부터 있으므로, 번호를 정하기 전에는 빈 화면으로 본다. */
const started = computed(() => categories.value.some((c) => !c.hidden || c.has_pin));

if (paged) openWindow('page', false);
else closeWindow('page');
// 다른 공간의 카테고리 주소로 들어오면 그 공간으로 바꾼다.
watch(() => [route.path, store.board], () => {
  const target = store.board?.categories.find((c) => route.path === `/c/${c.id}`);
  if (target) store.space = target.space;
}, { immediate: true, flush: 'sync' });
// 저장해 둔 폴더 주소는 넓은 화면에서도 열린다. 그 뒤의 주소는 바탕화면 하나뿐이다.
watch(() => [route.path, store.board, wide.value], () => {
  if (paged || !wide.value || !store.board) return;
  const key = keyOf(route.path);
  if (key !== null) openWindow(key);
  if (route.path !== '/') router.replace('/');
}, { immediate: true });
watch(() => route.path, () => {
  arranging.value = false;
  nextTick(() => (pane.value?.scrollTo(0, 0), desk.value?.scrollTo(0, 0), scrollTo(0, 0)));
});

async function setSpace(space: Space) {
  if (!wide.value) await router.push('/'); // 카테고리 주소에 있으면 그 카테고리의 공간으로 되돌아간다
  store.space = space;
}
function home() {
  for (const w of wins.value) w.min = true;
  if (paged) router.push('/');
}

/** 화면 하나만큼 내려왔는지. 맨 위로 가는 단추는 그때부터 보인다. */
const far = ref(false);
const scroller = () => desk.value?.querySelector('.overflow-y-auto') ?? desk.value;
const scrolled = () => (far.value = !wide.value && Math.max(scrollY, scroller()?.scrollTop ?? 0) > innerHeight * 0.8);
function toTop() {
  const behavior = matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
  scroller()?.scrollTo({ top: 0, behavior });
  scrollTo({ top: 0, behavior });
}
function shortcut(event: KeyboardEvent) {
  const typing = (event.target as HTMLElement).closest('input, textarea, select, dialog');
  if (typing || event.key !== '/' || event.ctrlKey || event.metaKey) return;
  event.preventDefault();
  bar.value?.focus();
}
const watcher = new ResizeObserver(() => wide.value && desk.value && Object.assign(area, { w: desk.value.clientWidth, h: desk.value.clientHeight }));
onMounted(() => {
  watcher.observe(desk.value!);
  addEventListener('keydown', shortcut);
  addEventListener('scroll', scrolled, { passive: true, capture: true });
  // 설정과 도구 화면은 저마다 필요한 것을 받는다.
  if (!paged || !store.board) loadBoard().catch((e) => store.offline || notify(e));
});
onBeforeUnmount(() => {
  watcher.disconnect();
  removeEventListener('keydown', shortcut);
  removeEventListener('scroll', scrolled, { capture: true });
  arranging.value = false;
});
</script>

<template>
  <div class="isolate" :class="{ shell: wide || !paged, 'overflow-clip': wide }" @click="opened" @auxclick="opened">
    <div aria-hidden="true" class="backdrop" :style="{ backgroundImage: backdrop(store.me) }" />
    <MenuBar v-if="wide" ref="bar" :wins="shown" :page="page" @space="setSpace" @home="home" />
    <PhoneBar v-else-if="!paged" ref="bar" @space="setSpace" />
    <header v-else class="bar glass flex flex-wrap items-center gap-x-6 px-4 py-3 md:px-8">
      <RouterLink to="/" class="flex min-h-11 items-center"><BrandMark long /></RouterLink>
      <ToolLinks v-if="!settings && !help" class="max-md:order-last max-md:w-full" />
      <div class="ml-auto flex items-center gap-1"><ConnectionMark /><HomeLink /></div>
    </header>
    <ProfilePanel v-if="wide || !paged" />
    <template v-if="shape === 'low' && !paged">
      <SitesPanel id="frequent" :title="t('자주 찾는')" :rows="frequent" :menu="siteMenu" :empty="t('두 번 이상 연 곳과 즐겨찾기가 여기에 나옵니다.')" />
      <SitesPanel id="recent" :title="t('최근 방문')" :rows="recent" :menu="siteMenu" :empty="store.me?.track_visits ? t('북마크를 열면 여기에 나옵니다.') : t('방문 기록이 꺼져 있습니다. 설정의 북마크에서 켤 수 있습니다.')" />
    </template>

    <!-- 화면 크기가 바뀌어도 slot을 다시 만들지 않도록 한 곳에만 둔다. -->
    <component :is="paged ? 'div' : 'main'" ref="desk" :class="wide ? 'relative isolate z-0 min-h-0 flex-1' : shape === 'low' && !paged ? ['flex min-h-0 flex-1 flex-col', { 'overflow-y-auto p-3': current === null }] : !paged && current === null ? ['min-h-[75dvh] px-2 pt-3 pb-(--dock-room)', dockRoom] : ''">
      <template v-if="store.board && (wide || (!paged && current === null))">
        <DeskIcons v-if="started" />
        <div v-else class="card mx-auto flex max-w-md flex-col items-center gap-4 px-6 py-14 text-center" :class="wide ? 'mt-14' : 'mx-2 mt-6'">
          <h2 class="text-2xl">{{ t('첫 북마크를 추가해 보세요') }}</h2>
          <p class="text-muted">{{ t('자주 가는 사이트 주소를 넣고, 담아 둘 카테고리를 만들면 됩니다.') }}</p>
          <button v-if="!store.offline" type="button" class="btn btn-main" @click="dialog = { kind: 'add' }"><Plus />{{ t('북마크 추가') }}</button>
        </div>
      </template>
      <template v-if="wide && store.board">
        <FolderWindow v-for="w in shown.filter((x) => x.key !== 'page')" v-show="!w.min" :id="w.key" :key="w.key" :win="w" />
      </template>
      <FolderWindow v-else-if="current !== null" :id="current" :key="current" />
      <DeskWindow v-if="paged" :win="wins.find((w) => w.key === 'page')" :title="page!.title" bare fixed :class="{ 'contents!': shape === 'low' }" @close="router.push('/')">
        <template #icon><component :is="page!.icon" class="size-[18px] flex-none" /></template>
        <template v-if="wide && !settings" #back><RouterLink to="/settings" class="-ml-1 flex min-h-8 flex-none items-center rounded-md pr-2 pl-1 text-[15px] font-semibold text-accent hover:bg-line pointer-coarse:min-h-11" :aria-label="t('설정으로 돌아가기')"><ChevronLeft class="size-5" />{{ t('설정') }}</RouterLink></template>
        <template v-if="wide && !settings && !help" #tools><ToolLinks /></template>
        <div ref="pane" :class="{ 'min-h-0 flex-1 overflow-y-auto': wide }">
          <RouterLink v-if="!wide && !settings" to="/settings" class="relative z-1 -mb-6 ml-2.5 flex min-h-11 w-fit items-center gap-1 pr-3 text-base font-semibold text-accent" :aria-label="t('설정으로 돌아가기')"><ChevronLeft class="size-5" />{{ t('설정') }}</RouterLink>
          <slot />
        </div>
      </DeskWindow>
    </component>

    <DockBar v-if="shape !== 'low' && !(touch && arranging)" :menu="siteMenu" :class="dockAt" />
    <div v-if="touch && arranging" class="fixed inset-x-0 bottom-0 z-30 flex items-center gap-4 border-t border-line bg-bg px-4 pt-3 pb-[calc(12px+env(safe-area-inset-bottom))]">
      <p class="min-w-0 flex-1">{{ t('손잡이를 끌어 순서를 바꾸세요.') }}</p>
      <button type="button" class="btn btn-main" @click="arranging = false">{{ t('완료') }}</button>
    </div>
    <button v-else-if="far && !paged" type="button" :aria-label="t('맨 위로')" class="fixed right-[calc(16px+env(safe-area-inset-right))] z-10 grid size-12 place-items-center rounded-full border border-line bg-bg text-ink shadow-lg" :class="shape === 'phone' ? ['bottom-(--dock-room)', dockRoom] : 'bottom-5'" @click="toTop"><ArrowUpToLine class="size-5" /></button>
    <BoardDialogs />
  </div>
</template>
