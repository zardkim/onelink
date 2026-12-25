<script lang="ts">
// 언어를 바꾸면 화면이 다시 만들어지므로 밖에 둔다.
let chosen = '';
</script>

<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { applyLanguage, languages, locale, t } from '../i18n';
import { api, message, type Me } from '../api';
import BrandMark from '../components/BrandMark.vue';
import { nextPath } from '../router';
import { saveMe, signedIn, store } from '../store';

const route = useRoute();
const router = useRouter();
const mode = computed(() => route.path.slice(1) as 'login' | 'signup' | 'setup');
const TEXT = {
  login: { heading: t('로그인'), action: t('로그인') },
  signup: { heading: t('회원가입'), action: t('가입하기') },
  setup: { heading: t('첫 계정을 만들어 주세요'), action: t('관리자 계정 만들기') },
};
const form = reactive({ username: '', password: '', again: '', signup_enabled: false });
const error = ref('');
const busy = ref(false);
/** 로그인하기 전에 고른 언어는 로그인한 계정에 저장한다. */
function choose(id: string) {
  chosen = id;
  applyLanguage(id);
}
watch(mode, () => (error.value = ''));

async function submit() {
  if (busy.value) return;
  if (mode.value !== 'login' && form.password !== form.again) {
    error.value = t('비밀번호가 서로 다릅니다.');
    return;
  }
  busy.value = true;
  error.value = '';
  try {
    const path = mode.value === 'setup' ? '/setup' : `/auth/${mode.value}`;
    signedIn(await api<Me>('POST', path, { username: form.username, password: form.password, signup_enabled: form.signup_enabled }));
    if (chosen) await saveMe({ language: chosen }).catch(() => {});
    chosen = '';
    await router.replace(nextPath(route.query.next));
  } catch (e) {
    error.value = message(e);
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <main class="grid min-h-dvh place-items-center bar-page px-5 py-10 text-base">
    <form class="flex w-full max-w-[440px] flex-col gap-[18px] rounded-2xl bg-bg shadow-xl px-6 py-8 sm:px-8 sm:py-9" @submit.prevent="submit">
      <BrandMark />
      <div>
        <h1 class="text-[26px] leading-tight">{{ TEXT[mode]?.heading }}</h1>
        <p v-if="mode === 'setup'" class="mt-2 text-muted">{{ t('이 계정이 관리자가 됩니다.') }}</p>
      </div>
      <label class="field">{{ t('아이디') }}<input v-model="form.username" class="input" name="username" required minlength="2" maxlength="32" autofocus autocomplete="username" autocapitalize="off" spellcheck="false" /></label>
      <label class="field">
        {{ t('비밀번호') }}
        <input v-model="form.password" class="input" name="password" type="password" required maxlength="128" :minlength="mode === 'login' ? undefined : 10" :autocomplete="mode === 'login' ? 'current-password' : 'new-password'" />
        <span v-if="mode !== 'login'" class="hint">{{ t('10자 이상') }}</span>
      </label>
      <label v-if="mode !== 'login'" class="field">{{ t('비밀번호 확인') }}<input v-model="form.again" class="input" type="password" required autocomplete="new-password" /></label>
      <div v-if="mode === 'setup'">
        <label class="flex min-h-11 items-center gap-3.5 font-medium"><input v-model="form.signup_enabled" type="checkbox" class="check" />{{ t('다른 사용자의 회원가입 허용') }}</label>
        <p class="hint pl-9">{{ form.signup_enabled ? t('접속할 수 있는 누구나 일반 사용자로 가입할 수 있습니다.') : t('관리자가 추가한 사람만 쓸 수 있습니다. 나중에 설정에서 바꿀 수 있습니다.') }}</p>
      </div>
      <p v-if="error" role="alert" class="font-medium text-bad">{{ error }}</p>
      <button class="btn btn-main min-h-[50px]" :disabled="busy">{{ TEXT[mode]?.action }}</button>
      <p v-if="mode !== 'setup' && store.config?.signup_enabled" class="flex items-center justify-center gap-1 text-muted">
        {{ mode === 'login' ? t('계정이 없나요?') : t('이미 계정이 있나요?') }}
        <RouterLink :to="{ path: mode === 'login' ? '/signup' : '/login', query: route.query }" class="flex min-h-11 items-center px-2 font-semibold text-accent">{{ mode === 'login' ? t('회원가입') : t('로그인') }}</RouterLink>
      </p>
      <div role="group" :aria-label="t('언어')" class="flex justify-center gap-1">
        <button v-for="l in languages" :key="l.id" type="button" :lang="l.id" :aria-pressed="locale === l.id" class="min-h-11 px-3 text-muted aria-pressed:font-semibold aria-pressed:text-ink" @click="choose(l.id)">{{ l.name }}</button>
      </div>
    </form>
  </main>
</template>
