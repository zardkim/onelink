/** HTTP로 연 내부망 주소에서는 브라우저가 클립보드를 주지 않아 예전 방식으로 복사한다. */
export async function copy(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const box = document.createElement('textarea');
    box.value = text;
    box.style.position = 'fixed';
    // 대화 상자가 열려 있으면 그 밖의 칸은 고를 수 없다.
    ([...document.querySelectorAll('dialog[open]')].at(-1) ?? document.body).append(box);
    box.select();
    const ok = document.execCommand('copy');
    box.remove();
    return ok;
  }
}
