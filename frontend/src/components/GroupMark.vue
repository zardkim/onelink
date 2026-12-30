<script setup lang="ts">
import { LayoutGrid } from '@lucide/vue';
import type { AppGroup } from '../apps';

/** 앱 분류의 아이콘. group이 없으면 모든 분류 */
defineProps<{ group?: AppGroup }>();
</script>

<template>
  <span aria-hidden="true" class="grid size-6 flex-none place-items-center rounded-md text-white" :style="{ background: group?.color ?? '#3f3f46' }"><component :is="group?.icon ?? LayoutGrid" class="size-3.5" /></span>
</template>
