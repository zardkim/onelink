<script setup lang="ts">
import { CircleCheck, CircleHelp, Eye, EyeOff, Pencil, RefreshCw, Trash2 } from '@lucide/vue';
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { formatDate, t } from '../i18n';
import { api, type Bookmark, type State } from '../api';
import BookmarkDialog from '../components/BookmarkDialog.vue';
import ConfirmDialog from '../components/ConfirmDialog.vue';
import MoreMenu from '../components/MoreMenu.vue';
import SpaceChips from '../components/SpaceChips.vue';
import PageFrame from '../components/PageFrame.vue';
import SiteIcon from '../components/SiteIcon.vue';
import { holdMenu, type MenuItem } from '../menu';
import { change, checkSite, loadBoard, notify, store } from '../store';

const GROUPS: { title: string; text: string; has: (b: Bookmark) => boolean; confirm?: boolean }[] = [
  { title: t('장애'), text: t('두 번 이상 접속하지 못했거나 사이트가 오류를 냈습니다.'), has: is('down') },
  { title: t('페이지 없음'), text: t('주소가 바뀌었거나 없어진 페이지입니다. 주소를 고치거나 삭제하세요.'), has: is('gone') },
  { title: t('제한'), text: t('사이트는 살아 있지만 로그인이 필요하거나 서버의 접속을 막습니다. 브라우저에서는 열릴 수 있습니다.'), has: is('limited'), confirm: true },
  { title: t('다시 확인 예정'), text: t('방금 접속하지 못했습니다. 잠깐의 끊김일 수 있어 5분쯤 뒤 다시 확인하고, 그때도 안 되면 장애로 표시합니다.'), has: (b) => b.retrying },
  { title: t('확인하지 못함'), text: t('서버가 접속하지 않는 주소입니다. 공유기나 NAS는 관리자가 내부망 접속을 켜면 확인합니다.'), has: (b) => b.state === 'unknown' && !b.retrying && !!b.reason },
  { title: t('정상으로 바꾼 사이트'), text: t('서버의 접속은 막지만 직접 정상이라고 확인한 사이트입니다. 장애가 나면 다시 알려 줍니다.'), has: (b) => b.confirmed },
  { title: t('확인에서 제외'), text: t('직접 제외한 사이트입니다.'), has: (b) => !b.check_enabled },
];
function is(state: State) {
  return (b: Bookmark) => b.state === state;
}

const dialog = ref<{ kind: 'edit' | 'remove'; bookmark: Bookmark } | null>(null);
const waiting = ref(0);
const names = computed(() => new Map(store.board?.categories.filter((c) => !c.hidden).map((c) => [c.id, c]) ?? []));
const mine = computed(() => (store.board?.bookmarks ?? []).filter((b) => names.value.get(b.category_id)?.space === store.space));
const groups = computed(() => GROUPS.map((g) => ({ ...g, rows: mine.value.filter(g.has) })).filter((g) => g.rows.length));
const count = (state: State) => mine.value.filter(is(state)).length;
const totals = computed(() => [
  [t('전체'), mine.value.length, '', undefined], [t('정상'), count('ok'), '', undefined], [t('장애'), count('down'), 'text-warn', GROUPS[0]!.text], [t('없음'), count('gone'), 'text-warn', GROUPS[1]!.text], [t('제한'), count('limited'), '', GROUPS[2]!.text],
] as const);

let timer = 0;
let alive = true;
async function follow() {
  clearTimeout(timer);
  try {
    waiting.value = (await api<{ waiting: number }>('GET', '/status')).waiting;
    await loadBoard(0);
  } catch (e) {
    waiting.value = 0;
    return notify(e);
  }
  if (alive && waiting.value) timer = window.setTimeout(follow, 2500);
}
onMounted(follow);
onBeforeUnmount(() => {
  alive = false;
  clearTimeout(timer);
});

async function checkAll() {
  try {
    waiting.value = (await api<{ waiting: number }>('POST', '/status/check-all')).waiting;
  } catch (e) {
    return notify(e);
  }
  timer = window.setTimeout(follow, 1500);
}

const when = (b: Bookmark) => (b.checked_at ? formatDate(b.checked_at, { month: 'long', day: 'numeric', hour: 'numeric', minute: '2-digit' }) : '');

const confirm = (b: Bookmark, limited_ok: boolean) => change('PATCH', `/bookmarks/${b.id}`, { limited_ok });

function menu(bookmark: Bookmark): MenuItem[] {
  return [
    ...(bookmark.check_enabled ? [{ label: t('다시 확인'), icon: RefreshCw, run: () => checkSite(bookmark) }] : []),
    ...(bookmark.state === 'limited' ? [{ label: t('정상으로 바꾸기'), icon: CircleCheck, run: () => confirm(bookmark, true) }] : []),
    ...(bookmark.confirmed ? [{ label: t('정상으로 바꾼 것 취소'), icon: CircleHelp, run: () => confirm(bookmark, false) }] : []),
    { label: t('수정'), icon: Pencil, run: () => (dialog.value = { kind: 'edit', bookmark }) },
    { label: bookmark.check_enabled ? t('접속 확인에서 제외') : t('접속 확인에 포함'), icon: bookmark.check_enabled ? EyeOff : Eye, run: () => change('PATCH', `/bookmarks/${bookmark.id}`, { check_enabled: !bookmark.check_enabled }).then(follow) },
    { label: t('삭제'), icon: Trash2, bad: true, run: () => (dialog.value = { kind: 'remove', bookmark }) },
  ];
}
</script>

