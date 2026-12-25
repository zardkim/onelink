<script setup lang="ts">
import { t } from '../i18n';
import BrandMark from './BrandMark.vue';
import ToolLinks from './ToolLinks.vue';
</script>

<template>
  <header class="flex flex-wrap bar items-center gap-x-6 px-4 py-3 md:px-8">
    <RouterLink to="/" class="flex min-h-11 items-center"><BrandMark /></RouterLink>
    <ToolLinks class="max-md:order-last max-md:w-full" />
    <RouterLink to="/" class="ml-auto flex min-h-11 items-center font-semibold text-accent">{{ t('북마크로 돌아가기') }}</RouterLink>
  </header>
</template>
