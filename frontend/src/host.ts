/** URL.parse()는 iOS 17과 2024년 이전 브라우저에 없다. */
export function hostOf(url: string): string {
  try {
    return new URL(url).host || url;
  } catch {
    return url;
  }
}
