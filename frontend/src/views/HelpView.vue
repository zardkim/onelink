<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue';
import { Search } from '@lucide/vue';
import PageFrame from '../components/PageFrame.vue';
import { found } from '../hangul';
import { locale, t } from '../i18n';
import { notify, store } from '../store';

/** 글은 help의 언어 파일에, 그림은 public/shots에 있다. 글의 **는 굵게 보인다. */
interface Topic { id: string; group: string; title: string; text: string; steps?: string[]; notes?: string[]; shot?: string; alt?: string; phone?: boolean; admin?: boolean }
const files = import.meta.glob<Topic[]>('../help/*.json', { import: 'default' });
const language = computed(() => (locale.value === 'ko' ? 'ko' : 'en'));
const all = shallowRef<Topic[]>([]);
onMounted(() => files[`../help/${language.value}.json`]!().then((topics) => (all.value = topics)).catch(notify));

const text = ref('');
const topics = computed(() => all.value.filter((x) => (!x.admin || store.me?.role === 'admin') && (!text.value.trim() || [x.title, x.text, ...(x.steps ?? []), ...(x.notes ?? [])].some((line) => found(line.replaceAll('**', ''), text.value)))));
/** 목차의 묶음. 글은 파일에 묶음 순서대로 적혀 있다. */
const groups = computed(() => [...new Set(topics.value.map((x) => x.group))].map((name) => ({ name, topics: topics.value.filter((x) => x.group === name) })));
const parts = (line: string) => line.split('**');
/** 목차가 창보다 길면 목차 안에서 스크롤한다. 창의 크기는 사용자가 바꿀 수 있다. */
const side = ref<HTMLElement | null>(null);
const watcher = new ResizeObserver(([entry]) => side.value?.style.setProperty('--room', `${entry!.contentRect.height - 40}px`));
onMounted(() => {
  const pane = side.value?.closest('.overflow-y-auto');
  if (pane) watcher.observe(pane);
});
onBeforeUnmount(() => watcher.disconnect());
/** 창 안에서 움직이므로 주소의 #으로는 가지 않는다. */
function go(id: string) {
  const at = document.getElementById(`help-${id}`);
  at?.scrollIntoView({ block: 'start' });
  at?.focus({ preventScroll: true });
}
</script>

<template>
  <PageFrame>
  <main class="mx-auto max-w-[1120px] px-4 pt-8 pb-24 text-base md:px-8">
    <h1 class="mb-4 text-3xl">{{ t('도움말') }}</h1>
    <div class="lg:flex lg:items-start lg:gap-7">
      <div ref="side" class="mb-5 flex flex-col gap-3 lg:sticky lg:top-5 lg:max-h-(--room) lg:w-[230px] lg:flex-none">
        <label class="relative block"><Search class="pointer-events-none absolute top-1/2 left-3 size-[18px] -translate-y-1/2 text-muted" /><input v-model="text" type="search" class="input pl-10!" :aria-label="t('도움말 검색')" :placeholder="t('도움말 검색')" /></label>
        <nav :aria-label="t('목차')" class="card min-h-0 overflow-y-auto pb-2">
          <div v-for="g in groups" :key="g.name">
          <p class="px-3.5 pt-3 pb-1 text-sm font-semibold text-muted">{{ g.name }}</p>
          <ul class="max-lg:flex max-lg:flex-wrap max-lg:gap-x-1">
            <li v-for="x in g.topics" :key="x.id"><button type="button" class="min-h-11 w-full rounded-lg px-3.5 text-left font-medium hover:bg-soft lg:min-h-9" @click="go(x.id)">{{ x.title }}</button></li>
          </ul>
          </div>
        </nav>
      </div>
      <div class="flex min-w-0 flex-1 flex-col gap-5">
        <p v-if="all.length && !topics.length" role="status" class="card p-5 text-muted">{{ t('찾는 내용이 없습니다. 다른 말로 찾아보세요.') }}</p>
        <section v-for="x in topics" :id="`help-${x.id}`" :key="x.id" tabindex="-1" :aria-labelledby="`help-${x.id}-title`" class="card scroll-mt-5 outline-none">
          <div class="card-head"><h2 :id="`help-${x.id}-title`" class="text-xl">{{ x.title }}</h2></div>
          <div class="flex flex-col gap-4 p-5" :class="{ 'md:flex-row-reverse md:items-start md:justify-end': x.phone }">
            <div class="flex min-w-0 flex-1 flex-col gap-3">
              <p><template v-for="(part, n) in parts(x.text)" :key="n"><strong v-if="n % 2">{{ part }}</strong><template v-else>{{ part }}</template></template></p>
              <ol v-if="x.steps" class="flex list-decimal flex-col gap-1.5 pl-5.5"><li v-for="s in x.steps" :key="s"><template v-for="(part, n) in parts(s)" :key="n"><strong v-if="n % 2">{{ part }}</strong><template v-else>{{ part }}</template></template></li></ol>
              <ul v-if="x.notes" class="flex list-disc flex-col gap-1.5 pl-5.5 text-muted"><li v-for="s in x.notes" :key="s"><template v-for="(part, n) in parts(s)" :key="n"><strong v-if="n % 2" class="text-ink">{{ part }}</strong><template v-else>{{ part }}</template></template></li></ul>
            </div>
            <img v-if="x.shot" :src="`/shots/${x.shot}-${language}.webp`" :alt="x.alt" :width="x.phone ? 390 : 1200" :height="x.phone ? 800 : 720" loading="lazy" class="h-auto rounded-lg border border-line" :class="x.phone ? 'w-[230px] max-w-full flex-none' : 'w-full'" />
          </div>
        </section>
      </div>
    </div>
  </main>
  </PageFrame>
</template>
