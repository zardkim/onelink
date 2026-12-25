import { reactive } from 'vue';

export type Tone = 'ok' | 'info' | 'bad';
export interface Toast { id: number; tone: Tone; text: string }

export const toasts = reactive<Toast[]>([]);
const timers = new Map<number, number>();
let last = 0;

export function dismiss(id: number) {
  hold(id);
  const at = toasts.findIndex((n) => n.id === id);
  if (at >= 0) toasts.splice(at, 1);
}
/** 읽는 동안(마우스를 올리거나 초점이 있을 때)에는 사라지지 않는다. */
export function hold(id: number) {
  clearTimeout(timers.get(id));
  timers.delete(id);
}
export function release({ id, tone }: Toast) {
  hold(id);
  timers.set(id, window.setTimeout(() => dismiss(id), tone === 'bad' ? 8000 : 4500));
}

export function toast(text: string, tone: Tone = 'ok') {
  const same = toasts.find((n) => n.text === text && n.tone === tone);
  if (same) dismiss(same.id); // 같은 오류가 이어져도 하나만 보인다
  const made: Toast = { id: ++last, tone, text };
  toasts.push(made);
  while (toasts.length > 4) dismiss(toasts[0]!.id);
  release(made);
}
