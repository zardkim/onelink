<script setup lang="ts">
import BrandMark from './BrandMark.vue';
import HomeLink from './HomeLink.vue';
import ToolLinks from './ToolLinks.vue';
</script>

<template>
  <header class="flex flex-wrap bar items-center gap-x-6 px-4 py-3 md:px-8">
    <RouterLink to="/" class="flex min-h-11 items-center"><BrandMark /></RouterLink>
    <ToolLinks class="max-md:order-last max-md:w-full" />
    <HomeLink />
  </header>
</template>
