<script setup lang="ts">
import { CircleCheck, CircleHelp, CircleMinus, CircleX, EyeOff, TriangleAlert, type LucideIcon } from '@lucide/vue';
import { computed, onMounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { api, type Stats } from '../api';
import { formatDate, number, t } from '../i18n';
import { hostOf } from '../host';
import { notify, store } from '../store';
import BarList from './BarList.vue';
import SettingsSection from './SettingsSection.vue';
import SiteIcon from './SiteIcon.vue';

const stats = ref<Stats | null>(null);
onMounted(() => api<Stats>('GET', `/stats?offset=${new Date().getTimezoneOffset()}`).then((s) => (stats.value = s)).catch(notify));

const tiles = computed((): [string, string, string?][] => {
  const s = stats.value!;
  return [
    [t('북마크'), number(s.bookmarks), '/all'],
    [t('카테고리 수'), number(s.categories.length)],
    [t('즐겨찾기'), number(s.favorites), '/favorites'],
    [t('열리지 않는 사이트'), number(s.broken), '/broken'],
    ...(s.opened === null ? [] : [[t('열어 본 북마크'), number(s.opened)] as [string, string]]),
  ];
});
const STATES: [string, string, LucideIcon, string][] = [
  ['ok', t('정상'), CircleCheck, 'text-muted'], ['limited', t('제한'), CircleHelp, 'text-muted'],
  ['down', t('장애'), TriangleAlert, 'caution-mark'], ['gone', t('없음'), CircleX, 'text-warn'],
  ['unknown', t('아직 모름'), CircleMinus, 'text-muted'], ['off', t('확인하지 않음'), EyeOff, 'text-muted'],
];
const categories = computed(() => stats.value!.categories.map((c) => ({
  key: c.id, name: store.me?.work_enabled ? `${c.name} (${c.space === 'work' ? t('업무') : t('개인')})` : c.name,
  count: c.count, to: `/c/${c.id}`, dot: c.color, note: c.broken ? t('열리지 않음 {count}개', { count: c.broken }) : undefined,
})));

const most = computed(() => Math.max(1, ...stats.value!.months.map((m) => m.count)));
const added = computed(() => stats.value!.months.reduce((sum, m) => sum + m.count, 0));
const peak = computed(() => stats.value!.months.findIndex((m) => m.count === most.value));
const month = (m: string, options: Intl.DateTimeFormatOptions) => formatDate(`${m}-15T12:00:00`, options);
const long = (m: string) => month(m, { year: 'numeric', month: 'long' });
const megabytes = (size: number) => `${number(size / 2 ** 20, 1)} MB`;
</script>

<template>
  <div v-if="stats">
    <ul :aria-label="t('요약')" class="mb-4 grid grid-cols-[repeat(auto-fit,minmax(120px,1fr))] gap-3">
      <li v-for="[name, value, to] in tiles" :key="name" class="card">
        <component :is="to ? RouterLink : 'div'" :to="to" class="flex h-full flex-col justify-between gap-1 px-4 py-3.5" :class="{ 'hover:bg-soft': to }">
          <span class="text-sm text-muted">{{ name }}</span><span class="text-3xl font-bold">{{ value }}</span>
        </component>
      </li>
    </ul>
    <p v-if="!stats.bookmarks" class="card mb-4 p-5">{{ t('북마크를 추가하면 여기에 통계가 나옵니다.') }}</p>
    <template v-else>
      <SettingsSection :title="t('카테고리별 북마크')"><BarList :rows="categories" :label="t('카테고리별 북마크')" /></SettingsSection>
      <SettingsSection :title="t('추가한 북마크')" :text="t('최근 12개월 동안 {count}개를 추가했습니다.', { count: added })">
        <ol aria-hidden="true" class="months flex h-44 gap-1 md:gap-2">
          <li v-for="(m, n) in stats.months" :key="m.month" :data-tip="`${long(m.month)}\n${t('{count}개', { count: m.count })}`" class="flex min-w-0 flex-1 flex-col text-center">
            <span class="flex min-h-0 flex-1 flex-col justify-end border-b border-line">
              <span v-if="m.count && (n === peak || n === stats.months.length - 1)" class="flex justify-center text-sm font-semibold whitespace-nowrap tabular-nums">{{ number(m.count) }}</span>
              <span class="pillar mx-auto w-full max-w-6 rounded-t bg-accent" :style="{ height: `${(m.count / most) * 80}%` }" :class="{ 'min-h-0.5': m.count }" />
            </span>
            <span class="mt-1.5 text-xs whitespace-nowrap text-muted" :class="{ 'max-md:invisible': (stats.months.length - 1 - n) % 2 }">{{ month(m.month, { month: 'short' }) }}</span>
          </li>
        </ol>
        <details>
          <summary class="flex min-h-11 w-fit cursor-pointer items-center font-semibold text-accent">{{ t('표로 보기') }}</summary>
          <table class="w-full max-w-sm text-left">
            <thead class="text-sm text-muted"><tr><th scope="col" class="py-1.5">{{ t('달') }}</th><th scope="col" class="text-right">{{ t('추가한 북마크') }}</th></tr></thead>
            <tbody class="rows"><tr v-for="m in [...stats.months].reverse()" :key="m.month"><td class="py-1.5">{{ long(m.month) }}</td><td class="text-right tabular-nums">{{ number(m.count) }}</td></tr></tbody>
          </table>
        </details>
      </SettingsSection>
      <SettingsSection :title="t('사이트 상태')">
        <ul class="grid grid-cols-[repeat(auto-fill,minmax(170px,1fr))] gap-x-6 gap-y-1">
          <li v-for="[id, name, icon, color] in STATES" :key="id" class="flex min-h-10 items-center gap-2.5"><component :is="icon" class="size-5 flex-none" :class="color" /><span class="min-w-0 flex-1 font-medium">{{ name }}</span><span class="font-semibold tabular-nums">{{ number(stats.states[id] ?? 0) }}</span></li>
        </ul>
        <div><RouterLink to="/status" class="btn">{{ t('자세히 보기') }}</RouterLink></div>
      </SettingsSection>
      <SettingsSection v-if="stats.sites.length" :title="t('많이 담은 사이트')" :text="t('두 개 이상 등록한 사이트입니다.')"><BarList :rows="stats.sites.map((s) => ({ key: s.site, name: s.site, count: s.count }))" :label="t('많이 담은 사이트')" /></SettingsSection>
      <SettingsSection v-if="stats.frequent.length" :title="t('자주 찾는 북마크')" :text="t('많이 찾은 순서입니다. 한동안 가지 않은 곳은 차츰 뒤로 밀려납니다.')">
        <ol :aria-label="t('자주 찾는 북마크')">
          <li v-for="(b, n) in stats.frequent" :key="b.id">
            <a :href="b.url" :data-visit="b.id" target="_blank" rel="noopener noreferrer" class="flex min-h-11 items-center gap-3 rounded-lg px-2 hover:bg-soft">
              <span class="w-5 flex-none text-right font-semibold text-muted tabular-nums">{{ n + 1 }}</span><SiteIcon :bookmark="b" :size="24" /><span class="min-w-0 truncate font-medium">{{ b.title }}</span><span class="ml-auto min-w-0 flex-none truncate text-sm text-muted max-sm:hidden">{{ hostOf(b.url) }}</span>
            </a>
          </li>
        </ol>
      </SettingsSection>
    </template>
    <SettingsSection v-if="stats.server" :title="t('서버 전체')" :text="t('관리자에게만 보입니다. 다른 사용자의 북마크는 개수만 셉니다.')">
      <dl class="grid grid-cols-[auto_1fr] gap-x-6 gap-y-2">
        <dt class="text-muted">{{ t('사용자') }}</dt><dd class="font-semibold">{{ t('{count}명', { count: number(stats.server.users) }) }}</dd>
        <dt class="text-muted">{{ t('모든 사용자의 북마크') }}</dt><dd class="font-semibold">{{ number(stats.server.bookmarks) }}</dd>
        <dt class="text-muted">{{ t('데이터베이스 크기') }}</dt><dd class="font-semibold">{{ megabytes(stats.server.size) }}</dd>
      </dl>
    </SettingsSection>
  </div>
</template>

<style scoped>
.months > li:hover .pillar {
  opacity: 0.75;
}
</style>