<template>
  <PageFrame>
  <main v-if="store.board" class="mx-auto flex max-w-[1100px] flex-col gap-4 px-4 pt-8 pb-14 text-base md:px-6">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h1 class="text-3xl">{{ t('사이트 상태') }}</h1>
      <button type="button" class="btn" :data-tip="t('등록한 사이트에 모두 다시 접속해 봅니다.')" :disabled="waiting > 0" @click="checkAll"><RefreshCw :class="{ 'motion-safe:animate-spin': waiting }" />{{ waiting ? t('{count}개 확인 중', { count: waiting }) : t('모두 다시 확인') }}</button>
    </div>
    <SpaceChips />
    <p role="status" class="sr-only">{{ t('전체 {total}개 중 정상 {ok}개, 장애 {down}개, 없음 {gone}개, 제한 {limited}개', { total: mine.length, ok: count('ok'), down: count('down'), gone: count('gone'), limited: count('limited') }) }}</p>
    <dl aria-hidden="true" class="card grid grid-cols-5 divide-x divide-line text-center">
      <div v-for="[name, n, color, tip] in totals" :key="name" class="py-3" :data-tip="tip"><dt class="text-sm text-muted">{{ name }}</dt><dd class="text-2xl font-bold" :class="n ? color : 'text-muted'">{{ n }}</dd></div>
    </dl>
    <p class="text-muted">{{ t('OneLink 서버에서 접속한 결과입니다. 지금 쓰는 기기에서는 다를 수 있습니다.') }}</p>
    <section v-for="g in groups" :key="g.title" class="card">
      <div class="card-head">
        <h2 class="text-lg">{{ t('{title} {count}개', { title: g.title, count: g.rows.length }) }}</h2>
        <p class="text-muted">{{ g.text }}</p>
      </div>
      <table class="w-full text-left md:table-fixed">
        <thead class="border-b border-line text-sm text-muted max-md:sr-only">
          <tr>
            <th scope="col" class="px-5 py-2 font-semibold">{{ t('사이트') }}</th>
            <th scope="col" class="w-[28%] px-3 font-semibold">{{ t('이유') }}</th>
            <th scope="col" class="w-[16%] px-3 font-semibold">{{ t('카테고리') }}</th>
            <th scope="col" class="w-[170px] px-3 font-semibold">{{ t('확인한 시각') }}</th>
            <td :class="g.confirm ? 'w-[200px]' : 'w-14'" />
          </tr>
        </thead>
        <tbody class="rows">
          <tr v-for="b in g.rows" :key="b.id" class="row pointer-coarse:select-none [-webkit-touch-callout:none]" v-on="holdMenu(t('{name} 메뉴', { name: b.title }), () => menu(b))">
            <td class="pl-4 max-md:w-full max-md:max-w-0 md:pl-5">
              <a :href="b.url" target="_blank" rel="noopener noreferrer" class="flex min-h-14 items-center gap-3 py-1.5">
                <SiteIcon :bookmark="b" :size="24" />
                <span class="min-w-0">
                  <span class="block truncate font-medium">{{ b.title }}</span>
                  <span class="block truncate text-sm text-muted md:hidden">{{ [b.check_enabled && b.reason, names.get(b.category_id)?.name, b.check_enabled && when(b)].filter(Boolean).join(', ') }}</span>
                </span>
              </a>
            </td>
            <td class="px-3 text-sm max-md:hidden">{{ b.check_enabled ? b.reason : '' }}</td>
            <td class="truncate px-3 text-sm max-md:hidden">{{ names.get(b.category_id)?.name }}</td>
            <td class="px-3 text-sm text-muted max-md:hidden">{{ b.check_enabled ? when(b) : '' }}</td>
            <td class="px-1"><div class="flex items-center justify-end gap-1"><button v-if="g.confirm" type="button" class="btn min-h-10! bg-bg! px-3! text-sm" :aria-label="t('{name}: 정상으로 바꾸기', { name: b.title })" :data-tip="t('직접 열어 보니 정상이면 누르세요. 물음표가 사라지고, 나중에 장애가 나면 다시 알려 줍니다.')" @click="confirm(b, true)"><CircleCheck /><span class="max-md:hidden">{{ t('정상으로 바꾸기') }}</span></button><MoreMenu :label="t('{name} 메뉴', { name: b.title })" :items="() => menu(b)" /></div></td>
          </tr>
        </tbody>
      </table>
    </section>
    <p v-if="!groups.length && !waiting" class="card p-5">{{ t('문제가 있는 사이트가 없습니다.') }}</p>
  </main>
  </PageFrame>
  <template v-if="dialog && store.board">
    <BookmarkDialog v-if="dialog.kind === 'edit'" :bookmark="dialog.bookmark" @close="dialog = null" />
    <ConfirmDialog v-else :title="t('북마크 삭제')" :text="t('‘{name}’을(를) 삭제할까요? 30일 안에는 관리자가 휴지통에서 되돌릴 수 있습니다.', { name: dialog.bookmark.title })" :action="t('삭제')" @confirm="change('DELETE', `/bookmarks/${dialog!.bookmark.id}`)" @close="dialog = null" />
  </template>
</template>
