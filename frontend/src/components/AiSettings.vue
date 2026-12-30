<script setup lang="ts">
import { Check, List, Power, Sparkles, Trash2, TriangleAlert } from '@lucide/vue';
import { computed, onMounted, ref } from 'vue';
import { t } from '../i18n';
import { api, type AiSettings } from '../api';
import { notify } from '../store';
import { toast } from '../toast';
import SettingsSection from './SettingsSection.vue';

const CONSOLES: Record<string, string> = {
  claude: 'https://platform.claude.com',
  openai: 'https://platform.openai.com/api-keys',
  gemini: 'https://aistudio.google.com/apikey',
};
const OTHER = ' ';

const ai = ref<AiSettings | null>(null);
const picked = ref('claude');
const key = ref('');
const url = ref('');
const model = ref('');
const typed = ref('');
const found = ref<string[]>([]);
const busy = ref(false);

const now = computed(() => ai.value!.providers.find((p) => p.id === picked.value)!);
const active = computed(() => ai.value!.providers.find((p) => p.id === ai.value!.provider)!);
const inUse = computed(() => ai.value!.enabled && ai.value!.provider === picked.value);
const local = computed(() => picked.value === 'local');
const models = computed(() => (local.value ? found.value.map((id) => ({ id, name: id })) : now.value.models));

function pick(id: string) {
  picked.value = id;
  key.value = '';
  url.value = now.value.url;
  found.value = local.value && now.value.model ? [now.value.model] : [];
  const listed = !now.value.model || models.value.some((m) => m.id === now.value.model);
  model.value = listed ? now.value.model : OTHER;
  typed.value = listed ? '' : now.value.model;
}
function show(settings: AiSettings, id = settings.provider) {
  ai.value = settings;
  pick(id);
}
onMounted(() => api<AiSettings>('GET', '/admin/ai').then(show).catch(notify));

async function run(work: () => Promise<void>) {
  if (busy.value) return;
  busy.value = true;
  try {
    await work();
  } catch (e) {
    notify(e);
  } finally {
    busy.value = false;
  }
}
const entered = () => ({ provider: picked.value, url: url.value, api_key: key.value });

const find = () =>
  run(async () => {
    found.value = await api<string[]>('POST', '/admin/ai/models', entered());
    if (!found.value.includes(model.value)) model.value = found.value[0] ?? '';
    if (!found.value.length) toast(t('설치된 모델이 없습니다. LLM 서버에 모델을 먼저 받아 주세요.'), 'bad');
  });
const save = () =>
  run(async () => {
    show(await api<AiSettings>('PUT', '/admin/ai', { ...entered(), model: model.value === OTHER ? typed.value : model.value }));
    toast(t('저장했습니다.'));
  });
const turnOff = () => run(async () => show(await api<AiSettings>('DELETE', '/admin/ai'), picked.value));
const forget = () => run(async () => show(await api<AiSettings>('DELETE', `/admin/ai/${picked.value}/key`), picked.value));
</script>

