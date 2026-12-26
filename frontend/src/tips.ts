/** 요소에 띄울 설명. 이름이 보이지 않는 단추는 읽어 주는 이름을, 잘린 글자는 전체를 보여 준다. */
export function tipFor(start: Element | null): { el: HTMLElement; text: string } | null {
  for (let el = start instanceof HTMLElement ? start : start?.parentElement ?? null; el && el !== document.body; el = el.parentElement) {
    if (el.dataset.tip !== undefined) return el.dataset.tip && !opened(el) ? { el, text: el.dataset.tip } : null;
    if (el.matches('button, a, input[type=checkbox]')) {
      const label = el.getAttribute('aria-label');
      return label && !opened(el) && el.innerText.trim() !== label ? { el, text: label } : null;
    }
    const cut = /truncate|line-clamp/.test(el.className) && (el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 2);
    if (cut) {
      // 링크에 따로 적은 설명이 있으면 그쪽이 더 자세하다.
      const outer = el.parentElement?.closest<HTMLElement>('[data-tip]');
      return outer?.dataset.tip ? { el: outer, text: outer.dataset.tip } : { el, text: el.innerText };
    }
  }
  return null;
}
const opened = (el: Element) => el.getAttribute('aria-expanded') === 'true' && el.hasAttribute('aria-haspopup');
