<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue';
import { Copy, Maximize2, Minimize2, Minus, Square, X } from '@lucide/vue';
import { desktop, dockRoom, shape } from '../desk';
import { t } from '../i18n';
import { fit, stretch } from '../places';
import { area, flipMax, raise, settle, top, wanted, type Win } from '../windows';

/** 창의 틀. 넓은 화면에서는 끌어 옮기고 크기를 바꾸며, 좁은 화면에서는 한 화면을 채운다. */
const props = defineProps<{ win?: Win; title: string; /** 좁은 화면에서 제목 줄을 그리지 않는다 */ bare?: boolean; /** 숨겨 두었다가 다시 부를 수 없는 창 */ fixed?: boolean }>();
const emit = defineEmits<{ close: [] }>();
const el = ref<HTMLElement | null>(null);
const wide = computed(() => shape.value === 'desk');
const active = computed(() => !wide.value || top.value === props.win);
const box = computed(() => (props.win ? fit(props.win.box, area) : null));
const place = computed(() => {
  if (!wide.value || !box.value) return undefined;
  const { x, y, w, h } = box.value;
  return { zIndex: props.win!.z, ...(props.win!.max ? { inset: '0' } : { left: `${x}px`, top: `${y}px`, width: `${w}px`, height: `${h}px` }) };
});

function drag(event: PointerEvent, move: (dx: number, dy: number) => void) {
  const handle = event.currentTarget as HTMLElement;
  const { clientX, clientY, pointerId } = event;
  let moved = false;
  handle.setPointerCapture(pointerId);
  const go = (e: PointerEvent) => {
    if (!moved && Math.hypot(e.clientX - clientX, e.clientY - clientY) < 4) return;
    moved = true;
    move(e.clientX - clientX, e.clientY - clientY);
  };
  const end = () => {
    handle.removeEventListener('pointermove', go);
    handle.removeEventListener('pointerup', end);
    handle.removeEventListener('pointercancel', end);
    if (moved) settle(props.win!);
  };
  handle.addEventListener('pointermove', go);
  handle.addEventListener('pointerup', end);
  handle.addEventListener('pointercancel', end);
}
const onButton = (event: Event) => !!(event.target as HTMLElement).closest('button, a, input');
function grab(event: PointerEvent) {
  if (!wide.value || event.button || onButton(event) || props.win!.max) return;
  const from = box.value!;
  drag(event, (dx, dy) => (props.win!.box = fit({ ...from, x: from.x + dx, y: from.y + dy }, area)));
}
function pull(event: PointerEvent, edge: string) {
  if (event.button) return;
  const from = box.value!;
  drag(event, (dx, dy) => (props.win!.box = stretch(from, edge, dx, dy, area)));
}
const EDGES = ['n', 's', 'e', 'w', 'ne', 'nw', 'se', 'sw'];
/** 창 안의 메뉴나 입력칸이 먼저 받은 Esc는 창을 닫지 않는다. */
const escape = (event: KeyboardEvent) => !event.defaultPrevented && !(event.target as HTMLElement).closest('input, textarea, select, dialog, [popover]') && emit('close');

watch(() => props.win && wanted.value === props.win.key, (now) => {
  if (!now) return;
  wanted.value = null;
  nextTick(() => el.value?.focus({ preventScroll: true }));
}, { immediate: true, flush: 'post' });
</script>

