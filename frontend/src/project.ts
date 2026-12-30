export const REPO = 'https://github.com/zardkim/onelink';
/** 내용을 채운 채로 GitHub의 새 글 화면을 연다. 북마크의 주소는 넣지 않는다. */
export function issueLink(name: string, address: string, device: string, version = ''): string {
  const lines = [`- App: ${name || '-'}`, `- Address: \`${address}\``, `- Device: ${device || '-'}`, ...(version ? [`- OneLink: ${version}`] : [])];
  return `${REPO}/issues/new?${new URLSearchParams({ title: `[App link] ${name || address} (${address})`, body: `This app address does not open.\n\n${lines.join('\n')}\n` })}`;
}
