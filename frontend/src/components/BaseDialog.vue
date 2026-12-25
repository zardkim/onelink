<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, useId } from 'vue';
import { placeToasts } from './ToastStack.vue';

defineProps<{ title: string }>();
const emit = defineEmits<{ close: [] }>();
const el = ref<HTMLDialogElement | null>(null);
const id = useId();
onMounted(() => {
  el.value?.showModal();
  placeToasts();
});
onBeforeUnmount(() => placeToasts(el.value));

// 입력칸에서 글자를 끌어 고르다 바깥에서 놓았을 때 닫히지 않도록, 누른 곳도 바깥인지 본다.
const pressedOutside = ref(false);
const outside = (e: Event) => e.target === el.value;
</script>

<template>
  <dialog
    ref="el"
    :aria-labelledby="id"
    class="m-auto max-h-[92dvh] w-[calc(100%-32px)] max-w-[440px] overflow-y-auto rounded-2xl border border-line bg-bg text-ink backdrop:bg-shade max-sm:mb-0 max-sm:w-full max-sm:max-w-full max-sm:rounded-b-none"
    @cancel.prevent="emit('close')"
    @pointerdown="pressedOutside = outside($event)"
    @click="pressedOutside && outside($event) && emit('close')"
  >
    <h2 :id="id" class="card-head text-xl max-sm:px-4!">{{ title }}</h2>
    <div class="flex flex-col gap-4 p-5 max-sm:px-4 max-sm:pb-[calc(32px+env(safe-area-inset-bottom))]">
      <slot />
    </div>
  </dialog>
</template>
