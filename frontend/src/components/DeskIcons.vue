<script setup lang="ts">
import { computed, ref } from 'vue';
import { useRouter } from 'vue-router';
import { ArrowUpRight } from '@lucide/vue';
import type { Bookmark, Category } from '../api';
import { byCategory, categories, favorites, isBroken, moveBookmark, orderCategories, prefs } from '../board';
import { desktop, shape } from '../desk';
import { categoryMenu, lookMenu, openFolder } from '../folders';
import { hostOf } from '../host';
import { t } from '../i18n';
import { isShut } from '../locks';
import { holdMenu, letGo } from '../menu';
import { siteMenu } from '../siteMenu';
import { carried, take, touch, useSortable } from '../sortable';
import { store } from '../store';
import { find } from '../windows';
import FolderIcon from './FolderIcon.vue';
import SiteTile from './SiteTile.vue';

/** 바탕화면에 놓인 폴더(카테고리)와 즐겨찾기한 사이트 */
const router = useRouter();
const wide = computed(() => shape.value === 'desk');
const list = ref<HTMLElement | null>(null);
useSortable(list, () => !touch && !store.offline, { group: 'folders', draggable: '.folder-item', touchHandle: '.none', byPointer: true, direction: 'vertical' }, (_, ids) => orderCategories(ids));

const rowsOf = (c: Category) => byCategory.value.get(c.id) ?? [];
const badOf = (c: Category) => rowsOf(c).filter(isBroken).length;
const isOpen = (c: Category) => wide.value && find(c.id)?.min === false;
const tip = (c: Category) => [isShut(c) ? `${c.name}: ${t('잠김')}` : `${c.name} · ${t('{count}개', { count: rowsOf(c).length })}`, badOf(c) && t('열리지 않음 {count}개', { count: badOf(c) }), !touch && t('끌어서 순서를 바꿀 수 있습니다.')].filter(Boolean).join('\n');

/** 창에서 끌어 온 북마크를 폴더에 넣는다. */
const over = ref(0);
const takes = (c: Category) => !!carried() && !isShut(c) && !rowsOf(c).some((b) => b.id === carried());
function drop(c: Category) {
  over.value = 0;
  if (takes(c)) moveBookmark(take(), c);
}
/** 폴더가 많으면 옆으로 넘어가므로 바퀴로도 옆으로 움직인다. */
function wheel(event: WheelEvent) {
  const el = list.value!;
  if (wide.value && el.scrollWidth > el.clientWidth && !event.deltaX) el.scrollBy({ left: desktop.value === 'mac' ? -event.deltaY : event.deltaY });
}
/** 빈 곳에서 시작한 것만 받는다. 폴더와 사이트에는 저마다 메뉴가 있다. */
const onBlank = <E extends Event>(name: 'contextmenu' | 'touchstart', event: E) => event.target === event.currentTarget && (holdMenu(t('보기'), lookMenu(router)) as Record<string, (e: E) => void>)[name]?.(event);
const hint = (b: Bookmark) => [b.title, hostOf(b.url)].join('\n');
</script>

<template>
  <ul
    ref="list" :aria-label="t('바탕화면')" class="icons" :class="[wide ? 'wide' : 'small', desktop]" @wheel.passive="wheel"
    @contextmenu="onBlank('contextmenu', $event)" @touchstart.passive="onBlank('touchstart', $event)" @touchmove.passive="letGo" @touchend="letGo" @touchcancel="letGo"
  >
    <li v-for="c in categories" :key="c.id" :data-id="c.id" class="folder-item hold" v-on="holdMenu(t('{name} 카테고리 메뉴', { name: c.name }), () => categoryMenu(c, router))">
      <button
        type="button" class="item" :class="{ open: isOpen(c), over: over === c.id }" :data-folder="c.id" :data-tip="tip(c)" :aria-label="[c.name, isShut(c) ? t('잠김') : t('{count}개', { count: rowsOf(c).length }), badOf(c) && t('열리지 않음 {count}개', { count: badOf(c) })].filter(Boolean).join(', ')"
        @click="openFolder(router, c.id)" @dragover="takes(c) && ($event.preventDefault(), (over = c.id))" @dragleave="over = 0" @drop.prevent="drop(c)"
      >
        <span class="pic"><FolderIcon :color="c.color" :width="wide ? 76 : 66" :locked="isShut(c)" :rows="c.hidden ? [] : rowsOf(c)" /><span v-if="badOf(c)" class="bad">{{ badOf(c) }}</span></span>
        <span class="name">{{ c.name }}</span>
      </button>
    </li>
    <template v-if="prefs.favorites">
      <li v-for="b in favorites" :key="`f${b.id}`" class="hold" v-on="holdMenu(t('{name} 메뉴', { name: b.title }), () => siteMenu(b))">
        <a :href="b.url" :data-visit="b.id" target="_blank" rel="noopener noreferrer" draggable="false" class="item" :data-tip="hint(b)">
          <span class="pic"><SiteTile :bookmark="b" small /><span v-if="desktop === 'windows'" aria-hidden="true" class="arrow"><ArrowUpRight class="size-3.5 stroke-3" /></span></span>
          <span class="name">{{ b.title }}</span>
        </a>
      </li>
    </template>
  </ul>
