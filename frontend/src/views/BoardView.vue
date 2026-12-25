<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { t } from '../i18n';
import type { Bookmark, Category } from '../api';
import BookmarkDialog from '../components/BookmarkDialog.vue';
import BrandMark from '../components/BrandMark.vue';
import CategoryDialog from '../components/CategoryDialog.vue';
import CategorySection from '../components/CategorySection.vue';
import ConfirmDialog from '../components/ConfirmDialog.vue';
import DeleteCategoryDialog from '../components/DeleteCategoryDialog.vue';
import SiteIcon from '../components/SiteIcon.vue';
import ToolLinks from '../components/ToolLinks.vue';
import { reorder, shift } from '../ordering';
import { touch, useSortable } from '../sortable';
import { change, loadBoard, notify, saveMe, store } from '../store';
import { opposite } from '../themes';

type Dialog =
  | { kind: 'add' }
  | { kind: 'edit'; bookmark: Bookmark }
  | { kind: 'remove'; bookmark: Bookmark }
  | { kind: 'category'; category: Category }
  | { kind: 'delete-category'; category: Category };
const dialog = ref<Dialog | null>(null);
const query = ref('');
const arranging = ref(false);
const search = ref<HTMLInputElement | null>(null);
const grid = ref<HTMLElement | null>(null);

const searching = computed(() => query.value.trim() !== '');
const categories = computed(() => store.board?.categories.filter((c) => c.space === store.space) ?? []);
const matches = computed(() => {
  const words = query.value.toLowerCase().split(/\s+/).filter(Boolean);
  return (store.board?.bookmarks ?? []).filter((b) => words.every((w) => `${b.title} ${b.url}`.toLowerCase().includes(w)));
});
const sections = computed(() =>
  categories.value
    .map((category) => ({ category, bookmarks: matches.value.filter((b) => b.category_id === category.id) }))
    .filter((s) => !searching.value || s.bookmarks.length),
);
const broken = computed(() => {
  const here = new Set(categories.value.map((c) => c.id));
  return (store.board?.bookmarks ?? []).filter((b) => (b.state === 'gone' || b.state === 'down') && here.has(b.category_id)).length;
});
const favorites = computed(() => {
  const here = new Set(categories.value.map((c) => c.id));
  return (store.board?.bookmarks ?? []).filter((b) => b.is_favorite && here.has(b.category_id));
});

function orderBookmarks(categoryId: number, ids: number[]) {
  store.board!.bookmarks = reorder(store.board!.bookmarks, ids, (b) => ({ ...b, category_id: categoryId }));
  change('PUT', '/bookmarks/order', { category_id: categoryId, ids });
}
function orderCategories(ids: number[]) {
  store.board!.categories = reorder(store.board!.categories, ids, (c) => c);
  change('PUT', '/categories/order', { space: store.space, ids });
}
const ordering = computed(() => !searching.value && !store.offline && (!touch || arranging.value));
useSortable(grid, () => ordering.value, { group: 'categories', handle: '.handle', touchHandle: '.category-grip' }, (_, ids) => orderCategories(ids));

const flipTheme = () => saveMe({ theme: opposite(store.me!.theme) }).catch(notify);

function shortcut(event: KeyboardEvent) {
  const typing = (event.target as HTMLElement).closest('input, textarea, dialog');
  if (event.key === '/' && !typing && !event.ctrlKey && !event.metaKey) {
    event.preventDefault();
    search.value?.focus();
  }
}
onMounted(() => {
  addEventListener('keydown', shortcut);
  loadBoard().catch((e) => store.offline || notify(e));
});
onBeforeUnmount(() => removeEventListener('keydown', shortcut));
</script>

