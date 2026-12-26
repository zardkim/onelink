<script setup lang="ts">
import { ref } from 'vue';
import { t } from '../i18n';
import { site } from '../site';
import SettingsSection from './SettingsSection.vue';

const props = defineProps<{ name: string }>();
const emit = defineEmits<{ save: [name: string] }>();
const name = ref(props.name);
</script>

<template>
  <SettingsSection :title="t('사이트 이름')" :text="t('화면 왼쪽 위, 브라우저 탭, 로그인 화면에 나오는 이름입니다. 모든 사용자에게 적용됩니다.')">
    <form class="flex flex-wrap gap-2" @submit.prevent="emit('save', name.trim() || 'OneLink')">
      <input v-model="name" class="input min-w-0 flex-[1_1_200px]" maxlength="30" placeholder="OneLink" :aria-label="t('사이트 이름')" autocomplete="off" />
      <button class="btn btn-main" :disabled="(name.trim() || 'OneLink') === site">{{ t('저장') }}</button>
    </form>
    <p class="text-muted">{{ t('비워 두고 저장하면 OneLink로 돌아갑니다. 이미 설치한 앱의 이름은 다시 설치해야 바뀔 수 있습니다.') }}</p>
  </SettingsSection>
</template>
