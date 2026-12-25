/** 다른 앱이 공유한 내용에서 주소와 제목을 찾는다. 안드로이드는 주소를 url이 아니라 text에 섞어 보내는 일이 많다. */
export function readShared(given: { url?: unknown; text?: unknown; title?: unknown }) {
  const [url, text, title] = [given.url, given.text, given.title].map((v) => (typeof v === 'string' ? v.trim() : ''));
  const find = (from: string) => /https?:\/\/[^\s<>"']+/i.exec(from)?.[0].replace(/[.,!?;:]+$/, '');
  const link = find(url!) ?? (url || (find(text!) ?? find(title!) ?? ''));
  const words = (from: string) => {
    const [before, ...after] = link ? from.split(link) : [from];
    return [before, ...after.map((part) => part.replace(/^[.,!?;:]+/, ''))].join(' ').replace(/\s+/g, ' ').trim();
  };
  const rest = words(text!);
  // 긴 글은 제목이 아니라 본문을 고른 것이므로 쓰지 않는다. 비워 두면 서버가 사이트 제목을 가져온다.
  return { url: link, title: words(title!) || (rest.length <= 120 ? rest : '') };
}
