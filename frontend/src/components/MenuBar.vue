<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch, type Component } from 'vue';
import { useRouter } from 'vue-router';
import { FolderPlus, Monitor, Plus, Settings, Star, TriangleAlert, Wrench } from '@lucide/vue';
import type { Space } from '../api';
import { categories } from '../board';
import { desktop, size } from '../desk';
import { broken, lookMenu, openFolder } from '../folders';
import { formatDate, t } from '../i18n';
import { menu, openMenu, type MenuItem } from '../menu';
import { dialog } from '../siteMenu';
import { store } from '../store';
import { toolMenu } from '../tools';
import { raise, top, type Win } from '../windows';
import BrandMark from './BrandMark.vue';
import CheckButton from './CheckButton.vue';
import ConnectionMark from './ConnectionMark.vue';
import FolderIcon from './FolderIcon.vue';
import ProfileMark from './ProfileMark.vue';
import SearchBox from './SearchBox.vue';

/** 넓은 화면의 위쪽 막대. 맥에서는 메뉴 막대, 윈도우 11에서는 열린 창이 나오는 작업표시줄이다. */
const props = defineProps<{ wins: Win[]; /** 설정과 도구 창의 이름과 그림 */ page?: { title: string; icon: Component } }>();
const emit = defineEmits<{ space: [space: Space]; home: [] }>();
const router = useRouter();
const mac = computed(() => desktop.value === 'mac');
const search = ref<InstanceType<typeof SearchBox> | null>(null);
defineExpose({ focus: () => search.value?.focus() });

/** 좁으면 보기 메뉴를 도구 메뉴에 이어 붙인다. */
const drops = computed(() => (size.width < 1024
  ? [{ name: '도구', icon: Wrench, items: () => [...toolMenu(router)(), ...lookMenu(router)()] }]
  : [{ name: '도구', icon: Wrench, items: toolMenu(router) }, { name: '보기', icon: Monitor, items: lookMenu(router) }]));
