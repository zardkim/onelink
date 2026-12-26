<script setup lang="ts">
import { t } from '../i18n';
import type { Bookmark } from '../api';
import { STATES } from '../states';

defineProps<{ bookmark: Bookmark }>();
</script>

<template>
  <span v-if="STATES[bookmark.state]" role="img" :aria-label="t(STATES[bookmark.state]!.label)" class="grid size-[22px] flex-none place-items-center rounded-full leading-none font-bold text-bg" :class="[STATES[bookmark.state]!.color, bookmark.state === 'gone' ? 'text-xl' : 'text-sm']">{{ STATES[bookmark.state]!.mark }}</span>
</template>
