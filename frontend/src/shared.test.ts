import { expect, it } from 'vitest';
import { readShared } from './shared';

it.each([
  [{ url: 'https://a.com/x?b=1', title: '제목' }, 'https://a.com/x?b=1', '제목'],
  [{ url: 'a.com', title: '북마클릿 아닌 주소' }, 'a.com', '북마클릿 아닌 주소'],
  [{ text: 'https://a.com/x', title: '크롬에서 공유' }, 'https://a.com/x', '크롬에서 공유'],
  [{ text: '재미있는 글 https://a.com/x' }, 'https://a.com/x', '재미있는 글'],
  [{ text: '보세요\nhttps://a.com/x.' }, 'https://a.com/x', '보세요'],
  [{ text: 'https://ko.wikipedia.org/wiki/서울_(도시)' }, 'https://ko.wikipedia.org/wiki/서울_(도시)', ''],
  [{ title: 'https://a.com', text: 'https://a.com' }, 'https://a.com', ''],
  [{ text: `${'긴 글 '.repeat(50)} https://a.com` }, 'https://a.com', ''],
  [{ text: '주소가 없는 글' }, '', '주소가 없는 글'],
  [{ url: ['a', 'b'] }, '', ''],
  [{}, '', ''],
])('%o', (given, url, title) => expect(readShared(given)).toEqual({ url, title }));
