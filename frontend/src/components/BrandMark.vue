<script setup lang="ts">
import { site } from '../site';

defineProps<{ /** 주지 않으면 관리자가 정한 사이트 이름 */ name?: string; /** 긴 이름을 자르지 않고 다음 줄로 넘긴다 */ long?: boolean }>();
</script>

<template>
  <span class="flex min-w-0 items-center gap-2 text-xl font-bold tracking-tight">
    <svg class="h-6 w-auto flex-none text-accent" viewBox="11 5 42 54" aria-hidden="true">
      <path fill="currentColor" fill-rule="evenodd" d="M18 5H46a7 7 0 0 1 7 7V56.4a2.6 2.6 0 0 1-4.1 2.1L32 46.5 15.1 58.5A2.6 2.6 0 0 1 11 56.4V12a7 7 0 0 1 7-7zM37 13V38H29.6V21.6L23.6 25V18.2L31.4 13z" />
    </svg>
    <span :class="long ? 'min-w-0 leading-snug wrap-anywhere' : 'max-w-[min(260px,44vw)] truncate'">{{ name ?? site }}</span>
  </span>
</template>
