<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue';
import { api, message, type Bookmark, type Category } from '../api';
import { loadBoard, notify, store } from '../store';
import BaseDialog from './BaseDialog.vue';
import ColorPicker, { suggestColor } from './ColorPicker.vue';

const props = defineProps<{ bookmark?: Bookmark }>();
const emit = defineEmits<{ close: [] }>();

const NEW = 0;
const categories = computed(() => store.board!.categories.filter((c) => c.space === store.space));
const url = ref(props.bookmark?.url ?? '');
const title = ref(props.bookmark?.title ?? '');
const favorite = ref(props.bookmark?.is_favorite ?? false);
const last = Number(sessionStorage.getItem(`onelink.category.${store.space}`));
const category = ref(
  props.bookmark?.category_id ?? categories.value.find((c) => c.id === last)?.id ?? categories.value[0]?.id ?? NEW,
);
const newName = ref('');
const newColor = ref(suggestColor(categories.value.map((c) => c.color)));
const error = ref('');
const busy = ref(false);

const found = ref<string[]>([]);
let timer = 0;
let turn = 0;
watch(url, (value) => {
  clearTimeout(timer);
  found.value = [];
  const mine = ++turn;
  if (props.bookmark || !value.includes('.')) return;
  timer = window.setTimeout(async () => {
    const query = new URLSearchParams({ url: value, space: store.space });
    const rows = await api<{ category: string }[]>('GET', `/bookmarks/lookup?${query}`).catch(() => []);
    if (mine === turn) found.value = [...new Set(rows.map((r) => r.category))];
  }, 300);
});
onBeforeUnmount(() => clearTimeout(timer));

async function save() {
  if (busy.value) return;
  busy.value = true;
  error.value = '';
  try {
    if (category.value === NEW) {
      const made = await api<Category>('POST', '/categories', { name: newName.value, color: newColor.value, space: store.space });
      // 뒤이은 북마크 저장이 실패해 다시 눌러도 카테고리가 두 번 생기지 않게 한다.
      store.board!.categories.push(made);
      category.value = made.id;
    }
    const body = { url: url.value, title: title.value, category_id: category.value, is_favorite: favorite.value };
    if (props.bookmark) await api('PATCH', `/bookmarks/${props.bookmark.id}`, body);
    else await api('POST', '/bookmarks', body);
    sessionStorage.setItem(`onelink.category.${store.space}`, String(category.value));
    emit('close');
    loadBoard().catch(notify);
  } catch (e) {
    error.value = message(e);
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <BaseDialog :title="bookmark ? '북마크 수정' : '북마크 추가'" @close="emit('close')">
    <form class="flex flex-col gap-4" @submit.prevent="save">
      <label class="field">주소<input v-model="url" class="input" required autofocus inputmode="url" autocapitalize="off" spellcheck="false" placeholder="https://" /></label>
      <p v-if="found.length" class="font-medium text-warn">이미 등록된 주소입니다: {{ found.join(', ') }}</p>
      <label class="field">이름<input v-model="title" class="input" maxlength="300" placeholder="비워 두면 사이트 제목을 가져옵니다" /></label>
      <div role="group" aria-label="카테고리" class="field gap-2">
        카테고리
        <div class="flex flex-wrap gap-2">
          <button v-for="c in categories" :key="c.id" type="button" class="chip" :aria-pressed="category === c.id" @click="category = c.id">{{ c.name }}</button>
          <button type="button" class="chip" :aria-pressed="category === NEW" @click="category = NEW">새 카테고리</button>
        </div>
        <template v-if="category === NEW">
          <input v-model="newName" class="input" required maxlength="60" aria-label="새 카테고리 이름" placeholder="새 카테고리 이름" />
          <ColorPicker v-model="newColor" />
        </template>
      </div>
      <label class="flex min-h-11 items-center gap-3"><input v-model="favorite" type="checkbox" class="check" />즐겨찾기에도 표시</label>
      <p v-if="error" role="alert" class="font-medium text-bad">{{ error }}</p>
      <div class="flex justify-end gap-2 max-sm:*:flex-1">
        <button type="button" class="btn" @click="emit('close')">취소</button>
        <button class="btn btn-main" :disabled="busy">{{ found.length ? '그래도 추가' : '저장' }}</button>
      </div>
    </form>
  </BaseDialog>
</template>
