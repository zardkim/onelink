export const $ = (id) => document.getElementById(id);

/** _locales의 문구. 브라우저가 쓰는 언어를 따른다. */
export const t = (key, ...values) => chrome.i18n.getMessage(key, values);
document.documentElement.lang = t('language');
for (const element of document.querySelectorAll('[data-t]')) element.textContent = t(element.dataset.t);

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
        'Accept-Language': t('language'),
        ...(token && { Authorization: `Bearer ${token}` }),
        ...(body && { 'Content-Type': 'application/json' }),
      },
      body: body && JSON.stringify(body),
      signal: AbortSignal.timeout(15000),
    });
  } catch {
    throw new ApiError(0, t('offline', server));
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(response.status, typeof data?.detail === 'string' ? data.detail : t('failed'));
  }
  if (!data) throw new ApiError(0, t('notOneLink'));
  return data;
}

/** '1.10.0' > '1.9.0' 처럼 숫자로 비교한다. */
export function isNewer(a, b) {
  const [x, y] = [a, b].map((v) => v.split('.').map(Number));
  for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0);
  return false;
}
export const version = chrome.runtime.getManifest().version;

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
