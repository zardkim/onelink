<script setup lang="ts">
import { RefreshCw } from '@lucide/vue';
import { computed, ref } from 'vue';
import { formatDate, t } from '../i18n';
import { notify, reconnect, store } from '../store';

const busy = ref(false);
const time = computed(() => formatDate(store.savedAt, { month: 'long', day: 'numeric', hour: 'numeric', minute: '2-digit' }));
async function retry() {
  busy.value = true;
  await reconnect().catch(notify);
  busy.value = false;
}
</script>

<template>
  <div role="status" class="flex flex-wrap items-center gap-x-4 border-b border-l-4 border-b-line border-l-warn bg-bg px-4 py-2 md:px-8">
    <p class="min-w-0 flex-[1_1_220px]"><strong class="font-semibold">{{ t('서버에 연결되지 않았습니다.') }}</strong> {{ t('{time}에 받은 목록이며, 연결되면 수정할 수 있습니다.', { time }) }}</p>
    <button type="button" class="flex min-h-11 items-center gap-2 font-semibold text-accent" :disabled="busy" @click="retry"><RefreshCw class="size-[18px]" />{{ t('다시 연결') }}</button>
  </div>
</template>
