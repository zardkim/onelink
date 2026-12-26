<script setup lang="ts">
import { ref } from 'vue';
import { useSortable } from '../sortable';

/** 카드 보기의 한 칸. 카드의 제목을 끌어 다른 자리나 다른 칸에 놓는다. */
const props = defineProps<{ enabled: boolean }>();
const emit = defineEmits<{ drop: [id: number, column: HTMLElement, index: number] }>();
const el = ref<HTMLElement | null>(null);
useSortable(el, () => props.enabled, { group: 'cards', handle: '.cat-head', touchHandle: '.cat-head', byPointer: true }, (to, ids, id) => emit('drop', id, to, ids.indexOf(id)));
</script>

<template>
  <div ref="el"><slot /></div>
</template>
