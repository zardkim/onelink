<script setup lang="ts">
import { computed, nextTick, ref } from 'vue';
import { RefreshCw, RotateCcw, Square, Tags } from '@lucide/vue';
import { bookmarks, categories } from '../board';
import { formatDate, number, t } from '../i18n';
import { base, reindex } from '../searchBase';
import { search, tagCounts, tagQuery } from '../searchIndex';
import { notify, saveMe, store } from '../store';
import { job, makeTags, undoable, undoTags, untagged } from '../tagging';
import { toast } from '../toast';
import SettingsSection from './SettingsSection.vue';
import SiteIcon from './SiteIcon.vue';
import SpaceChips from './SpaceChips.vue';
import WebSearchSettings from './WebSearchSettings.vue';

const busy = ref(false);
const query = ref('');
const input = ref<HTMLInputElement | null>(null);
/** 한꺼번에 보여 주는 결과 수 */
const MOST = 30;
const tags = computed(() => tagCounts(bookmarks.value));
const facts = computed((): [string, string][] => [
  [t('색인한 북마크'), t('{count}개', { count: number(base.value.entries.length) })],
  [t('태그'), t('{count}개', { count: number(tags.value.length) })],
  [t('태그가 있는 북마크'), t('{count}개', { count: number(base.value.entries.filter((e) => e.tags.length).length) })],
  [t('다른 이름으로도 찾는 북마크'), t('{count}개', { count: number(base.value.entries.filter((e) => e.names.length).length) })],
  [t('색인한 때'), formatDate(base.value.at, { dateStyle: 'medium', timeStyle: 'medium' })],
]);
/** 태그가 이미 있는 북마크에도 더할지 */
const every = ref(false);
const targets = computed(() => (every.value ? bookmarks.value : untagged.value));
const entryOf = computed(() => new Map(base.value.entries.map((e) => [e.bookmark.id, e])));
const nameOf = computed(() => new Map(categories.value.map((c) => [c.id, c.name])));
const found = computed(() => search(base.value.entries, query.value).map((b) => entryOf.value.get(b.id)!));

async function again() {
  if (busy.value) return;
  busy.value = true;
  try {
    await reindex();
    toast(t('북마크 {count}개를 다시 색인했습니다.', { count: base.value.entries.length }));
  } catch (error) {
    notify(error);
  }
  busy.value = false;
}
function look(tag: string) {
  query.value = tagQuery(tag);
  nextTick(() => input.value?.focus());
}
</script>

