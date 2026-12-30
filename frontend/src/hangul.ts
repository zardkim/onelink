const FIRST = [...'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'];
const LAST = ' ㄱ ㄲ ㄱㅅ ㄴ ㄴㅈ ㄴㅎ ㄷ ㄹ ㄹㄱ ㄹㅁ ㄹㅂ ㄹㅅ ㄹㅌ ㄹㅍ ㄹㅎ ㅁ ㅂ ㅂㅅ ㅅ ㅆ ㅇ ㅈ ㅊ ㅋ ㅌ ㅍ ㅎ'.split(' ');
const PAIRS: Record<string, string> = { ㄳ: 'ㄱㅅ', ㄵ: 'ㄴㅈ', ㄶ: 'ㄴㅎ', ㄺ: 'ㄹㄱ', ㄻ: 'ㄹㅁ', ㄼ: 'ㄹㅂ', ㄽ: 'ㄹㅅ', ㄾ: 'ㄹㅌ', ㄿ: 'ㄹㅍ', ㅀ: 'ㄹㅎ', ㅄ: 'ㅂㅅ' };

/** 글자를 자모로 푼다. '개발'을 치는 도중의 '갭'도 '개발'의 앞부분과 같아진다. */
export const letters = (text: string) =>
  text.normalize('NFC').toLowerCase().replace(/[\uac00-\ud7a3ㄱ-ㅎ]/g, (c) => {
    const code = c.charCodeAt(0) - 0xac00;
    if (code < 0) return PAIRS[c] ?? c;
    return FIRST[Math.floor(code / 588)]! + String.fromCharCode(0x314f + (Math.floor(code / 28) % 21)) + LAST[code % 28]!;
  });
export const initials = (text: string) =>
  text.normalize('NFC').toLowerCase().replace(/[\uac00-\ud7a3]/g, (c) => FIRST[Math.floor((c.charCodeAt(0) - 0xac00) / 588)]!);

/** 이름에 찾는 말이 들어 있는지 본다. 'ㄱㅂ'처럼 첫소리만 적어도 찾는다. */
export function found(name: string, query: string): boolean {
  const q = query.trim();
  return letters(name).includes(letters(q)) || (/^[ㄱ-ㅎ\s]+$/.test(q) && initials(name).includes(letters(q)));
}
