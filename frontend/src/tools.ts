import type { Component } from 'vue';
import type { Router } from 'vue-router';
import { Activity, CopyCheck, Sparkles } from '@lucide/vue';
import { t } from './i18n';
import type { MenuItem } from './menu';

export type Entry = [to: string, name: string, icon: Component];

/** 설정 메뉴, 홈의 도구 메뉴, 도구 화면의 위쪽 막대에 같은 순서로 나온다. */
export const tools = (): Entry[] => [
  ['/status', t('사이트 상태'), Activity],
  ['/duplicates', t('중복 검사'), CopyCheck],
  ['/organize', t('AI 분류'), Sparkles],
];
export const toolMenu = (router: Router) => (): MenuItem[] => tools().map(([to, label, icon]) => ({ label, icon, run: () => void router.push(to) }));
