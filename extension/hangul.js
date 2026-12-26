// frontend/src/hangul.ts와 같은 내용이다. 확장은 빌드 없이 그대로 배포하므로 따로 둔다. 둘이 같은지는 hangul.test.ts가 확인한다.
const FIRST = [...'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'];
const LAST = ' ㄱ ㄲ ㄱㅅ ㄴ ㄴㅈ ㄴㅎ ㄷ ㄹ ㄹㄱ ㄹㅁ ㄹㅂ ㄹㅅ ㄹㅌ ㄹㅍ ㄹㅎ ㅁ ㅂ ㅂㅅ ㅅ ㅆ ㅇ ㅈ ㅊ ㅋ ㅌ ㅍ ㅎ'.split(' ');
const PAIRS = { ㄳ: 'ㄱㅅ', ㄵ: 'ㄴㅈ', ㄶ: 'ㄴㅎ', ㄺ: 'ㄹㄱ', ㄻ: 'ㄹㅁ', ㄼ: 'ㄹㅂ', ㄽ: 'ㄹㅅ', ㄾ: 'ㄹㅌ', ㄿ: 'ㄹㅍ', ㅀ: 'ㄹㅎ', ㅄ: 'ㅂㅅ' };

const letters = (text) =>
  text.normalize('NFC').toLowerCase().replace(/[\uac00-\ud7a3ㄱ-ㅎ]/g, (c) => {
    const code = c.charCodeAt(0) - 0xac00;
    if (code < 0) return PAIRS[c] ?? c;
    return FIRST[Math.floor(code / 588)] + String.fromCharCode(0x314f + (Math.floor(code / 28) % 21)) + LAST[code % 28];
  });
const initials = (text) =>
  text.normalize('NFC').toLowerCase().replace(/[\uac00-\ud7a3]/g, (c) => FIRST[Math.floor((c.charCodeAt(0) - 0xac00) / 588)]);

/** 이름에 찾는 말이 들어 있는지 본다. 'ㄱㅂ'처럼 첫소리만 적어도 찾는다. */
export function found(name, query) {
  const q = query.trim();
  return letters(name).includes(letters(q)) || (/^[ㄱ-ㅎ\s]+$/.test(q) && initials(name).includes(letters(q)));
}
