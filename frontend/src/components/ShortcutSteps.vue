<script setup lang="ts">
import { Copy, Smartphone } from '@lucide/vue';
import { copy } from '../copy';
import { t } from '../i18n';
import { touch } from '../sortable';
import { toast } from '../toast';

/** 아이폰의 단축어로 앱을 여는 방법. 단축어는 사용자가 휴대폰에서 만들고, 여기서는 이름만 맞춘다. app은 열 앱의 이름. */
defineProps<{ app: string }>();
const name = defineModel<string>({ required: true });
const copyName = () => copy(name.value.trim()).then((ok) => (ok ? toast(t('이름을 복사했습니다.')) : toast(t('복사하지 못했습니다.'), 'bad')));
const make = () => (location.href = 'shortcuts://create-shortcut');
</script>

<template>
  <div class="flex flex-col gap-3 rounded-lg border border-line bg-soft p-3.5">
    <div class="field">
      <label for="shortcut-name">{{ t('단축어 이름') }}</label>
      <div class="flex gap-2">
        <input id="shortcut-name" v-model="name" class="input min-w-0 flex-1" maxlength="60" autocapitalize="off" autocomplete="off" spellcheck="false" />
        <button type="button" class="icon-btn" :disabled="!name.trim()" :aria-label="t('이름 복사')" :data-tip="t('이름 복사')" @click="copyName"><Copy /></button>
      </div>
    </div>
    <p class="font-medium">{{ t('아이폰에서 한 번만 만들면 됩니다.') }}</p>
    <ol class="flex list-decimal flex-col gap-1.5 pl-5">
      <li>{{ t('단축어 앱에서 새 단축어를 만듭니다.') }}</li>
      <li>{{ t('‘앱 열기’ 동작을 찾아 넣습니다.') }}</li>
      <li>{{ app ? t('흐리게 보이는 ‘앱’을 누르고 {app} 앱을 고릅니다.', { app }) : t('흐리게 보이는 ‘앱’을 누르고 열 앱을 고릅니다.') }}</li>
      <li>{{ t('맨 위의 이름을 눌러 이름 변경을 고르고, 위에 적은 이름과 똑같이 바꿉니다.') }}</li>
    </ol>
    <button v-if="touch" type="button" class="btn self-start" @click="make"><Smartphone />{{ t('새 단축어 만들기') }}</button>
  </div>
</template>
