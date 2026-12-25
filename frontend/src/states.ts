import type { State } from './api';

/** 정상과 미확인은 화면에 표시하지 않는다. */
export const STATES: Partial<Record<State, { label: string; color: string }>> = {
  down: { label: '장애', color: 'text-bad' },
  gone: { label: '없음', color: 'text-warn' },
  limited: { label: '제한', color: 'text-muted' },
};
