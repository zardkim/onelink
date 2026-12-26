<script setup lang="ts">
import { ref } from 'vue';
import { ImagePlus, Trash2 } from '@lucide/vue';
import { api, type Me } from '../api';
import { COLUMNS, prefs } from '../board';
import { photoUrl, wallpapers } from '../desk';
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
  <SettingsSection :title="t('카드로 보기')" :text="t('이 기기에만 적용됩니다.')">
    <div>
      <p id="columns" class="mb-2 font-medium">{{ t('한 줄에 보일 카드 수') }}</p>
      <div role="group" aria-labelledby="columns" class="flex flex-wrap gap-2">
        <button v-for="n in COLUMNS" :key="n" type="button" class="chip" :aria-pressed="prefs.columns === n" @click="prefs.columns = n">{{ t('{count}칸', { count: n }) }}</button>
      </div>
    </div>
    <p class="text-muted">{{ t('화면이 좁으면 카드가 읽히는 너비까지만 나누고, 휴대폰에서는 한 칸으로 나옵니다.') }}</p>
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
    <p class="hint">{{ t('JPG, PNG, WebP 파일을 20MB까지 올릴 수 있습니다. 크기를 줄이고 촬영 위치 같은 정보를 지운 뒤 저장합니다. 백업 파일에는 들어가지 않으므로 원본을 따로 보관해 주세요.') }}</p>
  </SettingsSection>
</template>
