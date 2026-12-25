export type Space = 'personal' | 'work';
export interface User { id: number; username: string; role: 'admin' | 'user'; is_active: boolean }
export interface Me extends User { theme: string; work_enabled: boolean }
export interface AuthConfig { needs_setup: boolean; signup_enabled: boolean }
export interface ServerSettings { signup_enabled: boolean; allow_lan: boolean }
export interface Category { id: number; space: Space; name: string; color: string; is_collapsed: boolean }
export interface Bookmark {
  id: number; category_id: number; title: string; url: string; icon: string | null; is_favorite: boolean; pending: boolean;
}
export interface Board { categories: Category[]; bookmarks: Bookmark[] }

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

let onExpired = () => {};
export const whenExpired = (handler: () => void) => (onExpired = handler);

export async function api<T = void>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      method,
      headers: body === undefined ? {} : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, '서버에 연결할 수 없습니다. 잠시 후 다시 해 주세요.');
  }
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith('/auth/')) onExpired();
    throw new ApiError(response.status, typeof data?.detail === 'string' ? data.detail : '요청을 처리하지 못했습니다.');
  }
  return data as T;
}

export const message = (error: unknown) => (error instanceof Error ? error.message : '알 수 없는 오류가 났습니다.');