<template>
  <header class="bar flex flex-wrap items-center gap-x-5 gap-y-2.5 px-4 py-3 md:px-8">
    <h1><BrandMark /></h1>
    <div v-if="store.me?.work_enabled" role="group" :aria-label="t('공간')" class="flex gap-1 rounded-[10px] bg-soft p-[3px]">
      <button v-for="[id, name] in [['personal', t('개인')], ['work', t('업무')]] as const" :key="id" type="button" :aria-pressed="store.space === id" class="min-h-[38px] rounded-lg px-4 pointer-coarse:min-h-11 text-sm font-semibold aria-pressed:bg-white aria-pressed:text-[#17181c]" @click="store.space = id">{{ name }}</button>
    </div>
    <ToolLinks v-if="!store.offline" class="max-xl:order-last max-xl:-my-1.5 max-xl:w-full" />
    <label class="flex h-[46px] items-center gap-2.5 rounded-[10px] bg-bg px-3.5 text-ink focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-white max-md:order-1 max-md:w-full md:mx-auto md:min-w-[180px] md:w-full md:max-w-[480px] md:flex-1">
      <svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><circle cx="8" cy="8" r="5.2" /><path d="M12 12l3.6 3.6" /></svg>
      <input ref="search" v-model="query" type="search" :aria-label="t('북마크 검색')" :placeholder="t('이름이나 주소로 검색')" class="min-w-0 flex-1 bg-transparent text-base text-ink outline-none placeholder:text-ink placeholder:opacity-70" @keydown.esc="query = ''" />
    </label>
    <div v-if="!store.offline" class="flex items-center gap-2 max-md:-mr-2.5 max-md:ml-auto max-md:gap-0">
      <button type="button" class="btn border-transparent bg-white text-[#17181c] max-md:hidden" @click="dialog = { kind: 'add' }">{{ t('추가') }}</button>
      <button type="button" class="icon-btn" :aria-label="t('라이트·다크 테마 전환')" @click="flipTheme">
        <svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="7" fill="none" stroke="currentColor" stroke-width="1.7" /><path d="M10 3a7 7 0 0 1 0 14z" fill="currentColor" /></svg>
      </button>
      <RouterLink to="/settings" class="icon-btn" :aria-label="t('설정')">
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><path d="M3 6h7M14 6h3M3 14h3M10 14h7" /><circle cx="12" cy="6" r="2" /><circle cx="8" cy="14" r="2" /></svg>
      </RouterLink>
    </div>
  </header>

  <nav v-if="favorites.length && !searching" :aria-label="t('즐겨찾기')" class="border-b border-line bg-bg">
    <div class="flex overflow-x-auto px-3 py-2 md:flex-wrap md:gap-x-1 md:overflow-visible md:px-6">
      <a v-for="b in favorites" :key="b.id" :href="b.url" target="_blank" rel="noopener noreferrer" :title="b.title" class="flex items-center rounded-[10px] font-medium hover:bg-soft max-md:w-[76px] max-md:flex-none max-md:flex-col max-md:gap-1.5 max-md:p-1 max-md:text-[13px] md:min-h-12 md:max-w-60 md:gap-2.5 md:pr-3.5 md:pl-2.5">
        <SiteIcon :bookmark="b" :size="28" />
        <span class="max-w-full truncate">{{ b.title }}</span>
      </a>
    </div>
  </nav>

  <main class="mx-auto max-w-[1600px] px-3 pt-3 pb-28 md:px-8 md:pt-6 md:pb-14">
    <RouterLink v-if="broken && !searching && !store.offline" to="/status" class="card mb-3 flex min-h-11 w-fit items-center border-warn px-4 font-semibold text-accent md:mb-4">{{ t('열리지 않는 사이트 {count}개 확인하기', { count: broken }) }}</RouterLink>
    <div ref="grid" class="gap-x-4 md:columns-[270px]">
      <CategorySection
        v-for="s in sections" :key="s.category.id" :category="s.category" :bookmarks="s.bookmarks" :searching="searching" :ordering="ordering"
        @arrange="arranging = true"
        @edit-category="dialog = { kind: 'category', category: s.category }"
        @delete-category="dialog = { kind: 'delete-category', category: s.category }"
        @move-category="(by) => orderCategories(shift(categories.map((c) => c.id), s.category.id, by))"
        @edit="(bookmark) => (dialog = { kind: 'edit', bookmark })"
        @remove="(bookmark) => (dialog = { kind: 'remove', bookmark })"
        @order="orderBookmarks"
      />
    </div>
    <p v-if="searching && store.board && !sections.length" class="card p-5">{{ t('검색 결과가 없습니다. 다른 이름이나 주소로 찾아보세요.') }}</p>
    <div v-else-if="store.board && !categories.length" class="card mx-auto mt-10 flex max-w-md flex-col items-center gap-4 px-6 py-14 text-center">
      <h2 class="text-2xl">{{ t('첫 북마크를 추가해 보세요') }}</h2>
      <p class="text-muted">{{ t('자주 가는 사이트 주소를 넣고, 담아 둘 카테고리를 만들면 됩니다.') }}</p>
      <button v-if="!store.offline" type="button" class="btn btn-main" @click="dialog = { kind: 'add' }">{{ t('북마크 추가') }}</button>
    </div>
  </main>

  <div v-if="touch && ordering" class="fixed inset-x-0 bottom-0 z-10 flex items-center gap-4 border-t border-line bg-bg px-4 pt-3 pb-[calc(12px+env(safe-area-inset-bottom))]">
    <p class="min-w-0 flex-1">{{ t('손잡이를 끌어 순서를 바꾸세요.') }}</p>
    <button type="button" class="btn btn-main" @click="arranging = false">{{ t('완료') }}</button>
  </div>
  <button v-else-if="store.board && !store.offline" type="button" :aria-label="t('북마크 추가')" class="fixed right-[calc(16px+env(safe-area-inset-right))] bottom-[calc(24px+env(safe-area-inset-bottom))] grid size-14 place-items-center rounded-2xl bg-accent text-on shadow-lg md:hidden" @click="dialog = { kind: 'add' }">
    <svg width="24" height="24" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14" /></svg>
  </button>

  <template v-if="dialog && store.board">
    <BookmarkDialog v-if="dialog.kind === 'add'" @close="dialog = null" />
    <BookmarkDialog v-else-if="dialog.kind === 'edit'" :bookmark="dialog.bookmark" @close="dialog = null" />
    <ConfirmDialog v-else-if="dialog.kind === 'remove'" :title="t('북마크 삭제')" :text="t('‘{name}’을(를) 삭제할까요?', { name: dialog.bookmark.title })" :action="t('삭제')" @confirm="change('DELETE', `/bookmarks/${dialog.bookmark.id}`)" @close="dialog = null" />
    <CategoryDialog v-else-if="dialog.kind === 'category'" :category="dialog.category" @close="dialog = null" />
    <DeleteCategoryDialog v-else-if="dialog.kind === 'delete-category'" :category="dialog.category" @close="dialog = null" />
  </template>
</template>
