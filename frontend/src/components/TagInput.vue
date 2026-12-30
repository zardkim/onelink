<script setup lang="ts">
import { computed, ref } from 'vue';
import { X } from '@lucide/vue';
import { bookmarks } from '../board';
import { found } from '../hangul';
import { t } from '../i18n';
import { tagsOf } from '../searchIndex';

/** 태그 넣기. 쉼표나 Enter로 하나씩 더하고, 쓰던 태그를 골라 넣을 수도 있다. */
const tags = defineModel<string[]>({ required: true });
defineProps<{ id: string }>();
const text = ref('');
const has = (tag: string) => tags.value.some((x) => x.toLowerCase() === tag.toLowerCase());
const known = computed(() => tagsOf(bookmarks.value).filter((tag) => !has(tag) && (!text.value.trim() || found(tag, text.value.replace(/^#/, '')))).slice(0, 8));

function add(raw = text.value) {
  for (const part of raw.split(',')) {
    const tag = part.trim().replace(/^#+/, '').replace(/\s+/g, ' ').trim().slice(0, 30);
    if (tag && !has(tag) && tags.value.length < 20) tags.value = [...tags.value, tag];
  }
  text.value = '';
}
function type(event: Event) {
  text.value = (event.target as HTMLInputElement).value;
  if (text.value.includes(',') && !(event as InputEvent).isComposing) add();
}
function key(event: KeyboardEvent) {
  if (event.isComposing) return;
  if (event.key === 'Enter' && text.value.trim()) {
    event.preventDefault(); // 양식은 저장하지 않는다
    add();
  } else if (event.key === 'Backspace' && !text.value && tags.value.length) tags.value = tags.value.slice(0, -1);
}
/** 다 치고 바로 저장을 눌러도 남도록 양식이 부른다. 초점을 잃을 때 넣으면 단추가 밀려 클릭이 빗나간다. */
defineExpose({ add });
</script>

<template>
  <div class="flex flex-col gap-2">
    <div class="input flex! h-auto! min-h-11 flex-wrap items-center gap-1.5 py-1.5! focus-within:outline-2 focus-within:outline-accent">
      <span v-for="tag in tags" :key="tag" class="flex max-w-full items-center rounded-full bg-soft pl-3 text-sm font-medium"><span class="truncate">#{{ tag }}</span><button type="button" class="grid size-8 flex-none place-items-center text-muted pointer-coarse:size-10" :aria-label="t('{name} 지우기', { name: tag })" @click="tags = tags.filter((x) => x !== tag)"><X class="size-3.5" /></button></span>
      <input :id="id" :value="text" class="min-w-24 flex-1 bg-transparent outline-none" maxlength="100" autocomplete="off" autocapitalize="off" enterkeyhint="done" :placeholder="tags.length ? '' : t('예: 영화, 가족')" @input="type" @keydown="key" />
    </div>
    <div v-if="known.length" role="group" :aria-label="t('쓰던 태그')" class="flex flex-wrap gap-1.5"><button v-for="tag in known" :key="tag" type="button" class="min-h-8 max-w-full truncate rounded-full border border-line px-3 text-sm pointer-coarse:min-h-10" @mousedown.prevent @click="add(tag)">#{{ tag }}</button></div>
  </div>
</template>
