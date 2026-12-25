<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue';
import { t } from '../i18n';
import { api, message, type Bookmark, type Category, type Found, type Suggestion } from '../api';
import { loadBoard, notify, store } from '../store';
import ColorPicker, { suggestColor } from './ColorPicker.vue';

const props = defineProps<{ bookmark?: Bookmark; initial?: { url: string; title: string } }>();
const emit = defineEmits<{ cancel: []; saved: [] }>();

const NEW = 0;
const categories = computed(() => store.board!.categories.filter((c) => c.space === store.space));
const url = ref(props.bookmark?.url ?? props.initial?.url ?? '');
const title = ref(props.bookmark?.title ?? props.initial?.title.slice(0, 300) ?? '');
const favorite = ref(props.bookmark?.is_favorite ?? false);
const last = Number(sessionStorage.getItem(`onelink.category.${store.space}`));
const category = ref(
  props.bookmark?.category_id ?? categories.value.find((c) => c.id === last)?.id ?? categories.value[0]?.id ?? NEW,
);
const newName = ref('');
const newColor = ref(suggestColor(categories.value.map((c) => c.color)));
const error = ref('');
const busy = ref(false);

const found = ref<Found[]>([]);
const same = computed(() => found.value.some((f) => !f.similar));
let timer = 0;
let turn = 0;
watch(url, (value) => {
  clearTimeout(timer);
  found.value = [];
  const mine = ++turn;
  if (props.bookmark || !value.includes('.')) return;
  timer = window.setTimeout(async () => {
    const query = new URLSearchParams({ url: value, space: store.space });
    const rows = await api<Found[]>('GET', `/bookmarks/lookup?${query}`).catch(() => []);
    if (mine === turn) found.value = rows;
  }, 300);
}, { immediate: true });

/** 자동 분류. 사용자가 카테고리를 직접 고른 뒤에는 바꾸지 않는다. */
const auto = !props.bookmark && !!store.me?.auto_category;
const picked = ref(false);
const thinking = ref<Promise<void> | null>(null);
const source = ref<Suggestion['source']>(null);
const SOURCES = { history: t('같은 사이트를 담아 둔 카테고리를 골랐습니다.'), rule: t('사이트 종류에 맞춰 골랐습니다.'), ai: t('AI가 골랐습니다.') };
let suggestTimer = 0;
let suggestTurn = 0;
/** 저장이 분류를 기다리는 중이면 풀어 준다. */
let release = () => {};

function pick(id: number) {
  picked.value = true;
  source.value = null;
  category.value = id;
  release();
}

async function suggest() {
  const mine = ++suggestTurn;
  const body = { url: url.value, title: title.value, space: store.space };
  const ask = (more: boolean) => api<Suggestion>('POST', '/bookmarks/suggest', { ...body, ask: more });
  try {
    let answer = await ask(false);
    if (answer.can_ask && mine === suggestTurn && !picked.value) answer = await ask(true);
    if (mine !== suggestTurn || picked.value || !answer.source) return;
    source.value = answer.source;
    category.value = answer.category_id ?? NEW;
    newName.value = answer.new_name ?? '';
  } catch {
    // 주소를 아직 다 쓰지 않았거나 서버가 답하지 못한 경우. 직접 고르면 된다.
  } finally {
    if (mine === suggestTurn) thinking.value = null;
  }
}
watch(url, (value) => {
  clearTimeout(suggestTimer);
  suggestTurn++;
  release();
  thinking.value = null;
  if (!auto || picked.value) return;
  source.value = null;
  if (!/[^\s.]\.[^\s.]{2,}|^https?:\/\/./.test(value)) return;
  // 바로 저장을 눌러도 기다릴 수 있도록 입력이 멈추기 전부터 약속을 만들어 둔다.
  thinking.value = new Promise((done) => {
    release = done;
    suggestTimer = window.setTimeout(() => suggest().then(done), props.initial ? 0 : 700);
  });
}, { immediate: true });
onBeforeUnmount(() => {
  clearTimeout(timer);
  clearTimeout(suggestTimer);
  suggestTurn++;
});

