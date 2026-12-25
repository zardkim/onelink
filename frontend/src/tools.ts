import { t } from './i18n';

/** 설정 메뉴, 홈과 도구 화면의 위쪽 막대에 같은 순서로 나온다. */
export const tools = (): [string, string][] => [['/status', t('사이트 상태')], ['/duplicates', t('중복 점검')], ['/organize', t('AI 분류')]];
