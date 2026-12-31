<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { Lock } from '@lucide/vue';
import type { Bookmark } from '../api';
import { desktop } from '../desk';
import { imageUrl, pictureOf } from '../folderIcons';
import SiteIcon from './SiteIcon.vue';

/** 카테고리 색을 입힌 폴더 그림. 아이콘을 고르거나 그림을 올렸으면 폴더 대신 그것만 보여 준다. 윈도우 11에서는 안에 든 사이트가 살짝 보인다. */
const props = defineProps<{ color: string; icon?: string; width: number; locked?: boolean; rows?: Bookmark[] }>();
const mix = (percent: number, other: string) => `color-mix(in oklab, ${props.color} ${percent}%, ${other})`;
const box = computed(() => ({ width: `${props.width}px`, height: `${(props.width * 78) / 96}px` }));
const picture = computed(() => pictureOf(props.icon));
/** 올린 그림을 받지 못하면 보통 폴더를 보여 준다. */
const failed = ref(false);
watch(() => props.icon, () => (failed.value = false));
const image = computed(() => (failed.value ? '' : imageUrl(props.icon)));
const sheets = computed(() => (props.width > 40 ? props.rows?.slice(0, 3) ?? [] : []));
const icon = computed(() => Math.round(props.width * 0.15));
/** 아이콘 타일의 한 변 */
const side = computed(() => (props.width * 78) / 96);
</script>

<template>
  <span aria-hidden="true" class="folder relative block flex-none" :style="box">
    <img v-if="image" :src="image" alt="" draggable="false" class="size-full object-contain" :class="width > 40 ? 'rounded-lg' : 'rounded-sm'" @error="failed = true" />
    <span v-else-if="picture" class="picked absolute inset-y-0 left-1/2 grid -translate-x-1/2 place-items-center text-white" :style="{ width: `${side}px`, borderRadius: `${side * 0.25}px`, background: `linear-gradient(${mix(90, '#fff')}, ${mix(90, '#000')})` }">
      <component :is="picture.picture" :style="{ width: `${side * 0.62}px`, height: `${side * 0.62}px`, filter: `drop-shadow(0 1px 1px ${mix(55, '#000')})` }" :stroke-width="2.25" />
    </span>
    <template v-else-if="desktop === 'mac'">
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
    <span v-if="locked && (image || picture)" class="absolute -right-1 -bottom-1 grid size-[26px] place-items-center rounded-full bg-[#17181c] text-white ring-2 ring-white"><Lock class="size-3.5" /></span>
    <svg v-else-if="locked" viewBox="0 0 96 78" class="absolute inset-0 size-full"><g transform="translate(37 35)"><rect x="1" y="9" width="20" height="16" rx="3.5" fill="#fff" /><path d="M6 10V6a5 5 0 0 1 10 0v4" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" /></g></svg>
  </span>
</template>