<template>
  <section
    ref="el" :aria-label="title" :tabindex="wide ? -1 : undefined" class="win flex flex-col outline-none" :class="[desktop, wide ? ['wide', { active, max: win?.max }] : shape === 'phone' ? ['window mx-2 mt-2 mb-(--dock-room) min-h-[70dvh]', dockRoom] : 'low min-h-0 flex-1']" :style="place"
    @pointerdown.capture="wide && win && raise(win)" @focusin="wide && win && raise(win)" @keydown.esc="wide && escape($event)"
  >
    <header v-if="wide || !bare" class="head flex flex-none items-center gap-2.5" :class="{ 'touch-none': wide }" @pointerdown="grab" @dblclick="wide && !onButton($event) && flipMax(win!)">
      <template v-if="desktop === 'mac'">
        <div class="lights flex flex-none">
          <button type="button" :aria-label="t('닫기')" @click="emit('close')"><i class="bg-[#ff5f57]"><X /></i></button>
          <template v-if="wide">
            <button v-if="!fixed" type="button" :aria-label="t('숨기기')" @click="win!.min = true"><i class="bg-[#febc2e]"><Minus /></i></button>
            <button type="button" :aria-label="win!.max ? t('원래 크기로') : t('크게 보기')" @click="flipMax(win!)"><i class="bg-[#28c840]"><component :is="win!.max ? Minimize2 : Maximize2" /></i></button>
          </template>
        </div>
      </template>
      <slot name="back" />
      <slot v-if="desktop !== 'mac'" name="icon" />
      <h2 class="min-w-0 truncate" :class="desktop === 'mac' ? 'text-[17px]' : 'text-[15px] font-semibold'">{{ title }}</h2>
      <slot name="note" />
      <div class="ml-auto flex h-full flex-none items-center gap-1">
        <slot v-if="desktop === 'mac'" name="tools" />
        <div v-else class="caption flex h-full">
          <template v-if="wide">
            <button v-if="!fixed" type="button" :aria-label="t('숨기기')" @click="win!.min = true"><Minus /></button>
            <button type="button" :aria-label="win!.max ? t('원래 크기로') : t('크게 보기')" @click="flipMax(win!)"><component :is="win!.max ? Copy : Square" /></button>
          </template>
          <button type="button" class="x" :aria-label="t('닫기')" @click="emit('close')"><X /></button>
        </div>
      </div>
    </header>
    <div v-if="desktop === 'windows' && $slots.tools && (wide || !bare)" class="flex h-12 flex-none items-center gap-1 border-b border-line bg-bg px-2 pointer-coarse:h-14"><slot name="tools" /></div>
    <slot />
    <template v-if="wide && !win!.max"><span v-for="edge in EDGES" :key="edge" aria-hidden="true" class="edge" :class="edge" @pointerdown.stop="pull($event, edge)" /></template>
  </section>
</template>

<style scoped>
.win.wide {
  position: absolute;
  overflow: hidden;
  border: 1px solid color-mix(in srgb, var(--line) 80%, #000);
  background: var(--page);
  box-shadow: 0 8px 24px rgb(5 10 30 / 0.3);
}
.win.wide.active {
  box-shadow: 0 22px 60px rgb(5 10 30 / 0.45), 0 2px 8px rgb(5 10 30 / 0.2);
}
.win.wide.mac {
  border-radius: 13px;
}
.win.wide.windows {
  border-radius: 9px;
}
.win.low {
  background: var(--page);
}
.head {
  background: var(--soft);
}
.mac > .head {
  height: 52px;
  padding: 0 10px 0 12px;
  border-bottom: 1px solid var(--line);
}
.windows > .head {
  height: 40px;
  padding-left: 14px;
}
.wide:not(.active) > .head h2 {
  color: var(--muted);
}
/* 보이는 동그라미는 작아도 누르는 자리는 24px이다. */
.lights button {
  display: grid;
  place-items: center;
  width: 24px;
  height: 28px;
}
.lights i {
  display: grid;
  place-items: center;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  box-shadow: inset 0 0 0 1px rgb(0 0 0 / 0.16);
  color: rgb(0 0 0 / 0.7);
}
.lights svg {
  width: 10px;
  height: 10px;
  stroke-width: 3.5;
  opacity: 0;
}
.lights:hover svg,
.lights button:focus-visible svg {
  opacity: 1;
}
.wide:not(.active) .lights:not(:hover) i {
  background: #a9aebb;
}
.caption button {
  display: grid;
  place-items: center;
  width: 46px;
  height: 100%;
}
.caption button:hover {
  background: color-mix(in srgb, var(--ink) 12%, transparent);
}
.caption .x:hover {
  background: #c42b1c;
  color: #fff;
}
.caption svg {
  width: 16px;
  height: 16px;
  stroke-width: 1.7;
}
.caption button:focus-visible {
  outline-offset: -3px;
}
@media (pointer: coarse) {
  .lights button {
    width: 34px;
    height: 44px;
  }
  .lights i {
    width: 24px;
    height: 24px;
  }
  .lights svg {
    width: 15px;
    height: 15px;
    opacity: 1;
  }
  .windows > .head {
    height: 46px;
  }
}
.edge {
  position: absolute;
  touch-action: none;
}
.n, .s {
  left: 10px;
  right: 10px;
  height: 6px;
  cursor: ns-resize;
}
.e, .w {
  top: 10px;
  bottom: 10px;
  width: 6px;
  cursor: ew-resize;
}
.ne, .nw, .se, .sw {
  width: 18px;
  height: 18px;
}
.n, .ne, .nw { top: 0; }
.s, .se, .sw { bottom: 0; }
.e, .ne, .se { right: 0; }
.w, .nw, .sw { left: 0; }
.ne, .sw { cursor: nesw-resize; }
.nw, .se { cursor: nwse-resize; }
</style>