<template>
  <div v-if="ai">
    <SettingsSection :title="t('AI 분류')" :text="t('규칙으로 정하지 못한 사이트를 AI가 분류합니다.')">
      <p class="font-medium">{{ ai.enabled ? t('사용 중: {name} ({model})', { name: active.name, model: active.model }) : t('AI 분류가 꺼져 있습니다.') }}</p>
      <p class="flex gap-2.5 rounded-lg bg-soft px-3.5 py-3 font-medium"><TriangleAlert class="caution-mark mt-0.5 size-5 flex-none" />{{ t('AI의 분류는 정확하지 않을 수 있습니다. 북마크가 엉뚱한 카테고리에 들어가면 직접 옮겨 주세요.') }}</p>
      <p v-if="ai.enabled && ai.last_error" class="font-medium text-warn">{{ t('마지막 요청이 실패했습니다.') }} {{ ai.last_error }}</p>
      <div v-if="ai.enabled" class="flex flex-wrap gap-2">
        <RouterLink to="/organize" class="btn"><Sparkles />{{ t('지금 북마크 분류하기') }}</RouterLink>
        <button type="button" class="btn" :disabled="busy" @click="turnOff"><Power />{{ t('AI 분류 끄기') }}</button></div>
    </SettingsSection>

    <SettingsSection :title="t('사용할 AI')" :text="t('한 번에 하나만 쓰며, 입력한 키는 AI마다 따로 저장됩니다.')">
      <div role="group" :aria-label="t('사용할 AI')" class="flex flex-wrap gap-2">
        <button v-for="p in ai.providers" :key="p.id" type="button" class="chip" :aria-pressed="picked === p.id" :disabled="busy" @click="pick(p.id)">{{ p.name }}</button>
      </div>
      <form class="flex flex-col gap-4" @submit.prevent="save">
        <template v-if="local">
          <label class="field">{{ t('LLM 서버 주소') }}<input v-model="url" type="url" class="input" required placeholder="http://192.168.0.10:11434" /></label>
          <p class="text-muted">{{ t('Ollama, LM Studio, llama.cpp, vLLM처럼 OpenAI 호환 API를 제공하는 프로그램을 쓸 수 있습니다. OneLink와 같은 장비에서 실행 중이면 localhost 대신 host.docker.internal을 적으세요.') }}</p>
        </template>
        <p v-if="now.key_lost" class="font-medium text-warn">{{ t('저장된 키를 풀 수 없습니다. 다른 서버의 백업으로 되돌렸다면 키를 다시 입력해 주세요.') }}</p>
        <label class="field">{{ local ? t('API 키(필요한 경우)') : t('{name} API 키', { name: now.name }) }}<input v-model="key" type="password" class="input" autocomplete="off" :required="!local && !now.has_key" :placeholder="now.has_key ? t('저장된 키를 씁니다') : ''" /></label>
        <div v-if="local"><button type="button" class="btn" :disabled="busy || !url" @click="find"><List />{{ t('모델 불러오기') }}</button></div>
        <label v-if="models.length" class="field">{{ t('모델') }}
          <select v-model="model" class="input" required>
            <option v-for="m in models" :key="m.id" :value="m.id">{{ m.name }}</option>
            <option v-if="!local" :value="OTHER">{{ t('다른 모델 직접 입력') }}</option>
          </select>
        </label>
        <label v-if="model === OTHER" class="field">{{ t('모델 ID') }}<input v-model.trim="typed" class="input" required autocapitalize="off" spellcheck="false" :placeholder="now.models[0]?.id" /></label>
        <div class="flex flex-wrap gap-2">
          <button class="btn btn-main" :disabled="busy || !model"><Check />{{ busy ? t('확인 중') : inUse ? t('확인하고 저장') : t('확인하고 켜기') }}</button>
          <button v-if="now.has_key" type="button" class="btn" :disabled="busy" @click="forget"><Trash2 />{{ t('저장된 키 지우기') }}</button>
        </div>
      </form>
      <template v-if="!local">
        <a :href="CONSOLES[picked]" target="_blank" rel="noopener noreferrer" class="flex min-h-11 w-fit items-center font-semibold text-accent">{{ t('{name} API 키 만들기', { name: now.name }) }}</a>
        <p class="text-muted">{{ t('쓴 만큼 API 키를 만든 계정에 요금이 청구됩니다. 키는 암호화해 이 서버의 DB에 저장하며, 저장한 뒤에는 화면에 다시 보여 주지 않습니다.') }}</p>
      </template>
      <p class="text-muted">{{ local ? t('켜면 모든 사용자가 추가하는 사이트의 주소, 제목, 설명과 카테고리 이름을 이 서버로 보냅니다. 이름에 cloud가 붙은 Ollama 모델처럼 외부로 다시 보내는 모델도 있으니 확인하세요.') : t('켜면 모든 사용자가 추가하는 사이트의 주소, 제목, 설명과 카테고리 이름이 {name} 제공사로 전송될 수 있습니다. 각 사용자는 자기 설정에서 자동 분류를 끌 수 있습니다.', { name: now.name }) }}</p>
    </SettingsSection>
  </div>
</template>
