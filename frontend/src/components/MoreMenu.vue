<script setup lang="ts">
import { computed, ref, type Component } from 'vue';
import { Ellipsis } from '@lucide/vue';
import { menu, openMenu, type MenuItem } from '../menu';

/**
 * icon을 주면 위쪽 막대의 단추로, 없으면 줄 끝의 점 세 개로 보인다. always는 마우스를 올리지 않아도 보인다.
 * 목록의 줄에서는 손가락으로 쓰는 화면이면 감추고 길게 눌러 연다(holdMenu). 화면 낭독기로는 계속 누를 수 있다. */
const props = defineProps<{ label: string; items: () => MenuItem[]; icon?: Component; always?: boolean; /** 점 세 개 대신 쓸 그림 */ button?: Component }>();
const picture = props.button;
const button = ref<HTMLButtonElement | null>(null);
const open = computed(() => !!button.value && menu.value?.source === button.value);
const toggle = () => (open.value ? (menu.value = null) : openMenu(props.label, props.items(), button.value!));
</script>

<template>
  <button ref="button" type="button" :aria-label="label" aria-haspopup="menu" :aria-expanded="open" :class="icon ? 'icon-btn' : ['grid h-11 w-11 flex-none place-items-center text-muted md:h-[38px] md:w-[34px]', always ? 'pointer-coarse:h-11 pointer-coarse:w-11' : 'more pointer-coarse:sr-only']" @click="toggle"><component :is="icon ?? picture ?? Ellipsis" class="size-5" /></button>
</template>

<style scoped>
@media (hover: hover) and (pointer: fine) {
  .more {
    opacity: 0;
  }
  .more:focus-visible,
  .more[aria-expanded='true'],
  :global(.row:hover .more),
  :global(.row:has(:focus-visible) .more) {
    opacity: 1;
  }
}
</style>
