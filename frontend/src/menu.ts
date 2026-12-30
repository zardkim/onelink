import { shallowRef, type Component } from 'vue';
import { store } from './store';

export interface MenuItem {
  label: string; icon: Component; bad?: boolean;
  run?: () => void;
  /** 누르면 같은 자리에 이어서 열리는 메뉴 */
  more?: () => MenuItem[];
  /** 여럿 중 하나를 고르는 항목에서 지금 고른 것인지 */
  checked?: boolean;
  tip?: string;
  /** 휴대폰에서 줄을 밀어 쓰는 것. 0은 오른쪽, 나머지는 왼쪽으로 밀면 이 순서로 나온다 */
  quick?: number;
  /** 밀어서 나온 아이콘의 바탕색 */
  color?: string;
}
interface Point { x: number; y: number }
interface OpenMenu { label: string; items: MenuItem[]; at: DOMRect | Point; source: HTMLElement; /** 아이콘만 가로로 늘어놓는다 */ bar?: boolean }

/** 지금 열린 메뉴. 하나만 열리며 MenuHost.vue가 그린다. */
export const menu = shallowRef<OpenMenu | null>(null);

export function openMenu(label: string, items: MenuItem[], source: HTMLElement, at: DOMRect | Point = source.getBoundingClientRect(), bar = false) {
  menu.value = { label, items, source, at, bar };
}

let timer = 0;
let held = false;
const HOLD = 500;

/** 길게 누르기를 그만둔다. */
export const letGo = () => clearTimeout(timer);

/** 마우스 오른쪽 단추와, 휴대폰에서 길게 누르기로 메뉴를 연다. Shift를 누르면 브라우저 메뉴가 나온다. */
export function holdMenu(label: string, items: () => MenuItem[], enabled = true) {
  if (!enabled || store.offline) return {};
  const open = (event: Event, at: Point) => openMenu(label, items(), event.currentTarget as HTMLElement, at);
  const cancel = letGo;
  return {
    contextmenu(event: MouseEvent) {
      if (event.shiftKey) return;
      event.preventDefault();
      cancel();
      if (!held) open(event, { x: event.clientX, y: event.clientY });
    },
    touchstart(event: TouchEvent) {
      cancel();
      held = false;
      const touch = event.touches[0]!;
      const target = event.currentTarget as HTMLElement;
      // 아이폰은 길게 눌러도 contextmenu를 알려 주지 않는다.
      if (event.touches.length === 1) timer = window.setTimeout(() => {
        held = true;
        openMenu(label, items(), target, { x: touch.clientX, y: touch.clientY });
      }, HOLD);
    },
    touchmove: cancel,
    touchcancel: cancel,
    touchend(event: TouchEvent) {
      cancel();
      if (held && event.cancelable) event.preventDefault(); // 손을 떼면서 사이트가 열리지 않게 한다
      held = false;
    },
  };
}
