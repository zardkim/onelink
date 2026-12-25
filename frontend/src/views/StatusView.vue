<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { api, type Bookmark, type Space, type State } from '../api';
import BookmarkDialog from '../components/BookmarkDialog.vue';
import BrandMark from '../components/BrandMark.vue';
import ConfirmDialog from '../components/ConfirmDialog.vue';
import MoreMenu, { type MenuItem } from '../components/MoreMenu.vue';
import SiteIcon from '../components/SiteIcon.vue';
import { change, checkSite, loadBoard, notify, store } from '../store';

const GROUPS: { title: string; text: string; has: (b: Bookmark) => boolean }[] = [
  { title: '장애', text: '두 번 이상 접속하지 못했거나 사이트가 오류를 냈습니다.', has: is('down') },
  { title: '페이지 없음', text: '주소가 바뀌었거나 없어진 페이지입니다. 주소를 고치거나 삭제하세요.', has: is('gone') },
  { title: '제한', text: '사이트는 살아 있지만 로그인이 필요하거나 서버의 접속을 막습니다. 브라우저에서는 열릴 수 있습니다.', has: is('limited') },
  { title: '다시 확인 예정', text: '방금 접속하지 못했습니다. 잠깐의 끊김일 수 있어 5분쯤 뒤 다시 확인하고, 그때도 안 되면 장애로 표시합니다.', has: (b) => b.retrying },
  { title: '확인하지 못함', text: '서버가 접속하지 않는 주소입니다. 공유기나 NAS는 관리자가 내부망 접속을 켜면 확인합니다.', has: (b) => b.state === 'unknown' && !b.retrying && !!b.reason },
  { title: '확인에서 제외', text: '직접 제외한 사이트입니다.', has: (b) => !b.check_enabled },
];
function is(state: State) {
  return (b: Bookmark) => b.state === state;
}

const dialog = ref<{ kind: 'edit' | 'remove'; bookmark: Bookmark } | null>(null);
const waiting = ref(0);
const names = computed(() => new Map(store.board?.categories.map((c) => [c.id, c]) ?? []));
const mine = computed(() => (store.board?.bookmarks ?? []).filter((b) => names.value.get(b.category_id)?.space === store.space));
const groups = computed(() => GROUPS.map((g) => ({ ...g, rows: mine.value.filter(g.has) })).filter((g) => g.rows.length));
const count = (state: State) => mine.value.filter(is(state)).length;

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

const when = (b: Bookmark) => (b.checked_at ? new Date(b.checked_at).toLocaleString('ko-KR', { month: 'long', day: 'numeric', hour: 'numeric', minute: '2-digit' }) : '');

function menu(bookmark: Bookmark): MenuItem[] {
  return [
    ...(bookmark.check_enabled ? [{ label: '다시 확인', run: () => checkSite(bookmark) }] : []),
    { label: '수정', run: () => (dialog.value = { kind: 'edit', bookmark }) },
    { label: bookmark.check_enabled ? '접속 확인에서 제외' : '접속 확인에 포함', run: () => change('PATCH', `/bookmarks/${bookmark.id}`, { check_enabled: !bookmark.check_enabled }).then(follow) },
    { label: '삭제', bad: true, run: () => (dialog.value = { kind: 'remove', bookmark }) },
  ];
}
const SPACES: [Space, string][] = [['personal', '개인'], ['work', '업무']];
</script>

<template>
  <header class="flex items-center gap-4 border-b border-line px-4 py-3 md:px-10 md:py-4">
    <RouterLink to="/" class="flex min-h-11 items-center"><BrandMark /></RouterLink>
    <RouterLink to="/" class="ml-auto flex min-h-11 items-center font-semibold text-accent">북마크로 돌아가기</RouterLink>
  </header>
  <main v-if="store.board" class="mx-auto flex max-w-[920px] flex-col gap-6 px-4 pt-8 pb-14 text-base md:px-6">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h1 class="text-3xl">사이트 상태</h1>
      <button type="button" class="btn" :disabled="waiting > 0" @click="checkAll">{{ waiting ? `${waiting}개 확인 중` : '모두 다시 확인' }}</button>
    </div>
    <div v-if="store.me?.work_enabled" role="group" aria-label="공간" class="flex gap-2">
      <button v-for="[id, name] in SPACES" :key="id" type="button" class="chip" :aria-pressed="store.space === id" @click="store.space = id">{{ name }}</button>
    </div>
    <div>
      <p role="status" class="font-medium">전체 {{ mine.length }}개 중 정상 {{ count('ok') }}개, 장애 {{ count('down') }}개, 없음 {{ count('gone') }}개, 제한 {{ count('limited') }}개</p>
      <p class="text-muted">OneLink 서버에서 접속한 결과입니다. 지금 쓰는 기기에서는 다를 수 있습니다.</p>
    </div>
    <section v-for="g in groups" :key="g.title" class="border-t border-line pt-6">
      <h2 class="text-lg">{{ g.title }} {{ g.rows.length }}개</h2>
      <p class="mb-3 text-muted">{{ g.text }}</p>
      <ul>
        <li v-for="b in g.rows" :key="b.id" class="row flex min-h-14 items-center gap-3 rounded-lg hover:bg-soft md:-mx-2 md:px-2">
          <a :href="b.url" target="_blank" rel="noopener noreferrer" class="flex min-w-0 flex-1 items-center gap-3 py-1.5">
            <SiteIcon :bookmark="b" :size="24" />
            <span class="min-w-0">
              <span class="block truncate font-medium">{{ b.title }}</span>
              <span class="block truncate text-sm text-muted">{{ [b.check_enabled && b.reason, names.get(b.category_id)?.name, b.check_enabled && when(b)].filter(Boolean).join(', ') }}</span>
            </span>
          </a>
          <MoreMenu :label="`${b.title} 메뉴`" :items="menu(b)" />
        </li>
      </ul>
    </section>
    <p v-if="!groups.length && !waiting" class="text-muted">문제가 있는 사이트가 없습니다.</p>
  </main>
  <template v-if="dialog && store.board">
    <BookmarkDialog v-if="dialog.kind === 'edit'" :bookmark="dialog.bookmark" @close="dialog = null" />
    <ConfirmDialog v-else title="북마크 삭제" :text="`'${dialog.bookmark.title}'을(를) 삭제할까요?`" action="삭제" @confirm="change('DELETE', `/bookmarks/${dialog!.bookmark.id}`)" @close="dialog = null" />
  </template>
</template>
