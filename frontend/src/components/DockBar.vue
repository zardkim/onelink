<script setup lang="ts">
import { computed, nextTick, ref } from 'vue';
import { ChevronDown, ChevronUp } from '@lucide/vue';
import { t } from '../i18n';
import type { Bookmark } from '../api';
import { favorites, frequent, latest, prefs } from '../board';
import { size } from '../desk';
import { holdMenu, type MenuItem } from '../menu';
import SiteTile from './SiteTile.vue';

defineProps<{ menu: (b: Bookmark) => MenuItem[] }>();

/** 이름이 보이지 않아 같은 아이콘이 두 번 나오면 헷갈리므로, 최근 방문에서는 왼쪽에 이미 있는 것을 뺀다. */
const groups = computed(() => {
  const phone = size.width < 768; // 좌우로 밀 수 있어 화면 너비에 맞춰 줄이지 않는다
  const room = phone ? 20 : Math.min(14, Math.floor((size.width - 92) / 64));
  if (!latest.value.length) return [{ name: t('즐겨찾기'), rows: favorites.value.slice(0, room) }].filter((g) => g.rows.length);
  const left = frequent.value.slice(0, phone ? 10 : Math.min(8, Math.ceil(room * 0.6)));
  const right = latest.value.filter((b) => !left.includes(b)).slice(0, phone ? 10 : Math.min(6, room - left.length));
  return [{ name: t('자주 찾는'), rows: left }, { name: t('최근 방문'), rows: right }].filter((g) => g.rows.length);
});

const toggle = ref<HTMLElement | null>(null);
function show(on: boolean) {
  prefs.dock = on;
  nextTick(() => toggle.value?.focus());
}
</script>

<template>
  <div v-if="groups.length && prefs.dock" class="dock flex rounded-[22px] border border-white/30 md:p-2">
    <div class="strip flex min-w-0">
    <nav v-for="(g, n) in groups" :key="g.name" :aria-label="g.name" class="flex flex-none gap-1 md:gap-2" :class="{ 'ml-1.5 border-l border-white/40 pl-1.5 md:ml-2.5 md:pl-2.5': n }">
      <a
        v-for="b in g.rows" :key="b.id" :href="b.url" :data-visit="b.id" :aria-label="b.title" data-tip="" target="_blank" rel="noopener noreferrer" draggable="false" class="site hold relative flex-none rounded-2xl"
        v-on="holdMenu(t('{name} 메뉴', { name: b.title }), () => menu(b))"
      >
        <SiteTile :bookmark="b" small class="tile" />
        <span aria-hidden="true" class="name absolute bottom-full left-1/2 mb-3 w-max max-w-56 -translate-x-1/2 truncate rounded-lg border border-line bg-bg px-2.5 py-1 text-sm font-medium text-ink shadow-md">{{ b.title }}</span>
      </a>
    </nav>
    </div>
    <button ref="toggle" type="button" class="hide ml-1 max-md:my-1.5 max-md:mr-1.5 max-md:ml-0 grid w-8 flex-none place-items-center self-stretch rounded-xl text-white hover:bg-white/20" :aria-label="t('Dock 숨기기')" @click="show(false)"><ChevronDown class="size-5" /></button>
  </div>
  <button v-else-if="groups.length" ref="toggle" type="button" class="dock-handle grid h-8 w-24 place-items-center rounded-full border border-white/30 text-white pointer-coarse:h-11" :aria-label="t('Dock 보이기')" @click="show(true)"><ChevronUp class="size-5" /></button>
</template>

<style scoped>
.dock {
  background: rgb(120 130 155 / 0.45);
  box-shadow: 0 12px 32px rgb(5 10 30 / 0.35);
  backdrop-filter: blur(20px) saturate(1.4);
}
.dock-handle {
  background: #3c465e;
}
.dock-handle:hover {
  background: #55617d;
}
.hide:focus-visible,
.dock-handle:focus-visible {
  outline: 2px solid #fff;
  outline-offset: -3px;
}
.site:focus-visible {
  outline: 2px solid #fff;
  box-shadow: 0 0 0 4px #17181c;
}
.tile {
  transform-origin: bottom;
  transition: transform 0.14s ease-out;
}
.name {
  visibility: hidden;
}
.site:focus-visible .name {
  visibility: visible;
}
@media (hover: hover) and (pointer: fine) {
  .site:hover .name {
    visibility: visible;
  }
}
@media (hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference) {
  .site:hover .tile {
    transform: scale(1.18);
  }
}
/* 흐림 효과는 휴대폰에서 스크롤할 때 깜빡이므로 쓰지 않는다. */
@media (max-width: 767px), (prefers-reduced-transparency: reduce) {
  .dock {
    background: #5b6478;
    backdrop-filter: none;
  }
}
/* 양쪽 끝을 흐리게 해서 더 있다는 것을 알린다. */
@media (max-width: 767px) {
  .strip {
    padding: 8px 12px;
    overflow-x: auto;
    overscroll-behavior-x: contain;
    scrollbar-width: none;
    mask-image: linear-gradient(to right, transparent, #000 12px calc(100% - 12px), transparent);
  }
  .strip::-webkit-scrollbar {
    display: none;
  }
}
</style>
