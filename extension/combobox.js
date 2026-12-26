import { $, t } from './common.js';
import { found } from './hangul.js';

const POPUP_HEIGHT = 600; // 크롬이 허용하는 팝업의 최대 높이

/** 이름을 쳐서 찾는 카테고리 선택. onPick(카테고리 또는 null, 새로 만들 이름) */
export function combobox(onPick) {
  const input = $('category');
  const list = $('category-list');
  let categories = [];
  let chosen = null;
  let query = null; // 찾는 말. 치기 전에는 null이고 고른 이름이 보인다.
  let active = 0;
  let options = [];

  const paint = () => {
    input.value = query ?? chosen?.name ?? t('newCategory');
    $('category-color').style.background = chosen?.color ?? 'none';
    $('category-color').textContent = chosen ? '' : '+';
    $('category-color').hidden = query !== null;
    input.classList.toggle('typing', query !== null);
  };

  function mark(index) {
    active = index;
    options.forEach(({ element }, i) => element.setAttribute('aria-selected', i === index));
    options[index].element.scrollIntoView({ block: 'nearest' });
    input.setAttribute('aria-activedescendant', options[index].element.id);
  }

  function row(name, color, index, pick) {
    const element = document.createElement('li');
    element.id = `category-${index}`;
    element.role = 'option';
    const swatch = document.createElement('span');
    swatch.className = 'swatch';
    swatch.ariaHidden = 'true';
    if (color) swatch.style.background = color;
    else swatch.textContent = '+';
    const text = document.createElement('span');
    text.textContent = name;
    element.append(swatch, text);
    element.addEventListener('mousemove', () => active !== index && mark(index));
    element.addEventListener('click', () => choose(index));
    return { element, pick };
  }

  function show() {
    const typed = (query ?? '').trim();
    const rows = typed ? categories.filter((c) => found(c.name, typed)) : categories;
    const exists = categories.some((c) => c.name.toLowerCase() === typed.toLowerCase());
    const fresh = typed && !exists ? typed.slice(0, 60) : '';
    options = rows.map((c, i) => row(c.name, c.color, i, () => onPick(c)));
    options.push(row(fresh ? t('makeCategory', fresh) : t('newCategory'), null, rows.length, () => onPick(null, fresh)));
    options.at(-1).element.classList.add('make');
    list.replaceChildren(...options.map((o) => o.element));
    if (!rows.length) {
      const none = document.createElement('li');
      none.role = 'presentation';
      none.className = 'hint';
      none.textContent = t('noCategory');
      list.prepend(none);
    }
    list.hidden = false;
    input.setAttribute('aria-expanded', true);
    // 목록은 아래 내용 위에 겹친다. 팝업이 짧으면 그만큼 늘린다.
    const top = input.getBoundingClientRect().bottom + scrollY + 4;
    list.style.maxHeight = `${Math.max(120, Math.min(240, POPUP_HEIGHT - top - 12))}px`;
    document.body.style.minHeight = `${top + list.offsetHeight + 12}px`;
    mark(typed ? 0 : chosen ? rows.indexOf(chosen) : rows.length);
  }

  function hide() {
    list.hidden = true;
    query = null;
    document.body.style.minHeight = '';
    input.setAttribute('aria-expanded', false);
    input.removeAttribute('aria-activedescendant');
    paint();
  }

  function choose(index) {
    const { pick } = options[index];
    hide();
    pick();
  }

  input.addEventListener('click', () => {
    if (!list.hidden) return;
    show();
    input.select();
  });
  input.addEventListener('focus', () => input.select());
  input.addEventListener('blur', hide);
  input.addEventListener('input', () => {
    query = input.value;
    paint();
    show();
  });
  input.addEventListener('keydown', (event) => {
    if (event.isComposing && event.key !== 'Escape') return;
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      if (list.hidden) return show();
      mark((active + (event.key === 'ArrowDown' ? 1 : options.length - 1)) % options.length);
    } else if (event.key === 'Enter' && !list.hidden) {
      event.preventDefault();
      choose(active);
    } else if (event.key === 'Escape' && !list.hidden) {
      event.preventDefault(); // 팝업은 닫지 않는다
      hide();
    }
  });
  // 누르는 동안 입력칸이 초점을 잃으면 목록이 먼저 닫힌다.
  list.addEventListener('mousedown', (event) => event.preventDefault());
  $('category-toggle').addEventListener('mousedown', (event) => event.preventDefault());
  $('category-toggle').addEventListener('click', () => {
    if (!list.hidden) return hide();
    input.focus();
    show();
  });

  return (all, id) => {
    categories = all;
    chosen = all.find((c) => c.id === id) ?? null;
    if (query === null) paint();
  };
}
