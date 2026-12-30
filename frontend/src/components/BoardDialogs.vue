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
import PinDialog from './PinDialog.vue';

onBeforeUnmount(() => (dialog.value = null));
</script>

<template>
  <template v-if="dialog && store.board">
    <BookmarkDialog v-if="dialog.kind === 'add'" :category="dialog.category" @close="dialog = null" />
    <BookmarkDialog v-else-if="dialog.kind === 'edit'" :bookmark="dialog.bookmark" @close="dialog = null" />
    <ConfirmDialog v-else-if="dialog.kind === 'remove'" :title="t('북마크 삭제')" :text="t('‘{name}’을(를) 삭제할까요? 30일 안에는 관리자가 휴지통에서 되돌릴 수 있습니다.', { name: dialog.bookmark.title })" :action="t('삭제')" @confirm="change('DELETE', `/bookmarks/${dialog.bookmark.id}`)" @close="dialog = null" />
    <MoveDialog v-else-if="dialog.kind === 'move'" :bookmark="dialog.bookmark" @close="dialog = null" />
    <CategoryDialog v-else-if="dialog.kind === 'category' || dialog.kind === 'icon'" :category="dialog.category" :icon-only="dialog.kind === 'icon'" @close="dialog = null" />
    <CategoryDialog v-else-if="dialog.kind === 'new-category'" @close="dialog = null" />
    <PinDialog v-else-if="dialog.kind === 'pin'" :category="dialog.category" :start="dialog.start" @close="dialog = null" />
    <DeleteCategoryDialog v-else-if="dialog.kind === 'delete-category'" :category="dialog.category" @close="dialog = null" />
  </template>
</template>
