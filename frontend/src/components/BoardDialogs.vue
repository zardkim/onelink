<script setup lang="ts">
import { onBeforeUnmount } from 'vue';
import { t } from '../i18n';
import { dialog } from '../siteMenu';
import { change, store } from '../store';
import BookmarkDialog from './BookmarkDialog.vue';
import CategoryDialog from './CategoryDialog.vue';
import ConfirmDialog from './ConfirmDialog.vue';
import DeleteCategoryDialog from './DeleteCategoryDialog.vue';
import MoveDialog from './MoveDialog.vue';

onBeforeUnmount(() => (dialog.value = null));
</script>

<template>
  <template v-if="dialog && store.board">
    <BookmarkDialog v-if="dialog.kind === 'add'" @close="dialog = null" />
    <BookmarkDialog v-else-if="dialog.kind === 'edit'" :bookmark="dialog.bookmark" @close="dialog = null" />
    <ConfirmDialog v-else-if="dialog.kind === 'remove'" :title="t('북마크 삭제')" :text="t('‘{name}’을(를) 삭제할까요?', { name: dialog.bookmark.title })" :action="t('삭제')" @confirm="change('DELETE', `/bookmarks/${dialog.bookmark.id}`)" @close="dialog = null" />
    <MoveDialog v-else-if="dialog.kind === 'move'" :bookmark="dialog.bookmark" @close="dialog = null" />
    <CategoryDialog v-else-if="dialog.kind === 'category'" :category="dialog.category" @close="dialog = null" />
    <DeleteCategoryDialog v-else-if="dialog.kind === 'delete-category'" :category="dialog.category" @close="dialog = null" />
  </template>
</template>
