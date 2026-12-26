<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue';
import { AppWindow, Image, PanelBottomClose, PanelBottomOpen, PanelLeft, Settings, TriangleAlert } from '@lucide/vue';
import { useRouter } from 'vue-router';
import { formatDate, t } from '../i18n';
import type { Space } from '../api';
import { MODES, prefs } from '../board';
import { menu, openMenu, type MenuItem } from '../menu';
import { notify, saveMe, store } from '../store';
import BrandMark from './BrandMark.vue';
import ProfileMark from './ProfileMark.vue';

const props = defineProps<{ /** 북마크 화면인지. 다른 화면에서는 보기 방식을 바꿔도 보이는 것이 없다 */ board?: boolean; broken: number; tools: () => MenuItem[] }>();
const emit = defineEmits<{ space: [space: Space] }>();
const router = useRouter();

const look = (): MenuItem[] => [
  ...(!props.board ? [] : MODES.map(([mode, label, icon]) => ({ label: t(label), icon, checked: prefs.mode === mode, run: () => (prefs.mode = mode) }))),
  ...(!props.board ? [] : [{ label: prefs.folded ? t('사이드바 펼치기') : t('사이드바 접기'), icon: PanelLeft, run: () => (prefs.folded = !prefs.folded) }]),
  { label: prefs.dock ? t('Dock 숨기기') : t('Dock 보이기'), icon: prefs.dock ? PanelBottomClose : PanelBottomOpen, run: () => (prefs.dock = !prefs.dock) },
  { label: t('배경 바꾸기'), icon: Image, run: () => void router.push('/settings/display') },
  { label: t('기본형으로 바꾸기'), icon: AppWindow, run: () => void saveMe({ layout: 'basic' }).catch(notify) },
];
const drops = [{ name: '도구', items: () => props.tools() }, { name: '보기', items: look }];
const opened = (event: MouseEvent, name: string, items: MenuItem[]) => {
  const button = event.currentTarget as HTMLElement;
  if (menu.value?.source === button) return void (menu.value = null);
  const { left, bottom } = button.getBoundingClientRect();
  openMenu(name, items, button, { x: left, y: bottom + 4 });
};

const now = ref(new Date().toISOString());
let timer = 0;
/** 분이 바뀌는 순간에 맞춰 고친다. */
function tick() {
  now.value = new Date().toISOString();
  timer = window.setTimeout(tick, 60_050 - (Date.now() % 60_000));
}
tick();
onBeforeUnmount(() => clearTimeout(timer));
</script>

<template>
  <header class="glass flex flex-none items-center gap-1 px-4 text-[15px] font-medium text-white">
    <component :is="board ? 'h1' : 'p'" class="mr-2 [&_svg]:h-[18px] [&_svg]:text-white [&_span]:text-base"><RouterLink to="/" class="entry -ml-2 px-2!" :data-tip="board ? undefined : t('북마크로 돌아가기')"><BrandMark /></RouterLink></component>
    <div v-if="store.me?.work_enabled" role="group" :aria-label="t('공간')" class="flex">
      <button v-for="[id, name] in [['personal', t('개인')], ['work', t('업무')]] as const" :key="id" type="button" :aria-pressed="store.space === id" class="entry aria-pressed:bg-white/22 aria-pressed:font-bold" @click="emit('space', id)">{{ name }}</button>
    </div>
    <button v-for="d in drops" :key="d.name" type="button" class="entry" aria-haspopup="menu" :aria-expanded="menu?.label === t(d.name)" @click="opened($event, t(d.name), d.items())">{{ t(d.name) }}</button>
    <div class="ml-auto flex items-center gap-1">
      <RouterLink v-if="broken" to="/broken" class="entry gap-1.5" :aria-label="`${t('열리지 않는 사이트')} ${broken}`"><TriangleAlert class="size-[18px]" />{{ broken }}</RouterLink>
      <RouterLink to="/settings" class="entry" :aria-label="t('설정')"><Settings class="size-[18px]" /></RouterLink>
      <button type="button" class="entry" popovertarget="profile" aria-haspopup="dialog" :aria-label="t('프로필')"><ProfileMark class="size-6! text-xs!" /></button>
      <time :datetime="now" class="ml-2 whitespace-nowrap tabular-nums max-lg:hidden">{{ formatDate(now, { month: 'short', day: 'numeric', weekday: 'short', hour: 'numeric', minute: '2-digit' }) }}</time>
    </div>
  </header>
</template>

<style scoped>
.entry {
  display: flex;
  align-items: center;
  min-height: 32px;
  margin: 4px 0;
  padding: 0 11px;
  border-radius: 7px;
}
@media (pointer: coarse) {
  .entry {
    min-height: 44px;
  }
}
.entry:hover,
.entry[aria-expanded='true'] {
  background: rgb(255 255 255 / 0.18);
}
.entry:focus-visible {
  outline-color: #fff;
  outline-offset: -2px;
}
</style>
