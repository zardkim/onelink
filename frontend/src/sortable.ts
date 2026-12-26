import Sortable from 'sortablejs';
import { onBeforeUnmount, shallowRef, watch, type Ref } from 'vue';

const idsOf = (el: HTMLElement) => [...el.children].map((c) => Number((c as HTMLElement).dataset.id)).filter(Boolean);

/** 손가락으로 끌면 스크롤과 충돌하므로 '순서 편집'을 켰을 때 손잡이로만 옮긴다. */
export const touch = !matchMedia('(hover: hover) and (pointer: fine)').matches;

/** 지금 끌고 있는 북마크. 사이드바의 카테고리에 놓으면 그쪽이 꺼내 가고, 목록의 순서는 바꾸지 않는다. */
export const dragged = shallowRef<number | null>(null);
export function takeDragged() {
  const id = dragged.value;
  dragged.value = null;
  return id;
}

/** 끌어서 순서 바꾸기. DOM은 원래대로 돌려놓고 결과만 알려 주므로 Vue가 그린 목록과 어긋나지 않는다. */
export function useSortable(
  el: Ref<HTMLElement | null>,
  enabled: () => boolean,
  options: { group: string; handle?: string; touchHandle: string; /** 목록 안에서 순서를 바꿀 수 있는지 */ sorting?: () => boolean; /** 다른 목록에서 받지 않는다 */ closed?: boolean; /** 단추 위에서도 끌린다. 파이어폭스는 단추로 시작한 브라우저 끌기를 막는다 */ byPointer?: boolean },
  done: (target: HTMLElement, ids: number[], id: number) => void,
) {
  let sortable: Sortable | undefined;
  const { touchHandle, sorting = () => true, closed, group, byPointer, ...rest } = options;
  // 목록이 나중에 생기거나 사라질 수 있다.
  watch(el, (now) => {
    sortable?.destroy();
    sortable = undefined;
    if (!now) return;
    sortable = Sortable.create(now, {
      ...rest,
      group: closed ? { name: group, put: false } : group,
      sort: sorting(),
      ...(byPointer && { forceFallback: true, fallbackOnBody: true, fallbackTolerance: 5, scrollSensitivity: 60, scrollSpeed: 14 }),
      ...(touch && { handle: touchHandle }),
      animation: 120,
      ghostClass: 'dragging',
      disabled: !enabled(),
      onStart({ item }) {
        if (options.group === 'bookmarks') dragged.value = Number(item.dataset.id);
      },
      onEnd({ item, from, to, oldIndex }) {
        const before = idsOf(from).join();
        const ids = idsOf(to);
        item.remove();
        from.insertBefore(item, from.children[oldIndex!] ?? null);
        if (options.group === 'bookmarks' && takeDragged() === null) return;
        if (from !== to || before !== idsOf(from).join()) done(to, ids, Number(item.dataset.id));
      },
    });
  }, { immediate: true, flush: 'post' });
  watch(enabled, (on) => sortable?.option('disabled', !on));
  watch(sorting, (on) => sortable?.option('sort', on));
  onBeforeUnmount(() => sortable?.destroy());
}
