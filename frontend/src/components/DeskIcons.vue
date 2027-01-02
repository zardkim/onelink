<script setup lang="ts">
import { computed, ref, watchEffect } from 'vue';
import { useRouter } from 'vue-router';
import { ArrowUpRight, FolderPlus, TriangleAlert } from '@lucide/vue';
import type { Bookmark, Category } from '../api';
import { byCategory, categories, favorites, isBroken, moveBookmark, orderCategories, prefs } from '../board';
import { desktop, shape } from '../desk';
import { categoryMenu, lookMenu, openFolder, showsFavorites } from '../folders';
import { hostOf } from '../host';
import { t } from '../i18n';
import { isShut } from '../locks';
import { holdMenu, letGo } from '../menu';
import { dialog, siteMenu } from '../siteMenu';
import { carried, take, touch, useSortable } from '../sortable';
import { store } from '../store';
import { ICON, type Spot } from '../places';
import { EDGE, icons, putIcon, spots } from '../icons';
import { find } from '../windows';
import FolderIcon from './FolderIcon.vue';
import SiteTile from './SiteTile.vue';

/** 바탕화면에 놓인 폴더(카테고리)와 즐겨찾기한 사이트 */
const router = useRouter();
const wide = computed(() => shape.value === 'desk');
const list = ref<HTMLElement | null>(null);
useSortable(list, () => !touch && !wide.value && !store.offline, { group: 'folders', draggable: '.folder-item', touchHandle: '.none', byPointer: true, direction: 'vertical' }, (_, ids) => orderCategories(ids));

/** 휴대폰에서는 한 줄에 놓는 수에 맞춰 그림의 크기도 바꾼다. */
const columns = computed(() => (shape.value === 'phone' ? prefs.columns : 0));
const picture = computed(() => (wide.value ? 76 : { 2: 112, 3: 88 }[columns.value] ?? 66));
const rowsOf = (c: Category) => byCategory.value.get(c.id) ?? [];
const badOf = (c: Category) => rowsOf(c).filter(isBroken).length;
const isOpen = (c: Category) => wide.value && find(c.id)?.min === false;
const tip = (c: Category) => [isShut(c) ? `${c.name}: ${t('잠김')}` : `${c.name} · ${t('{count}개', { count: rowsOf(c).length })}`, badOf(c) && t('열리지 않음 {count}개', { count: badOf(c) }), !touch && (wide.value ? t('끌어서 원하는 곳에 놓을 수 있습니다.') : t('끌어서 순서를 바꿀 수 있습니다.'))].filter(Boolean).join('\n');

