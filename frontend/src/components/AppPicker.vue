<script setup lang="ts">
import { computed, ref } from 'vue';
import { Check, Search } from '@lucide/vue';
import { locale, t } from '../i18n';
import { GROUPS, type PhoneApp } from '../apps';
import { appName, searchApps } from '../appLink';
import { touch } from '../sortable';
import AppGroupSelect from './AppGroupSelect.vue';
import BaseDialog from './BaseDialog.vue';
import GroupMark from './GroupMark.vue';

/** 휴대폰 앱 고르기. fit은 북마크에 맞는 앱, value는 지금 고른 앱. */
const props = defineProps<{ value?: PhoneApp; fit?: PhoneApp }>();
const emit = defineEmits<{ close: []; pick: [app: PhoneApp]; custom: [] }>();

const query = ref('');
const only = ref('');
const lists = computed(() => {
  if (query.value.trim()) return [{ key: '', name: t('찾은 앱'), group: undefined, apps: searchApps(query.value) }].filter((list) => list.apps.length);
  const groups = GROUPS.value.map((group) => ({ key: group.ko, name: group[locale.value === 'ko' ? 'ko' : 'en'], group, apps: group.apps }));
  if (only.value) return groups.filter((group) => group.key === only.value);
  return props.fit ? [{ key: '', name: t('이 북마크에 맞는 앱'), group: undefined, apps: [props.fit] }, ...groups] : groups;
});
/** 갈래를 고르면 처음부터 보여 준다. */
const body = ref<HTMLElement | null>(null);
function show(key: string) {
  only.value = key;
  body.value?.closest('dialog')?.scrollTo(0, 0);
}
function first() {
  const app = query.value.trim() ? lists.value[0]?.apps[0] : undefined;
  if (app) emit('pick', app);
}
</script>

<template>
  <!-- 북마크 양식 밖에 두어 Enter가 양식을 저장하지 않게 한다. -->
  <Teleport to="body">
    <BaseDialog :title="t('앱 고르기')" @close="emit('close')">
      <!-- 휴대폰에서는 자판이 목록을 가리지 않게 찾는 칸에 초점을 두지 않고, 자판이 올라와도 결과가 보이도록 창 높이를 지킨다. -->
      <div ref="body" class="flex min-h-[70dvh] flex-col gap-4">
        <div class="sticky top-0 z-2 -mx-5 -mt-5 flex flex-col gap-3 bg-bg px-5 pt-4 pb-2 max-sm:-mx-4 max-sm:px-4">
          <div class="relative outline-none" tabindex="-1" :autofocus="touch">
            <Search aria-hidden="true" class="pointer-events-none absolute top-1/2 left-3.5 size-4.5 -translate-y-1/2 text-muted" />
            <!-- v-model은 한글을 조합하는 동안 값을 주지 않는다. -->
            <input :value="query" type="search" :autofocus="!touch" class="input pl-10.5!" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" :aria-label="t('앱 이름으로 찾기')" :placeholder="t('앱 이름으로 찾기')" @input="query = ($event.target as HTMLInputElement).value" @keydown.enter="!$event.isComposing && first()" />
          </div>
          <AppGroupSelect v-if="!query.trim()" :value="only" @pick="show" />
        </div>
        <section v-for="list in lists" :key="list.key + list.name" :aria-label="list.name">
          <h3 class="mb-1 flex items-center gap-2 text-sm font-medium text-muted"><GroupMark v-if="list.group" :group="list.group" />{{ list.name }}</h3>
          <ul class="-mx-2.5 grid grid-cols-2 gap-x-1">
            <li v-for="app in list.apps" :key="app.url" class="min-w-0">
              <button type="button" class="flex min-h-11 w-full items-center gap-2 rounded-lg px-2.5 text-left font-medium hover:bg-soft" :aria-pressed="app.url === value?.url" @click="emit('pick', app)"><span class="min-w-0 flex-1 truncate">{{ appName(app) }}</span><Check v-if="app.url === value?.url" class="size-4 flex-none text-accent" /></button>
            </li>
          </ul>
        </section>
        <p v-if="!lists.length" role="status" class="text-muted">{{ t('목록에 없는 앱입니다.') }}</p>
        <div class="sticky bottom-0 z-1 -mx-5 mt-auto -mb-5 flex justify-end gap-2 border-t border-line bg-bg px-5 py-3 max-sm:-mx-4 max-sm:-mb-[calc(32px+env(safe-area-inset-bottom))] max-sm:px-4 max-sm:pb-[calc(12px+env(safe-area-inset-bottom))] max-sm:*:flex-1">
          <button type="button" class="btn" @click="emit('custom')">{{ t('앱 주소 직접 입력') }}</button>
          <button type="button" class="btn" @click="emit('close')">{{ t('취소') }}</button>
        </div>
      </div>
    </BaseDialog>
  </Teleport>
</template>
