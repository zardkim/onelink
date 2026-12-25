<script setup lang="ts">
import { t } from '../i18n';
import BrandMark from './BrandMark.vue';
</script>

<template>
  <header class="flex flex-wrap items-center gap-x-6 border-b border-line px-4 py-3 md:px-10 md:py-4">
    <RouterLink to="/" class="flex min-h-11 items-center"><BrandMark /></RouterLink>
    <nav :aria-label="t('북마크 정리')" class="flex gap-5 max-md:order-last max-md:w-full">
      <RouterLink v-for="[to, name] in [['/status', t('사이트 상태')], ['/duplicates', t('중복')]] as const" :key="to" :to="to" class="flex min-h-11 items-center border-b-2 border-transparent font-semibold text-muted" active-class="border-accent! text-ink!">{{ name }}</RouterLink>
    </nav>
    <RouterLink to="/" class="ml-auto flex min-h-11 items-center font-semibold text-accent">{{ t('북마크로 돌아가기') }}</RouterLink>
  </header>
</template>
