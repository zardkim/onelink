<script setup lang="ts">
import { ref } from 'vue';
import { ImagePlus, Trash2 } from '@lucide/vue';
import { api, type Me } from '../api';
import { COLUMNS, prefs } from '../board';
import { photoUrl, shape, wallpapers } from '../desk';
import { showsFavorites } from '../folders';
import { t } from '../i18n';
import { notify, saveMe, store } from '../store';
import SettingsSection from './SettingsSection.vue';

const input = ref<HTMLInputElement | null>(null);
const busy = ref(false);
const save = (changes: Parameters<typeof saveMe>[0]) => saveMe(changes).catch(notify);

async function photo(method: 'PUT' | 'DELETE', file?: File) {
  busy.value = true;
  try {
    store.me = await api<Me>(method, '/me/photo', file);
  } catch (error) {
    notify(error);
  }
  busy.value = false;
}
function chosen() {
  const file = input.value!.files?.[0];
  input.value!.value = '';
  if (file) photo('PUT', file);
}
</script>

<template>
  <SettingsSection :title="t('바탕화면')" :text="shape === 'desk' ? t('아이콘의 배치와 함께 모든 PC에 적용됩니다.') : t('이 기기에만 적용됩니다.')">
    <label class="flex min-h-11 items-center gap-3.5 font-medium"><input v-model="showsFavorites" type="checkbox" class="check" />{{ t('폴더 옆에 즐겨찾기한 사이트도 놓기') }}</label>
    <div v-if="shape !== 'desk'" class="flex flex-wrap items-center justify-between gap-2">
      <span id="folder-columns" class="font-medium">{{ t('한 줄에 놓을 폴더 수') }}</span>
      <div role="group" aria-labelledby="folder-columns" class="flex gap-2"><button v-for="n in COLUMNS" :key="n" type="button" class="chip" :aria-pressed="prefs.columns === n" @click="prefs.columns = n">{{ t('{count}개', { count: n }) }}</button></div>
    </div>
  </SettingsSection>
  <SettingsSection v-if="store.me" :title="t('배경')" :text="t('사진은 나에게만 보입니다.')">
    <div role="group" :aria-label="t('배경')" class="grid grid-cols-[repeat(auto-fill,minmax(140px,1fr))] gap-3">
      <button v-for="w in [...wallpapers.map((w) => ({ ...w, name: t(w.name) })), ...(store.me.photo ? [{ id: 'photo', name: t('내 사진'), url: photoUrl(store.me) }] : [])]" :key="w.id" type="button" :aria-pressed="store.me.wallpaper === w.id" class="overflow-hidden rounded-xl bg-soft pb-2.5 font-semibold ring-1 ring-line aria-pressed:ring-2 aria-pressed:ring-accent" @click="save({ wallpaper: w.id })">
        <span aria-hidden="true" class="mb-2.5 block h-[84px] bg-cover bg-center" :style="{ backgroundImage: `url(${w.url})` }" />{{ w.name }}
      </button>
    </div>
    <div class="flex flex-wrap gap-2">
      <button type="button" class="btn" :disabled="busy" @click="input!.click()"><ImagePlus />{{ busy ? t('처리하고 있습니다') : store.me.photo ? t('다른 사진으로 바꾸기') : t('내 사진 올리기') }}</button>
      <button v-if="store.me.photo" type="button" class="btn" :disabled="busy" @click="photo('DELETE')"><Trash2 />{{ t('사진 지우기') }}</button>
      <input ref="input" type="file" accept="image/jpeg,image/png,image/webp" class="hidden" :aria-label="t('배경 사진')" @change="chosen" />
    </div>
    <p class="hint">{{ t('JPG, PNG, WebP 파일을 20MB까지 올릴 수 있습니다. 크기를 줄이고 촬영 위치 같은 정보를 지운 뒤 저장합니다.') }}</p>
  </SettingsSection>
</template>
