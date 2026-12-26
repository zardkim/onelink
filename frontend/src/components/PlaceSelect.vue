<script setup lang="ts">
import { t } from '../i18n';
import type { Category } from '../api';
import type { Place } from '../organize';

/** 카테고리는 #번호, 새로 만들 것은 이름 그대로를 값으로 쓴다. */
defineProps<{ value: string; categories: Category[]; names: string[]; label: (to: Place) => string }>();
const emit = defineEmits<{ pick: [value: string] }>();
</script>

<template>
  <select class="input" :value="value" @change="emit('pick', ($event.target as HTMLSelectElement).value)">
    <option v-if="!value" value="" disabled>{{ t('카테고리 고르기') }}</option>
    <optgroup v-if="categories.length" :label="t('내 카테고리')">
      <option v-for="c in categories" :key="c.id" :value="`#${c.id}`">{{ c.name }}</option>
    </optgroup>
    <optgroup v-if="names.length" :label="t('새 카테고리')">
      <option v-for="n in names" :key="n" :value="n">{{ label(n) }}</option>
    </optgroup>
  </select>
</template>
