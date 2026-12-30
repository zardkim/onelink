<script setup lang="ts">
import { computed } from 'vue';
import type { Bookmark } from '../api';
import { desktop } from '../desk';
import SiteIcon from './SiteIcon.vue';

/** 카테고리 색을 입힌 폴더 그림. 윈도우 11에서는 안에 든 사이트가 살짝 보인다. */
const props = defineProps<{ color: string; width: number; locked?: boolean; rows?: Bookmark[] }>();
const mix = (percent: number, other: string) => `color-mix(in oklab, ${props.color} ${percent}%, ${other})`;
const box = computed(() => ({ width: `${props.width}px`, height: `${(props.width * 78) / 96}px` }));
const sheets = computed(() => (props.width > 40 ? props.rows?.slice(0, 3) ?? [] : []));
const icon = computed(() => Math.round(props.width * 0.15));
</script>

<template>
  <span aria-hidden="true" class="folder relative block flex-none" :style="box">
    <template v-if="desktop === 'mac'">
      <svg viewBox="0 0 96 78" class="size-full">
        <path d="M4 13a9 9 0 0 1 9-9h19c3 0 5 1 7 3l5 5h39a9 9 0 0 1 9 9v44a9 9 0 0 1-9 9H13a9 9 0 0 1-9-9z" :style="{ fill: mix(78, '#000') }" />
        <path d="M4 29a8 8 0 0 1 8-8h72a8 8 0 0 1 8 8v37a8 8 0 0 1-8 8H12a8 8 0 0 1-8-8z" :style="{ fill: mix(74, '#fff') }" />
        <path d="M4 45h88v21a8 8 0 0 1-8 8H12a8 8 0 0 1-8-8z" :style="{ fill: mix(86, '#fff') }" opacity=".75" />
        <path d="M12 22h72" stroke="#fff" stroke-opacity=".55" stroke-width="1.6" />
      </svg>
    </template>
    <template v-else>
      <svg viewBox="0 0 96 78" class="absolute inset-0 size-full"><path d="M4 11a5 5 0 0 1 5-5h24c2 0 3 .6 4 2l5 6h45a5 5 0 0 1 5 5v50a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5z" :style="{ fill: mix(80, '#000') }" /></svg>
      <span v-for="(b, n) in sheets" :key="b.id" class="absolute flex h-[40%] w-[23%] justify-center rounded-[3px] bg-white pt-[4%]" :style="{ left: `${15 + n * 24}%`, top: `${n % 2 ? 21 : 17}%` }"><SiteIcon :bookmark="b" :size="icon" /></span>
      <svg viewBox="0 0 96 78" class="absolute inset-0 size-full">
        <path d="M4 39a5 5 0 0 1 5-5h78a5 5 0 0 1 5 5v30a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5z" :style="{ fill: mix(80, '#fff') }" />
        <path d="M9 74h78a5 5 0 0 0 5-5v-3H4v3a5 5 0 0 0 5 5z" :style="{ fill: mix(94, '#000') }" />
      </svg>
    </template>
    <svg v-if="locked" viewBox="0 0 96 78" class="absolute inset-0 size-full"><g transform="translate(37 35)"><rect x="1" y="9" width="20" height="16" rx="3.5" fill="#fff" /><path d="M6 10V6a5 5 0 0 1 10 0v4" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" /></g></svg>
  </span>
</template>
