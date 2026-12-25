export function luminance(hex: string) {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!;
}

export function contrast(a: string, b: string) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi! + 0.05) / (lo! + 0.05);
}

/** 카테고리 색 위에 올릴 글자색. 흰색과 검은색 중 하나는 어떤 색에서도 4.5:1을 넘는다. */
export const textOn = (hex: string) => (contrast('#ffffff', hex) >= 4.5 ? '#ffffff' : '#000000');
