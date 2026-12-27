<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, useId, watch } from 'vue';
import { History, Search, X } from '@lucide/vue';
import { t } from '../i18n';
import { dropSearch, keepSearch, searches } from '../searches';

/** found는 지금 검색에 결과가 있는지. 결과가 없던 말은 기록에 남기지 않는다. */
const props = defineProps<{ found: boolean }>();
const query = defineModel<string>({ required: true });
const list = useId();
const input = ref<HTMLInputElement | null>(null);
const box = ref<HTMLElement | null>(null);
const panel = ref<HTMLElement | null>(null);
const wanted = ref(false);
/** 화살표로 고른 줄. 고르기 전에는 -1 */
const active = ref(-1);
const open = computed(() => wanted.value && !query.value && searches.value.length > 0);

const keep = () => props.found && keepSearch(query.value);
function place() {
  if (!open.value || !box.value || !panel.value) return;
  const { left, bottom, width } = box.value.getBoundingClientRect();
  const wide = Math.max(width, Math.min(280, innerWidth - 16));
  const height = (visualViewport?.offsetTop ?? 0) + (visualViewport?.height ?? innerHeight) - bottom - 12;
  Object.assign(panel.value.style, { left: `${Math.max(8, Math.min(left, innerWidth - wide - 8))}px`, top: `${bottom + 5}px`, width: `${wide}px`, maxHeight: `${Math.max(120, height)}px` });
}
watch(open, async (now) => {
  active.value = -1;
  if (!now) return;
  await nextTick();
  panel.value?.showPopover();
  place();
});
function pick(text: string) {
  query.value = text;
  keepSearch(text);
  input.value?.focus();
}
function key(event: KeyboardEvent) {
  if (event.isComposing) return;
  const count = searches.value.length;
  if (event.key === 'Escape') {
    if (open.value) wanted.value = false;
    else query.value = '';
  } else if ((event.key === 'ArrowDown' || event.key === 'ArrowUp') && !query.value && count) {
    event.preventDefault();
    wanted.value = true;
    active.value = event.key === 'ArrowDown' ? (active.value + 1) % count : (Math.max(active.value, 0) - 1 + count) % count;
    nextTick(() => panel.value?.querySelector('[aria-selected=true]')?.scrollIntoView({ block: 'nearest' }));
  } else if (event.key === 'Enter') {
    if (open.value && active.value >= 0) pick(searches.value[active.value]!);
    else keep();
  } else if (event.key === 'Delete' && open.value && active.value >= 0) {
    event.preventDefault();
    dropSearch(searches.value[active.value]);
    active.value = Math.min(active.value, count - 2);
  }
}
function leave() {
  wanted.value = false;
  keep();
}
onMounted(() => {
  visualViewport?.addEventListener('resize', place);
  addEventListener('resize', place);
  addEventListener('scroll', place, { passive: true });
});
onBeforeUnmount(() => {
  visualViewport?.removeEventListener('resize', place);
  removeEventListener('resize', place);
  removeEventListener('scroll', place);
});
defineExpose({ focus: () => input.value?.focus(), keep });
</script>

<template>
  <div ref="box" class="flex min-w-0 items-center rounded-[10px] bg-bg text-ink">
    <label class="flex h-full min-w-0 flex-1 items-center gap-2.5 px-3.5">
      <Search class="size-[18px] flex-none" />
      <input
        ref="input" v-model="query" type="search" role="combobox" autocomplete="off" :aria-label="t('북마크 검색')" :placeholder="t('이름이나 주소로 검색')" :aria-expanded="open" :aria-controls="list" :aria-activedescendant="open && active >= 0 ? `${list}-${active}` : undefined"
        class="min-w-0 flex-1 bg-transparent text-base text-ink outline-none placeholder:text-ink placeholder:opacity-70" @focus="wanted = true" @click="wanted = true" @input="wanted = true" @keydown="key" @blur="leave"
      />
    </label>
    <!-- 좁은 화면의 머리글은 글자색이 달라 그 밖에 그린다. -->
    <Teleport to="body">
      <!-- 누르는 동안 입력칸이 초점을 잃으면 목록이 먼저 닫힌다. -->
      <div v-if="open" ref="panel" popover="manual" class="fixed inset-auto m-0 overflow-y-auto overscroll-contain rounded-xl border border-line bg-bg p-1.5 text-ink shadow-lg" @mousedown.prevent>
        <div class="flex items-center justify-between pl-2.5">
          <p class="text-sm font-semibold text-muted">{{ t('최근 검색어') }}</p>
          <button type="button" tabindex="-1" class="min-h-9 px-2.5 text-sm font-semibold text-accent pointer-coarse:min-h-11" @click="dropSearch()">{{ t('모두 지우기') }}</button>
        </div>
        <ul :id="list" role="listbox" :aria-label="t('최근 검색어')">
          <li v-for="(s, i) in searches" :id="`${list}-${i}`" :key="s" role="option" :aria-selected="active === i" class="flex min-h-10 cursor-pointer items-center gap-3 rounded-lg pl-2.5 aria-selected:bg-soft pointer-coarse:min-h-11" @mousemove="active = i" @click="pick(s)">
            <History class="size-4 flex-none text-muted" /><span class="min-w-0 flex-1 truncate">{{ s }}</span>
            <button type="button" tabindex="-1" class="grid size-10 flex-none place-items-center text-muted pointer-coarse:size-11" :aria-label="t('{name} 지우기', { name: s })" @click.stop="dropSearch(s)"><X class="size-4" /></button>
          </li>
        </ul>
      </div>
    </Teleport>
  </div>
</template>
