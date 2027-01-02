<script setup lang="ts">
import { computed, ref } from 'vue';
import { useRouter } from 'vue-router';
import { Briefcase, ChartNoAxesColumn, Clock, Plus, Settings, Star, TriangleAlert, User, Wrench } from '@lucide/vue';
import type { Space } from '../api';
import { shape } from '../desk';
import { broken, lookMenu, openFolder } from '../folders';
import { t } from '../i18n';
import { dialog } from '../siteMenu';
import { store } from '../store';
import { toolMenu } from '../tools';
import BrandMark from './BrandMark.vue';
import CheckButton from './CheckButton.vue';
import ConnectionMark from './ConnectionMark.vue';
import MoreMenu from './MoreMenu.vue';
import ProfileMark from './ProfileMark.vue';
import SearchBox from './SearchBox.vue';

/** 휴대폰의 위쪽 막대. 세로에서는 로고, 단추, 검색이 한 줄씩이고, 가로로 눕히면 가운데에 검색이 있다. */
const emit = defineEmits<{ space: [space: Space] }>();
const router = useRouter();
const low = computed(() => shape.value === 'low');
const search = ref<InstanceType<typeof SearchBox> | null>(null);
defineExpose({ focus: () => search.value?.focus() });
const tools = () => [...toolMenu(router)(), ...lookMenu(router)()];
</script>

<template>
  <!-- 세로에서는 이름이 길어도 잘리지 않게 로고가 한 줄을 다 쓴다. -->
  <h1 v-if="!low" class="bar glass relative z-21 px-3 pt-1"><RouterLink to="/" class="flex min-h-11 w-fit items-center"><BrandMark long /></RouterLink></h1>
  <header class="bar glass relative z-21 flex flex-none items-center gap-1 px-3" :class="{ 'py-2': low }">
    <h1 v-if="low" class="[&_span]:gap-0 [&_span]:text-[0px]"><RouterLink to="/" class="flex min-h-11 items-center pr-1"><BrandMark /></RouterLink></h1>
    <div v-if="store.me?.work_enabled" role="group" :aria-label="t('공간')" class="flex flex-none gap-0.5 rounded-[10px] bg-soft p-[3px]">
      <button v-for="[id, name, icon] in [['personal', t('개인'), User], ['work', t('업무'), Briefcase]] as const" :key="id" type="button" :aria-pressed="store.space === id" :aria-label="name" class="grid h-9 min-w-9 place-items-center rounded-lg text-sm font-semibold aria-pressed:bg-white aria-pressed:text-[#17181c]" @click="emit('space', id)"><component :is="icon" class="size-[18px] min-[385px]:hidden" /><span class="px-2 max-[384px]:hidden">{{ name }}</span></button>
    </div>
    <template v-if="low">
      <button type="button" class="icon-btn" :aria-label="t('즐겨찾기')" @click="openFolder(router, 'favorites')"><Star class="size-[22px]" /></button>
      <SearchBox ref="search" class="mx-auto h-10 max-w-[480px] min-w-[120px] flex-1 rounded-[10px]" />
      <button type="button" class="icon-btn" popovertarget="frequent" aria-haspopup="dialog" :aria-label="t('자주 찾는')"><ChartNoAxesColumn class="size-5" /></button>
      <button type="button" class="icon-btn" popovertarget="recent" aria-haspopup="dialog" :aria-label="t('최근 방문')"><Clock class="size-5" /></button>
    </template>
    <div class="-mr-1.5 flex items-center" :class="low || store.me?.work_enabled ? ['ml-auto flex-none', { '*:w-10 max-[339px]:*:w-9': !low }] : '-ml-1.5 flex-1 justify-between'">
      <ConnectionMark class="px-1!" :class="low ? 'min-w-9' : store.me?.work_enabled ? 'w-8!' : 'min-w-11'" />
      <CheckButton v-if="!store.offline" class="justify-center px-1!" />
      <button v-if="broken.length" type="button" class="icon-btn relative" :aria-label="`${t('열리지 않는 사이트')} ${broken.length}`" @click="openFolder(router, 'broken')"><TriangleAlert class="caution-mark size-[22px]" /><span aria-hidden="true" class="caution absolute top-0.5 right-0 min-w-[18px] rounded-full px-1 text-center text-xs leading-[18px] font-bold">{{ broken.length }}</span></button>
      <button v-if="low && !store.offline" type="button" class="icon-btn" :aria-label="t('추가')" @click="dialog = { kind: 'add' }"><Plus class="size-[22px]" /></button>
      <MoreMenu :label="t('도구')" :icon="Wrench" :items="tools" />
      <RouterLink to="/settings" class="icon-btn" :aria-label="t('설정')"><Settings class="size-5" /></RouterLink>
      <button type="button" class="icon-btn" popovertarget="profile" aria-haspopup="dialog" :aria-label="t('프로필')"><ProfileMark /></button>
    </div>
  </header>
  <!-- 휴대폰에서는 화면 전체가 움직이므로 검색 줄만 위에 붙여 둔다. -->
  <div v-if="!low" class="finder bar glass sticky top-[env(safe-area-inset-top)] z-20 flex items-center gap-1 px-3 pt-1.5 pb-2.5">
    <button type="button" class="icon-btn -ml-2" :aria-label="t('즐겨찾기')" @click="openFolder(router, 'favorites')"><Star class="size-[22px]" /></button>
    <SearchBox ref="search" class="h-11 flex-1 rounded-[11px]" />
    <button v-if="!store.offline" type="button" class="icon-btn -mr-2" :aria-label="t('추가')" @click="dialog = { kind: 'add' }"><Plus class="size-6" /></button>
  </div>
</template>
