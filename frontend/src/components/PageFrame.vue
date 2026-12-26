<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue';
import { Settings } from '@lucide/vue';
import { useRoute, useRouter } from 'vue-router';
import type { Space } from '../api';
import { bookmarks, isBroken } from '../board';
import { backdrop, shape } from '../desk';
import { t } from '../i18n';
import { opened, siteMenu } from '../siteMenu';
import { loadBoard, notify, store } from '../store';
import { toolMenu } from '../tools';
import BoardDialogs from './BoardDialogs.vue';
import BrandMark from './BrandMark.vue';
import DockBar from './DockBar.vue';
import HomeLink from './HomeLink.vue';
import MenuBar from './MenuBar.vue';
import ProfilePanel from './ProfilePanel.vue';
import ToolLinks from './ToolLinks.vue';

/** 설정과 도구 화면의 틀. 화면 모양에 따라 위쪽 막대만 두거나, 데스크톱형의 창 안에 내용을 넣는다. */
const props = defineProps<{ settings?: boolean }>();
const route = useRoute();
const router = useRouter();
const pane = ref<HTMLElement | null>(null);
const broken = computed(() => bookmarks.value.filter(isBroken).length);

async function setSpace(space: Space) {
  if (props.settings) await router.push('/'); // 설정에는 공간이 없으니 그 공간의 북마크를 연다
  store.space = space;
}
watch(() => route.path, () => nextTick(() => (pane.value?.scrollTo(0, 0), scrollTo(0, 0))));
// Dock에 나올 북마크는 이 화면으로 바로 들어오면 아직 없다.
onMounted(() => store.board || loadBoard().catch(notify));
</script>

<template>
  <!-- 설정에서 화면 모양을 바꿔도 내용을 다시 만들지 않도록 slot은 한 곳에만 둔다. -->
  <div :class="{ shell: shape === 'desk', isolate: shape !== 'basic' }" @click="opened" @auxclick="opened">
    <div v-if="shape !== 'basic'" aria-hidden="true" class="backdrop" :style="{ backgroundImage: backdrop(store.me) }" />
    <template v-if="shape === 'desk'">
      <MenuBar :broken="broken" :tools="toolMenu(router)" @space="setSpace" />
      <ProfilePanel />
    </template>
    <header v-else class="bar flex flex-wrap items-center gap-x-6 px-4 py-3 md:px-8" :class="{ glass: shape === 'phone' }">
      <RouterLink to="/" class="flex min-h-11 items-center"><BrandMark /></RouterLink>
      <ToolLinks v-if="!settings" class="max-md:order-last max-md:w-full" />
      <HomeLink />
    </header>
    <div :class="{ phone: 'window mx-2 mt-2 mb-[calc(84px+env(safe-area-inset-bottom))] min-h-[70dvh] [--dock-room:calc(84px+env(safe-area-inset-bottom))]', desk: 'window mx-auto mt-5 mb-4 flex w-[calc(100%-64px)] max-w-[1240px] min-h-0 flex-1 flex-col', basic: '' }[shape]">
      <div v-if="shape === 'desk'" class="flex min-h-[57px] flex-none items-center gap-6 border-b border-line bg-bg px-5">
        <p v-if="settings" class="flex items-center gap-2 text-lg font-bold"><Settings class="size-5 text-muted" />{{ t('설정') }}</p>
        <ToolLinks v-else />
        <HomeLink />
      </div>
      <div ref="pane" :class="{ 'min-h-0 flex-1 overflow-y-auto': shape === 'desk' }"><slot /></div>
    </div>
    <template v-if="shape !== 'basic'">
      <DockBar :menu="siteMenu" :class="shape === 'desk' ? 'mb-3 flex-none self-center' : 'fixed bottom-[calc(8px+env(safe-area-inset-bottom))] left-1/2 z-10 -translate-x-1/2'" />
      <BoardDialogs />
    </template>
  </div>
</template>
