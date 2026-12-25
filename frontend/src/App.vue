<script setup lang="ts">
import { store } from './store';
</script>

<template>
  <RouterView />
  <p v-if="store.notice" role="alert" class="fixed inset-x-4 bottom-6 z-50 mx-auto w-fit max-w-md rounded-xl bg-ink px-5 py-3 font-medium text-bg">
    {{ store.notice }}
  </p>
</template>
