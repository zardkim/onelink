<script setup lang="ts">
import { House } from '@lucide/vue';
import { t } from '../i18n';
</script>

<template>
  <RouterLink to="/" class="ml-auto flex min-h-11 items-center gap-2 font-semibold text-accent"><House class="size-[18px]" />{{ t('북마크로 돌아가기') }}</RouterLink>
</template>
