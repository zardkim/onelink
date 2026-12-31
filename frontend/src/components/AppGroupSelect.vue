<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, useId } from 'vue';
import { Check, ChevronDown } from '@lucide/vue';
import { GROUPS, type AppGroup } from '../apps';
import { locale, t } from '../i18n';
import GroupMark from './GroupMark.vue';

/** 앱 분류를 고르는 콤보박스. value는 분류의 한국어 이름이고, 비어 있으면 모두 */
const props = defineProps<{ value: string }>();
const emit = defineEmits<{ pick: [key: string] }>();

const list = useId();
const button = ref<HTMLButtonElement | null>(null);
const panel = ref<HTMLElement | null>(null);
const open = ref(false);
const active = ref(0);
const rows = computed((): (AppGroup | undefined)[] => [undefined, ...GROUPS.value]);
const name = (group?: AppGroup) => (group ? group[locale.value === 'ko' ? 'ko' : 'en'] : t('모든 분류'));
const count = (group?: AppGroup) => (group ? group.apps.length : GROUPS.value.reduce((sum, g) => sum + g.apps.length, 0));
const chosen = computed(() => GROUPS.value.find((g) => g.ko === props.value));

function place() {
  if (!open.value || !button.value || !panel.value) return;
  const { left, bottom, width } = button.value.getBoundingClientRect();
  const height = (visualViewport?.offsetTop ?? 0) + (visualViewport?.height ?? innerHeight) - bottom - 12;
  Object.assign(panel.value.style, { left: `${left}px`, top: `${bottom + 4}px`, width: `${width}px`, maxHeight: `${Math.max(160, Math.min(440, height))}px` });
}
const reveal = () => nextTick(() => panel.value?.querySelector('[aria-selected=true]')?.scrollIntoView({ block: 'nearest' }));
async function show() {
  open.value = true;
  active.value = rows.value.indexOf(chosen.value);
  await nextTick();
  panel.value?.showPopover();
  place();
  reveal();
}
const flip = () => (open.value ? void (open.value = false) : show());
function choose(index: number) {
  open.value = false;
  emit('pick', rows.value[index]?.ko ?? '');
}
function key(event: KeyboardEvent) {
  const to = { ArrowDown: active.value + 1, ArrowUp: active.value - 1, Home: 0, End: rows.value.length - 1 }[event.key];
  if (to !== undefined) {
    event.preventDefault();
    if (!open.value) return void show();
    active.value = (to + rows.value.length) % rows.value.length;
    reveal();
  } else if (open.value && (event.key === 'Enter' || event.key === ' ')) {
    event.preventDefault();
    choose(active.value);
  } else if (open.value && event.key === 'Escape') {
    event.preventDefault(); // 대화상자는 닫지 않는다
    event.stopPropagation();
    open.value = false;
  }
}
onMounted(() => {
  visualViewport?.addEventListener('resize', place);
  addEventListener('scroll', place, true);
});
onBeforeUnmount(() => {
  visualViewport?.removeEventListener('resize', place);
  removeEventListener('scroll', place, true);
});
/** 사파리는 단추를 눌러도 초점을 주지 않아, 바깥을 눌렀는지 직접 본다. */
const outside = (event: Event) => !button.value?.contains(event.target as Node) && !panel.value?.contains(event.target as Node) && (open.value = false);
onMounted(() => document.addEventListener('pointerdown', outside, true));
onBeforeUnmount(() => document.removeEventListener('pointerdown', outside, true));
</script>

<template>
  <div>
    <button
      ref="button" type="button" role="combobox" aria-haspopup="listbox" class="input flex items-center gap-3 text-left" :aria-label="`${t('앱 분류')}: ${name(chosen)}`" :aria-expanded="open" :aria-controls="list"
      :aria-activedescendant="open ? `${list}-${active}` : undefined" @click="flip" @keydown="key" @blur="open = false"
    >
      <GroupMark :group="chosen" /><span class="min-w-0 flex-1 truncate font-medium">{{ name(chosen) }}</span><ChevronDown class="size-4.5 flex-none text-muted" />
    </button>
    <!-- 누르는 동안 단추가 초점을 잃으면 목록이 먼저 닫힌다. -->
    <ul v-if="open" :id="list" ref="panel" popover="manual" role="listbox" :aria-label="t('앱 분류')" class="fixed inset-auto m-0 overflow-y-auto overscroll-contain rounded-xl border border-line bg-bg p-1.5 text-ink shadow-lg" @mousedown.prevent>
      <li v-for="(group, i) in rows" :id="`${list}-${i}`" :key="i" role="option" :aria-selected="active === i" class="flex min-h-10 cursor-pointer items-center gap-3 rounded-lg px-2.5 font-medium aria-selected:bg-soft pointer-coarse:min-h-11" @mousemove="active = i" @click="choose(i)">
        <GroupMark :group="group" /><span class="min-w-0 flex-1 truncate">{{ name(group) }}</span><Check v-if="group === chosen" class="size-4 flex-none text-accent" /><span class="flex-none text-sm text-muted tabular-nums">{{ count(group) }}</span>
      </li>
    </ul>
  </div>
</template>
