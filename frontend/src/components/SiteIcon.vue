<script setup lang="ts">
import { computed, ref, watch, watchEffect } from 'vue';
import type { Bookmark } from '../api';
import { hostOf } from '../host';

const props = defineProps<{ bookmark: Bookmark; size: number }>();
/** 아이콘을 대표하는 색. 아이콘 받침을 칠할 때 쓴다. */
const emit = defineEmits<{ tint: [color: string] }>();
const failed = ref(false);
/** 배경이 투명한 아주 어두운(밝은) 아이콘은 같은 밝기의 테마에서 묻히므로 받침을 깐다. */
const tone = ref<'dark' | 'light' | undefined>();
watch(() => props.bookmark.icon, () => {
  failed.value = false;
  tone.value = undefined;
});

function measure(event: Event) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 16;
  const context = canvas.getContext('2d', { willReadFrequently: true });
  if (!context) return;
  context.drawImage(event.target as HTMLImageElement, 0, 0, 16, 16);
  const { data } = context.getImageData(0, 0, 16, 16);
  let solid = 0;
  let light = 0;
  const sum = [0, 0, 0];
  for (let i = 0; i < data.length; i += 4) {
    if (data[i + 3]! < 128) continue;
    solid++;
    for (let c = 0; c < 3; c++) sum[c]! += data[i + c]!;
    light += (0.2126 * data[i]! + 0.7152 * data[i + 1]! + 0.0722 * data[i + 2]!) / 255;
  }
  if (solid) emit('tint', `rgb(${sum.map((v) => Math.round(v / solid)).join(' ')})`);
  if (!solid || solid > 245) return; // 배경이 꽉 찬 아이콘은 받침이 필요 없다
  const average = light / solid;
  tone.value = average < 0.25 ? 'dark' : average > 0.85 ? 'light' : undefined;
}

// 흰 글자가 4.5:1 이상으로 읽히는 어두운 색만 쓴다.
const COLORS = ['#3a5bb0', '#7a4bb5', '#a3345f', '#a8432a', '#805a10', '#2b6d5c', '#17708f', '#4a5568'];
const color = computed(() => {
  const host = hostOf(props.bookmark.url).replace(/:\d+$/, '');
  return COLORS[[...host].reduce((sum, c) => (sum * 31 + c.charCodeAt(0)) >>> 0, 0) % COLORS.length];
});
watchEffect(() => (!props.bookmark.icon || failed.value) && emit('tint', color.value));
const box = computed(() => ({ width: `${props.size}px`, height: `${props.size}px`, borderRadius: `${props.size / 4}px` }));
</script>

<template>
  <img v-if="bookmark.icon && !failed" :src="bookmark.icon" alt="" decoding="sync" draggable="false" class="flex-none object-contain" :style="box" :data-tone="tone" @load="measure" @error="failed = true" />
  <span v-else aria-hidden="true" class="grid flex-none place-items-center font-bold text-white uppercase" :style="{ ...box, background: color, fontSize: `${size * 0.52}px` }">{{ [...bookmark.title][0] }}</span>
</template>

<style scoped>
:global([data-scheme='dark'] img[data-tone='dark']) {
  background: #e9e9ec;
  box-shadow: 0 0 0 2px #e9e9ec;
}
:global([data-scheme='light'] img[data-tone='light']) {
  background: #3a3d45;
  box-shadow: 0 0 0 2px #3a3d45;
}
</style>
