<script setup lang="ts">
import { watch } from 'vue';
import { backdrop } from './desk';
import { formatDate, locale, t } from './i18n';
import { toast } from './toast';
import AppReportDialog from './components/AppReportDialog.vue';
import BrandMark from './components/BrandMark.vue';
import MenuHost from './components/MenuHost.vue';
import TipHost from './components/TipHost.vue';
import ToastStack from './components/ToastStack.vue';
import { store } from './store';

const reload = () => location.reload();
watch(() => store.offline, (now, before) => {
  if (now) toast(t('서버에 연결되지 않았습니다. {time}에 받은 목록이며, 연결되면 수정할 수 있습니다.', { time: formatDate(store.savedAt, { month: 'long', day: 'numeric', hour: 'numeric', minute: '2-digit' }) }), 'info');
  else if (before && store.me) toast(t('서버에 다시 연결되었습니다.'));
}, { immediate: true });
</script>

<template>
  <main v-if="store.unreachable" class="isolate px-4 py-16">
    <div aria-hidden="true" class="backdrop" :style="{ backgroundImage: backdrop(null) }" />
    <div class="card mx-auto flex max-w-md flex-col items-start gap-4 p-6">
    <BrandMark long />
    <h1 class="text-2xl">{{ t('서버에 연결할 수 없습니다') }}</h1>
    <p class="text-muted">{{ t('이 기기에 저장된 목록도 없습니다. 네트워크와 서버를 확인한 뒤 다시 시도해 주세요.') }}</p>
    <button type="button" class="btn btn-main" @click="reload">{{ t('다시 시도') }}</button>
    </div>
  </main>
  <!-- 언어를 바꾸면 화면을 처음부터 다시 그린다. -->
  <RouterView v-else :key="locale" />
  <AppReportDialog v-if="store.me" />
  <MenuHost />
  <ToastStack />
  <TipHost />
</template>
