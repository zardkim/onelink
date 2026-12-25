<script setup lang="ts">
import { Download } from '@lucide/vue';
import { t } from '../i18n';
import { installed, installPrompt } from '../install';
import SettingsSection from './SettingsSection.vue';

const secure = isSecureContext;
// iPadOS는 자신을 Mac이라고 알리므로 터치 여부를 함께 본다.
const apple = /iPhone|iPad|iPod/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);

async function install() {
  await installPrompt.value?.prompt();
  installPrompt.value = null; // 한 번만 쓸 수 있다
}
</script>

<template>
  <SettingsSection :title="t('앱으로 설치')" :text="t('홈 화면에서 바로 열고, 서버에 연결되지 않을 때도 마지막 목록을 봅니다.')">
    <p v-if="installed">{{ t('앱으로 열려 있습니다.') }}</p>
    <template v-else-if="!secure">
      <p>{{ t('지금 주소로는 설치할 수 없습니다. HTTPS 주소로 접속해 주세요.') }}</p>
      <p class="text-muted">{{ t('브라우저는 HTTPS 주소이거나 서버를 설치한 장비의 localhost일 때만 설치와 오프라인 보기를 허용합니다.') }}</p>
    </template>
    <div v-else-if="installPrompt"><button type="button" class="btn" @click="install"><Download />{{ t('설치') }}</button></div>
    <p v-else-if="apple">{{ t('Safari에서 공유 버튼을 누르고 ‘홈 화면에 추가’를 고르세요. 설치한 앱에서는 한 번 더 로그인해야 합니다.') }}</p>
    <p v-else>{{ t('브라우저 메뉴에서 ‘앱 설치’ 또는 ‘홈 화면에 추가’를 고르세요.') }}</p>
    <p v-if="secure && !apple" class="text-muted">{{ t('안드로이드에서는 설치한 뒤 다른 앱의 공유 메뉴에서 OneLink를 골라 북마크를 추가할 수 있습니다.') }}</p>
  </SettingsSection>
</template>
