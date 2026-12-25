import Sortable from 'sortablejs';
import { onBeforeUnmount, onMounted, watch, type Ref } from 'vue';

const idsOf = (el: HTMLElement) => [...el.children].map((c) => Number((c as HTMLElement).dataset.id)).filter(Boolean);

/** 끌어서 순서 바꾸기. DOM은 원래대로 돌려놓고 결과만 알려 주므로 Vue가 그린 목록과 어긋나지 않는다. */
export function useSortable(
  el: Ref<HTMLElement | null>,
  enabled: () => boolean,
  options: { group: string; handle?: string },
  done: (target: HTMLElement, ids: number[]) => void,
) {
  let sortable: Sortable | undefined;
  // 손가락으로는 스크롤과 충돌하므로 마우스에서만 쓴다. 터치에서는 메뉴의 '앞으로/뒤로'를 쓴다.
  const mouse = matchMedia('(hover: hover) and (pointer: fine)').matches;
  onMounted(() => {
    if (!mouse || !el.value) return;
    sortable = Sortable.create(el.value, {
      ...options,
      animation: 120,
      ghostClass: 'dragging',
      disabled: !enabled(),
      onEnd({ item, from, to, oldIndex }) {
        const before = idsOf(from).join();
        const ids = idsOf(to);
        item.remove();
        from.insertBefore(item, from.children[oldIndex!] ?? null);
        if (from !== to || before !== idsOf(from).join()) done(to, ids);
      },
    });
  });
  watch(enabled, (on) => sortable?.option('disabled', !on));
  onBeforeUnmount(() => sortable?.destroy());
}
