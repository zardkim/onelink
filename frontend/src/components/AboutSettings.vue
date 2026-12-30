<script setup lang="ts">
import { BookOpen, CircleAlert, CircleHelp, Code, History } from '@lucide/vue';
import { computed, onMounted, ref } from 'vue';
import { api, type About, type PackageLicense } from '../api';
import { locale, t } from '../i18n';
import { REPO } from '../project';
import { notify } from '../store';
import BrandMark from './BrandMark.vue';
import SettingsSection from './SettingsSection.vue';

const links = computed(() => [
  { to: `${REPO}/blob/main/.github/${locale.value.startsWith('ko') ? 'guide.md' : 'guide.en.md'}`, name: t('자세한 사용 안내'), icon: BookOpen },
  { to: `${REPO}/releases`, name: t('바뀐 점'), icon: History },
  { to: REPO, name: t('소스 코드'), icon: Code },
  { to: `${REPO}/issues`, name: t('문제 알리기'), icon: CircleAlert },
]);
const about = ref<About | null>(null);
onMounted(() => api<About>('GET', '/about').then((a) => (about.value = a)).catch(notify));

/** 전문이 길어 펼칠 때 받는다. */
const packages = ref<PackageLicense[] | null>(null);
let asked = false;
function load(event: Event) {
  if (!(event.target as HTMLDetailsElement).open || asked) return;
  asked = true;
  api<PackageLicense[]>('GET', '/licenses').then((p) => (packages.value = p)).catch((e) => ((asked = false), notify(e)));
}
const origin = location.origin;
/** 파일은 80자에서 줄을 바꿔 두었다. 좁은 화면에서 들쭉날쭉하지 않게 문단으로 잇는다. */
const paragraphs = (text: string) => text.trim().split(/\n{2,}/).map((p) => p.replace(/\n/g, ' ')).join('\n\n');
</script>

<template>
  <div v-if="about">
    <SettingsSection :title="t('사이트 정보')">
      <div class="flex flex-col gap-1"><BrandMark name="OneLink" class="text-2xl!" /><p class="text-muted">{{ t('직접 설치해 쓰는 북마크 시작 페이지입니다.') }}</p></div>
      <dl class="grid gap-x-6 sm:grid-cols-[auto_1fr] sm:gap-y-2">
        <dt class="text-muted">{{ t('버전') }}</dt><dd class="font-semibold max-sm:mb-2">{{ about.version }}</dd>
        <template v-if="about.extension"><dt class="text-muted">{{ t('브라우저 확장') }}</dt><dd class="font-semibold max-sm:mb-2">{{ about.extension }}</dd></template>
        <dt class="text-muted">{{ t('이 서버의 주소') }}</dt><dd class="font-semibold max-sm:mb-2">{{ origin }}</dd>
        <dt class="text-muted">{{ t('만든 사람') }}</dt><dd class="font-semibold max-sm:mb-2">nuricom</dd>
      </dl>
      <div class="flex flex-wrap gap-2"><RouterLink to="/help" class="btn btn-main"><CircleHelp />{{ t('도움말') }}</RouterLink><a v-for="l in links" :key="l.to" :href="l.to" target="_blank" rel="noopener noreferrer" class="btn"><component :is="l.icon" />{{ l.name }}</a></div>
    </SettingsSection>
    <SettingsSection :title="t('라이선스')" :text="t('OneLink는 MIT 라이선스로 공개한 오픈소스입니다. 저작권 표시와 이 허가문을 남기면 누구나 쓰고, 고치고, 나눌 수 있습니다.')">
      <pre v-if="about.license" lang="en" class="rounded-lg bg-soft p-4 font-sans text-sm whitespace-pre-wrap">{{ paragraphs(about.license) }}</pre>
    </SettingsSection>
    <SettingsSection :title="t('함께 쓰는 오픈소스')" :text="t('OneLink에 들어 있는 다른 프로그램과 글꼴, 그 라이선스입니다.')">
      <details @toggle="load">
        <summary class="flex min-h-11 w-fit cursor-pointer items-center font-semibold text-accent">{{ t('목록 보기') }}</summary>
        <p v-if="!packages" class="text-muted">{{ t('불러오는 중입니다.') }}</p>
        <ul v-else :aria-label="t('함께 쓰는 오픈소스')" class="rows mt-1 overflow-hidden rounded-lg border border-line">
          <li v-for="p in packages" :key="p.name + p.version">
            <details>
              <summary class="flex min-h-11 cursor-pointer flex-wrap items-baseline gap-x-2.5 px-4 py-2.5"><span class="font-medium">{{ p.name }}</span><span class="text-sm text-muted">{{ p.version }}</span><span class="ml-auto text-sm text-muted">{{ p.license }}</span></summary>
              <pre lang="en" class="max-h-96 overflow-y-auto bg-soft p-4 font-sans text-sm whitespace-pre-wrap" tabindex="0">{{ p.text }}</pre>
            </details>
          </li>
        </ul>
      </details>
    </SettingsSection>
  </div>
</template>
