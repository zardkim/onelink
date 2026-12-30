<script setup lang="ts">
import { computed, ref } from 'vue';
import { Activity } from '@lucide/vue';
import { bookmarks, checking, startCheck } from '../board';
import { t } from '../i18n';
import ConfirmDialog from './ConfirmDialog.vue';

/** 위쪽 막대의 점검 단추. 점검하는 동안에는 남은 개수가 나온다. */
const busy = computed(() => !!checking.value);
const asking = ref(false);
const count = computed(() => bookmarks.value.filter((b) => b.check_enabled).length);
const label = computed(() => (checking.value ? t('{count}개 점검 중', { count: checking.value.left }) : t('모든 사이트 점검')));
</script>

<template>
  <button type="button" class="entry" :aria-label="label" :aria-disabled="busy" @click="asking = !busy"><Activity class="size-[18px]" :class="{ 'motion-safe:animate-pulse': busy }" /><span v-if="checking" class="tabular-nums">{{ checking.left }}</span></button>
  <Teleport v-if="asking" to="body"><ConfirmDialog safe :title="t('모든 사이트 점검')" :text="t('사이트 {count}개가 열리는지 지금 확인할까요? 많으면 몇 분 걸릴 수 있습니다.', { count })" :action="t('점검')" @confirm="startCheck(0)" @close="asking = false" /></Teleport>
</template>
