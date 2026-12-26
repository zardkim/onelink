<script setup lang="ts">
import type { Component } from 'vue';
import { Briefcase, User } from '@lucide/vue';
import { t } from '../i18n';
import type { Space } from '../api';
import { shape } from '../desk';
import { store } from '../store';

const SPACES: [Space, string, Component][] = [['personal', t('개인'), User], ['work', t('업무'), Briefcase]];
</script>

<template>
  <div v-if="store.me?.work_enabled && shape !== 'desk'" role="group" :aria-label="t('공간')" class="flex gap-2">
    <button v-for="[id, name, icon] in SPACES" :key="id" type="button" class="chip inline-flex items-center gap-2" :aria-pressed="store.space === id" @click="store.space = id"><component :is="icon" class="size-4 flex-none" />{{ name }}</button>
  </div>
</template>