</template>

<style scoped>
.icons {
  display: grid;
  align-content: start;
}
.icons.wide {
  position: absolute;
  inset: 12px 14px 8px;
  grid-auto-flow: column;
  grid-template-rows: repeat(auto-fill, 114px);
  grid-auto-columns: 104px;
  gap: 4px 6px;
  justify-content: start;
  overflow: auto hidden;
  scrollbar-width: thin;
  scrollbar-color: rgb(255 255 255 / 0.5) transparent;
}
/* 맥은 오른쪽 위에서, 윈도우는 왼쪽 위에서 시작한다. */
.icons.wide.mac {
  direction: rtl;
}
.icons.small {
  grid-template-columns: repeat(auto-fill, minmax(76px, 1fr));
  grid-auto-rows: minmax(108px, auto);
  gap: 6px 2px;
  min-height: 100%;
}
.icons > li {
  direction: ltr;
  min-width: 0;
}
.item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
  width: 100%;
  min-height: 108px;
  padding: 9px 3px 4px;
  border-radius: 10px;
}
.pic {
  position: relative;
  display: grid;
  place-items: center;
  height: 62px;
}
.pic :deep(.folder) {
  filter: drop-shadow(0 3px 5px rgb(0 0 0 / 0.3));
}
/* 배경 사진이 무엇이든 읽히도록 그림자를 두 겹으로 준다. */
.name {
  display: -webkit-box;
  max-width: 100%;
  padding: 1px 4px;
  overflow: hidden;
  border-radius: 5px;
  color: #fff;
  font-size: 14px;
  font-weight: 600;
  line-height: 1.25;
  text-align: center;
  text-shadow: 0 0 2px rgb(0 0 0 / 0.9), 0 1px 4px rgb(0 0 0 / 0.8), 0 0 8px rgb(0 0 0 / 0.5);
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}
.bad {
  position: absolute;
  top: -3px;
  right: -8px;
  min-width: 22px;
  padding: 0 5px;
  border-radius: 11px;
  background: #b42318;
  box-shadow: 0 0 0 2px #fff;
  color: #fff;
  font-size: 13px;
  font-weight: 700;
  line-height: 22px;
  text-align: center;
}
.arrow {
  position: absolute;
  bottom: 2px;
  left: -4px;
  display: grid;
  place-items: center;
  width: 20px;
  height: 20px;
  border-radius: 5px;
  background: #fff;
  box-shadow: 0 1px 3px rgb(0 0 0 / 0.4);
  color: #2447d8;
}
.item:focus-visible {
  outline: 2px solid #fff;
  outline-offset: -2px;
  box-shadow: 0 0 0 2px #17181c;
}
.mac .open .name,
.mac .over .name {
  background: #2b5fdc;
  text-shadow: none;
}
.windows .open,
.windows .over {
  background: rgb(255 255 255 / 0.24);
  box-shadow: inset 0 0 0 1px rgb(255 255 255 / 0.45);
}
@media (hover: hover) and (pointer: fine) {
  .mac .item:hover .pic {
    filter: brightness(1.1);
  }
  .windows .item:hover:not(.open) {
    background: rgb(255 255 255 / 0.15);
  }
}
</style>
