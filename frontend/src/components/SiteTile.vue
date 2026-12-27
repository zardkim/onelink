<script setup lang="ts">
import { ref } from 'vue';
import type { Bookmark } from '../api';
import SiteIcon from './SiteIcon.vue';
import StateBadge from './StateBadge.vue';

defineProps<{ bookmark: Bookmark; small?: boolean }>();
const tint = ref('');
</script>

<template>
  <span class="tile relative grid place-items-center" :class="small ? 'size-[50px] rounded-[14px] md:size-14 md:rounded-2xl' : 'size-[72px] rounded-[19px]'" :style="{ '--tint': tint || 'var(--muted)' }">
    <SiteIcon :bookmark="bookmark" :size="small ? 30 : 40" @tint="tint = $event" />
    <StateBadge :bookmark="bookmark" class="absolute -top-1.5 -right-1.5 ring-2 ring-bg" />
  </span>
</template>

<style scoped>
.tile {
  border: 1px solid color-mix(in srgb, var(--tint) 30%, var(--line));
  background: color-mix(in srgb, var(--tint) 14%, var(--bg));
  box-shadow: 0 1px 3px rgb(15 20 40 / 0.1), 0 10px 20px -8px color-mix(in srgb, var(--tint) var(--glow), transparent);
}
</style>
