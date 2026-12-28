<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, useId, watch } from 'vue';
import { ChevronDown, Smartphone } from '@lucide/vue';
import { t } from '../i18n';
import { api, type Bookmark, type Category, type Found, type Suggestion } from '../api';
import { loadBoard, notify, store } from '../store';
import { isShut } from '../locks';
import { knownApp, openApp } from '../appLink';
import { touch } from '../sortable';
import CategorySelect from './CategorySelect.vue';
import ColorPicker, { suggestColor } from './ColorPicker.vue';

const props = defineProps<{ bookmark?: Bookmark; initial?: { url: string; title: string }; /** 처음에 골라 둘 카테고리 */ into?: Category }>();
const emit = defineEmits<{ cancel: []; saved: [] }>();

const NEW = 0;
const field = useId();
const nameBox = ref<HTMLInputElement | null>(null);
const categories = computed(() => store.board!.categories.filter((c) => c.space === store.space && !isShut(c)));
const url = ref(props.bookmark?.url ?? props.initial?.url ?? '');
const title = ref(props.bookmark?.title ?? props.initial?.title.slice(0, 300) ?? '');
const favorite = ref(props.bookmark?.is_favorite ?? false);
const last = Number(sessionStorage.getItem(`onelink.category.${store.space}`));
const category = ref(
  props.bookmark?.category_id ?? props.into?.id ?? (categories.value.find((c) => c.id === last) ?? categories.value.find((c) => !c.hidden))?.id ?? NEW,
);
/** 히든 카테고리에 담을 때는 즐겨찾기를 묻지 않고, 골랐던 자리로 기억하지도 않는다. */
const secret = computed(() => !!categories.value.find((c) => c.id === category.value)?.hidden);
const newName = ref('');
const newColor = ref(suggestColor(categories.value.map((c) => c.color)));
const busy = ref(false);
/** 휴대폰에서 열기 */
const app = ref(props.bookmark?.app_url ?? '');
const openIn = ref(props.bookmark?.open_in ?? 'ask');
/** 앱 주소를 지우면 앱으로 열 수 없다. */
const opens = computed({ get: () => (openIn.value === 'app' && !app.value.trim() ? 'ask' : openIn.value), set: (value) => (openIn.value = value) });
const known = computed(() => knownApp(url.value.trim()));
const appOpen = !!app.value || openIn.value !== 'ask';

const found = ref<Found[]>([]);
const same = computed(() => found.value.some((f) => !f.similar));
let timer = 0;
let turn = 0;
watch(url, (value) => {
  clearTimeout(timer);
  found.value = [];
  const mine = ++turn;
  if (props.bookmark || props.into?.hidden || !value.includes('.')) return;
  timer = window.setTimeout(async () => {
    const query = new URLSearchParams({ url: value, space: store.space });
    const rows = await api<Found[]>('GET', `/bookmarks/lookup?${query}`).catch(() => []);
    if (mine === turn) found.value = rows;
  }, 300);
}, { immediate: true });

/** 자동 분류. 사용자가 카테고리를 직접 고른 뒤에는 바꾸지 않는다. */
const auto = !props.bookmark && !!store.me?.auto_category;
const picked = ref(!!props.into);
const thinking = ref<Promise<void> | null>(null);
const source = ref<Suggestion['source']>(null);
const SOURCES = { history: t('같은 사이트를 담아 둔 카테고리를 골랐습니다.'), rule: t('사이트 종류에 맞춰 골랐습니다.'), ai: t('AI가 골랐습니다.') };
let suggestTimer = 0;
let suggestTurn = 0;
/** 저장이 분류를 기다리는 중이면 풀어 준다. */
let release = () => {};

