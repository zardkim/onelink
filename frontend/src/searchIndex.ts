import { computed } from 'vue';
import list from './aliases.json';
import type { Bookmark } from './api';
import { parse, siteApp } from './appLink';
import { APPS } from './apps';
import { initials, letters } from './hangul';

/**
 * 북마크 검색의 색인. 'google'로 '구글'을, '플렉스'로 'plex'를 찾도록 같은 이름을 함께 적어 둔다.
 * 이름의 묶음은 앱 목록(apps.ts)과 aliases.json에서 온다. 더하려면 aliases.json에 한 줄을 넣는다.
 */
const plain = (text: string) => text.normalize('NFC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '');
const GROUPS = computed(() => {
  const groups = new Map<string, Set<string>>();
  for (const names of [...APPS.value.map((app) => app.names), ...(list as string[]).map((line) => line.split('|'))]) {
    // 한 글자 이름(X, 숲)은 아무 데나 맞으므로 주소로만 알아본다.
    for (const key of names.map(plain).filter((name) => name.length > 1)) groups.set(key, new Set([...(groups.get(key) ?? []), ...names]));
  }
  return groups;
});
const LONGEST = computed(() => Math.max(...[...GROUPS.value.keys()].map((key) => key.length)));

/** 글에 든 낱말과, 이어 붙인 두세 낱말로 같은 이름을 찾는다. '구글지도'처럼 붙여 쓴 것은 앞부분으로 찾는다. */
function others(text: string): string[] {
  const words = text.normalize('NFC').toLowerCase().match(/[\p{L}\p{N}]+/gu) ?? [];
  const out = new Set<string>();
  const add = (key: string) => GROUPS.value.get(key)?.forEach((name) => out.add(name));
  words.forEach((word, i) => {
    for (let n = 1; n <= 3 && i + n <= words.length; n++) add(words.slice(i, i + n).join(''));
    if (/^[\uac00-\ud7a3]/.test(word)) for (let n = Math.min(word.length - 1, LONGEST.value); n > 1; n--) add(word.slice(0, n));
  });
  return [...out];
}

interface Field { text: string; letters: string; first: string }
const field = (text: string): Field => ({ text: text.toLowerCase(), letters: letters(text), first: initials(text) });
/** 앞의 것에서 찾을수록 위에 나온다. */
export interface Entry { bookmark: Bookmark; title: Field; tags: Field[]; more: Field; category: Field; /** 함께 찾는 다른 이름 */ names: string[] }

export function entry(bookmark: Bookmark, category = ''): Entry {
  const { title, url } = bookmark;
  const tags = bookmark.tags ?? []; // 예전에 저장해 둔 목록에는 없다
  const to = parse(url);
  const same = new Set([...others(`${title} ${tags.join(' ')}`), ...(to ? others(to.hostname.split('.').slice(0, -1).join(' ')) : []), ...((to && siteApp(to))?.names ?? [])]);
  return {
    bookmark,
    title: field(title),
    tags: tags.map(field),
    // 띄어 쓴 이름을 붙여서 쳐도 찾는다.
    more: field([url, title.replace(/\s+/g, ''), ...[...same].flatMap((name) => [name, name.replace(/\s+/g, '')])].join('\n')),
    category: field(category),
    names: [...same].filter((name) => name.toLowerCase() !== title.toLowerCase()),
  };
}

const fits = (f: Field, q: Field) => f.text.includes(q.text) || f.letters.includes(q.letters) || (/^[\u3131-\u314e]+$/.test(q.text) && f.first.includes(q.letters));
/** 찾은 자리의 순서. 작을수록 앞이고, 없으면 -1 */
function rank(e: Entry, word: string): number {
  if (word.startsWith('#')) {
    const q = field(word.slice(1).replace(/_/g, ' '));
    return !q.text ? (e.tags.length ? 0 : -1) : e.tags.some((tag) => tag.text === q.text) ? 0 : e.tags.some((tag) => tag.letters.startsWith(q.letters)) ? 1 : -1;
  }
  const q = field(word);
  if (fits(e.title, q)) return e.title.letters.startsWith(q.letters) ? 0 : 1;
  if (e.tags.some((tag) => fits(tag, q))) return 2;
  if (fits(e.more, q)) return 3;
  return fits(e.category, q) ? 4 : -1;
}
/** 띄어 쓴 말이 모두 든 것만 찾는다. */
export function search(entries: Entry[], query: string): Bookmark[] {
  const words = query.normalize('NFC').toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  return entries
    .map((e) => {
      const ranks = words.map((word) => rank(e, word));
      return { b: e.bookmark, at: ranks.includes(-1) ? -1 : Math.max(...ranks) };
    })
    .filter((x) => x.at >= 0)
    .sort((a, b) => a.at - b.at)
    .map((x) => x.b);
}
/** 태그를 누르면 넣는 검색어. 띄어쓰기는 밑줄로 바꿔야 한 낱말이 된다. */
export const tagQuery = (tag: string) => `#${tag.replace(/ /g, '_')}`;
/** 많이 쓴 태그부터 */
export function tagCounts(rows: Bookmark[]): [string, number][] {
  const count = new Map<string, number>();
  for (const tag of rows.flatMap((b) => b.tags ?? [])) count.set(tag, (count.get(tag) ?? 0) + 1);
  return [...count].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
}
export const tagsOf = (rows: Bookmark[]) => tagCounts(rows).map(([tag]) => tag);
