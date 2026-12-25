export const $ = (id) => document.getElementById(id);

export const load = () => chrome.storage.local.get({ server: '', token: '', username: '', lastCategory: {} });
export const save = (values) => chrome.storage.local.set(values);

/** 권한은 사용자가 입력한 서버 하나에만 받는다. 포트는 권한 형식에 넣을 수 없어 뺀다. */
export function permissionFor(server) {
  const { protocol, hostname } = new URL(server);
  return { origins: [`${protocol}//${hostname}/*`] };
}

export class ApiError extends Error {
  constructor(status, text) {
    super(text);
    this.status = status;
  }
}

export async function api({ server, token }, method, path, body) {
  let response;
  try {
    response = await fetch(`${server}/api/v1${path}`, {
      method,
      credentials: 'omit',
      cache: 'no-store',
      headers: {
        ...(token && { Authorization: `Bearer ${token}` }),
        ...(body && { 'Content-Type': 'application/json' }),
      },
      body: body && JSON.stringify(body),
      signal: AbortSignal.timeout(15000),
    });
  } catch {
    throw new ApiError(0, `${server}에 연결할 수 없습니다. 주소와 서버 상태를 확인해 주세요.`);
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(response.status, typeof data?.detail === 'string' ? data.detail : '서버가 요청을 처리하지 못했습니다.');
  }
  if (!data) throw new ApiError(0, '이 주소는 OneLink 서버가 아닌 것 같습니다.');
  return data;
}

export function applyTheme(id) {
  // 라이트·다크가 아닌 테마를 쓰는 계정에서는 시스템 설정을 따른다.
  if (id === 'light' || id === 'dark') document.documentElement.dataset.theme = id;
}

export function chip(label, pressed, onClick) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'chip';
  button.textContent = label;
  button.setAttribute('aria-pressed', pressed);
  button.addEventListener('click', onClick);
  return button;
}
