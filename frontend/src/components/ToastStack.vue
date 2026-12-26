<script lang="ts">
let stack: HTMLElement | null = null;

/**
 * 열린 대화상자 밖은 누를 수도, 화면 읽기 프로그램이 읽을 수도 없다. 그래서 대화상자가 있으면 그 안으로 옮긴다.
 * popover로 띄우므로 어디에 있어도 맨 위에 그려진다.
 */
export function placeToasts(leaving?: HTMLElement | null) {
  if (!stack) return;
  const host = [...document.querySelectorAll<HTMLElement>('dialog[open]')].filter((d) => d !== leaving).at(-1) ?? document.body;
  if (stack.parentElement !== host) host.append(stack);
  if (stack.matches(':popover-open')) stack.hidePopover();
  if (stack.childElementCount) stack.showPopover();
}
</script>

<script setup lang="ts">
import { onMounted, ref, watch } from 'vue';
import { CircleAlert, CircleCheck, Info, X } from '@lucide/vue';
import { t } from '../i18n';
import { dismiss, hold, release, toasts } from '../toast';

const el = ref<HTMLElement | null>(null);
const LOOK = {
  ok: { icon: CircleCheck, color: 'text-accent', edge: 'border-l-accent' },
  info: { icon: Info, color: 'text-muted', edge: 'border-l-muted' },
  bad: { icon: CircleAlert, color: 'text-bad', edge: 'border-l-bad' },
};
onMounted(() => {
  stack = el.value;
  placeToasts();
});
watch(() => toasts.map((n) => n.id).join(), () => placeToasts(), { flush: 'post' });
</script>

<template>
  <div ref="el" popover="manual" class="toasts">
    <div v-for="n in toasts" :key="n.id" :role="n.tone === 'bad' ? 'alert' : 'status'" class="toast flex items-start gap-3 rounded-xl border border-l-4 border-line bg-bg py-1.5 pr-1.5 pl-4 text-[15px] text-ink shadow-lg" :class="LOOK[n.tone].edge" @pointerenter="hold(n.id)" @pointerleave="release(n)" @focusin="hold(n.id)" @focusout="release(n)">
      <component :is="LOOK[n.tone].icon" class="mt-2.5 size-5 flex-none" :class="LOOK[n.tone].color" />
      <p class="min-w-0 flex-1 py-2 font-medium">{{ n.text }}</p>
      <button type="button" class="icon-btn text-muted" :aria-label="t('알림 닫기')" @click="dismiss(n.id)"><X class="size-5" /></button>
    </div>
  </div>
</template>

<style scoped>
.toasts {
  position: fixed;
  inset: auto 24px calc(24px + var(--toast-lift, 0px) + env(safe-area-inset-bottom)) auto;
  width: min(400px, calc(100% - 24px));
  margin: 0;
  padding: 0;
  overflow: visible;
  border: 0;
  background: none;
  pointer-events: none;
}
.toasts:popover-open {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.toast {
  pointer-events: auto;
}
/* 휴대폰에서는 아래쪽에 저장 단추와 추가 단추가 있어 위에 띄운다. */
@media (max-width: 767px) {
  .toasts {
    inset: calc(12px + env(safe-area-inset-top)) 12px auto;
    width: auto;
  }
}
@media (prefers-reduced-motion: no-preference) {
  .toast:last-child {
    animation: arrive 0.18s ease-out;
  }
}
@keyframes arrive {
  from {
    opacity: 0;
    transform: translateY(8px);
  }
}
</style>
