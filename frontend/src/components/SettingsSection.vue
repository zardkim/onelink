<script setup lang="ts">
defineProps<{ title: string; text?: string }>();
</script>

<template>
  <section class="flex flex-wrap gap-x-12 gap-y-4 border-t border-line py-7 first-of-type:border-t-0 first-of-type:pt-0">
    <div class="min-w-0 flex-[1_1_220px]">
      <h2 class="mb-1 text-lg">{{ title }}</h2>
      <p v-if="text" class="text-muted">{{ text }}</p>
    </div>
    <div class="flex min-w-0 flex-[2_1_min(100%,440px)] flex-col gap-3.5"><slot /></div>
  </section>
</template>
