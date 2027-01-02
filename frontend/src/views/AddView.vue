<script setup lang="ts">
import { onMounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { t } from '../i18n';
import BookmarkForm from '../components/BookmarkForm.vue';
import { backdrop } from '../desk';
import ConnectionMark from '../components/ConnectionMark.vue';
import BrandMark from '../components/BrandMark.vue';
import SpaceChips from '../components/SpaceChips.vue';
import { readShared } from '../shared';
import { loadBoard, notify, store } from '../store';

/** 북마클릿이 여는 작은 창이자 휴대폰의 공유 메뉴가 여는 화면. 주소로 열기만 해서는 저장되지 않고 사용자가 저장을 눌러야 한다. */
const route = useRoute();
const router = useRouter();
const initial = readShared(route.query);
const saved = ref(false);

onMounted(() => loadBoard(0).catch((e) => store.offline || notify(e)));
watch(saved, () => setTimeout(() => window.close(), 1200));

function cancel() {
  if (window.opener || history.length <= 1) window.close();
  router.push('/');
}
</script>

<template>
  <div class="isolate">
  <div aria-hidden="true" class="backdrop" :style="{ backgroundImage: backdrop(store.me) }" />
  <header class="bar glass flex items-center px-4 py-1.5"><BrandMark long /><ConnectionMark class="ml-auto flex-none" /></header>
  <main class="mx-auto max-w-[500px] p-3"><div class="card flex flex-col gap-5 p-4">
    <template v-if="saved">
      <h1 class="text-2xl">{{ t('저장했습니다') }}</h1>
      <p class="text-muted">{{ t('이 화면은 닫아도 됩니다.') }}</p>
      <RouterLink to="/" class="btn w-fit">{{ t('내 북마크 보기') }}</RouterLink>
    </template>
    <template v-else-if="store.board">
      <h1 class="text-2xl">{{ t('북마크 추가') }}</h1>
      <p v-if="store.offline" class="text-warn">{{ t('지금은 저장할 수 없습니다. 이 화면을 그대로 두고 연결된 뒤에 저장을 누르세요.') }}</p>
      <SpaceChips />
      <BookmarkForm :key="store.space" :initial="initial" @saved="saved = true" @cancel="cancel" />
    </template>
  </div></main>
  </div>
</template>
