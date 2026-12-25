<script setup lang="ts">
import type { Space } from '../api';
import { store } from '../store';

const SPACES: [Space, string][] = [['personal', '개인'], ['work', '업무']];
</script>

<template>
  <div v-if="store.me?.work_enabled" role="group" aria-label="공간" class="flex gap-2">
    <button v-for="[id, name] in SPACES" :key="id" type="button" class="chip" :aria-pressed="store.space === id" @click="store.space = id">{{ name }}</button>
  </div>
</template>
