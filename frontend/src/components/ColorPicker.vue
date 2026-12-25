<script setup lang="ts">
import { t } from '../i18n';

const color = defineModel<string>({ required: true });
</script>

<script lang="ts">
const COLORS = [
  ['파랑', '#2f6fde'], ['보라', '#6d4bd1'], ['분홍', '#be185d'], ['빨강', '#c62f2f'],
  ['주황', '#c2410c'], ['황토', '#a16207'], ['초록', '#15803d'], ['청록', '#0f766e'],
] as const;

/** 아직 쓰지 않은 색을 먼저 권한다. */
export const suggestColor = (used: string[]) => (COLORS.find(([, c]) => !used.includes(c)) ?? COLORS[used.length % COLORS.length]!)[1] as string;
</script>

<template>
  <div role="group" :aria-label="t('색상')" class="-ml-2 flex flex-wrap">
    <button v-for="[name, value] in COLORS" :key="value" type="button" :aria-label="t(name)" :aria-pressed="color === value" class="grid size-11 place-items-center" @click="color = value">
      <span class="size-6 rounded-full" :style="{ background: value, boxShadow: color === value ? '0 0 0 2px var(--bg), 0 0 0 4px var(--ink)' : '' }" />
    </button>
  </div>
</template>
