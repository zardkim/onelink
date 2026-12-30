<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { Check, ChevronRight } from '@lucide/vue';
import { menu, type MenuItem } from '../menu';

const panel = ref<HTMLElement | null>(null);
let top = 0;

watch(menu, (now) => {
  const el = panel.value!;
  if (!now) return el.hidePopover();
  top = now.source.getBoundingClientRect().top;
  if (!el.matches(':popover-open')) el.showPopover();
  const { offsetWidth: w, offsetHeight: h, style } = el;
  const { at } = now;
  // 단추에서 열면 오른쪽 끝을 맞춰 아래에, 누른 자리에서 열면 그 옆에 둔다.
  const [left, above, below] = 'right' in at ? [at.right - w, at.top, at.bottom] : [at.x, at.y, at.y];
  style.left = `${Math.max(8, Math.min(left, innerWidth - w - 8))}px`;
  style.top = `${Math.max(8, below + h > innerHeight - 8 ? above - h : below)}px`;
  el.querySelector('button')?.focus({ preventScroll: true });
}, { flush: 'post' });

const close = () => (menu.value = null);
/** 메뉴를 연 곳으로 초점을 돌려놓고 닫는다. */
function leave() {
  const source = menu.value?.source;
  close();
  (source?.matches('button') ? source : source?.querySelector<HTMLElement>('a'))?.focus({ preventScroll: true });
}
const outside = (event: Event) => {
  const target = event.target as Node;
  // 메뉴를 연 단추를 다시 누르면 그 단추가 닫는다.
  if (menu.value && !panel.value!.contains(target) && !(menu.value.source.matches('button') && menu.value.source.contains(target))) close();
};
/** 메뉴를 연 자리가 실제로 움직였을 때만 닫는다. 열기 직전에 한 스크롤의 알림이 늦게 오기도 한다. */
const scrolled = () => menu.value && Math.abs(menu.value.source.getBoundingClientRect().top - top) > 4 && close();
onMounted(() => {
  document.addEventListener('pointerdown', outside, true);
  document.addEventListener('scroll', scrolled, true);
  addEventListener('resize', close);
});
onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', outside, true);
  document.removeEventListener('scroll', scrolled, true);
  removeEventListener('resize', close);
});

function step(event: KeyboardEvent, by: number) {
  const all = [...panel.value!.querySelectorAll('button')];
  const next = all.indexOf(event.target as HTMLButtonElement) + by;
  all[(next + all.length) % all.length]?.focus();
}
function pick(item: MenuItem) {
  if (item.more) return void (menu.value = { ...menu.value!, label: item.label, items: item.more() });
  leave();
  item.run?.();
}
</script>

<template>
  <div
    ref="panel" popover="manual" role="menu" :aria-label="menu?.label"
    class="fixed inset-auto m-0 max-h-[calc(100dvh-16px)] max-w-[min(320px,calc(100vw-16px))] overflow-y-auto rounded-xl border border-line bg-bg p-1.5 text-ink shadow-lg" :class="menu?.bar ? 'gap-1.5 open:flex' : 'min-w-44'"
    @keydown.down.prevent="step($event, 1)" @keydown.up.prevent="step($event, -1)" @keydown.right.prevent="step($event, 1)" @keydown.left.prevent="step($event, -1)" @keydown.esc.prevent.stop="leave" @keydown.tab.prevent="leave" @contextmenu.prevent
  >
    <template v-if="menu?.bar">
      <button v-for="item in menu.items" :key="item.label" type="button" role="menuitem" :aria-label="item.label" class="grid size-12 place-items-center rounded-lg text-white hover:brightness-110 active:brightness-85" :style="{ background: item.color }" @click="pick(item)"><component :is="item.icon" class="size-5" /></button>
    </template>
    <template v-else-if="menu">
      <button v-for="item in menu.items" :key="item.label" type="button" :role="item.checked === undefined ? 'menuitem' : 'menuitemradio'" :aria-checked="item.checked" :aria-haspopup="item.more && 'menu'" :data-tip="item.tip" class="flex min-h-10 w-full items-center gap-3 rounded-lg pr-4 pl-3 text-left font-medium hover:bg-soft focus-visible:bg-soft pointer-coarse:min-h-11" :class="{ 'text-bad': item.bad }" @click="pick(item)"><component :is="item.icon" class="size-[18px] flex-none" :class="{ 'text-muted': !item.bad }" />{{ item.label }}<Check v-if="item.checked" class="ml-auto size-4 flex-none text-accent" /><ChevronRight v-if="item.more" class="ml-auto size-4 flex-none text-muted" /></button>
    </template>
  </div>
</template>
