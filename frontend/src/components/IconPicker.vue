<script setup lang="ts">
import { computed, ref } from 'vue';
import { ImagePlus, Link, RotateCcw } from '@lucide/vue';
import { api } from '../api';
import { fitting, LIBRARY, pictureOf, type FolderPicture } from '../folderIcons';
import { found } from '../hangul';
import { locale, t } from '../i18n';
import { notify } from '../store';
import FolderIcon from './FolderIcon.vue';

/** 폴더에 쓸 그림 고르기. 카테고리 이름에 어울리는 것을 먼저 권한다. */
const icon = defineModel<string>({ required: true });
const props = defineProps<{ name: string; color: string }>();
const query = ref('');
const nameOf = (one: FolderPicture) => one[locale.value === 'ko' ? 'ko' : 'en'];
const lists = computed(() => {
  if (query.value.trim()) return [{ title: '', rows: LIBRARY.filter((one) => one.words.some((word) => found(word, query.value))) }];
  const fits = fitting(props.name);
  return [...(fits.length ? [{ title: t('이름에 어울리는 아이콘'), rows: fits }] : []), { title: t('모든 아이콘'), rows: LIBRARY }];
});
const now = computed(() => (icon.value.startsWith('img:') ? t('내 이미지') : pictureOf(icon.value) ? nameOf(pictureOf(icon.value)!) : t('기본 폴더')));

const file = ref<HTMLInputElement | null>(null);
const linking = ref(false);
const address = ref('');
const busy = ref(false);
async function get(path: string, body: unknown) {
  busy.value = true;
  try {
    icon.value = (await api<{ icon: string }>('POST', path, body)).icon;
    linking.value = false;
    address.value = '';
  } catch (error) {
    notify(error);
  }
  busy.value = false;
}
function chosen() {
  const one = file.value!.files?.[0];
  file.value!.value = '';
  if (one) get('/icons', one);
}
const bring = () => address.value.trim() && !busy.value && get('/icons/link', { url: address.value.trim() });
</script>

<template>
  <div role="group" :aria-label="t('아이콘')" class="flex flex-col gap-3 rounded-xl border border-line p-3.5">
    <div class="flex items-center gap-4">
      <FolderIcon :color="color" :icon="icon" :width="76" />
      <div class="min-w-0 flex-1"><p class="font-medium">{{ t('아이콘') }}</p><p class="truncate text-sm text-muted" role="status">{{ busy ? t('처리하고 있습니다') : now }}</p></div>
      <button v-if="icon" type="button" class="icon-btn" :aria-label="t('기본 폴더로 되돌리기')" :data-tip="t('기본 폴더로 되돌리기')" @click="icon = ''"><RotateCcw /></button>
    </div>
    <input :value="query" type="search" class="input" autocomplete="off" :aria-label="t('아이콘 찾기')" :placeholder="t('아이콘 찾기 (예: 게임)')" @input="query = ($event.target as HTMLInputElement).value" @keydown.enter="!$event.isComposing && $event.preventDefault()" />
    <div class="max-h-52 overflow-y-auto overscroll-contain" tabindex="-1">
      <template v-for="list in lists" :key="list.title">
        <h3 v-if="list.title" class="mb-1 text-sm font-medium text-muted not-first:mt-3">{{ list.title }}</h3>
        <div role="group" :aria-label="list.title || t('아이콘')" class="grid grid-cols-[repeat(auto-fill,minmax(44px,1fr))] gap-1">
          <button v-for="one in list.rows" :key="one.key" type="button" class="grid h-11 place-items-center rounded-lg hover:bg-soft aria-pressed:bg-accent aria-pressed:text-on" :aria-label="nameOf(one)" :data-tip="nameOf(one)" :aria-pressed="icon === one.key" @click="icon = one.key"><component :is="one.picture" class="size-5.5" /></button>
        </div>
        <p v-if="!list.rows.length" role="status" class="py-2 text-muted">{{ t('맞는 아이콘이 없습니다.') }}</p>
      </template>
    </div>
    <div class="flex flex-wrap gap-2">
      <button type="button" class="btn" :disabled="busy" @click="file!.click()"><ImagePlus />{{ t('이미지 올리기') }}</button>
      <button type="button" class="btn" :aria-expanded="linking" @click="linking = !linking"><Link />{{ t('이미지 링크') }}</button>
      <input ref="file" type="file" accept="image/png,image/jpeg,image/webp,image/gif,image/bmp,image/x-icon,.ico" class="hidden" :aria-label="t('아이콘 이미지')" @change="chosen" />
    </div>
    <div v-if="linking" class="flex gap-2">
      <input v-model="address" class="input min-w-0 flex-1" inputmode="url" autocapitalize="off" autocomplete="off" spellcheck="false" maxlength="2000" :aria-label="t('이미지 주소')" placeholder="https://…/logo.png" @keydown.enter.prevent="bring" />
      <button type="button" class="btn" :disabled="busy || !address.trim()" @click="bring">{{ t('가져오기') }}</button>
    </div>
    <p class="hint">{{ t('고른 아이콘이나 이미지는 폴더 그림을 대신합니다. 링크로 넣은 이미지도 서버에 저장하므로 그 사이트가 없어져도 남습니다.') }}</p>
  </div>
</template>
