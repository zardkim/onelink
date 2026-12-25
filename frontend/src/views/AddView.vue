<script setup lang="ts">
import { onMounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import BookmarkForm from '../components/BookmarkForm.vue';
import BrandMark from '../components/BrandMark.vue';
import SpaceChips from '../components/SpaceChips.vue';
import { loadBoard, notify, store } from '../store';

/** 북마클릿이 여는 작은 창. 주소로 열기만 해서는 저장되지 않고 사용자가 저장을 눌러야 한다. */
const route = useRoute();
const router = useRouter();
const text = (value: unknown) => (typeof value === 'string' ? value : '');
const initial = { url: text(route.query.url), title: text(route.query.title) };
const saved = ref(false);

onMounted(() => loadBoard(0).catch(notify));
watch(saved, () => setTimeout(() => window.close(), 1200));

function cancel() {
  if (window.opener || history.length <= 1) window.close();
  router.push('/');
}
</script>

<template>
  <main class="mx-auto flex max-w-[480px] flex-col gap-5 px-5 py-6">
    <BrandMark />
    <template v-if="saved">
      <h1 class="text-2xl">저장했습니다</h1>
      <p class="text-muted">이 창은 닫아도 됩니다.</p>
      <RouterLink to="/" class="btn w-fit">내 북마크 보기</RouterLink>
    </template>
    <template v-else-if="store.board">
      <h1 class="text-2xl">북마크 추가</h1>
      <SpaceChips />
      <BookmarkForm :key="store.space" :initial="initial" @saved="saved = true" @cancel="cancel" />
    </template>
  </main>
</template>
