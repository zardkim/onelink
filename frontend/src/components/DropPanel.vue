<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue';

/** 위쪽 막대의 단추(PanelButton) 아래에 펼쳐지는 판. 막대 안에 두면 글자색을 물려받으므로 막대 밖에 둔다. */
const props = defineProps<{ id: string; label: string }>();
const panel = ref<HTMLElement | null>(null);
const button = () => document.querySelector<HTMLElement>(`[popovertarget="${props.id}"]`);
const shown = ref(false);

function place(event: Event) {
  shown.value = (event as ToggleEvent).newState === 'open';
  button()?.setAttribute('aria-expanded', String(shown.value));
  if (!shown.value) return;
  const { right, bottom } = button()!.getBoundingClientRect();
  const el = panel.value!;
  const wide = document.documentElement.clientWidth;
  el.style.top = `${bottom + 6}px`;
  el.style.maxHeight = `calc(100dvh - ${bottom + 18}px)`;
  el.style.right = `${Math.max(8, Math.min(wide - right, wide - Math.min(320, wide - 16) - 8))}px`;
}
const close = () => panel.value?.matches(':popover-open') && panel.value.hidePopover();
/** 일부 아이폰은 빈 곳을 눌러도 닫지 않아 직접 닫는다. */
const outside = (event: Event) => {
  const target = event.target as Element;
  if (!panel.value?.contains(target) && !button()?.contains(target) && !target.closest('[role=menu]')) close();
};
const scrolled = (event: Event) => event.target === document && close();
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
defineExpose({ close });
</script>

<template>
  <!-- 바깥을 누르거나 Esc를 누르면 닫는 일은 브라우저가 한다. -->
  <div :id="id" ref="panel" popover role="dialog" :aria-label="label" class="fixed inset-auto m-0 w-[min(320px,calc(100vw-16px))] overflow-y-auto overscroll-contain rounded-xl border border-line bg-bg text-ink shadow-lg" @beforetoggle="place">
    <slot v-if="shown" :close="close" />
  </div>
</template>
