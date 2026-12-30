<script setup lang="ts">
import { computed } from 'vue';
import { number, t } from '../i18n';
import { RouterLink } from 'vue-router';

export interface BarRow { key: string | number; name: string; count: number; to?: string; dot?: string; note?: string }

/** 이름과 개수를 가로 막대로 비교한다. 개수를 글자로도 적으므로 막대는 화면 낭독기에 읽어 주지 않는다. */
const SHOWN = 8;
const props = defineProps<{ rows: BarRow[]; label: string }>();
const most = computed(() => Math.max(1, ...props.rows.map((r) => r.count)));
const parts = computed(() => [props.rows.slice(0, SHOWN), props.rows.slice(SHOWN)].filter((p) => p.length));
</script>

<template>
  <div class="flex flex-col gap-1">
    <component :is="n ? 'details' : 'div'" v-for="(part, n) in parts" :key="n">
      <summary v-if="n" class="flex min-h-11 w-fit cursor-pointer items-center font-semibold text-accent">{{ t('나머지 {count}개 보기', { count: part.length }) }}</summary>
      <ul :aria-label="n ? undefined : label">
        <li v-for="r in part" :key="r.key">
          <component :is="r.to ? RouterLink : 'div'" :to="r.to" class="block rounded-lg px-2 py-2" :class="{ 'hover:bg-soft': r.to }">
            <span class="flex items-center gap-2.5">
              <span v-if="r.dot" class="size-3 flex-none rounded" :style="{ background: r.dot }" />
              <span class="min-w-0 truncate font-medium">{{ r.name }}</span>
              <span v-if="r.note" class="flex-none text-sm font-semibold text-warn">{{ r.note }}</span>
              <span class="ml-auto flex-none font-semibold tabular-nums">{{ number(r.count) }}</span>
            </span>
            <span aria-hidden="true" class="mt-1.5 block h-2 rounded-r bg-soft"><span class="block h-full rounded-r bg-accent" :style="{ width: `${(r.count / most) * 100}%` }" /></span>
          </component>
        </li>
      </ul>
    </component>
  </div>
</template>