/** moving을 주면 새로 추가하지 않고, 이미 있는 북마크를 고른 카테고리로 옮긴다. */
async function save(moving?: Found) {
  if (busy.value) return;
  busy.value = true;
  error.value = '';
  try {
    if (thinking.value && !picked.value) await thinking.value;
    if (category.value === NEW) {
      if (!newName.value.trim()) throw new Error(t('카테고리를 고르거나 새 카테고리 이름을 입력해 주세요.'));
      const made = await api<Category>('POST', '/categories', { name: newName.value, color: newColor.value, space: store.space });
      // 뒤이은 북마크 저장이 실패해 다시 눌러도 카테고리가 두 번 생기지 않게 한다.
      store.board!.categories.push(made);
      category.value = made.id;
    }
    const body = { url: url.value, title: title.value, category_id: category.value, is_favorite: favorite.value };
    if (moving) await api('PATCH', `/bookmarks/${moving.id}`, { category_id: category.value });
    else if (props.bookmark) await api('PATCH', `/bookmarks/${props.bookmark.id}`, body);
    else await api('POST', '/bookmarks', body);
    sessionStorage.setItem(`onelink.category.${store.space}`, String(category.value));
    emit('saved');
    loadBoard().catch(notify);
  } catch (e) {
    error.value = message(e);
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <form class="flex flex-col gap-4" @submit.prevent="save()">
    <label class="field">{{ t('주소') }}<input v-model="url" class="input" required autofocus inputmode="url" autocapitalize="off" spellcheck="false" placeholder="https://" /></label>
    <div v-if="found.length" role="status">
      <p class="font-medium text-warn">{{ same ? t('이미 등록된 주소입니다.') : t('http·https나 www.만 다른 비슷한 주소가 있습니다.') }}</p>
      <ul>
        <li v-for="f in found.slice(0, 3)" :key="f.id" class="flex flex-wrap items-center gap-x-4">
          <span class="min-w-0 flex-1 truncate">{{ t('{category}의 {title}', { category: f.category, title: f.title }) }}</span>
          <a :href="f.url" target="_blank" rel="noopener noreferrer" class="flex min-h-11 items-center font-semibold text-accent">{{ t('열기') }}</a>
          <button v-if="f.category_id !== category" type="button" class="min-h-11 font-semibold text-accent" :disabled="busy" @click="save(f)">{{ t('고른 카테고리로 이동') }}</button>
        </li>
      </ul>
    </div>
    <label class="field">{{ t('이름') }}<input v-model="title" class="input" maxlength="300" :placeholder="t('비워 두면 사이트 제목을 가져옵니다')" /></label>
    <div role="group" :aria-label="t('카테고리')" class="field gap-2">
      {{ t('카테고리') }}
      <div class="flex flex-wrap gap-2">
        <button v-for="c in categories" :key="c.id" type="button" class="chip" :aria-pressed="category === c.id" @click="pick(c.id)">{{ c.name }}</button>
        <button type="button" class="chip" :aria-pressed="category === NEW" @click="pick(NEW)">{{ t('새 카테고리') }}</button>
      </div>
      <template v-if="category === NEW">
        <input v-model="newName" class="input" maxlength="60" :aria-label="t('새 카테고리 이름')" :placeholder="t('새 카테고리 이름')" @input="picked = true, release()" />
        <ColorPicker v-model="newColor" />
      </template>
      <p v-if="auto && (thinking || source) && !picked" role="status" class="hint">{{ thinking ? t('어울리는 카테고리를 찾고 있습니다.') : SOURCES[source!] }}</p>
    </div>
    <label class="flex min-h-11 items-center gap-3"><input v-model="favorite" type="checkbox" class="check" />{{ t('즐겨찾기에도 표시') }}</label>
    <p v-if="error" role="alert" class="font-medium text-bad">{{ error }}</p>
    <div class="flex justify-end gap-2 max-sm:*:flex-1">
      <button type="button" class="btn" @click="emit('cancel')">{{ t('취소') }}</button>
      <button class="btn btn-main" :disabled="busy">{{ busy && thinking && !picked ? t('분류 중') : same ? t('그래도 추가') : t('저장') }}</button>
    </div>
  </form>
</template>
