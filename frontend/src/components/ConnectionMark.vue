<script setup lang="ts">
import { computed, ref } from 'vue';
import { formatDate, t } from '../i18n';
import { notify, reconnect, store } from '../store';
import { toast } from '../toast';

/** 위쪽 막대의 서버 연결 표시. 온라인은 녹색, 오프라인은 빨간색 점이다. 누르면 바로 다시 연결해 본다. */
const busy = ref(false);
const name = computed(() => (store.offline ? t('오프라인') : t('온라인')));
const time = computed(() => store.savedAt && formatDate(store.savedAt, { month: 'long', day: 'numeric', hour: 'numeric', minute: '2-digit' }));
const tip = computed(() => [`${t('서버 연결')}: ${name.value}`, time.value && t('{time}에 받은 목록', { time: time.value }), store.offline && t('누르면 다시 연결합니다.')].filter(Boolean).join('\n'));
async function press() {
  if (busy.value) return;
  busy.value = true;
  const was = store.offline;
  try {
    await reconnect();
    if (!was) toast(t('서버에 연결되어 있습니다.')); // 끊겼다가 이어진 것은 App.vue가 알린다
  } catch (error) {
    if (was) notify(error);
  }
  busy.value = false;
}
</script>

<template>
  <button type="button" class="entry justify-center" :aria-label="`${t('서버 연결')}: ${name}`" :data-tip="tip" :aria-busy="busy" @click="press">
    <i aria-hidden="true" class="size-3 rounded-full ring-1 ring-black/25" :class="[store.offline ? 'bg-[#ef4444]' : 'bg-[#22c55e]', { 'motion-safe:animate-pulse': busy }]" />
  </button>
</template>
