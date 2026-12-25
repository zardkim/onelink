<script setup lang="ts">
import { t } from '../i18n';
import type { Space } from '../api';
import { store } from '../store';

const SPACES: [Space, string][] = [['personal', t('개인')], ['work', t('업무')]];
</script>

<template>
  <div v-if="store.me?.work_enabled" role="group" :aria-label="t('공간')" class="flex gap-2">
    <button v-for="[id, name] in SPACES" :key="id" type="button" class="chip" :aria-pressed="store.space === id" @click="store.space = id">{{ name }}</button>
  </div>
</template>
