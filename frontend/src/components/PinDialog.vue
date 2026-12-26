<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue';
import { t } from '../i18n';
import { api, message, type Category } from '../api';
import { openCategory, shut } from '../locks';
import { toast } from '../toast';
import BaseDialog from './BaseDialog.vue';

/** set은 번호를 처음 정하거나 바꾼다. open은 번호를 넣어 연다. reset은 잊은 번호를 계정 비밀번호로 새로 정한다. */
const props = defineProps<{ category: Category; start: 'set' | 'open' }>();
const emit = defineEmits<{ close: [] }>();
const mode = ref<'set' | 'open' | 'reset'>(props.start);
const pin = ref('');
const again = ref('');
const password = ref('');
const wrong = ref('');
const busy = ref(false);
const first = ref<HTMLInputElement | null>(null);

const title = computed(() => {
  const name = props.category.name;
  if (mode.value === 'open') return t('‘{name}’ 열기', { name });
  return mode.value === 'reset' ? t('비밀번호 다시 정하기') : props.category.has_pin ? t('비밀번호 바꾸기') : t('‘{name}’ 비밀번호 정하기', { name });
});
const digits = (event: Event) => {
  const box = event.target as HTMLInputElement;
  return (box.value = box.value.replace(/\D/g, '').slice(0, 6));
};
function typed(event: Event) {
  pin.value = digits(event);
  wrong.value = '';
  if (mode.value === 'open' && pin.value.length === 6) save();
}
async function save() {
  if (busy.value) return;
  if (mode.value !== 'open' && pin.value !== again.value) return void (wrong.value = t('두 번 입력한 숫자가 다릅니다.'));
  busy.value = true;
  try {
    if (mode.value === 'open') await openCategory(props.category.id, pin.value);
    else {
      await api('PUT', `/categories/${props.category.id}/pin`, { pin: pin.value, password: password.value });
      if (props.category.has_pin) {
        toast(t('비밀번호를 바꿨습니다.'));
        shut(props.category.id);
      } else {
        toast(t('비밀번호를 정했습니다. 이제 북마크를 담을 수 있습니다.'));
        await openCategory(props.category.id, pin.value);
      }
    }
    emit('close');
  } catch (e) {
    wrong.value = message(e);
    if (mode.value === 'open') pin.value = '';
    busy.value = false;
    await nextTick();
    if (mode.value === 'open') first.value?.focus();
  }
  busy.value = false;
}
function forgot() {
  mode.value = 'reset';
  pin.value = wrong.value = '';
  nextTick(() => document.querySelector<HTMLInputElement>('dialog input')?.focus());
}
onMounted(() => first.value?.focus());
</script>

<template>
  <BaseDialog :title="title" @close="emit('close')">
    <form class="flex flex-col gap-4" @submit.prevent="save">
      <p v-if="mode === 'set' && !category.has_pin" class="text-muted">{{ t('다음부터는 이 숫자 6자리를 넣어야 안의 북마크가 보입니다. 여기에 담은 북마크는 검색, 즐겨찾기, 자주 찾는, 통계, 중복 검사, AI 분류에 나오지 않고 방문 기록도 남지 않습니다.') }}</p>
      <label v-if="mode === 'reset'" class="field">{{ t('계정 비밀번호') }}<input v-model="password" type="password" class="input" required autocomplete="current-password" /></label>
      <!-- type=password로 두면 브라우저가 저장할지 물어 흔적이 남는다. -->
      <label class="field">{{ mode === 'open' ? t('비밀번호 (숫자 6자리)') : t('새 비밀번호 (숫자 6자리)') }}<input ref="first" :value="pin" type="text" inputmode="numeric" pattern="[0-9]{6}" maxlength="6" required autocomplete="off" class="input pin" :aria-invalid="!!wrong" aria-describedby="pin-wrong" :disabled="busy" @input="typed" /></label>
      <label v-if="mode !== 'open'" class="field">{{ t('한 번 더 입력') }}<input :value="again" type="text" inputmode="numeric" pattern="[0-9]{6}" maxlength="6" required autocomplete="off" class="input pin" @input="again = digits($event), wrong = ''" /></label>
      <p id="pin-wrong" role="alert" class="font-medium text-bad empty:hidden">{{ wrong }}</p>
      <button v-if="mode === 'open'" type="button" class="min-h-11 w-fit font-semibold text-accent" @click="forgot">{{ t('비밀번호를 잊었습니다') }}</button>
      <div class="flex justify-end gap-2 max-sm:*:flex-1">
        <button type="button" class="btn" @click="emit('close')">{{ t('취소') }}</button>
        <button class="btn btn-main" :disabled="busy">{{ mode === 'open' ? t('열기') : mode === 'set' && !category.has_pin ? t('정하기') : t('변경') }}</button>
      </div>
    </form>
  </BaseDialog>
</template>

<style scoped>
.pin {
  -webkit-text-security: disc;
  letter-spacing: 0.3em;
}
</style>
