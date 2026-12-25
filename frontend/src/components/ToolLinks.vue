<script setup lang="ts">
import { t } from '../i18n';
import { tools } from '../tools';
</script>

<template>
  <nav :aria-label="t('도구')" class="flex gap-x-5">
    <RouterLink v-for="[to, name] in tools()" :key="to" :to="to" class="flex min-h-11 items-center border-b-2 border-transparent font-semibold whitespace-nowrap hover:border-white/50" active-class="border-white!">{{ name }}</RouterLink>
  </nav>
</template>