<template>
  <div v-if="store.board">
    <SpaceChips class="mb-4" />
    <SettingsSection :title="t('자동 태그')" :text="t('사이트의 종류와 내용에 맞는 태그를 붙입니다.')">
      <label class="flex min-h-11 items-center gap-3.5 font-medium"><input type="checkbox" class="check" :checked="store.me?.auto_tags" @change="saveMe({ auto_tags: ($event.target as HTMLInputElement).checked }).catch(notify)" />{{ t('새 북마크에 자동으로 붙이기') }}</label>
      <p class="text-muted">{{ t('태그를 직접 적은 북마크에는 붙이지 않습니다. 관리자가 AI를 켠 경우에는 사이트의 주소, 제목, 설명과 쓰고 있는 태그를 AI에 보내 짓습니다. 주소에서 물음표 뒷부분은 빼고 보내며, 내부망 주소와 히든 카테고리는 보내지 않습니다.') }}</p>
      <div class="flex flex-col gap-2 border-t border-line pt-4">
        <p class="font-medium">{{ t('이미 있는 북마크') }}</p>
        <label class="flex min-h-11 items-center gap-3.5"><input v-model="every" type="checkbox" class="check" :disabled="job.on" />{{ t('태그가 있는 북마크에도 더하기') }}</label>
        <div class="flex flex-wrap items-center gap-2">
          <button v-if="!job.on" type="button" class="btn btn-main" :disabled="!targets.length || store.offline" @click="makeTags(targets)"><Tags />{{ t('자동 태그 생성 ({count}개)', { count: number(targets.length) }) }}</button>
          <button v-else type="button" class="btn" :disabled="job.stop" @click="job.stop = true"><Square />{{ t('중지') }}</button>
          <button v-if="!job.on && undoable.length" type="button" class="btn" @click="undoTags"><RotateCcw />{{ t('방금 붙인 태그 되돌리기') }}</button>
        </div>
        <div v-if="job.on" class="flex flex-col gap-1.5">
          <p role="status" class="tabular-nums">{{ t('{total}개 중 {count}개를 마쳤습니다. 다른 화면으로 가도 계속합니다.', { total: number(job.all), count: number(job.done) }) }}</p>
          <div aria-hidden="true" class="h-2 overflow-hidden rounded-full bg-soft"><div class="h-full rounded-full bg-accent transition-[width]" :style="{ width: `${(job.done / job.all) * 100}%` }" /></div>
        </div>
        <p v-else-if="!targets.length" class="text-muted">{{ every ? t('북마크가 없습니다.') : t('모든 북마크에 태그가 있습니다.') }}</p>
      </div>
    </SettingsSection>
    <WebSearchSettings v-if="store.me?.role === 'admin'" />
    <SettingsSection :title="t('검색 색인')" :text="t('이름, 주소, 태그와 한글·영어 이름을 미리 정리해 둔 목록입니다. 검색창은 이 목록에서 찾습니다.')">
      <dl class="grid grid-cols-[auto_1fr] gap-x-6 gap-y-2">
        <template v-for="[name, value] in facts" :key="name"><dt class="text-muted">{{ name }}</dt><dd class="font-semibold tabular-nums">{{ value }}</dd></template>
      </dl>
      <div><button type="button" class="btn" :disabled="busy" @click="again"><RefreshCw :class="{ 'animate-spin': busy }" />{{ t('재색인') }}</button></div>
      <p class="text-muted">{{ t('북마크나 태그를 바꾸면 자동으로 다시 만듭니다. 검색 결과가 이상할 때만 누르세요. 북마크와 태그는 바뀌지 않습니다.') }}</p>
      <p class="text-muted">{{ t('히든 카테고리의 북마크는 색인에 넣지 않습니다.') }}</p>
    </SettingsSection>
    <SettingsSection :title="t('태그')" :text="tags.length ? t('누르면 그 태그가 달린 북마크를 아래에서 보여 줍니다.') : undefined">
      <p v-if="!tags.length">{{ t('아직 태그가 없습니다. 위의 자동 태그 생성을 누르거나, 북마크를 추가하거나 수정할 때 답니다.') }}</p>
      <ul v-else :aria-label="t('태그')" class="flex max-h-64 flex-wrap gap-2 overflow-y-auto">
        <li v-for="[tag, count] in tags" :key="tag" class="max-w-full"><button type="button" class="chip flex max-w-full items-center gap-2" :aria-pressed="query === tagQuery(tag)" @click="look(tag)"><span class="truncate">#{{ tag }}</span><span class="flex-none text-sm tabular-nums opacity-75">{{ number(count) }}</span></button></li>
      </ul>
    </SettingsSection>
    <SettingsSection :title="t('색인 확인')" :text="t('찾는 말을 넣으면 어떤 북마크가 어떤 이름과 태그로 색인됐는지 보여 줍니다.')">
      <input ref="input" v-model="query" type="search" class="input" autocomplete="off" autocapitalize="off" :aria-label="t('색인에서 찾기')" :placeholder="t('이름, 주소, 태그 검색')" />
      <template v-if="query.trim()">
        <p role="status">{{ found.length ? (found.length > MOST ? t('{total}개 중 {count}개를 보여 줍니다.', { total: number(found.length), count: MOST }) : t('{count}개', { count: found.length })) : t('색인에서 찾지 못했습니다. 북마크에 태그를 달면 그 말로도 찾을 수 있습니다.') }}</p>
        <ul v-if="found.length" :aria-label="t('색인 확인')" class="rows overflow-hidden rounded-lg border border-line">
          <li v-for="e in found.slice(0, MOST)" :key="e.bookmark.id" class="flex items-start gap-3 px-4 py-2.5">
            <SiteIcon :bookmark="e.bookmark" :size="24" class="mt-0.5" />
            <div class="min-w-0 flex-1">
              <p class="truncate font-medium">{{ e.bookmark.title }}</p>
              <p class="truncate text-sm text-muted">{{ nameOf.get(e.bookmark.category_id) }} · {{ e.bookmark.url }}</p>
              <p v-if="e.bookmark.tags?.length" class="text-sm text-accent">{{ e.bookmark.tags.map((tag) => `#${tag}`).join(' ') }}</p>
              <p v-if="e.names.length" class="text-sm">{{ t('다른 이름: {names}', { names: e.names.join(', ') }) }}</p>
            </div>
          </li>
        </ul>
      </template>
    </SettingsSection>
  </div>
</template>
