<script setup lang="ts">
import { computed } from 'vue';
import { Activity } from '@lucide/vue';
import { checking, startCheck } from '../board';
import { t } from '../i18n';

/** 위쪽 막대의 점검 단추. 점검하는 동안에는 남은 개수가 나온다. */
const busy = computed(() => !!checking.value);
const label = computed(() => (checking.value ? t('{count}개 점검 중', { count: checking.value.left }) : t('모든 사이트 점검')));
</script>

<template>
  <button type="button" class="entry" :aria-label="label" :aria-disabled="busy" @click="busy || startCheck(0)"><Activity class="size-[18px]" :class="{ 'motion-safe:animate-pulse': busy }" /><span v-if="checking" class="tabular-nums">{{ checking.left }}</span></button>
</template>
