export type Space = 'personal' | 'work';
export interface User { id: number; username: string; role: 'admin' | 'user'; is_active: boolean }
export interface Me extends User { theme: string; work_enabled: boolean; auto_category: boolean }
export interface AuthConfig { needs_setup: boolean; signup_enabled: boolean }
export interface ServerSettings { signup_enabled: boolean; allow_lan: boolean; check_hours: 0 | 1 | 6 | 24 }
export type State = 'ok' | 'limited' | 'gone' | 'down' | 'unknown';
export interface Category { id: number; space: Space; name: string; color: string; is_collapsed: boolean }
export interface Bookmark {
  id: number; category_id: number; title: string; url: string; icon: string | null; is_favorite: boolean; pending: boolean;
  check_enabled: boolean; state: State; reason: string; retrying: boolean; checked_at: string | null;
}
export interface Board { categories: Category[]; bookmarks: Bookmark[] }

export interface Found { id: number; category_id: number; category: string; title: string; url: string; similar: boolean }
export interface DuplicateGroup { key: string; kind: 'same' | 'similar'; space: Space; items: { id: number; created_at: string }[] }
export interface Device { id: number; name: string; created_at: string; last_used_at: string | null }
export interface Suggestion { category_id: number | null; new_name: string | null; source: 'history' | 'rule' | 'ai' | null; can_ask: boolean }
export interface AiSettings { enabled: boolean; model: string; has_key: boolean; models: { id: string; name: string }[]; last_error: string }
export interface ImportResult { added: number; duplicates: number; skipped: number; categories: number }

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

let onExpired = () => {};
export const whenExpired = (handler: () => void) => (onExpired = handler);

async function send(method: string, path: string, body?: unknown): Promise<Response> {
  const file = body instanceof Blob;
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      method,
      headers: body === undefined ? {} : { 'Content-Type': file ? 'text/html' : 'application/json' },
      body: body === undefined || file ? body : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, '서버에 연결할 수 없습니다. 잠시 후 다시 해 주세요.');
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    if (response.status === 401 && !path.startsWith('/auth/')) onExpired();
    throw new ApiError(response.status, typeof data?.detail === 'string' ? data.detail : '요청을 처리하지 못했습니다.');
  }
  return response;
}

export async function api<T = void>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await send(method, path, body);
  return (response.status === 204 ? undefined : await response.json()) as T;
}

/** 서버가 만든 파일을 받아 저장한다. 오류가 나면 화면에 남아 안내할 수 있다. */
export async function download(method: string, path: string, body?: unknown) {
  const response = await send(method, path, body);
  const link = document.createElement('a');
  link.href = URL.createObjectURL(await response.blob());
  link.download = /filename="([^"]+)"/.exec(response.headers.get('Content-Disposition') ?? '')?.[1] ?? 'onelink';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 60_000);
}

export const message = (error: unknown) => (error instanceof Error ? error.message : '알 수 없는 오류가 났습니다.');
