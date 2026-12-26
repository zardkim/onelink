<script setup lang="ts">
import { ref } from 'vue';
import { Search } from '@lucide/vue';
import { t } from '../i18n';

const query = defineModel<string>({ required: true });
const input = ref<HTMLInputElement | null>(null);
defineExpose({ focus: () => input.value?.focus() });
</script>

<template>
  <label class="flex min-w-0 items-center gap-2.5 rounded-[10px] bg-bg px-3.5 text-ink">
    <Search class="size-[18px] flex-none" />
    <input ref="input" v-model="query" type="search" :aria-label="t('북마크 검색')" :placeholder="t('이름이나 주소로 검색')" class="min-w-0 flex-1 bg-transparent text-base text-ink outline-none placeholder:text-ink placeholder:opacity-70" @keydown.esc="query = ''" />
  </label>
</template>
