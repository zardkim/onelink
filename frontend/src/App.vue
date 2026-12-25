<script setup lang="ts">
import { locale, t } from './i18n';
import BrandMark from './components/BrandMark.vue';
import ConnectionBanner from './components/ConnectionBanner.vue';
import { store } from './store';

const reload = () => location.reload();
</script>

<template>
  <main v-if="store.unreachable" class="px-4 py-16">
    <div class="card mx-auto flex max-w-md flex-col items-start gap-4 p-6">
    <BrandMark />
    <h1 class="text-2xl">{{ t('서버에 연결할 수 없습니다') }}</h1>
    <p class="text-muted">{{ t('이 기기에 저장된 목록도 없습니다. 네트워크와 서버를 확인한 뒤 다시 시도해 주세요.') }}</p>
    <button type="button" class="btn btn-main" @click="reload">{{ t('다시 시도') }}</button>
    </div>
  </main>
  <template v-else>
    <ConnectionBanner v-if="store.offline" />
    <!-- 언어를 바꾸면 화면을 처음부터 다시 그린다. -->
    <RouterView :key="locale" />
  </template>
  <p v-if="store.notice" role="alert" class="fixed inset-x-4 bottom-[calc(24px+env(safe-area-inset-bottom))] z-50 mx-auto w-fit max-w-md rounded-xl bg-ink px-5 py-3 font-medium text-bg">
    {{ store.notice }}
  </p>
</template>
