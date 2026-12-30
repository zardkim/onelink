<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { useRouter } from 'vue-router';
import { ArrowDownWideNarrow, GripVertical, LockOpen, Plus, RefreshCw, Star, TriangleAlert } from '@lucide/vue';
import type { Bookmark } from '../api';
import { byCategory, categories, checking, favorites, isBroken, isManual, MODES, sortOf } from '../board';
import { desktop, shape } from '../desk';
import { arranging, broken, categoryMenu, sorts, unlockName } from '../folders';
import { t } from '../i18n';
import { askPin, isShut } from '../locks';
import type { MenuItem } from '../menu';
import { bookmarkMenu, dialog } from '../siteMenu';
import { touch } from '../sortable';
import { refreshBoard, store } from '../store';
import { closeWindow, modeOf, setMode, type Key, type Win } from '../windows';
import DeskWindow from './DeskWindow.vue';
import FolderIcon from './FolderIcon.vue';
import LockButton from './LockButton.vue';
import MoreMenu from './MoreMenu.vue';
import SiteList from './SiteList.vue';

/** 폴더 하나의 창. 카테고리와, 여러 카테고리에서 모은 즐겨찾기와 열리지 않는 사이트를 보여 준다. */
const props = defineProps<{ id: Key; win?: Win }>();
const router = useRouter();
const wide = computed(() => shape.value === 'desk');
const category = computed(() => categories.value.find((c) => c.id === props.id));
const locked = computed(() => !!category.value && isShut(category.value));
const rows = computed(() => (category.value ? byCategory.value.get(category.value.id)! : props.id === 'favorites' ? favorites.value : broken.value));
const title = computed(() => category.value?.name ?? (props.id === 'favorites' ? t('즐겨찾기') : t('열리지 않는 사이트')));
const empty = computed(() => (category.value ? t('아직 북마크가 없습니다. 추가하거나 다른 카테고리에서 옮겨 오세요.') : props.id === 'broken' ? t('열리지 않는 사이트가 없습니다.') : touch ? t('즐겨찾기가 없습니다. 북마크를 오른쪽으로 밀면 추가됩니다.') : t('즐겨찾기가 없습니다. 북마크 메뉴에서 추가할 수 있습니다.')));
const names = computed(() => new Map(categories.value.map((c) => [c.id, c.name])));
const mode = computed(() => modeOf(props.id));
const bad = computed(() => (props.id === 'broken' ? 0 : rows.value.filter(isBroken).length));
const checkingHere = computed(() => (checking.value && category.value && checking.value.id === category.value.id ? checking.value.left : 0));
const sortName = computed(() => (category.value && !isManual(category.value) ? t(sortOf(category.value)[3]) : ''));
const status = computed(() => [t('{count}개', { count: rows.value.length }), checkingHere.value && t('{count}개 점검 중', { count: checkingHere.value }), sortName.value].filter(Boolean).join(' · '));

const ordering = computed(() => !store.offline && (!touch || arranging.value));
const menu = (b: Bookmark, move?: (by: -1 | 1) => void): MenuItem[] =>
  bookmarkMenu(b, move, touch ? [{ label: t('순서 편집'), icon: GripVertical, run: () => (arranging.value = true) }] : [], mode.value !== 'list');
// 새 북마크는 마지막에 연 카테고리에 먼저 담는다.
watch(category, (c) => c && !c.hidden && sessionStorage.setItem(`onelink.category.${store.space}`, String(c.id)), { immediate: true });

function close() {
  if (wide.value) {
    closeWindow(props.id);
    document.querySelector<HTMLElement>(`[data-folder="${props.id}"]`)?.focus({ preventScroll: true });
  } else if (history.state?.back === '/') router.back();
  else router.push('/');
}
const turning = ref(false);
const refresh = () => ((turning.value = true), refreshBoard().finally(() => (turning.value = false)));
const tool = 'flex h-9 items-center gap-1.5 rounded-lg px-2.5 font-medium whitespace-nowrap hover:bg-[color-mix(in_srgb,var(--ink)_9%,transparent)] pointer-coarse:h-11';
</script>

