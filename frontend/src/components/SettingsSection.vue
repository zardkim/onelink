<script setup lang="ts">
defineProps<{ title: string; text?: string }>();
</script>

<template>
  <section class="card mb-4">
    <div class="card-head">
      <h2 class="text-lg">{{ title }}</h2>
      <p v-if="text" class="text-muted">{{ text }}</p>
    </div>
    <div class="flex flex-col gap-3.5 p-5"><slot /></div>
  </section>
</template>
