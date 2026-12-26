<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, useId } from 'vue';
import { Check, ChevronDown, Plus } from '@lucide/vue';
import { t } from '../i18n';
import type { Category } from '../api';
import { found } from '../hangul';

/** 이름을 쳐서 찾는 카테고리 선택. value가 0이면 새 카테고리다. */
const props = defineProps<{ id: string; value: number; categories: Category[] }>();
const emit = defineEmits<{ pick: [id: number, name?: string] }>();

const NEW = 0;
const list = useId();
const input = ref<HTMLInputElement | null>(null);
const panel = ref<HTMLElement | null>(null);
const open = ref(false);
/** 찾는 말. 치기 전에는 null이고 고른 이름이 보인다. */
const query = ref<string | null>(null);
const active = ref(0);

const chosen = computed(() => props.categories.find((c) => c.id === props.value));
const name = computed(() => chosen.value?.name ?? t('새 카테고리'));
const rows = computed(() => (query.value?.trim() ? props.categories.filter((c) => found(c.name, query.value!)) : props.categories));
const typed = computed(() => (query.value ?? '').trim());
const exists = computed(() => props.categories.some((c) => c.name.toLowerCase() === typed.value.toLowerCase()));
const makes = computed(() => (typed.value && !exists.value ? typed.value.slice(0, 60) : ''));

/** 휴대폰 자판이 올라오면 보이는 높이가 줄어든다. 위아래 중 넓은 쪽에 펼친다. */
function place() {
  if (!open.value || !input.value || !panel.value) return;
  const box = input.value.getBoundingClientRect();
  const view = visualViewport;
  const top = view?.offsetTop ?? 0;
  const below = top + (view?.height ?? innerHeight) - box.bottom - 12;
  const above = box.top - top - 12;
  const up = below < 220 && above > below;
  Object.assign(panel.value.style, {
    left: `${box.left}px`,
    width: `${box.width}px`,
    maxHeight: `${Math.max(96, Math.min(300, up ? above : below))}px`,
    top: up ? 'auto' : `${box.bottom + 4}px`,
    bottom: up ? `${document.documentElement.clientHeight - box.top + 4}px` : 'auto',
  });
}
const reveal = () => nextTick(() => panel.value?.querySelector('[aria-selected=true]')?.scrollIntoView({ block: 'nearest' }));

async function show() {
  if (open.value) return;
  open.value = true;
  active.value = chosen.value ? rows.value.indexOf(chosen.value) : rows.value.length;
  await nextTick();
  panel.value?.showPopover();
  place();
  reveal();
}
function hide() {
  open.value = false;
  query.value = null;
}
function type(event: Event) {
  // v-model은 한글을 조합하는 동안 값을 주지 않아 직접 읽는다.
  query.value = (event.target as HTMLInputElement).value;
  active.value = 0;
  show().then(() => {
    active.value = 0;
    place();
    reveal();
  });
}
function choose(index: number) {
  const row = rows.value[index];
  const fresh = makes.value;
  hide();
  if (row) emit('pick', row.id);
  else emit('pick', NEW, fresh || undefined);
}
function key(event: KeyboardEvent) {
  if (event.isComposing && event.key !== 'Escape') return;
  const count = rows.value.length + 1;
  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    event.preventDefault();
    if (!open.value) return void show();
    active.value = (active.value + (event.key === 'ArrowDown' ? 1 : count - 1)) % count;
    reveal();
  } else if (event.key === 'Enter' && open.value) {
    event.preventDefault();
    choose(active.value);
  } else if (event.key === 'Escape' && open.value) {
    event.preventDefault(); // 대화상자는 닫지 않는다
    event.stopPropagation();
    hide();
  }
}
function toggle() {
  if (open.value) return hide();
  input.value?.focus();
  show();
}
onMounted(() => {
  visualViewport?.addEventListener('resize', place);
  addEventListener('scroll', place, true);
});
onBeforeUnmount(() => {
  visualViewport?.removeEventListener('resize', place);
  removeEventListener('scroll', place, true);
});
</script>

<template>
  <div class="relative">
    <span v-if="query === null" aria-hidden="true" class="pointer-events-none absolute top-4 left-3.5 grid size-3.5 place-items-center rounded" :style="{ background: chosen?.color }"><Plus v-if="!chosen" class="size-4" /></span>
    <input
      :id="id" ref="input" class="input pr-11!" :class="query === null ? 'pl-9.5!' : ''" role="combobox" aria-autocomplete="list" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="done"
      :value="query ?? name" :placeholder="t('카테고리 찾기')" :aria-expanded="open" :aria-controls="list" :aria-activedescendant="open ? `${list}-${active}` : undefined"
      @focus="($event.target as HTMLInputElement).select()" @click="show(), query === null && input?.select()" @input="type" @keydown="key" @blur="hide"
    />
    <button type="button" tabindex="-1" aria-hidden="true" class="absolute inset-y-0 right-0 grid w-11 place-items-center text-muted" @mousedown.prevent @click="toggle"><ChevronDown class="size-4.5" /></button>
    <!-- 누르는 동안 입력칸이 초점을 잃으면 목록이 먼저 닫힌다. -->
    <ul v-if="open" :id="list" ref="panel" popover="manual" role="listbox" :aria-label="t('카테고리')" class="fixed inset-auto m-0 overflow-y-auto overscroll-contain rounded-xl border border-line bg-bg p-1.5 text-ink shadow-lg" @mousedown.prevent>
      <li v-for="(c, i) in rows" :id="`${list}-${i}`" :key="c.id" role="option" :aria-selected="active === i" class="flex min-h-10 cursor-pointer items-center gap-3 rounded-lg px-2.5 font-medium aria-selected:bg-soft pointer-coarse:min-h-11" @mousemove="active = i" @click="choose(i)">
        <span class="size-3.5 flex-none rounded" :style="{ background: c.color }" /><span class="min-w-0 flex-1 truncate">{{ c.name }}</span><Check v-if="c.id === value" class="size-4 flex-none text-accent" />
      </li>
      <li v-if="!rows.length" role="presentation" class="px-2.5 py-2 text-muted">{{ t('맞는 카테고리가 없습니다.') }}</li>
      <li :id="`${list}-${rows.length}`" role="option" :aria-selected="active === rows.length" class="flex min-h-10 cursor-pointer items-center gap-3 rounded-lg px-2.5 font-semibold text-accent aria-selected:bg-soft pointer-coarse:min-h-11" @mousemove="active = rows.length" @click="choose(rows.length)">
        <Plus class="size-4 flex-none" /><span class="min-w-0 flex-1 truncate">{{ makes ? t('‘{name}’ 새로 만들기', { name: makes }) : t('새 카테고리') }}</span>
      </li>
    </ul>
  </div>
</template>
