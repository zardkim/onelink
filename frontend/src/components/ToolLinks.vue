<script setup lang="ts">
import { t } from '../i18n';
import { tools } from '../tools';
</script>

<template>
  <nav :aria-label="t('도구')" class="flex flex-wrap gap-x-3 md:gap-x-5">
    <RouterLink v-for="[to, name, icon] in tools()" :key="to" :to="to" class="flex min-h-11 items-center gap-1.5 border-b-2 max-md:text-sm border-transparent font-semibold whitespace-nowrap hover:border-current/50" active-class="border-current!"><component :is="icon" class="size-[18px] flex-none" />{{ name }}</RouterLink>
  </nav>
</template>
