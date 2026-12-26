<script setup lang="ts">
import { computed } from 'vue';
import { Check, Languages, LogOut, Palette, UserCog } from '@lucide/vue';
import { languages, t } from '../i18n';
import { logOut, notify, saveMe, store } from '../store';
import { themes } from '../themes';
import DropPanel from './DropPanel.vue';

const choices = computed(() => [
  { key: 'theme' as const, name: t('테마'), icon: Palette, items: [{ id: 'system', name: t('시스템 설정') }, ...themes.map((x) => ({ id: x.id, name: t(x.name) }))] },
  { key: 'language' as const, name: t('언어'), icon: Languages, items: [{ id: 'system', name: t('브라우저 설정') }, ...languages] },
]);
const row = 'flex min-h-11 w-full items-center gap-3 rounded-lg px-2.5 text-left font-medium hover:bg-soft focus-visible:-outline-offset-2';
</script>

<template>
  <DropPanel id="profile" v-slot="{ close }" :label="t('프로필')">
    <div class="border-b border-line bg-soft px-4 py-3">
      <p class="truncate text-base font-bold">{{ store.me?.username }}</p>
      <p class="text-sm text-muted">{{ store.me?.role === 'admin' ? t('관리자') : t('일반 사용자') }}</p>
    </div>
    <div v-for="c in choices" :key="c.key" role="group" :aria-label="c.name" class="border-b border-line px-4 py-3">
      <p class="mb-2 flex items-center gap-2 text-sm font-medium text-muted"><component :is="c.icon" class="size-4" />{{ c.name }}</p>
      <div class="flex flex-wrap gap-1.5">
        <button v-for="i in c.items" :key="i.id" type="button" class="chip flex min-h-9! items-center gap-1.5 px-3! text-sm pointer-coarse:min-h-11!" :aria-pressed="store.me?.[c.key] === i.id" @click="saveMe({ [c.key]: i.id }).catch(notify)"><Check v-if="store.me?.[c.key] === i.id" class="size-3.5" />{{ i.name }}</button>
      </div>
    </div>
    <div class="p-1.5">
      <RouterLink to="/settings/account" :class="row" @click="close"><UserCog class="size-[18px] text-muted" />{{ t('계정 정보') }}</RouterLink>
      <button type="button" :class="row" @click="logOut().catch(notify)"><LogOut class="size-[18px] text-muted" />{{ t('로그아웃') }}</button>
    </div>
  </DropPanel>
</template>
