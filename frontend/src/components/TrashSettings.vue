<script setup lang="ts">
import { Folder, Link, LockKeyhole, RotateCcw, Trash2 } from '@lucide/vue';
import { onMounted, ref } from 'vue';
import { api, type TrashItem, type TrashList } from '../api';
import { formatDate, number, t } from '../i18n';
import { loadBoard, notify, store } from '../store';
import { toast } from '../toast';
import ConfirmDialog from './ConfirmDialog.vue';
import SettingsSection from './SettingsSection.vue';

const trash = ref<TrashList | null>(null);
const asking = ref<TrashItem | 'all' | null>(null);
const busy = ref(false);
const load = async () => void (trash.value = await api<TrashList>('GET', '/admin/trash'));
onMounted(() => load().catch(notify));

const nameOf = (i: TrashItem) => (i.hidden ? (i.kind === 'category' ? t('숨긴 카테고리') : t('숨긴 카테고리의 북마크')) : i.name);
const details = (i: TrashItem) => [
  i.kind === 'category' ? t('카테고리, 북마크 {count}개', { count: i.count }) : i.category,
  i.username !== store.me?.username && i.username,
  t('{date} 삭제', { date: formatDate(i.deleted_at, { dateStyle: 'medium', timeStyle: 'short' }) }),
].filter(Boolean).join(' · ');

async function act(method: string, path: string, done: string) {
  if (busy.value) return;
  busy.value = true;
  try {
    await api(method, `/admin/trash${path}`);
    toast(done);
    loadBoard().catch(notify);
  } catch (e) {
    notify(e);
  }
  await load().catch(notify);
  busy.value = false;
}
const restore = (i: TrashItem) => act('POST', `/${i.id}/restore`, t('‘{name}’을(를) 되돌렸습니다.', { name: nameOf(i) }));
function remove() {
  if (asking.value === 'all') act('DELETE', '', t('휴지통을 비웠습니다.'));
  else act('DELETE', `/${asking.value!.id}`, t('완전히 삭제했습니다.'));
}
</script>

<template>
  <SettingsSection v-if="trash" :title="t('휴지통')" :text="t('모든 사용자가 삭제한 북마크와 카테고리를 {days}일 동안 보관합니다. 되돌리면 원래 주인의 원래 카테고리로 돌아갑니다.', { days: trash.days })">
    <p v-if="!trash.items.length">{{ t('휴지통이 비어 있습니다.') }}</p>
    <template v-else>
      <p v-if="trash.total > trash.items.length" class="text-muted">{{ t('전체 {total}개 중 최근 {count}개를 보여 줍니다.', { total: number(trash.total), count: number(trash.items.length) }) }}</p>
      <ul :aria-label="t('휴지통')" class="rows overflow-hidden rounded-lg border border-line">
        <li v-for="i in trash.items" :key="i.id" class="flex flex-wrap items-center gap-x-3 gap-y-1 py-2 pr-2 pl-4">
          <component :is="i.hidden ? LockKeyhole : i.kind === 'category' ? Folder : Link" class="size-5 flex-none text-muted" />
          <div class="min-w-0 flex-[1_1_200px]">
            <p class="truncate font-medium">{{ nameOf(i) }}</p>
            <p v-if="i.url" class="truncate text-sm text-muted">{{ i.url }}</p>
            <p class="text-sm text-muted">{{ details(i) }}</p>
          </div>
          <div class="ml-auto flex gap-1.5">
            <button type="button" class="btn" :disabled="busy" @click="restore(i)"><RotateCcw />{{ t('되돌리기') }}</button>
            <button type="button" class="btn px-3!" :aria-label="t('{name} 완전히 삭제', { name: nameOf(i) })" :disabled="busy" @click="asking = i"><Trash2 class="text-bad" /></button>
          </div>
        </li>
      </ul>
      <div><button type="button" class="btn" :disabled="busy" @click="asking = 'all'"><Trash2 />{{ t('휴지통 비우기') }}</button></div>
    </template>
  </SettingsSection>
  <ConfirmDialog v-if="asking" :title="asking === 'all' ? t('휴지통 비우기') : t('완전히 삭제')" :text="asking === 'all' ? t('휴지통에 있는 {count}개를 모두 삭제할까요? 되돌릴 수 없습니다.', { count: trash!.total }) : t('‘{name}’을(를) 완전히 삭제할까요? 되돌릴 수 없습니다.', { name: nameOf(asking) })" :action="t('삭제')" @confirm="remove" @close="asking = null" />
</template>
