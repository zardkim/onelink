export interface Language {
  name: string;
  /** 프로필 메뉴에서 아이콘 대신 쓰는 글자 */
  mark: string;
  messages: Record<string, string>;
}

/** {n}은 값으로, {n|bookmark|bookmarks}는 n이 1이면 앞의 낱말로, 아니면 뒤의 낱말로 바꾼다. */
export function fill(text: string, values: Record<string, string | number> = {}): string {
  return text.replace(/\{(\w+)(?:\|([^|}]*)\|([^|}]*))?\}/g, (_, key: string, one?: string, many?: string) =>
    one === undefined ? String(values[key] ?? '') : values[key] === 1 ? one : many!);
}