const opened = (event: MouseEvent, name: string, items: MenuItem[]) => {
  const button = event.currentTarget as HTMLElement;
  if (menu.value?.source === button) return void (menu.value = null);
  const { left, bottom } = button.getBoundingClientRect();
  openMenu(name, items, button, { x: left, y: bottom + 4 });
};
const tasks = computed(() => props.wins.map((win) => {
  const c = categories.value.find((x) => x.id === win.key);
  return { win, color: c?.color, folder: c?.icon, ...(win.key === 'page' ? props.page! : { title: c?.name ?? (win.key === 'favorites' ? t('즐겨찾기') : t('열리지 않는 사이트')), icon: win.key === 'favorites' ? Star : TriangleAlert }) };
}));
const press = (win: Win) => (win === top.value && win.key !== 'page' ? (win.min = true) : raise(win));
/** 창을 많이 열어 단추가 넘치면 지금 쓰는 창의 단추가 보이게 민다. */
const strip = ref<HTMLElement | null>(null);
watch([top, () => size.width], () => strip.value?.querySelector('.on')?.scrollIntoView({ block: 'nearest', inline: 'nearest' }), { flush: 'post' });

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
  <header class="glass topbar relative z-2 grid flex-none grid-cols-[minmax(max-content,1fr)_minmax(150px,420px)_minmax(max-content,1fr)] items-center gap-3 px-3 text-[15px] font-medium" :class="{ tall: !mac }">
    <div class="flex min-w-0 items-center gap-0.5">
      <component :is="page ? 'div' : 'h1'" class="[&_svg]:text-current" :class="mac ? '[&_span]:text-base [&_svg]:h-[18px] max-lg:[&_span]:gap-0 max-lg:[&_span]:text-[0px]' : '[&_span]:gap-0 [&_span]:text-[0px] [&_svg]:h-6'"><button type="button" class="entry px-2.5!" :aria-label="t('바탕화면 보기')" @click="emit('home')"><BrandMark /></button></component>
      <div v-if="store.me?.work_enabled" role="group" :aria-label="t('공간')" class="flex flex-none">
        <button v-for="[id, name] in [['personal', t('개인')], ['work', t('업무')]] as const" :key="id" type="button" :aria-pressed="store.space === id" class="entry aria-pressed:font-bold" @click="emit('space', id)">{{ name }}</button>
      </div>
      <button type="button" class="entry" :aria-label="t('즐겨찾기')" @click="openFolder(router, 'favorites')"><Star class="size-[18px]" /></button>
      <button v-for="d in drops" :key="d.name" type="button" class="entry" aria-haspopup="menu" :aria-label="t(d.name)" :aria-expanded="menu?.label === t(d.name)" @click="opened($event, t(d.name), d.items())"><component :is="d.icon" class="size-[18px]" /></button>
      <nav v-if="!mac" ref="strip" :aria-label="t('열린 창')" class="tasks ml-1 flex min-w-0 flex-1 gap-0.5">
        <button v-for="{ win, title, color, folder, icon } in tasks" :key="win.key" type="button" class="entry task" :class="{ on: win === top }" :aria-label="title" :aria-current="win === top ? 'true' : undefined" @click="press(win)">
          <FolderIcon v-if="color" :color="color" :icon="folder" :width="24" /><component :is="icon" v-else class="size-[18px] flex-none" /><span class="word truncate">{{ title }}</span>
        </button>
      </nav>
    </div>
    <SearchBox ref="search" class="find" />
    <div class="flex items-center justify-end gap-0.5">
      <ConnectionMark named />
      <CheckButton v-if="!store.offline" />
      <button v-if="broken.length" type="button" class="entry" :aria-label="`${t('열리지 않는 사이트')} ${broken.length}`" @click="openFolder(router, 'broken')"><TriangleAlert class="caution-mark size-[19px]" />{{ broken.length }}</button>
      <button v-if="!store.offline" type="button" class="entry" :aria-label="t('추가')" @click="dialog = { kind: 'add' }"><Plus class="size-5" /></button>
      <button v-if="!store.offline && size.width >= 1024" type="button" class="entry" :aria-label="t('새 카테고리')" :data-tip="t('새 카테고리')" @click="dialog = { kind: 'new-category' }"><FolderPlus class="size-[19px]" /></button>
      <RouterLink to="/settings" class="entry" :aria-label="t('설정')"><Settings class="size-[18px]" /></RouterLink>
      <button type="button" class="entry" popovertarget="profile" aria-haspopup="dialog" :aria-label="t('프로필')"><ProfileMark class="size-6! text-xs!" /></button>
      <time :datetime="now" class="ml-1.5 whitespace-nowrap tabular-nums max-lg:hidden">{{ formatDate(now, { month: 'short', day: 'numeric', weekday: 'short', hour: 'numeric', minute: '2-digit' }) }}</time>
    </div>
  </header>
</template>

<style scoped>
.topbar {
  min-height: 40px;
}
.topbar.tall {
  min-height: 52px;
}
.find {
  height: 30px;
  border-radius: 9px;
}
.tall .find {
  height: 36px;
  border-radius: 18px;
}
/* 창을 많이 열어도 검색이 가운데에서 밀려나지 않게, 자기 너비를 막대에 알리지 않는다. */
.tasks {
  min-width: 92px;
  overflow: auto hidden;
  contain: inline-size;
  scrollbar-width: none;
}
.task {
  position: relative;
  flex: 0 1 150px;
  min-width: 44px;
  overflow: hidden;
  container-type: inline-size;
}
.word {
  display: none;
}
@container (min-width: 60px) {
  .word {
    display: block;
  }
}
.task::after {
  content: '';
  position: absolute;
  bottom: 2px;
  left: 50%;
  width: 6px;
  height: 3px;
  border-radius: 2px;
  background: currentColor;
  opacity: 0.55;
  translate: -50%;
}
.task.on::after {
  width: 18px;
  opacity: 1;
}
@media (pointer: coarse) {
  .find,
  .tall .find {
    height: 40px;
  }
}
</style>
