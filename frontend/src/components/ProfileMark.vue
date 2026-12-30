<script setup lang="ts">
import { computed } from 'vue';
import { store } from '../store';

const letter = computed(() => [...(store.me?.username ?? '')][0]);
</script>

<template>
  <span aria-hidden="true" class="grid size-7 flex-none place-items-center rounded-full bg-white ring-1 ring-black/10 text-sm font-bold text-[#2447d8] uppercase">{{ letter }}</span>
</template>
