<script setup lang="ts">
import { computed } from 'vue';
import { CircleHelp, Globe, LogOut, Monitor, UserCog } from '@lucide/vue';
import { languages, t } from '../i18n';
import { logOut, notify, saveMe, store } from '../store';
import { themes } from '../themes';
import DropPanel from './DropPanel.vue';

/** 언어는 그림으로 나타내기 어려워 그 언어의 글자를 아이콘으로 쓴다. */
const choices = computed(() => [
  { key: 'theme' as const, name: t('색'), items: [{ id: 'system', name: t('시스템 설정'), icon: Monitor, mark: '' }, ...themes.map((x) => ({ id: x.id, name: t(x.name), icon: x.icon, mark: '' }))] },
  { key: 'language' as const, name: t('언어'), items: [{ id: 'system', name: t('브라우저 설정'), icon: Globe, mark: '' }, ...languages.map((x) => ({ ...x, icon: null }))] },
]);
const row = 'flex min-h-11 w-full items-center gap-3 rounded-lg px-2.5 text-left font-medium hover:bg-soft focus-visible:-outline-offset-2';
</script>

<template>
  <DropPanel id="profile" v-slot="{ close }" :label="t('프로필')">
    <div class="border-b border-line bg-soft px-4 py-3">
      <p class="truncate text-base font-bold">{{ store.me?.username }}</p>
      <p class="text-sm text-muted">{{ store.me?.role === 'admin' ? t('관리자') : t('일반 사용자') }}</p>
    </div>
    <div class="flex flex-col gap-2 border-b border-line px-4 py-3">
      <div v-for="c in choices" :key="c.key" role="group" :aria-label="c.name" class="flex items-center gap-3">
        <p class="min-w-0 flex-1"><span class="block font-medium">{{ c.name }}</span><span class="block truncate text-sm text-muted">{{ c.items.find((i) => i.id === store.me?.[c.key])?.name }}</span></p>
        <div class="flex flex-none gap-0.5 rounded-[10px] border border-line p-0.5">
          <button v-for="i in c.items" :key="i.id" type="button" :lang="i.mark ? i.id : undefined" :aria-label="i.name" :aria-pressed="store.me?.[c.key] === i.id" class="grid h-9 w-10 place-items-center rounded-lg text-[15px] font-bold hover:bg-soft aria-pressed:bg-accent aria-pressed:text-on pointer-coarse:h-11 pointer-coarse:w-11" @click="saveMe({ [c.key]: i.id }).catch(notify)"><component :is="i.icon" v-if="i.icon" class="size-[18px]" /><template v-else>{{ i.mark }}</template></button>
        </div>
      </div>
    </div>
    <div class="p-1.5">
      <RouterLink to="/settings/account" :class="row" @click="close"><UserCog class="size-[18px] text-muted" />{{ t('계정 정보') }}</RouterLink>
      <RouterLink to="/help" :class="row" @click="close"><CircleHelp class="size-[18px] text-muted" />{{ t('도움말') }}</RouterLink>
      <button type="button" :class="row" @click="logOut().catch(notify)"><LogOut class="size-[18px] text-muted" />{{ t('로그아웃') }}</button>
    </div>
  </DropPanel>
</template>