watchEffect(() => (icons.value = [...categories.value.map((c) => `c${c.id}`), ...(showsFavorites.value ? favorites.value.map((b) => `b${b.id}`) : [])]));
/** 끌고 있는 아이콘과 그 자리 */
const held = ref<{ key: string; spot: Spot } | null>(null);
/** 넓은 화면에서는 아이콘마다 자리를 준다. 자리는 폴더가 시작하는 변에서 잰다. */
const place = (key: string) => {
  if (!wide.value) return undefined;
  const { x, y } = held.value?.key === key ? held.value.spot : spots.value.get(key) ?? { x: 0, y: 0 };
  return { [desktop.value === 'mac' ? 'right' : 'left']: `${x + EDGE.x}px`, top: `${y + EDGE.top}px`, width: `${ICON.w}px`, zIndex: held.value?.key === key ? 1 : undefined };
};
function grab(event: PointerEvent, key: string) {
  if (!wide.value || event.button || !event.isPrimary) return;
  const from = spots.value.get(key)!;
  const { clientX, clientY, pointerId } = event;
  const side = desktop.value === 'mac' ? -1 : 1;
  const go = (e: PointerEvent) => {
    if (e.pointerId !== pointerId) return;
    if (!held.value && Math.hypot(e.clientX - clientX, e.clientY - clientY) < (touch ? 10 : 5)) return;
    letGo();
    held.value = { key, spot: { x: from.x + (e.clientX - clientX) * side, y: from.y + e.clientY - clientY } };
  };
  const end = (e: PointerEvent) => {
    if (e.pointerId !== pointerId) return;
    removeEventListener('pointermove', go);
    removeEventListener('pointerup', end);
    removeEventListener('pointercancel', end);
    if (!held.value) return;
    if (e.type === 'pointerup') {
      putIcon(key, held.value.spot);
      // 놓으면서 폴더나 사이트가 열리지 않게 한다.
      const stop = (click: Event) => (click.preventDefault(), click.stopPropagation());
      addEventListener('click', stop, { capture: true, once: true });
      setTimeout(() => removeEventListener('click', stop, { capture: true }));
    }
    held.value = null;
  };
  addEventListener('pointermove', go);
  addEventListener('pointerup', end);
  addEventListener('pointercancel', end);
}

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
    ref="list" :aria-label="t('바탕화면')" class="icons" :class="[wide ? 'wide' : 'small', desktop]" :style="columns ? { '--columns': columns, '--pic': `${Math.round(picture * 0.8125) + 8}px`, '--tile': picture / 66, '--text': `${[17, 15, 14][columns - 2]}px` } : undefined" @wheel.passive="wheel" @dragstart.prevent
    @contextmenu="onBlank('contextmenu', $event)" @touchstart.passive="onBlank('touchstart', $event)" @touchmove.passive="letGo" @touchend="letGo" @touchcancel="letGo"
  >
    <li v-for="c in categories" :key="c.id" :data-id="c.id" class="folder-item hold" :class="{ held: held?.key === `c${c.id}` }" :style="place(`c${c.id}`)" @pointerdown="grab($event, `c${c.id}`)" v-on="holdMenu(t('{name} 카테고리 메뉴', { name: c.name }), () => categoryMenu(c, router))">
      <button
        type="button" class="item" :class="{ open: isOpen(c), over: over === c.id }" :data-folder="c.id" :data-tip="tip(c)" :aria-label="[c.name, isShut(c) ? t('잠김') : t('{count}개', { count: rowsOf(c).length }), badOf(c) && t('열리지 않음 {count}개', { count: badOf(c) })].filter(Boolean).join(', ')"
        @click="openFolder(router, c.id)" @dragover="takes(c) && ($event.preventDefault(), (over = c.id))" @dragleave="over = 0" @drop.prevent="drop(c)"
      >
        <span class="pic"><FolderIcon :color="c.color" :icon="c.icon" :width="picture" :locked="isShut(c)" :rows="c.hidden ? [] : rowsOf(c)" /><span v-if="badOf(c)" class="bad"><TriangleAlert class="size-3.5 stroke-[2.6]" />{{ badOf(c) }}</span></span>
        <span class="name">{{ c.name }}</span>
      </button>
    </li>
    <template v-if="showsFavorites">
      <li v-for="b in favorites" :key="`f${b.id}`" class="hold" :class="{ held: held?.key === `b${b.id}` }" :style="place(`b${b.id}`)" @pointerdown="grab($event, `b${b.id}`)" v-on="holdMenu(t('{name} 메뉴', { name: b.title }), () => siteMenu(b))">
        <a :href="b.url" :data-visit="b.id" target="_blank" rel="noopener noreferrer" draggable="false" class="item" :data-tip="hint(b)">
          <span class="pic"><SiteTile :bookmark="b" small class="site-tile" /><span v-if="desktop === 'windows'" aria-hidden="true" class="arrow"><ArrowUpRight class="size-3.5 stroke-3" /></span></span>
          <span class="name">{{ b.title }}</span>
        </a>
      </li>
    </template>
    <li v-if="!wide && !store.offline">
      <button type="button" class="item" @click="dialog = { kind: 'new-category' }"><span class="pic"><span aria-hidden="true" class="new" :style="{ width: `${picture * 0.92}px`, height: `${picture * 0.7}px` }"><FolderPlus :size="picture * 0.36" /></span></span><span class="name">{{ t('새 카테고리') }}</span></button>
    </li>
  </ul>
</template>

<style scoped>
.icons {
  display: grid;
  align-content: start;
}
.icons.wide {
  display: block;
  position: absolute;
  inset: 0;
  overflow: auto hidden;
  scrollbar-width: thin;
  scrollbar-color: rgb(255 255 255 / 0.5) transparent;
}
/* 맥은 오른쪽 위에서, 윈도우는 왼쪽 위에서 시작한다. */
.icons.wide.mac {
  direction: rtl;
}
.icons.small {
  grid-template-columns: repeat(var(--columns, auto-fill), minmax(76px, 1fr));
  grid-auto-rows: minmax(108px, auto);
  gap: 6px 2px;
  min-height: 100%;
}
.icons > li {
  direction: ltr;
  min-width: 0;
}
.wide > li {
  position: absolute;
  touch-action: none;
  user-select: none;
}
.held {
  opacity: 0.8;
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
  height: var(--pic, 62px);
}
.site-tile {
  scale: var(--tile, 1);
}
.new {
  display: grid;
  place-items: center;
  border: 2px dashed rgb(255 255 255 / 0.85);
  border-radius: 12px;
  background: rgb(0 0 0 / 0.28);
  color: #fff;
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
  font-size: var(--text, 14px);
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
  display: flex;
  gap: 2px;
  align-items: center;
  padding: 0 6px 0 5px;
  border-radius: 11px;
  background: #ffc933;
  box-shadow: 0 0 0 1.5px #5c4200;
  color: #2b2000;
  font-size: 13px;
  font-weight: 700;
  line-height: 22px;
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
