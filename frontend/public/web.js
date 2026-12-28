// 아이폰에서 웹으로 열기. src/appLink.ts가 새 탭 안의 격리된 틀에 띄운다.
// 사파리는 누름으로 열린 탭의 이동을 앱으로 넘기지만, 출처가 다른 틀이 시작한 이동은 넘기지 않는다.
// 누른 효과가 1초 동안 이어지므로 그 뒤에 옮긴다.
const url = location.hash.slice(1);
if (top !== self && /^https?:\/\//i.test(url)) setTimeout(() => top.location.replace(url), 1100);