<template>
  <DeskWindow :win="win" :title="title" @close="close">
    <template #icon>
      <FolderIcon v-if="category" :color="category.color" :icon="category.icon" :width="24" />
      <component :is="id === 'favorites' ? Star : TriangleAlert" v-else class="size-[18px] flex-none" />
    </template>
    <template #note><p class="flex-none text-sm text-muted" :class="{ 'max-[419px]:hidden': true, 'max-md:hidden': desktop === 'windows' || sortName || checkingHere, hidden: wide && desktop === 'windows' }">{{ locked ? t('잠김') : status }}</p></template>
    <template v-if="!locked" #tools>
      <!-- 맥은 보기 방식이 앞에, 윈도우 11은 명령이 앞에 온다. -->
      <div class="contents" :class="{ '[&>.look]:order-last [&>.look]:ml-auto': desktop === 'windows' }">
        <div role="group" :aria-label="t('보기 방식')" class="look flex flex-none rounded-[10px] border border-line bg-bg p-[3px]">
          <button v-for="[m, label, icon] in MODES" :key="m" type="button" :aria-label="t(label)" :aria-pressed="mode === m" class="grid h-7 w-9 place-items-center rounded-[7px] aria-pressed:bg-accent aria-pressed:text-on pointer-coarse:h-9 min-[375px]:pointer-coarse:w-10" @click="setMode(id, m)"><component :is="icon" class="size-[18px]" /></button>
        </div>
        <!-- 휴대폰은 자리가 좁아 카테고리 메뉴에 둔다. -->
        <button v-if="!store.offline && (wide || !category)" type="button" :class="tool" :aria-label="t('새로고침')" :data-tip="t('새로고침')" :disabled="turning" @click="refresh"><RefreshCw class="size-[18px]" :class="{ 'animate-spin': turning }" /></button>
        <template v-if="category && !store.offline">
          <button type="button" :class="[tool, { 'max-[374px]:hidden': desktop === 'mac' }]" :aria-label="t('여기에 북마크 추가')" @click="dialog = { kind: 'add', category }"><Plus class="size-[18px]" /><span v-if="desktop === 'windows'">{{ t('추가') }}</span></button>
          <MoreMenu v-if="wide" always :button="ArrowDownWideNarrow" :label="t('정렬')" :items="() => sorts(category)" class="rounded-lg text-ink! hover:bg-[color-mix(in_srgb,var(--ink)_9%,transparent)]" />
          <LockButton v-if="category.hidden" :category="category" />
          <MoreMenu always :label="t('{name} 카테고리 메뉴', { name: category.name })" :items="() => categoryMenu(category!)" class="rounded-lg text-ink! hover:bg-[color-mix(in_srgb,var(--ink)_9%,transparent)]" />
        </template>
        <RouterLink v-else-if="id === 'broken' && !store.offline" to="/status" :class="tool">{{ t('자세히 보기') }}</RouterLink>
      </div>
    </template>

    <div class="@container min-h-0 flex-1 overflow-y-auto bg-bg p-3 md:p-4">
      <div v-if="locked" class="flex min-h-full flex-col items-center justify-center gap-4 py-6 text-center">
        <FolderIcon :color="category!.color" :icon="category!.icon" :width="86" locked />
        <p class="max-w-sm text-base">{{ category!.has_pin ? t('잠긴 카테고리입니다. 비밀번호를 넣으면 북마크가 보입니다.') : t('숫자 6자리 비밀번호를 정하면 북마크를 담을 수 있습니다.') }}</p>
        <button v-if="!store.offline" type="button" class="btn btn-main" @click="askPin(category!)"><LockOpen />{{ unlockName(category!) }}</button>
      </div>
      <template v-else>
        <p v-if="!rows.length" class="px-2 py-3 text-muted">{{ empty }}</p>
        <SiteList v-if="rows.length || category" :key="mode" :mode="mode" :bookmarks="rows" :category="category" :ordering="ordering" :names="category ? undefined : names" :place="category?.id ?? 0" :whole="id === 'broken'" :menu="menu" />
      </template>
    </div>
    <p v-if="wide && desktop === 'windows' && !locked" class="flex-none border-t border-line bg-bg px-4 py-1 text-[13px] text-muted">{{ status }}<template v-if="bad"> · <span class="font-semibold text-warn">{{ t('열리지 않음 {count}개', { count: bad }) }}</span></template></p>
  </DeskWindow>
</template>
