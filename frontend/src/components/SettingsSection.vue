<script setup lang="ts">
defineProps<{ title: string; text: string }>();
</script>

<template>
  <section class="flex flex-wrap gap-x-12 gap-y-4 border-t border-line py-7">
    <div class="min-w-0 flex-[1_1_220px]">
      <h2 class="mb-1 text-lg">{{ title }}</h2>
      <p class="text-muted">{{ text }}</p>
    </div>
    <div class="flex min-w-0 flex-[2_1_min(100%,440px)] flex-col gap-3.5"><slot /></div>
  </section>
</template>
