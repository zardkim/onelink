import type { State } from './api';

/** 정상과 미확인은 화면에 표시하지 않는다. 색을 구분하기 어려워도 알 수 있게 모양을 다르게 한다. */
export const STATES: Partial<Record<State, { label: string; mark: string; color: string }>> = {
  down: { label: '장애', mark: '!', color: 'caution' },
  gone: { label: '없음', mark: '×', color: 'bg-warn text-bg' },
  limited: { label: '제한', mark: '?', color: 'bg-muted text-bg' },
};
