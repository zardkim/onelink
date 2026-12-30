import { onBeforeUnmount, ref, shallowRef, watch } from 'vue';
import { menu } from './menu';

/** 왼쪽으로 밀어 아이콘을 펼쳐 둔 줄. 하나만 열린다. */
const opened = shallowRef<HTMLElement | null>(null);
const shut = () => (opened.value = null);
document.addEventListener('pointerdown', (event) => opened.value && !opened.value.contains(event.target as Node) && shut(), true);
document.addEventListener('scroll', shut, { capture: true, passive: true });

const START = 8;
const PULL = 64;
const TILE = 36;

interface Options {
  enabled: () => boolean;
  /** 아이콘으로 볼 때. 자리가 좁아 펼치지 않고 조금만 밀린다 */
  tile: () => boolean;
  /** 펼칠 너비. 0이면 왼쪽으로 밀리지 않는다 */
  width: () => number;
  /** 오른쪽으로 밀 수 있는지 */
  right: () => boolean;
  onRight: () => void;
  /** 아이콘 보기에서 왼쪽으로 밀었을 때 */
  onLeft: (el: HTMLElement) => void;
}

/** 손가락으로 좌우로 밀기. 세로로 움직이면 스크롤에 맡긴다(줄에는 touch-action: pan-y가 있어야 한다). */
export function useSwipe(options: Options) {
  const dx = ref(0);
  const moving = ref(false);
  /** 지금 손을 떼면 오른쪽 동작을 한다 */
  const ready = ref(false);
  let el: HTMLElement | null = null;
  let from: { x: number; y: number; base: number } | null = null;

  function settle() {
    from = null;
    moving.value = ready.value = false;
    dx.value = el && opened.value === el ? -options.width() : 0;
  }
  watch(opened, () => !moving.value && settle());
  onBeforeUnmount(() => el && opened.value === el && shut());

  return {
    dx, moving, ready, shut,
    on: {
      touchstart(event: TouchEvent) {
        if (moving.value) settle();
        from = null;
        if (!options.enabled() || event.touches.length !== 1) return;
        el = event.currentTarget as HTMLElement;
        const { clientX: x, clientY: y } = event.touches[0]!;
        from = { x, y, base: opened.value === el ? -options.width() : 0 };
      },
      touchmove(event: TouchEvent) {
        if (!from) return;
        const { clientX, clientY } = event.touches[0]!;
        const [x, y] = [clientX - from.x, clientY - from.y];
        if (!moving.value) {
          if (Math.max(Math.abs(x), Math.abs(y)) < START) return;
          // 길게 눌러 메뉴가 이미 열렸거나, 세로로 움직였거나, 손가락을 더 댔다.
          if (menu.value || event.touches.length > 1 || Math.abs(x) < Math.abs(y) * 1.3) return void (from = null);
          moving.value = true;
        }
        if (event.cancelable) event.preventDefault();
        const most = options.tile() ? TILE + 8 : PULL + 24;
        const wide = options.width() && (options.tile() ? most : options.width() + 24);
        dx.value = Math.max(-wide, Math.min(from.base || !options.right() ? 0 : most, from.base + x));
        ready.value = dx.value >= (options.tile() ? TILE : PULL);
      },
      touchend(event: TouchEvent) {
        if (!moving.value) {
          // 펼친 줄을 누르면 사이트를 열지 않고 접는다. 아이콘은 그대로 눌린다.
          if (el && opened.value === el && !(event.target as Element).closest('[data-quick]')) {
            if (event.cancelable) event.preventDefault();
            shut();
          }
          from = null;
          return;
        }
        if (event.cancelable) event.preventDefault(); // 손을 떼면서 사이트가 열리지 않게 한다
        const [go, at, base] = [ready.value, dx.value, from!.base];
        if (options.tile()) {
          settle();
          if (go) options.onRight();
          else if (at <= -TILE) options.onLeft(el!);
          return;
        }
        const open = base ? at < -options.width() + 24 : at < -40;
        opened.value = open ? el : opened.value === el ? null : opened.value;
        settle();
        if (go) options.onRight();
      },
      touchcancel: settle,
    },
  };
}
