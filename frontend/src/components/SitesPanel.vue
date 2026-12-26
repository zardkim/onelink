<script setup lang="ts">
import { t } from '../i18n';
import type { Bookmark } from '../api';
import { hostOf } from '../host';
import { holdMenu, type MenuItem } from '../menu';
import DropPanel from './DropPanel.vue';
import SiteIcon from './SiteIcon.vue';
import StateBadge from './StateBadge.vue';

const hint = (b: Bookmark) => [b.title, hostOf(b.url)].join('\n');
defineProps<{ id: string; title: string; empty: string; rows: Bookmark[]; menu: (b: Bookmark) => MenuItem[] }>();
</script>

<template>
  <DropPanel :id="id" v-slot="{ close }" :label="title">
    <h2 class="border-b border-line bg-soft px-4 py-2.5 text-[15px] tracking-normal">{{ title }}</h2>
    <p v-if="!rows.length" class="p-4 text-muted">{{ empty }}</p>
    <ul class="p-1.5">
      <li v-for="b in rows" :key="b.id" class="hold" v-on="holdMenu(t('{name} 메뉴', { name: b.title }), () => menu(b))">
        <a :href="b.url" :data-visit="b.id" target="_blank" rel="noopener noreferrer" draggable="false" :data-tip="hint(b)" class="flex min-h-11 items-center gap-3 rounded-lg px-2.5 font-medium hover:bg-soft focus-visible:-outline-offset-2" @click="close">
          <SiteIcon :bookmark="b" :size="24" /><span class="min-w-0 flex-1 truncate">{{ b.title }}</span><StateBadge :bookmark="b" />
        </a>
      </li>
    </ul>
  </DropPanel>
</template>
