<script setup lang="ts">
import { t } from '../i18n';
import type { Bookmark, Category } from '../api';
import { toast } from '../toast';
import BaseDialog from './BaseDialog.vue';
import BookmarkForm from './BookmarkForm.vue';

defineProps<{ bookmark?: Bookmark; category?: Category }>();
const emit = defineEmits<{ close: [] }>();
</script>

<template>
  <BaseDialog :title="bookmark ? t('북마크 수정') : t('북마크 추가')" @close="emit('close')">
    <BookmarkForm :bookmark="bookmark" :into="category" @cancel="emit('close')" @saved="toast(t('저장했습니다.')), emit('close')" />
  </BaseDialog>
</template>
