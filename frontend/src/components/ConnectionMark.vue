<script setup lang="ts">
import { computed, ref } from 'vue';
import { Wifi, WifiOff } from '@lucide/vue';
import { formatDate, t } from '../i18n';
import { notify, reconnect, store } from '../store';
import { toast } from '../toast';

/** 위쪽 막대의 서버 연결 표시. 누르면 바로 다시 연결해 본다. */
defineProps<{ /** 이름까지 적는다 */ named?: boolean }>();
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
  <button type="button" class="entry relative justify-center" :class="{ 'caution hover:bg-[#ffd75e]!': store.offline }" :aria-label="`${t('서버 연결')}: ${name}`" :data-tip="tip" :aria-busy="busy" @click="press">
    <span class="relative" :class="{ 'motion-safe:animate-pulse': busy }"><component :is="store.offline ? WifiOff : Wifi" class="size-[18px]" /><i v-if="!store.offline" aria-hidden="true" class="absolute -right-1 -bottom-0.5 size-2 rounded-full bg-[#22c55e] ring-1 ring-black/40" /></span>
    <span v-if="named" class="max-[1180px]:hidden">{{ name }}</span>
  </button>
</template>
