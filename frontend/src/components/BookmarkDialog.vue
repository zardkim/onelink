<script setup lang="ts">
import type { Bookmark } from '../api';
import BaseDialog from './BaseDialog.vue';
import BookmarkForm from './BookmarkForm.vue';

defineProps<{ bookmark?: Bookmark }>();
const emit = defineEmits<{ close: [] }>();
</script>

<template>
  <BaseDialog :title="bookmark ? '북마크 수정' : '북마크 추가'" @close="emit('close')">
    <BookmarkForm :bookmark="bookmark" @cancel="emit('close')" @saved="emit('close')" />
  </BaseDialog>
</template>
