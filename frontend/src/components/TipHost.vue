<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue';
import { tipFor } from '../tips';

/** 모든 화면의 툴팁. data-tip에 적은 설명이나 단추의 이름을 마우스를 올리거나 Tab으로 갔을 때 보여 준다. 손가락으로는 뜨지 않는다. */
const DELAY = 450;
const box = ref<HTMLElement | null>(null);
const text = ref('');
let now: HTMLElement | null = null;
let timer = 0;
let closedAt = 0;
let watching = 0;

function hide() {
  clearTimeout(timer);
  clearInterval(watching);
  now = null;
  const el = box.value;
  if (!el?.matches(':popover-open')) return;
  el.hidePopover();
  el.textContent = ''; // 숨긴 카테고리를 잠근 뒤에 이름과 주소가 남지 않게 한다
  closedAt = Date.now();
}
function show() {
  const el = box.value;
  if (!now?.isConnected || !el) return hide();
  el.textContent = text.value;
  if (el.matches(':popover-open')) el.hidePopover();
  clearInterval(watching);
  watching = window.setInterval(() => now?.isConnected || hide(), 300); // 가리키던 것이 목록에서 사라지면 함께 닫는다
  el.showPopover(); // 나중에 연 것이 위에 온다. 대화상자와 메뉴 위에도 보인다.
  const at = now.getBoundingClientRect();
  const { offsetWidth: w, offsetHeight: h, style } = el;
  const beside = now.closest('[role=menu], [role=listbox]')?.getBoundingClientRect();
  let left = at.left + at.width / 2 - w / 2;
  let top = at.bottom + 8 + h > innerHeight - 4 ? at.top - h - 8 : at.bottom + 8;
  if (beside) {
    left = beside.right + 8 + w > innerWidth ? beside.left - w - 8 : beside.right + 8;
    top = at.top + at.height / 2 - h / 2;
  }
  style.left = `${Math.max(6, Math.min(left, document.documentElement.clientWidth - w - 6))}px`;
  style.top = `${Math.max(6, Math.min(top, innerHeight - h - 6))}px`;
}
function aim(target: EventTarget | null, delay: number) {
  const found = tipFor(target as Element | null);
  if (found && found.el === now) return;
  hide();
  if (!found) return;
  now = found.el;
  text.value = found.text;
  // 하나를 본 뒤 옆 단추로 옮기면 기다리지 않는다.
  timer = window.setTimeout(show, Date.now() - closedAt < 300 ? 60 : delay);
}
const over = (event: PointerEvent) => event.pointerType === 'mouse' && !event.buttons && aim(event.target, DELAY);
const focus = (event: FocusEvent) => (event.target as Element).matches(':focus-visible:not(input, textarea, select, [role=menuitem], [role=menuitemradio])') && aim(event.target, DELAY);
const key = (event: KeyboardEvent) => event.key !== 'Tab' && hide();

const LISTEN: [string, (event: never) => void][] = [
  ['pointerover', over], ['pointerdown', hide], ['focusin', focus], ['focusout', hide], ['keydown', key], ['scroll', hide], ['dragstart', hide], ['contextmenu', hide],
];
onMounted(() => {
  for (const [name, run] of LISTEN) document.addEventListener(name, run as EventListener, true);
  document.documentElement.addEventListener('pointerleave', hide);
});
onBeforeUnmount(() => {
  for (const [name, run] of LISTEN) document.removeEventListener(name, run as EventListener, true);
  document.documentElement.removeEventListener('pointerleave', hide);
});
</script>

<template>
  <div ref="box" popover="manual" role="tooltip" class="tip pointer-events-none fixed inset-auto m-0 w-max max-w-[min(320px,calc(100vw-12px))] rounded-lg px-2.5 py-1.5 text-[13px] leading-snug font-medium whitespace-pre-line shadow-lg" />
</template>

<style scoped>
.tip {
  border: 1px solid var(--line);
  background: var(--ink);
  color: var(--bg);
}
</style>
