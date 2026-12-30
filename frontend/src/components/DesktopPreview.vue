<script setup lang="ts">
import { backdrop } from '../desk';
import { store } from '../store';

/** 설정에서 테마를 고르는 단추에 넣는 작은 바탕화면 */
defineProps<{ kind: 'mac' | 'windows' }>();
const colors = ['#5b9cf5', '#3dba8c', '#f0a43a'];
</script>

<template>
  <span aria-hidden="true" class="relative mb-2.5 block h-[120px] bg-cover bg-center" :style="{ backgroundImage: backdrop(store.me) }">
    <span class="absolute inset-x-0 top-0" :class="kind === 'mac' ? 'h-2.5 bg-[#101528]/85' : 'h-3.5 bg-[#f1f5fc]'"><span class="absolute inset-y-[25%] left-[35%] w-[30%] rounded-full" :class="kind === 'mac' ? 'bg-white/40' : 'bg-[#aab3c6]'" /></span>
    <span v-for="(c, n) in colors" :key="c" class="absolute h-3 w-4 rounded-[2px]" :class="kind === 'mac' ? 'right-2.5' : 'left-2.5'" :style="{ background: c, top: `${22 + n * 20}px` }" />
    <span class="absolute top-7 h-14 w-1/2 border border-[#d0d5e0] bg-white" :class="kind === 'mac' ? 'left-[20%] rounded-md' : 'left-[30%] rounded-[3px]'">
      <span v-if="kind === 'mac'" class="absolute top-1.5 left-1.5 flex gap-[3px]"><span v-for="c in ['#ff5f57', '#febc2e', '#28c840']" :key="c" class="size-[5px] rounded-full" :style="{ background: c }" /></span>
      <span v-else class="absolute top-1.5 right-1.5 h-[3px] w-5 bg-[#5b6070]" />
    </span>
    <span class="absolute bottom-1.5 left-1/2 h-3.5 w-20 -translate-x-1/2 rounded-md bg-[#c8d0e6]/80" />
  </span>
</template>