function pick(id: number, name?: string) {
  picked.value = true;
  source.value = null;
  category.value = id;
  if (name) newName.value = name;
  else if (id === NEW) nextTick(() => nameBox.value?.focus());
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
  try {
    if (thinking.value && !picked.value) await thinking.value;
    if (category.value === NEW) {
      if (!newName.value.trim()) throw new Error(t('카테고리를 고르거나 새 카테고리 이름을 입력해 주세요.'));
      const made = await api<Category>('POST', '/categories', { name: newName.value, color: newColor.value, space: store.space });
      // 뒤이은 북마크 저장이 실패해 다시 눌러도 카테고리가 두 번 생기지 않게 한다.
      store.board!.categories.push(made);
      category.value = made.id;
    }
    const body = { url: url.value, title: title.value, category_id: category.value, is_favorite: favorite.value, app_url: app.value, open_in: opens.value };
    if (moving) await api('PATCH', `/bookmarks/${moving.id}`, { category_id: category.value });
    else if (props.bookmark) await api('PATCH', `/bookmarks/${props.bookmark.id}`, body);
    else await api('POST', '/bookmarks', body);
    if (!secret.value) sessionStorage.setItem(`onelink.category.${store.space}`, String(category.value));
    emit('saved');
    loadBoard().catch(notify);
  } catch (e) {
    notify(e);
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
    <div class="field gap-2">
      <label :for="field">{{ t('카테고리') }}</label>
      <CategorySelect :id="field" :value="category" :categories="categories" @pick="pick" />
      <template v-if="category === NEW">
        <input ref="nameBox" v-model="newName" class="input" maxlength="60" :aria-label="t('새 카테고리 이름')" :placeholder="t('새 카테고리 이름')" @input="picked = true, release()" />
        <ColorPicker v-model="newColor" />
      </template>
      <p v-if="auto && (thinking || source) && !picked" role="status" class="hint">{{ thinking ? t('어울리는 카테고리를 찾고 있습니다.') : SOURCES[source!] }}</p>
    </div>
    <label v-if="!secret" class="flex min-h-11 items-center gap-3"><input v-model="favorite" type="checkbox" class="check" />{{ t('즐겨찾기에도 표시') }}</label>
    <details :open="appOpen" class="group rounded-xl border border-line">
      <summary class="flex min-h-11 cursor-pointer list-none items-center gap-2.5 px-3.5 font-medium [&::-webkit-details-marker]:hidden"><Smartphone class="size-[18px] text-muted" />{{ t('휴대폰에서 열기') }}<ChevronDown class="ml-auto size-4 text-muted group-open:rotate-180" /></summary>
      <div class="flex flex-col gap-3 px-3.5 pb-3.5">
        <label class="field">{{ t('앱 주소') }}<input v-model="app" class="input" maxlength="2000" inputmode="url" autocapitalize="off" autocomplete="off" spellcheck="false" :placeholder="t('예: {address}', { address: known || 'youtube://' })" :aria-describedby="`${field}-app`" /></label>
        <div v-if="(known && app !== known) || (touch && app)" class="flex flex-wrap gap-2">
          <button v-if="known && app !== known" type="button" class="btn min-h-10! px-3.5! text-sm pointer-coarse:min-h-11!" :data-tip="known" @click="app = known">{{ t('추천 주소 넣기') }}</button>
          <button v-if="touch && app" type="button" class="btn min-h-10! px-3.5! text-sm pointer-coarse:min-h-11!" :disabled="!/^(?!(https?|javascript|data|file|blob):)[a-z][a-z0-9+.-]*:/i.test(app.trim())" @click="openApp(app.trim())"><Smartphone />{{ t('앱이 열리는지 확인') }}</button>
        </div>
        <p :id="`${field}-app`" class="hint">{{ t('앱으로 열려면 앱 주소가 필요합니다. PC에서는 언제나 웹으로 열립니다.') }}</p>
        <fieldset>
          <legend class="font-medium">{{ t('누르면') }}</legend>
          <label class="flex min-h-11 items-center gap-3"><input v-model="opens" type="radio" class="check" value="ask" />{{ app.trim() ? t('앱과 웹 중에서 고르기') : t('휴대폰이 정하는 대로 열기') }}</label>
          <label v-if="app.trim()" class="flex min-h-11 items-center gap-3"><input v-model="opens" type="radio" class="check" value="app" />{{ t('바로 앱으로 열기') }}</label>
          <label class="flex min-h-11 items-center gap-3"><input v-model="opens" type="radio" class="check" value="web" />{{ t('바로 웹으로 열기') }}</label>
        </fieldset>
      </div>
    </details>
    <div class="flex justify-end gap-2 max-sm:*:flex-1">
      <button type="button" class="btn" @click="emit('cancel')">{{ t('취소') }}</button>
      <button class="btn btn-main" :disabled="busy">{{ busy && thinking && !picked ? t('분류 중') : same ? t('그래도 추가') : t('저장') }}</button>
    </div>
  </form>
</template>
