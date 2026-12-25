<script setup lang="ts">
import { nextTick, ref, type Component } from 'vue';
import { Ellipsis } from '@lucide/vue';

export interface MenuItem { label: string; icon: Component; run: () => void; bad?: boolean }
/** icon을 주면 위쪽 막대의 단추로, 없으면 줄 끝의 점 세 개로 보인다. */
defineProps<{ label: string; items: MenuItem[]; icon?: Component }>();

const button = ref<HTMLButtonElement | null>(null);
const panel = ref<HTMLElement | null>(null);
const open = ref(false);

async function toggled(event: Event) {
  open.value = (event as ToggleEvent).newState === 'open';
  if (!open.value) return;
  await nextTick();
  const at = button.value!.getBoundingClientRect();
  const { offsetWidth: w, offsetHeight: h, style } = panel.value!;
  style.left = `${Math.max(8, at.right - w)}px`;
  style.top = `${at.bottom + h > innerHeight - 8 ? Math.max(8, at.top - h) : at.bottom}px`;
  panel.value!.querySelector('button')?.focus();
}

function step(event: KeyboardEvent, by: number) {
  const all = [...panel.value!.querySelectorAll('button')];
  const next = all.indexOf(event.target as HTMLButtonElement) + by;
  all[(next + all.length) % all.length]?.focus();
}

function pick(item: MenuItem) {
  panel.value?.hidePopover();
  item.run();
}
</script>

<template>
  <button ref="button" type="button" :aria-label="label" aria-haspopup="menu" :aria-expanded="open" :title="icon && label" :class="icon ? 'icon-btn' : 'more grid h-11 w-11 flex-none place-items-center text-muted md:h-[38px] md:w-[34px] pointer-coarse:h-11 pointer-coarse:w-11'" @click="panel?.togglePopover({ source: button! })"><component :is="icon ?? Ellipsis" class="size-5" /></button>
  <!-- 위쪽 막대나 카드 머리의 색을 물려받지 않게 밖에 그린다. -->
  <Teleport to="body">
  <div ref="panel" popover role="menu" :aria-label="label" class="fixed inset-auto m-0 min-w-44 rounded-xl border border-line bg-bg p-1.5 text-ink shadow-lg" @toggle="toggled" @keydown.down.prevent="step($event, 1)" @keydown.up.prevent="step($event, -1)">
    <button v-for="item in items" :key="item.label" type="button" role="menuitem" class="flex min-h-11 w-full items-center gap-3 rounded-lg pr-4 pl-3 text-left font-medium hover:bg-soft focus-visible:bg-soft" :class="{ 'text-bad': item.bad }" @click="pick(item)"><component :is="item.icon" class="size-[18px] flex-none" :class="{ 'text-muted': !item.bad }" />{{ item.label }}</button>
  </div>
  </Teleport>
</template>

<style scoped>
@media (hover: hover) and (pointer: fine) {
  .more {
    opacity: 0;
  }
  .more:focus-visible,
  .more[aria-expanded='true'],
  :global(.row:hover .more),
  :global(.row:focus-within .more) {
    opacity: 1;
  }
}
</style>
